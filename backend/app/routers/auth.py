"""Authentication and user routers."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.routers.deps import get_current_user
from app.schemas.common import Token
from app.schemas.resource import (
    UserLoginRequest,
    UserProfileResponse,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import AuthService
from app.models import User
from app.utils.pagination import paginate

router = APIRouter(prefix="/api", tags=["auth", "users"])


# ---------- Auth ----------
@router.post("/auth/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(body: UserRegisterRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService(db).register(body)


@router.post("/auth/login", response_model=Token)
async def login(body: UserLoginRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService(db).login(body)


# ---------- User profile ----------
@router.get("/users/me", response_model=UserProfileResponse)
async def get_me(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.repositories.user_repository import UserRepository
    repo = UserRepository(db)
    profile = await repo.get_with_profile(current_user.id)
    user_resp = UserResponse.model_validate(profile) if profile else None
    prof_row = await repo.get_profile(current_user.id)
    return UserProfileResponse(
        id=prof_row.id if prof_row else 0,
        user_id=current_user.id,
        daily_study_hours=prof_row.daily_study_hours if prof_row else 3,
        academic_level=prof_row.academic_level if prof_row else "undergraduate",
        created_at=current_user.created_at,
        updated_at=prof_row.updated_at if prof_row else None,
        user=user_resp,
    )


@router.put("/users/me", response_model=UserProfileResponse)
async def update_me(
    body: UserProfileUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await AuthService(db).update_profile(current_user.id, body)
    return await get_me(db, current_user)
