Jobify — Ish Topish Platformasi

FastAPI asosidagi professional ish topish platformasi backend tizimi.

Texnologiyalar

| Texnologiya | Versiya | Maqsad |
|-------------|---------|--------|
| Python | 3.12+ | Asosiy til |
| FastAPI | 0.111 | Web framework |
| PostgreSQL | 16 | Ma'lumotlar bazasi |
| SQLAlchemy | 2.0 | Async ORM |
| Alembic | 1.13 | Migratsiyalar |
| Redis | 7 | Cache + Broker |
| Celery | 5.4 | Async tasklar |
| JWT | — | Autentifikatsiya |
| Docker | — | Containerization |

Loyiha Tuzilmasi

```
jobify/
├── app/
│   ├── api/v1/
│   │   ├── endpoints/
│   │   │   ├── auth.py          # Register, Login, Refresh, Logout
│   │   │   ├── profile.py       # Candidate & Company profil
│   │   │   ├── resume.py        # Resume CRUD + PDF upload
│   │   │   ├── vacancy.py       # Vakansiya CRUD + Search/Filter
│   │   │   ├── apply.py         # Ariza tizimi
│   │   │   ├── favorites.py     # Saralangan vakansiyalar
│   │   │   ├── notifications.py # Bildirishnomalar
│   │   │   └── admin.py         # Admin panel
│   │   └── router.py
│   ├── core/
│   │   ├── config.py            # Sozlamalar
│   │   ├── security.py          # JWT, password hash
│   │   └── dependencies.py     # Auth dependencylar
│   ├── db/
│   │   └── database.py          # Async DB session
│   ├── models/
│   │   └── models.py            # SQLAlchemy modellari
│   ├── schemas/
│   │   └── schemas.py           # Pydantic schemalar
│   ├── services/
│   │   └── notification_service.py
│   ├── tasks/
│   │   ├── celery_app.py        # Celery konfiguratsiya
│   │   └── email_tasks.py       # Email vazifalar
│   ├── utils/
│   │   └── file_utils.py        # Fayl yuklash
│   └── main.py                  # FastAPI app
├── alembic/                     # DB migratsiyalar
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```
# 8_oy_imtihon
