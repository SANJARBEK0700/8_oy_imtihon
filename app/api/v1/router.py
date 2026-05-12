from fastapi import APIRouter
from app.api.v1.endpoints import auth, profile, resume, vacancy, apply, favorites, notifications, admin

api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(resume.router)
api_router.include_router(vacancy.router)
api_router.include_router(apply.router)
api_router.include_router(favorites.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
