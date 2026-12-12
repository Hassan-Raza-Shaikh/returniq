"""Authentication and staff roster endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import User
from app.schemas.schemas import LoginRequest, TokenResponse, UserOut
from app.services.auth_service import (
    create_access_token,
    get_current_user,
    get_shop_name,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(user)
    shop_name = get_shop_name(db, user.shop_id)
    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            shop_id=user.shop_id,
            shop_name=shop_name,
            name=user.name,
            email=user.email,
            role=user.role,
        ),
    )


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return UserOut(
        id=current_user.id,
        shop_id=current_user.shop_id,
        shop_name=get_shop_name(db, current_user.shop_id),
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
    )


@router.get("/staff", response_model=list[UserOut])
def list_shop_staff(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List staff/admin users belonging strictly to the authenticated user's shop."""
    shop_name = get_shop_name(db, current_user.shop_id)
    users = db.query(User).filter(User.shop_id == current_user.shop_id).order_by(User.name).all()
    return [
        UserOut(
            id=u.id,
            shop_id=u.shop_id,
            shop_name=shop_name,
            name=u.name,
            email=u.email,
            role=u.role,
        )
        for u in users
    ]
