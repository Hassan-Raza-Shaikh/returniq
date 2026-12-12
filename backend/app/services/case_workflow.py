"""Case lifecycle state machine and validated status transitions."""

from fastapi import HTTPException, status

ALLOWED_TRANSITIONS: dict[str, list[str]] = {
    "NEW": ["NEEDS_ORDER_MATCH", "NEEDS_INFORMATION", "UNDER_REVIEW", "AWAITING_APPROVAL", "REJECTED", "CLOSED"],
    "NEEDS_ORDER_MATCH": ["NEEDS_INFORMATION", "UNDER_REVIEW", "REJECTED", "CLOSED"],
    "NEEDS_INFORMATION": ["NEEDS_ORDER_MATCH", "UNDER_REVIEW", "AWAITING_APPROVAL", "REJECTED", "CLOSED"],
    "UNDER_REVIEW": ["NEEDS_ORDER_MATCH", "NEEDS_INFORMATION", "AWAITING_APPROVAL", "REJECTED", "CLOSED"],
    "AWAITING_APPROVAL": ["NEEDS_INFORMATION", "UNDER_REVIEW", "APPROVED", "REJECTED"],
    "APPROVED": ["IN_RETURN_TRANSIT", "ITEM_RECEIVED", "INSPECTION_REQUIRED", "RESOLUTION_IN_PROGRESS", "RESOLVED"],
    "IN_RETURN_TRANSIT": ["ITEM_RECEIVED", "INSPECTION_REQUIRED", "RESOLUTION_IN_PROGRESS", "RESOLVED"],
    "ITEM_RECEIVED": ["INSPECTION_REQUIRED", "RESOLUTION_IN_PROGRESS", "RESOLVED", "REJECTED"],
    "INSPECTION_REQUIRED": ["RESOLUTION_IN_PROGRESS", "APPROVED", "REJECTED", "RESOLVED"],
    "RESOLUTION_IN_PROGRESS": ["RESOLVED", "CLOSED"],
    "RESOLVED": ["CLOSED"],
    "REJECTED": ["CLOSED", "UNDER_REVIEW"],
    "CLOSED": [],
}


def get_allowed_next_statuses(current_status: str) -> list[str]:
    return list(ALLOWED_TRANSITIONS.get(current_status, []))


def validate_transition(current_status: str, new_status: str) -> None:
    """Validate status transition against the controlled lifecycle graph."""
    if current_status == new_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Case is already in status '{current_status}'.",
        )
    allowed = ALLOWED_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid status transition from '{current_status}' to '{new_status}'. "
                f"Allowed next statuses: {allowed or ['NONE (terminal state)']}."
            ),
        )
