"""Authentication endpoints: register (initial setup only), login, and profile."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.models.user import User
from backend.app.schemas.user import UserCreate, UserLogin, UserOut, Token
from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from backend.app.services.audit.audit_service import log_audit_event
from backend.app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register initial HR administrator",
)
def register_initial_admin(user_in: UserCreate, db: Session = Depends(get_db)):
    """Creates the initial HR administrator account. Only permitted if no users exist."""
    existing_user_count = db.query(User).count()
    if existing_user_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration is disabled: an administrator account already exists.",
        )

    user = User(
        email=user_in.email.lower().strip(),
        password_hash=hash_password(user_in.password),
        role="hr_admin",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db,
        user_id=user.id,
        action="CREATE_INITIAL_ADMIN",
        entity_type="user",
        entity_id=user.id,
        new_value={"email": user.email, "role": user.role},
    )

    return user


@router.post(
    "/login",
    response_model=Token,
    summary="Authenticate and receive JWT access token",
)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """Authenticates HR admin with email and password."""
    email_clean = login_data.email.lower().strip()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    access_token = create_access_token(subject=user.id, role=user.role)

    log_audit_event(
        db=db,
        user_id=user.id,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=user.id,
        new_value={"email": user.email},
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get current user information",
)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns details of the currently authenticated HR administrator."""
    return current_user
