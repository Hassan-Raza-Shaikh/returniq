"""Versioned merchant return policy endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import ReturnPolicy, User
from app.schemas.schemas import PolicyCreateRequest, PolicyOut
from app.services.auth_service import get_current_user, require_roles

router = APIRouter(prefix="/policies", tags=["policies"])


@router.get("", response_model=list[PolicyOut])
def list_policies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    policies = (
        db.query(ReturnPolicy)
        .filter(ReturnPolicy.shop_id == current_user.shop_id)
        .order_by(ReturnPolicy.version.desc())
        .all()
    )
    return [
        PolicyOut(
            id=p.id,
            shop_id=p.shop_id,
            version=p.version,
            policy_json=p.policy_json,
            active_from=p.active_from,
            is_active=p.is_active,
        )
        for p in policies
    ]


@router.get("/active", response_model=PolicyOut)
def get_active_shop_policy(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    policy = (
        db.query(ReturnPolicy)
        .filter(ReturnPolicy.shop_id == current_user.shop_id, ReturnPolicy.is_active.is_(True))
        .order_by(ReturnPolicy.version.desc())
        .first()
    )
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active return policy configured.")
    return PolicyOut(
        id=policy.id,
        shop_id=policy.shop_id,
        version=policy.version,
        policy_json=policy.policy_json,
        active_from=policy.active_from,
        is_active=policy.is_active,
    )


@router.post("", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
def create_new_policy_version(
    payload: PolicyCreateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Admin-only: create a new versioned return policy without mutating historical versions."""
    latest = (
        db.query(ReturnPolicy)
        .filter(ReturnPolicy.shop_id == current_user.shop_id)
        .order_by(ReturnPolicy.version.desc())
        .first()
    )
    next_version = (latest.version + 1) if latest else 1

    db.query(ReturnPolicy).filter(
        ReturnPolicy.shop_id == current_user.shop_id,
        ReturnPolicy.is_active.is_(True),
    ).update({"is_active": False})

    new_policy = ReturnPolicy(
        shop_id=current_user.shop_id,
        version=next_version,
        policy_json=payload.model_dump(),
        is_active=True,
    )
    db.add(new_policy)
    db.commit()
    db.refresh(new_policy)
    return PolicyOut(
        id=new_policy.id,
        shop_id=new_policy.shop_id,
        version=new_policy.version,
        policy_json=new_policy.policy_json,
        active_from=new_policy.active_from,
        is_active=new_policy.is_active,
    )
