from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from typing import List
from app.db.database import get_db
from app.models.models import User, Vacancy, Apply, UserRole
from app.schemas.schemas import UserOut, VacancyOut, MessageResponse
from app.core.dependencies import require_admin

router = APIRouter(prefix="/admin", tags=["Admin Panel"])


@router.get("/users", response_model=List[UserOut])
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    role: UserRole = Query(None),
    is_active: bool = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)

    offset = (page - 1) * size
    result = await db.execute(query.order_by(User.created_at.desc()).offset(offset).limit(size))
    return result.scalars().all()


@router.patch("/users/{user_id}/activate", response_model=MessageResponse)
async def toggle_user_status(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Foydalanuvchi topilmadi")

    user.is_active = not user.is_active
    db.add(user)
    action = "faollashtirildi" if user.is_active else "bloklandi"
    return MessageResponse(message=f"Foydalanuvchi {action}")


@router.delete("/users/{user_id}", response_model=MessageResponse)
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Foydalanuvchi topilmadi")
    if user.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admin o'chirilib bo'lmaydi")

    await db.delete(user)
    return MessageResponse(message="Foydalanuvchi o'chirildi")


@router.get("/stats")
async def get_stats(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    total_users = (await db.execute(select(func.count(User.id)))).scalar()
    total_candidates = (await db.execute(select(func.count(User.id)).where(User.role == UserRole.CANDIDATE))).scalar()
    total_hr = (await db.execute(select(func.count(User.id)).where(User.role == UserRole.HR))).scalar()
    total_vacancies = (await db.execute(select(func.count(Vacancy.id)))).scalar()
    active_vacancies = (await db.execute(select(func.count(Vacancy.id)).where(Vacancy.is_active == True))).scalar()
    total_applies = (await db.execute(select(func.count(Apply.id)))).scalar()

    return {
        "users": {
            "total": total_users,
            "candidates": total_candidates,
            "hr": total_hr,
        },
        "vacancies": {
            "total": total_vacancies,
            "active": active_vacancies,
        },
        "applies": {
            "total": total_applies,
        },
    }
