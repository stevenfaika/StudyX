"""Auth and user management service."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.user_repository import UserRepository
from app.schemas.common import Token
from app.schemas.resource import UserLoginRequest, UserProfileUpdateRequest, UserRegisterRequest, UserResponse
from app.utils.errors import AppError, conflict, not_found, unauthorized


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)

    async def register(self, body: UserRegisterRequest) -> Token:
        existing = await self.users.get_by_email(body.email)
        if existing:
            raise conflict("Email already registered", error_code="AUTH_EMAIL_EXISTS")

        user = await self.users.create(
            email=body.email,
            hashed_password=hash_password(body.password),
            display_name=body.display_name,
        )
        token = create_access_token(user.id, extra={"email": user.email})
        return Token(access_token=token)

    async def login(self, body: UserLoginRequest) -> Token:
        user = await self.users.get_by_email(body.email)
        if not user or not verify_password(body.password, user.hashed_password):
            raise unauthorized("Invalid email or password", error_code="AUTH_CREDENTIALS_INVALID")
        if not user.is_active:
            raise unauthorized("Account is disabled", error_code="AUTH_ACCOUNT_DISABLED")
        token = create_access_token(user.id, extra={"email": user.email})
        return Token(access_token=token)

    async def get_profile(self, user_id: int) -> UserResponse:
        user = await self.users.get_by_id(user_id)
        if not user:
            raise not_found("User", error_code="USER_NOT_FOUND")
        return UserResponse.model_validate(user)

    async def update_profile(self, user_id: int, body: UserProfileUpdateRequest) -> UserResponse:
        user = await self.users.update_profile(
            user_id,
            display_name=body.display_name,
            daily_study_hours=body.daily_study_hours,
            academic_level=body.academic_level,
        )
        if not user:
            raise not_found("User", error_code="USER_NOT_FOUND")
        return UserResponse.model_validate(user)
