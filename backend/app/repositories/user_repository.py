"""User repository — queries against users + user_profiles."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import User, UserProfile


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ---------- Reads ----------
    async def get_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_profile(self, user_id: int) -> User | None:
        stmt = (
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.profile))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_profile(self, user_id: int) -> UserProfile | None:
        stmt = select(UserProfile).where(UserProfile.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    # ---------- Writes ----------
    async def create(
        self,
        *,
        email: str,
        hashed_password: str,
        display_name: str | None = None,
    ) -> User:
        user = User(
            email=email.lower(),
            hashed_password=hashed_password,
            display_name=display_name or "Student",
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()
        # Initialize default profile.
        self.db.add(UserProfile(user_id=user.id))
        await self.db.flush()
        return user

    async def update_profile(
        self,
        user_id: int,
        *,
        display_name: str | None = None,
        daily_study_hours: int | None = None,
        academic_level: str | None = None,
    ) -> User | None:
        user = await self.get_by_id(user_id)
        if not user:
            return None

        if display_name is not None:
            user.display_name = display_name

        profile = await self.get_profile(user_id)
        if profile:
            if daily_study_hours is not None:
                profile.daily_study_hours = daily_study_hours
            if academic_level is not None:
                profile.academic_level = academic_level
        return user
