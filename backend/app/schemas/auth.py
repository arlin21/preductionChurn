"""Schémas d'authentification."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from app.core.constants import Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class TokenPayload(BaseModel):
    sub: str
    role: Role
    exp: int


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: int
    full_name: str
    email: EmailStr
    role: Role
