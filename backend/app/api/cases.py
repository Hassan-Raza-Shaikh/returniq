"""Case lifecycle, order matching, policy evaluation, human approval, costs, and evidence routes."""

from datetime import datetime, timezone
from decimal import Decimal
import os
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.api.orders import serialize_order
from app.config import settings
from app.db.session import get_db
from app.services.storage_service import load_evidence, save_evidence
from app.models.entities import (
    Case,
    CaseCost,
    CaseEvent,
    CaseMessage,
    CaseResolution,
    Customer,
    EvidenceFile,
    FulfilmentEvent,
    Order,
    OrderItem,
    ProductVariant,
    User,
)
from app.schemas.schemas import (
    ApproveResolutionRequest,
    CaseCostOut,
    CaseCreateRequest,
    CaseDetailOut,
    CaseEventOut,
    CaseListItemOut,
    CaseMessageOut,
    CaseResolutionOut,
    CostCreateRequest,
    EvidenceFileOut,
    MatchOrderRequest,
    PolicyEvaluationResult,
    ProposeResolutionRequest,
    RequestInfoRequest,
    StatusTransitionRequest,
)
from app.services.audit_service import mask_phone, record_event
from app.services.auth_service import get_current_user
from app.services.case_workflow import get_allowed_next_statuses, validate_transition
from app.services.complaint_extractor import draft_customer_response
from app.services.cost_service import compute_cost_summary
from app.services.order_matcher import check_duplicate_case_for_order
from app.services.policy_engine import evaluate_case_policy

router = APIRouter(prefix="/cases", tags=["cases"])


def _load_case_or_404(db: Session, case_id: str, shop_id: str) -> Case:
    case = (
        db.query(Case)
        .options(
            joinedload(Case.customer),
            joinedload(Case.assignee),
            joinedload(Case.order)
            .joinedload(Order.customer),
            joinedload(Case.order)
            .joinedload(Order.items)
            .joinedload(OrderItem.variant)
            .joinedload(ProductVariant.product),
            joinedload(Case.order)
            .joinedload(Order.fulfilment_events)
            .joinedload(FulfilmentEvent.recorded_variant),
            joinedload(Case.messages),
            joinedload(Case.events).joinedload(CaseEvent.actor),
            joinedload(Case.resolutions).joinedload(CaseResolution.approver),
            joinedload(Case.costs).joinedload(CaseCost.recorder),
            joinedload(Case.evidence_files),
        )
        .filter(Case.id == case_id, Case.shop_id == shop_id)
        .first()
    )
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found in your shop.")
    return case


def serialize_case_detail(db: Session, case: Case) -> CaseDetailOut:
    user_lookup: dict[str, str] = {}
    for u in db.query(User).filter(User.shop_id == case.shop_id).all():
        user_lookup[u.id] = u.name

    dup_warn, _, _ = check_duplicate_case_for_order(db, case.shop_id, case.order_id, exclude_case_id=case.id)

    return CaseDetailOut(
        id=case.id,
        shop_id=case.shop_id,
        case_reference=case.case_reference,
        category=case.category,
        summary=case.summary,
        status=case.status,
        priority=case.priority,
        assigned_to=case.assigned_to,
        assignee_name=case.assignee.name if case.assignee else None,
        extracted_json=case.extracted_json,
        policy_result_json=case.policy_result_json,
        allowed_next_statuses=get_allowed_next_statuses(case.status),
        created_at=case.created_at,
        closed_at=case.closed_at,
        customer_id=case.customer_id,
        customer_name=case.customer.name if case.customer else None,
        masked_phone=mask_phone(case.customer.phone) if case.customer else None,
        order=serialize_order(case.order) if case.order else None,
        messages=[
            CaseMessageOut(
                id=m.id,
                direction=m.direction,
                channel=m.channel,
                message_text=m.message_text,
                language=m.language,
                created_at=m.created_at,
            )
            for m in case.messages
        ],
        events=[
            CaseEventOut(
                id=ev.id,
                actor_id=ev.actor_id,
                actor_name=ev.actor.name if ev.actor else "System",
                event_type=ev.event_type,
                old_value=ev.old_value,
                new_value=ev.new_value,
                reason=ev.reason,
                created_at=ev.created_at,
            )
            for ev in case.events
        ],
        resolutions=[
            CaseResolutionOut(
                id=r.id,
                proposed_action=r.proposed_action,
                approved_action=r.approved_action,
                decision=r.decision,
                draft_response=r.draft_response,
                approved_response=r.approved_response,
                policy_version=r.policy_version,
                proposed_by_name=user_lookup.get(r.proposed_by) if r.proposed_by else None,
                approved_by_name=r.approver.name if r.approver else None,
                approved_at=r.approved_at,
                created_at=r.created_at,
            )
            for r in case.resolutions
        ],
        costs=[
            CaseCostOut(
                id=c.id,
                cost_type=c.cost_type,
                amount=c.amount,
                currency=c.currency,
                note=c.note,
                recorded_by_name=c.recorder.name if c.recorder else "Staff",
                created_at=c.created_at,
            )
            for c in case.costs
        ],
        cost_summary=compute_cost_summary(case.costs),
        evidence_files=[
            EvidenceFileOut(
                id=ef.id,
                original_filename=ef.original_filename,
                media_type=ef.media_type,
                non_authoritative_notes=ef.non_authoritative_notes,
                uploaded_by_name=user_lookup.get(ef.uploaded_by, "Staff"),
                created_at=ef.created_at,
                download_url=f"/cases/{case.id}/evidence/{ef.id}",
            )
            for ef in case.evidence_files
        ],
        duplicate_warning=dup_warn,
    )


def _next_case_reference(db: Session, shop_id: str) -> str:
    count = db.query(Case).filter(Case.shop_id == shop_id).count()
    return f"RET-{1001 + count}"


@router.post("", response_model=CaseDetailOut, status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CaseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a complaint case from staff-reviewed extraction and optional verified order."""
    order: Order | None = None
    customer_id = payload.customer_id

    if payload.order_id:
        order = (
            db.query(Order)
            .filter(Order.id == payload.order_id, Order.shop_id == current_user.shop_id)
            .first()
        )
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected order not found in your shop.")
        customer_id = order.customer_id
    elif customer_id:
        cust = (
            db.query(Customer)
            .filter(Customer.id == customer_id, Customer.shop_id == current_user.shop_id)
            .first()
        )
        if not cust:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found in your shop.")

    assignee_id = payload.assigned_to or current_user.id
    if assignee_id:
        assignee = db.query(User).filter(User.id == assignee_id, User.shop_id == current_user.shop_id).first()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid assignee for this shop.")

    initial_status = "UNDER_REVIEW" if order else "NEEDS_ORDER_MATCH"
    case_ref = _next_case_reference(db, current_user.shop_id)
    # Ensure uniqueness
    while db.query(Case).filter(Case.shop_id == current_user.shop_id, Case.case_reference == case_ref).first():
        case_ref = f"RET-{uuid.uuid4().hex[:6].upper()}"

    case = Case(
        shop_id=current_user.shop_id,
        case_reference=case_ref,
        customer_id=customer_id,
        order_id=order.id if order else None,
        category=payload.extraction.issue_category,
        summary=payload.extraction.summary,
        status=initial_status,
        priority=payload.priority,
        assigned_to=assignee_id,
        extracted_json=payload.extraction.model_dump(),
    )
    db.add(case)
    db.flush()

    db.add(
        CaseMessage(
            case_id=case.id,
            direction="INBOUND",
            channel=payload.channel,
            message_text=payload.message_text,
            language=payload.extraction.language,
        )
    )
    record_event(
        db=db,
        case_id=case.id,
        actor_id=current_user.id,
        event_type="CASE_CREATED",
        old_value=None,
        new_value=initial_status,
        reason=(
            f"Case created by {current_user.name} with linked order {order.order_number}."
            if order
            else f"Case created by {current_user.name}; order match pending."
        ),
    )
    db.commit()
    loaded = _load_case_or_404(db, case.id, current_user.shop_id)
    return serialize_case_detail(db, loaded)


@router.get("", response_model=list[CaseListItemOut])
def list_cases(
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    assignee: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Case)
        .options(
            joinedload(Case.customer),
            joinedload(Case.order),
            joinedload(Case.assignee),
            joinedload(Case.costs),
        )
        .filter(Case.shop_id == current_user.shop_id)
    )
    if status_filter:
        q = q.filter(Case.status == status_filter)
    if category:
        q = q.filter(Case.category == category)
    if assignee:
        q = q.filter(Case.assigned_to == assignee)
    if start_date:
        try:
            sd = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
            q = q.filter(Case.created_at >= sd)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format (expected YYYY-MM-DD).")
    if end_date:
        try:
            ed = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
            q = q.filter(Case.created_at <= ed)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format (expected YYYY-MM-DD).")

    cases = q.order_by(Case.created_at.desc()).all()
    results = []
    for c in cases:
        csum = compute_cost_summary(c.costs)
        results.append(
            CaseListItemOut(
                id=c.id,
                case_reference=c.case_reference,
                customer_name=c.customer.name if c.customer else None,
                masked_phone=mask_phone(c.customer.phone) if c.customer else None,
                category=c.category,
                summary=c.summary,
                status=c.status,
                priority=c.priority,
                order_id=c.order_id,
                order_number=c.order.order_number if c.order else None,
                assignee_name=c.assignee.name if c.assignee else None,
                eligibility=(c.policy_result_json or {}).get("eligibility") if c.policy_result_json else None,
                operational_cost=csum.operational_case_cost if csum.has_recorded_operational_costs else None,
                created_at=c.created_at,
                closed_at=c.closed_at,
            )
        )
    return results


@router.get("/{case_id}", response_model=CaseDetailOut)
def get_case_detail(
    case_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    return serialize_case_detail(db, case)


@router.post("/{case_id}/match-order", response_model=CaseDetailOut)
def link_order_to_case(
    case_id: str,
    payload: MatchOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit staff confirmation is required to link an order.",
        )
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    order = db.query(Order).filter(Order.id == payload.order_id, Order.shop_id == current_user.shop_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found in your shop.")

    old_order = case.order.order_number if case.order else "NONE"
    case.order_id = order.id
    case.customer_id = order.customer_id

    if case.status in ("NEW", "NEEDS_ORDER_MATCH", "NEEDS_INFORMATION"):
        old_status = case.status
        case.status = "UNDER_REVIEW"
        record_event(
            db, case.id, current_user.id, "STATUS_CHANGED",
            old_value=old_status, new_value="UNDER_REVIEW",
            reason=f"Order {order.order_number} linked by staff.",
        )

    record_event(
        db, case.id, current_user.id, "ORDER_MATCHED",
        old_value=old_order, new_value=order.order_number,
        reason=payload.reason,
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/evaluate-policy", response_model=CaseDetailOut)
def evaluate_policy_endpoint(
    case_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    result = evaluate_case_policy(db, case)
    case.policy_result_json = result.model_dump(mode="json")

    record_event(
        db,
        case.id,
        current_user.id,
        "POLICY_EVALUATED",
        old_value=None,
        new_value=f"{result.eligibility} (v{result.policy_version})",
        reason=f"Reason codes: {', '.join(result.reason_codes)}; next action: {result.next_action}",
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/propose-resolution", response_model=CaseDetailOut)
def propose_resolution_endpoint(
    case_id: str,
    payload: ProposeResolutionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    policy_res = evaluate_case_policy(db, case)
    case.policy_result_json = policy_res.model_dump(mode="json")

    proposed_action = payload.proposed_action or policy_res.next_action
    lang = (case.extracted_json or {}).get("language", "english")
    if case.messages:
        lang = case.messages[0].language or lang

    draft = draft_customer_response(
        language=lang,
        customer_name=case.customer.name if case.customer else None,
        order_number=case.order.order_number if case.order else None,
        proposed_action=proposed_action,
        policy_result=policy_res,
    )
    if payload.custom_note:
        draft = f"{draft}\n\n[Note: {payload.custom_note}]"

    res = CaseResolution(
        case_id=case.id,
        proposed_action=proposed_action,
        decision="PENDING",
        draft_response=draft,
        policy_version=policy_res.policy_version,
        proposed_by=current_user.id,
    )
    db.add(res)

    if case.status in ("NEW", "NEEDS_INFORMATION", "UNDER_REVIEW"):
        old_status = case.status
        case.status = "AWAITING_APPROVAL"
        record_event(
            db, case.id, current_user.id, "STATUS_CHANGED",
            old_value=old_status, new_value="AWAITING_APPROVAL",
            reason=f"Proposed resolution '{proposed_action}' queued for human approval.",
        )

    record_event(
        db, case.id, current_user.id, "RESOLUTION_PROPOSED",
        old_value=None, new_value=proposed_action,
        reason=f"Grounded in policy v{policy_res.policy_version} ({policy_res.eligibility}).",
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/approve-resolution", response_model=CaseDetailOut)
def approve_resolution_endpoint(
    case_id: str,
    payload: ApproveResolutionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)

    # Role-based control for financial refund / adjustment approvals
    action_upper = payload.approved_action.upper()
    is_financial_refund = any(k in action_upper for k in ("REFUND", "PAYOUT", "FINANCIAL_ADJUSTMENT"))
    if payload.decision in ("APPROVED", "EDITED_AND_APPROVED") and is_financial_refund and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a store owner/admin can approve refund payouts or financial adjustments.",
        )

    latest_res = case.resolutions[-1] if case.resolutions else None
    now = datetime.now(timezone.utc)

    if latest_res and latest_res.decision == "PENDING":
        latest_res.decision = payload.decision
        latest_res.approved_action = payload.approved_action
        latest_res.approved_response = payload.approved_response
        latest_res.approved_by = current_user.id
        latest_res.approved_at = now
    else:
        res = CaseResolution(
            case_id=case.id,
            proposed_action=payload.approved_action,
            approved_action=payload.approved_action,
            decision=payload.decision,
            draft_response=payload.approved_response,
            approved_response=payload.approved_response,
            policy_version=(case.policy_result_json or {}).get("policy_version"),
            proposed_by=current_user.id,
            approved_by=current_user.id,
            approved_at=now,
        )
        db.add(res)

    target_status = {
        "APPROVED": "APPROVED",
        "EDITED_AND_APPROVED": "APPROVED",
        "REQUEST_INFO": "NEEDS_INFORMATION",
        "REJECTED": "REJECTED",
    }[payload.decision]

    old_status = case.status
    if old_status != target_status:
        validate_transition(old_status, target_status)
        case.status = target_status
        if target_status == "REJECTED":
            case.closed_at = now
        record_event(
            db, case.id, current_user.id, "STATUS_CHANGED",
            old_value=old_status, new_value=target_status,
            reason=payload.reason,
        )

    lang = case.messages[0].language if case.messages else "english"
    db.add(
        CaseMessage(
            case_id=case.id,
            direction="OUTBOUND",
            channel=case.messages[0].channel if case.messages else "whatsapp",
            message_text=payload.approved_response,
            language=lang,
        )
    )
    record_event(
        db, case.id, current_user.id, f"RESOLUTION_{payload.decision}",
        old_value=None, new_value=payload.approved_action,
        reason=payload.reason,
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/request-information", response_model=CaseDetailOut)
def request_information_endpoint(
    case_id: str,
    payload: RequestInfoRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    old_status = case.status
    if old_status != "NEEDS_INFORMATION":
        validate_transition(old_status, "NEEDS_INFORMATION")
        case.status = "NEEDS_INFORMATION"
        record_event(
            db, case.id, current_user.id, "STATUS_CHANGED",
            old_value=old_status, new_value="NEEDS_INFORMATION",
            reason=payload.reason,
        )

    lang = case.messages[0].language if case.messages else "english"
    db.add(
        CaseMessage(
            case_id=case.id,
            direction="OUTBOUND",
            channel=case.messages[0].channel if case.messages else "whatsapp",
            message_text=payload.message_draft,
            language=lang,
        )
    )
    record_event(
        db, case.id, current_user.id, "INFORMATION_REQUESTED",
        old_value=None, new_value=", ".join(payload.missing_fields),
        reason=payload.reason,
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/status", response_model=CaseDetailOut)
def transition_case_status(
    case_id: str,
    payload: StatusTransitionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    validate_transition(case.status, payload.new_status)

    old_status = case.status
    case.status = payload.new_status
    if payload.new_status in ("RESOLVED", "REJECTED", "CLOSED"):
        case.closed_at = datetime.now(timezone.utc)
    elif old_status in ("RESOLVED", "REJECTED") and payload.new_status == "UNDER_REVIEW":
        case.closed_at = None

    if payload.assigned_to:
        assignee = db.query(User).filter(User.id == payload.assigned_to, User.shop_id == current_user.shop_id).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="Invalid assignee for this shop.")
        case.assigned_to = assignee.id

    record_event(
        db, case.id, current_user.id, "STATUS_CHANGED",
        old_value=old_status, new_value=payload.new_status,
        reason=payload.reason,
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/costs", response_model=CaseDetailOut, status_code=status.HTTP_201_CREATED)
def add_case_cost(
    case_id: str,
    payload: CostCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    if payload.cost_type == "refund_amount" and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a store owner/admin can record refund payout amounts.",
        )

    cost = CaseCost(
        case_id=case.id,
        cost_type=payload.cost_type,
        amount=Decimal(payload.amount),
        currency=payload.currency,
        note=payload.note,
        recorded_by=current_user.id,
    )
    db.add(cost)
    record_event(
        db,
        case.id,
        current_user.id,
        "COST_RECORDED",
        old_value=None,
        new_value=f"{payload.cost_type}: {payload.currency} {payload.amount}",
        reason=payload.note or "Operational cost entry recorded by staff.",
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.post("/{case_id}/evidence", response_model=CaseDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_case_evidence(
    case_id: str,
    file: UploadFile = File(...),
    non_authoritative_notes: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload customer evidence image/audio to private storage (never public)."""
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    allowed_types = {"image/jpeg", "image/png", "image/webp", "audio/mpeg", "audio/wav", "audio/webm"}
    content_type = file.content_type or "application/octet-stream"
    if content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported media type. Allowed: JPEG, PNG, WEBP, MP3, WAV, WEBM.",
        )

    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File exceeds 5MB limit.")

    safe_ext = Path(file.filename or "evidence.bin").suffix[:10]
    storage_key = f"{current_user.shop_id}/{case.id}/{uuid.uuid4().hex}{safe_ext}"
    try:
        storage_key = save_evidence(storage_key, data, content_type)
    except Exception as exc:  # S3 misconfigured or unreachable
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Evidence storage failed: {exc.__class__.__name__}")

    ef = EvidenceFile(
        case_id=case.id,
        storage_key=storage_key,
        media_type=content_type,
        original_filename=os.path.basename(file.filename or "evidence"),
        non_authoritative_notes=non_authoritative_notes or "Uploaded for human staff inspection (non-authoritative).",
        uploaded_by=current_user.id,
    )
    db.add(ef)
    record_event(
        db, case.id, current_user.id, "EVIDENCE_UPLOADED",
        old_value=None, new_value=ef.original_filename,
        reason="Staff attached evidence file for manual inspection.",
    )
    db.commit()
    return serialize_case_detail(db, _load_case_or_404(db, case.id, current_user.shop_id))


@router.get("/{case_id}/evidence/{file_id}")
def download_case_evidence(
    case_id: str,
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Authenticated, tenant-scoped private evidence download."""
    case = _load_case_or_404(db, case_id, current_user.shop_id)
    ef = db.query(EvidenceFile).filter(EvidenceFile.id == file_id, EvidenceFile.case_id == case.id).first()
    if not ef:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence file not found.")
    data = load_evidence(ef.storage_key)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored evidence file missing.")
    return Response(
        content=data,
        media_type=ef.media_type,
        headers={"Content-Disposition": f'attachment; filename="{ef.original_filename}"'},
    )
