from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1 import (
    anonymous,
    articles,
    auth,
    comments,
    community,
    history,
    messages,
    moderation,
    notifications,
    opinions,
    posts,
    reports,
    saved,
    search,
    settings as settings_router,
    support,
    uploads,
    users,
)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, get_db
from app.core.redis import redis_client
from app.services.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Unify Backend API (FastAPI + PostgreSQL + SQLAlchemy + Alembic + Redis + AI Moderation)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

upload_path = Path(settings.UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(upload_path)), name="uploads")

api_prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=api_prefix)
app.include_router(users.router, prefix=api_prefix)
app.include_router(settings_router.router, prefix=api_prefix)
app.include_router(posts.router, prefix=api_prefix)
app.include_router(articles.router, prefix=api_prefix)
app.include_router(opinions.router, prefix=api_prefix)
app.include_router(comments.router, prefix=api_prefix)
app.include_router(saved.router, prefix=api_prefix)
app.include_router(history.router, prefix=api_prefix)
app.include_router(notifications.router, prefix=api_prefix)
app.include_router(search.router, prefix=api_prefix)
app.include_router(messages.router, prefix=api_prefix)
app.include_router(anonymous.router, prefix=api_prefix)
app.include_router(community.router, prefix=api_prefix)
app.include_router(reports.router, prefix=api_prefix)
app.include_router(support.router, prefix=api_prefix)
app.include_router(uploads.router, prefix=api_prefix)
app.include_router(moderation.router, prefix=api_prefix)


@app.get("/api/SearchQuery/{query}")
def legacy_search_compat(query: str, db: Session = Depends(get_db)):
    return search.search_suggestions(q=query, db=db)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    redis_ok = False
    try:
        redis_ok = bool(redis_client.raw.ping())
    except Exception:
        redis_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "redis": "in_memory_fallback" if redis_client.using_fallback else ("connected" if redis_ok else "error"),
    }
