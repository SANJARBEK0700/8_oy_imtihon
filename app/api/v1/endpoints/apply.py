from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
from app.db.database import get_db
from app.models.models import User, Apply, Vacancy, Resume, Notification, UserRole
from app.schemas.schemas import ApplyCreate, ApplyOut, ApplyStatusUpdate, MessageResponse
from app.core.dependencies import get_current_user, require_candidate, require_hr
from app.services.notification_service import create_notification
from app.tasks.email_tasks import send_apply_notification_email

router = APIRouter(prefix="/apply", tags=["Apply"])


@router.post("/{vacancy_id}", response_model=ApplyOut, status_code=status.HTTP_201_CREATED)
async def apply_to_vacancy(
    vacancy_id: int,
    data: ApplyCreate,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    # Vacancy mavjudligini tekshirish
    vacancy_result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    vacancy = vacancy_result.scalar_one_or_none()
    if not vacancy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vakansiya topilmadi")

    # Vacancy active bo'lishi kerak
    if not vacancy.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bu vakansiya yopilgan")

    # Deadline tekshirish
    if vacancy.deadline and vacancy.deadline < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ushbu vakansiyaga ariza topshirish muddati tugagan"
        )

    # Duplicate apply tekshirish
    existing_result = await db.execute(
        select(Apply).where(
            Apply.candidate_id == current_user.id,
            Apply.vacancy_id == vacancy_id
        )
    )
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Siz bu vakansiyaga allaqachon ariza topshirgansiz"
        )

    # Resume tekshirish
    if data.resume_id:
        resume_result = await db.execute(
            select(Resume).where(Resume.id == data.resume_id, Resume.user_id == current_user.id)
        )
        if not resume_result.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume topilmadi")

    apply = Apply(
        candidate_id=current_user.id,
        vacancy_id=vacancy_id,
        resume_id=data.resume_id,
        cover_letter=data.cover_letter,
    )
    db.add(apply)
    await db.flush()

    # Notification yaratish
    await create_notification(
        db=db,
        user_id=current_user.id,
        title="Ariza yuborildi",
        message=f"'{vacancy.title}' vakansiyasiga arizangiz muvaffaqiyatli yuborildi.",
        notification_type="apply_sent",
    )

    # Email (async celery task)
    try:
        send_apply_notification_email.delay(
            user_email=current_user.email,
            user_name=current_user.full_name,
            vacancy_title=vacancy.title,
        )
    except Exception:
        pass  # Email yuborilmasa ham apply saqlanadi

    await db.refresh(apply)
    return apply


@router.get("/my", response_model=List[ApplyOut])
async def get_my_applies(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Apply)
        .where(Apply.candidate_id == current_user.id)
        .order_by(Apply.created_at.desc())
    )
    return result.scalars().all()


@router.get("/vacancy/{vacancy_id}", response_model=List[ApplyOut])
async def get_vacancy_applies(
    vacancy_id: int,
    status_filter: str = Query(None),
    current_user: User = Depends(require_hr),
    db: AsyncSession = Depends(get_db),
):
    query = select(Apply).where(Apply.vacancy_id == vacancy_id)
    if status_filter:
        query = query.where(Apply.status == status_filter)

    result = await db.execute(query.order_by(Apply.created_at.desc()))
    return result.scalars().all()


@router.patch("/{apply_id}/status", response_model=ApplyOut)
async def update_apply_status(
    apply_id: int,
    data: ApplyStatusUpdate,
    current_user: User = Depends(require_hr),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Apply).where(Apply.id == apply_id))
    apply = result.scalar_one_or_none()
    if not apply:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ariza topilmadi")

    apply.status = data.status
    if data.hr_note:
        apply.hr_note = data.hr_note
    db.add(apply)

    # Candidate ga notification
    await create_notification(
        db=db,
        user_id=apply.candidate_id,
        title="Ariza holati yangilandi",
        message=f"Arizangiz holati: {data.status.value}",
        notification_type="apply_status_update",
    )

    await db.refresh(apply)
    return apply


@router.delete("/{apply_id}", response_model=MessageResponse)
async def cancel_apply(
    apply_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Apply).where(Apply.id == apply_id, Apply.candidate_id == current_user.id)
    )
    apply = result.scalar_one_or_none()
    if not apply:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ariza topilmadi")

    await db.delete(apply)
    return MessageResponse(message="Ariza bekor qilindi")
