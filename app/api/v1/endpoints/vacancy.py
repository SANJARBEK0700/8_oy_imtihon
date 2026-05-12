from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from typing import Optional
from app.db.database import get_db
from app.models.models import User, Vacancy, CompanyProfile, UserRole, ExperienceLevel, JobType
from app.schemas.schemas import (
    VacancyCreate, VacancyUpdate, VacancyOut, VacancyListResponse, MessageResponse
)
from app.core.dependencies import get_current_user, require_hr

router = APIRouter(prefix="/vacancies", tags=["Vacancy"])


@router.get("/", response_model=VacancyListResponse)
async def list_vacancies(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None, description="Title yoki tavsif bo'yicha qidirish"),
    location: Optional[str] = Query(None),
    job_type: Optional[JobType] = Query(None),
    experience_level: Optional[ExperienceLevel] = Query(None),
    salary_min: Optional[int] = Query(None),
    salary_max: Optional[int] = Query(None),
    is_active: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    query = select(Vacancy).where(Vacancy.is_active == is_active)

    if search:
        query = query.where(
            or_(
                Vacancy.title.ilike(f"%{search}%"),
                Vacancy.description.ilike(f"%{search}%"),
                Vacancy.skills_required.ilike(f"%{search}%"),
            )
        )
    if location:
        query = query.where(Vacancy.location.ilike(f"%{location}%"))
    if job_type:
        query = query.where(Vacancy.job_type == job_type)
    if experience_level:
        query = query.where(Vacancy.experience_level == experience_level)
    if salary_min is not None:
        query = query.where(Vacancy.salary_min >= salary_min)
    if salary_max is not None:
        query = query.where(Vacancy.salary_max <= salary_max)

    # Total count
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    # Pagination
    offset = (page - 1) * size
    query = query.order_by(Vacancy.created_at.desc()).offset(offset).limit(size)
    result = await db.execute(query)
    items = result.scalars().all()

    return VacancyListResponse(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


@router.post("/", response_model=VacancyOut, status_code=status.HTTP_201_CREATED)
async def create_vacancy(
    data: VacancyCreate,
    current_user: User = Depends(require_hr),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Avval kompaniya profil yarating"
        )
    vacancy = Vacancy(company_id=company.id, **data.model_dump())
    db.add(vacancy)
    await db.flush()
    await db.refresh(vacancy)
    return vacancy


@router.get("/{vacancy_id}", response_model=VacancyOut)
async def get_vacancy(
    vacancy_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    vacancy = result.scalar_one_or_none()
    if not vacancy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vakansiya topilmadi")

    # Views count oshirish
    vacancy.views_count += 1
    db.add(vacancy)
    return vacancy


@router.put("/{vacancy_id}", response_model=VacancyOut)
async def update_vacancy(
    vacancy_id: int,
    data: VacancyUpdate,
    current_user: User = Depends(require_hr),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    vacancy = result.scalar_one_or_none()
    if not vacancy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vakansiya topilmadi")

    # Faqat o'z vakansiyasini o'zgartira oladi (admin bundan mustasno)
    company_result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    company = company_result.scalar_one_or_none()
    if current_user.role != UserRole.ADMIN and (not company or vacancy.company_id != company.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu vakansiyani o'zgartirish huquqi yo'q")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(vacancy, field, value)
    db.add(vacancy)
    await db.refresh(vacancy)
    return vacancy


@router.delete("/{vacancy_id}", response_model=MessageResponse)
async def delete_vacancy(
    vacancy_id: int,
    current_user: User = Depends(require_hr),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    vacancy = result.scalar_one_or_none()
    if not vacancy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vakansiya topilmadi")

    company_result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    company = company_result.scalar_one_or_none()
    if current_user.role != UserRole.ADMIN and (not company or vacancy.company_id != company.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu vakansiyani o'chirish huquqi yo'q")

    await db.delete(vacancy)
    return MessageResponse(message="Vakansiya o'chirildi")


@router.get("/my/vacancies", response_model=VacancyListResponse)
async def get_my_vacancies(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_hr),
    db: AsyncSession = Depends(get_db),
):
    company_result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    company = company_result.scalar_one_or_none()
    if not company:
        return VacancyListResponse(items=[], total=0, page=page, size=size, pages=0)

    query = select(Vacancy).where(Vacancy.company_id == company.id)
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    offset = (page - 1) * size
    query = query.order_by(Vacancy.created_at.desc()).offset(offset).limit(size)
    result = await db.execute(query)
    items = result.scalars().all()

    return VacancyListResponse(
        items=items, total=total, page=page, size=size,
        pages=(total + size - 1) // size,
    )
