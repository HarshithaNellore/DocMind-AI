from datetime import datetime
import re
from typing import Literal
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator
from auth.auth_handler import is_valid_email

_USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")


class RegisterRequest(BaseModel):
    username: str = Field(
        ...,
        validation_alias=AliasChoices("username", "name"),
        min_length=3,
        max_length=50,
    )
    email: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=12, max_length=72)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        normalized = value.strip()
        if not _USERNAME_PATTERN.fullmatch(normalized):
            raise ValueError(
                "Username must be 3–50 characters using letters, numbers, dots, dashes, or underscores."
            )
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if len(normalized) > 100 or not is_valid_email(normalized):
            raise ValueError("Please enter a valid email address.")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be 72 UTF-8 bytes or fewer.")
        return value


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if len(normalized) > 100 or not is_valid_email(normalized):
            raise ValueError("Please enter a valid email address.")
        return normalized


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    created_at: datetime
    last_login: datetime | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserResponse


class LogoutResponse(BaseModel):
    detail: str
    revoked_server_side: Literal[False] = False
