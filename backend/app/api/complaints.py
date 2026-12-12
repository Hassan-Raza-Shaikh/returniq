"""Complaint interpretation endpoint (AI extraction + candidate order lookup, no side effects)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import User
from app.schemas.schemas import ComplaintInterpretRequest, ComplaintInterpretResponse
from app.services.auth_service import get_current_user
from app.services.complaint_extractor import interpret_complaint
from app.services.order_matcher import match_orders

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.post("/interpret", response_model=ComplaintInterpretResponse)
def interpret_customer_complaint(
    payload: ComplaintInterpretRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Classify and extract structured details from a complaint message.

    Returns AI extraction + candidate order search results. Never auto-commits
    an order match or makes a final eligibility decision.
    """
    extraction, ai_source, ai_notice = interpret_complaint(payload.message_text)

    order_match = match_orders(
        db=db,
        shop_id=current_user.shop_id,
        order_reference=extraction.order_reference,
        phone=extraction.customer_phone,
        customer_name=extraction.customer_name,
    )

    return ComplaintInterpretResponse(
        extraction=extraction,
        ai_source=ai_source,  # type: ignore[arg-type]
        ai_notice=ai_notice,
        order_match=order_match,
    )
