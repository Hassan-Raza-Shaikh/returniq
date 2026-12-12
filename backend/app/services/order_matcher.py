"""Order search, candidate disambiguation, and duplicate complaint detection."""

import re
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.entities import Case, Customer, Order, OrderItem, ProductVariant
from app.schemas.schemas import OrderCandidateOut, OrderMatchResult
from app.services.audit_service import mask_phone


def _normalize_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("92") and len(digits) == 12:
        return "0" + digits[2:]
    return digits


def _build_product_summary(order: Order) -> str:
    if not order.items:
        return "No line items"
    parts = []
    for item in order.items:
        v = item.variant
        p = v.product if v else None
        if p and v:
            parts.append(f"{item.quantity}x {p.name} ({v.size}/{v.colour})")
    return ", ".join(parts) if parts else "Order items"


def _to_candidate(order: Order, reason: str) -> OrderCandidateOut:
    return OrderCandidateOut(
        order_id=order.id,
        order_number=order.order_number,
        customer_id=order.customer.id,
        customer_name=order.customer.name,
        masked_phone=mask_phone(order.customer.phone),
        placed_at=order.placed_at,
        delivered_at=order.delivered_at,
        status=order.status,
        payment_method=order.payment_method,
        channel=order.channel,
        courier=order.courier,
        product_summary=_build_product_summary(order),
        match_reason=reason,
    )


def check_duplicate_case_for_order(
    db: Session,
    shop_id: str,
    order_id: str | None,
    exclude_case_id: str | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Check if an active/recent case already exists for the given order within the same shop."""
    if not order_id:
        return None, None, None
    query = db.query(Case).filter(
        Case.shop_id == shop_id,
        Case.order_id == order_id,
        Case.status != "CLOSED",
    )
    if exclude_case_id:
        query = query.filter(Case.id != exclude_case_id)
    existing = query.order_by(Case.created_at.desc()).first()
    if not existing:
        return None, None, None
    warning = (
        f"Duplicate notice: Existing open/active case {existing.case_reference} "
        f"(status: {existing.status}) is already linked to this order."
    )
    return warning, existing.id, existing.case_reference


def match_orders(
    db: Session,
    shop_id: str,
    order_reference: str | None = None,
    phone: str | None = None,
    customer_name: str | None = None,
    query: str | None = None,
) -> OrderMatchResult:
    """Search orders strictly within shop_id following safe matching priority.

    Priority:
    1. Exact order number -> MATCHED
    2. Exact phone number -> MATCHED (1 order) or MULTIPLE_CANDIDATES (>1 orders)
    3. Name or general query -> MULTIPLE_CANDIDATES / MANUAL_CONFIRMATION_REQUIRED
    4. NO_MATCH
    """
    base_q = (
        db.query(Order)
        .join(Customer, Order.customer_id == Customer.id)
        .options(
            joinedload(Order.customer),
            joinedload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product),
        )
        .filter(Order.shop_id == shop_id, Customer.shop_id == shop_id)
    )

    # 1. Exact order number
    ref = (order_reference or "").strip()
    if not ref and query and re.match(r"^[A-Za-z]{2,5}-\d{3,6}$", query.strip()):
        ref = query.strip()

    if ref:
        exact = base_q.filter(func.upper(Order.order_number) == ref.upper()).all()
        if len(exact) == 1:
            order = exact[0]
            dup_warn, dup_id, dup_ref = check_duplicate_case_for_order(db, shop_id, order.id)
            return OrderMatchResult(
                match_state="MATCHED",
                candidates=[_to_candidate(order, "Exact order number match")],
                duplicate_warning=dup_warn,
                existing_case_id=dup_id,
                existing_case_reference=dup_ref,
            )

    # 2. Exact phone number
    raw_phone = phone
    if not raw_phone and query and re.search(r"3\d{2}[-\s]?\d{7}", query):
        raw_phone = query
    if raw_phone:
        norm = _normalize_phone(raw_phone)
        all_shop_orders = base_q.order_by(Order.placed_at.desc()).all()
        phone_matches = [o for o in all_shop_orders if _normalize_phone(o.customer.phone) == norm]
        if len(phone_matches) == 1:
            order = phone_matches[0]
            dup_warn, dup_id, dup_ref = check_duplicate_case_for_order(db, shop_id, order.id)
            return OrderMatchResult(
                match_state="MATCHED",
                candidates=[_to_candidate(order, "Exact customer phone match (single order)")],
                duplicate_warning=dup_warn,
                existing_case_id=dup_id,
                existing_case_reference=dup_ref,
            )
        if len(phone_matches) > 1:
            return OrderMatchResult(
                match_state="MULTIPLE_CANDIDATES",
                candidates=[
                    _to_candidate(o, "Exact customer phone match — staff must select order")
                    for o in phone_matches[:8]
                ],
            )

    # 3. General search or name-based suggestion (never silently auto-matched)
    term = (query or customer_name or ref or "").strip().lower()
    if term:
        all_orders = base_q.order_by(Order.placed_at.desc()).all()
        hits = []
        for o in all_orders:
            if (
                term in o.order_number.lower()
                or term in o.customer.name.lower()
                or term in _normalize_phone(o.customer.phone)
            ):
                hits.append(o)
        if hits:
            state = "MANUAL_CONFIRMATION_REQUIRED" if len(hits) == 1 else "MULTIPLE_CANDIDATES"
            return OrderMatchResult(
                match_state=state,
                candidates=[
                    _to_candidate(o, "Search candidate — requires staff confirmation")
                    for o in hits[:10]
                ],
            )

    return OrderMatchResult(match_state="NO_MATCH", candidates=[])
