from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.models import User, CandidateProfile, CompanyProfile, UserRole
from app.schemas.schemas import (
    CandidateProfileCreate, CandidateProfileUpdate, CandidateProfileOut,
    CompanyProfileCreate, CompanyProfileUpdate, CompanyProfileOut, MessageResponse
)
from app.core.dependencies import get_current_user
from app.utils.file_utils import save_upload_file, delete_file

router = APIRouter(prefix="/profile", tags=["Profile"])


# ─── Candidate Profile ───────────────────────────────────────────────────────

@router.get("/candidate", response_model=CandidateProfileOut)
async def get_candidate_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profil topilmadi")
    return profile


@router.post("/candidate", response_model=CandidateProfileOut, status_code=status.HTTP_201_CREATED)
async def create_candidate_profile(
    data: CandidateProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Profil allaqachon mavjud")

    profile = CandidateProfile(user_id=current_user.id, **data.model_dump())
    db.add(profile)
    await db.flush()
    await db.refresh(profile)
    return profile


@router.put("/candidate", response_model=CandidateProfileOut)
async def update_candidate_profile(
    data: CandidateProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profil topilmadi")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.add(profile)
    await db.refresh(profile)
    return profile


@router.post("/candidate/avatar", response_model=MessageResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Faqat rasm fayllari qabul qilinadi")

    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profil topilmadi")

    if profile.avatar_url:
        await delete_file(profile.avatar_url)

    file_path = await save_upload_file(file, subfolder="avatars")
    profile.avatar_url = file_path
    db.add(profile)
    return MessageResponse(message="Avatar muvaffaqiyatli yuklandi")


# ─── Company Profile ─────────────────────────────────────────────────────────

@router.get("/company", response_model=CompanyProfileOut)
async def get_company_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kompaniya profili topilmadi")
    return profile


@router.post("/company", response_model=CompanyProfileOut, status_code=status.HTTP_201_CREATED)
async def create_company_profile(
    data: CompanyProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in (UserRole.HR, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faqat HR/Kompaniya vakillari profil yarata oladi"
        )
    result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kompaniya profili allaqachon mavjud")

    profile = CompanyProfile(user_id=current_user.id, **data.model_dump())
    db.add(profile)
    await db.flush()
    await db.refresh(profile)
    return profile


@router.put("/company", response_model=CompanyProfileOut)
async def update_company_profile(
    data: CompanyProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kompaniya profili topilmadi")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.add(profile)
    await db.refresh(profile)
    return profile
