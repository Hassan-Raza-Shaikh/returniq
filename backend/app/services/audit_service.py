"""Audit logging and privacy masking helpers."""

from sqlalchemy.orm import Session

from app.models.entities import CaseEvent


def record_event(
    db: Session,
    case_id: str,
    actor_id: str | None,
    event_type: str,
    old_value: str | None = None,
    new_value: str | None = None,
    reason: str | None = None,
) -> CaseEvent:
    """Append an immutable audit timeline event for a case."""
    ev = CaseEvent(
        case_id=case_id,
        actor_id=actor_id,
        event_type=event_type,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
    )
    db.add(ev)
    return ev


def mask_phone(phone: str | None) -> str:
    """Mask phone digits for non-sensitive list/candidate display."""
    if not phone:
        return "N/A"
    cleaned = phone.strip()
    if len(cleaned) <= 4:
        return "****"
    return f"{cleaned[:4]}***{cleaned[-4:]}"
