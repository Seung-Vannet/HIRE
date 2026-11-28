"""User and authentication schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    role: str = "hr_admin"


class UserCreate(UserBase):
    """User registration schema."""
    password: str


class UserLogin(BaseModel):
    """User login request schema."""
    email: EmailStr
    password: str


class UserOut(UserBase):
    """User response schema."""
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """JWT access token response."""
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TokenPayload(BaseModel):
    """Decoded JWT payload."""
    sub: Optional[str] = None
    role: Optional[str] = None
    exp: Optional[int] = None
