from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List
from app.db.database import get_db
from app.models.models import User, Resume, UserRole
from app.schemas.schemas import ResumeOut, ResumeUpdate, MessageResponse
from app.core.dependencies import get_current_user
from app.core.config import settings
from app.utils.file_utils import save_upload_file, delete_file

router = APIRouter(prefix="/resumes", tags=["Resume"])


@router.get("/", response_model=List[ResumeOut])
async def get_my_resumes(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
    )
    return result.scalars().all()


@router.post("/upload", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    title: str = Form(...),
    is_primary: bool = Form(False),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Faqat PDF
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Faqat PDF formatdagi fayllar qabul qilinadi"
        )
    # Hajm tekshirish
    contents = await file.read()
    if len(contents) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fayl hajmi {settings.MAX_FILE_SIZE // (1024 * 1024)}MB dan oshmasligi kerak"
        )
    await file.seek(0)

    # Agar primary bo'lsa, boshqalarni false qilish
    if is_primary:
        await db.execute(
            update(Resume)
            .where(Resume.user_id == current_user.id)
            .values(is_primary=False)
        )

    file_path = await save_upload_file(file, subfolder="resumes")
    resume = Resume(
        user_id=current_user.id,
        title=title,
        file_path=file_path,
        file_size=len(contents),
        is_primary=is_primary,
    )
    db.add(resume)
    await db.flush()
    await db.refresh(resume)
    return resume


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Resume).where(Resume.id == resume_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume topilmadi")

    # Faqat owner yoki admin
    if resume.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ruxsat yo'q")
    return resume


@router.patch("/{resume_id}", response_model=ResumeOut)
async def update_resume(
    resume_id: int,
    data: ResumeUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume topilmadi")

    if data.is_primary:
        await db.execute(
            update(Resume)
            .where(Resume.user_id == current_user.id, Resume.id != resume_id)
            .values(is_primary=False)
        )

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(resume, field, value)
    db.add(resume)
    await db.refresh(resume)
    return resume


@router.delete("/{resume_id}", response_model=MessageResponse)
async def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume topilmadi")

    await delete_file(resume.file_path)
    await db.delete(resume)
    return MessageResponse(message="Resume o'chirildi")
