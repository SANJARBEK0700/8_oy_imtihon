import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.v1.router import api_router
from app.db.database import create_tables
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(os.path.join(settings.UPLOAD_DIR, "resumes"), exist_ok=True)
    os.makedirs(os.path.join(settings.UPLOAD_DIR, "avatars"), exist_ok=True)
    await create_tables()
    yield
    # Shutdown (agar kerak bo'lsa)


app = FastAPI(
    title="Jobify API",
    description="""
## Jobify — Ish Topish Platformasi API

Ushbu API ish beruvchilar va ish qidiruvchilar o'rtasidagi platformani boshqaradi.

### Xususiyatlar:
- 🔐 JWT Authentication (Access + Refresh token)
- 👤 Rol asosidagi ruxsatlar (Admin, HR, Candidate)
- 📄 Resume CRUD + PDF yuklash
- 💼 Vakansiya CRUD + Qidirish/Filter
- 📬 Ariza tizimi
- ⭐ Saralangan vakansiyalar
- 🔔 Bildirishnomalar
- 📧 Email notifications (Celery + Redis)
    """,
    version="1.0.0",
    contact={
        "name": "Jobify Team",
        "email": "admin@jobify.uz",
    },
    license_info={
        "name": "MIT",
    },
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production'da aniq domainlarni yozing
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files (uploads)
if os.path.exists(settings.UPLOAD_DIR):
    app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# API Router
app.include_router(api_router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "message": "Jobify API ishlayapti 🚀",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
