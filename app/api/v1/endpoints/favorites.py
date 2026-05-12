from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List
from app.db.database import get_db
from app.models.models import User, Favorite, Vacancy
from app.schemas.schemas import FavoriteOut, MessageResponse
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/favorites", tags=["Favorites"])


@router.get("/", response_model=List[FavoriteOut])
async def get_favorites(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Favorite)
        .options(selectinload(Favorite.vacancy))
        .where(Favorite.user_id == current_user.id)
        .order_by(Favorite.created_at.desc())
    )
    return result.scalars().all()


@router.post("/{vacancy_id}", response_model=FavoriteOut, status_code=status.HTTP_201_CREATED)
async def add_favorite(
    vacancy_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    vacancy_result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    if not vacancy_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vakansiya topilmadi")

    existing = await db.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.vacancy_id == vacancy_id
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Allaqachon saralanganlarga qo'shilgan")

    favorite = Favorite(user_id=current_user.id, vacancy_id=vacancy_id)
    db.add(favorite)
    await db.flush()
    await db.refresh(favorite)
    return favorite


@router.delete("/{vacancy_id}", response_model=MessageResponse)
async def remove_favorite(
    vacancy_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.vacancy_id == vacancy_id
        )
    )
    favorite = result.scalar_one_or_none()
    if not favorite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saralanganlarda topilmadi")

    await db.delete(favorite)
    return MessageResponse(message="Saralanganlarda o'chirildi")
