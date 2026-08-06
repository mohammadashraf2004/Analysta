from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

Base = declarative_base()

# --- Async engine, used by FastAPI request handlers ---
async_engine = create_async_engine(settings.database_url, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False, class_=AsyncSession)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


# --- Sync engine, used by Celery workers (Celery doesn't play well with asyncio sessions) ---
sync_engine = create_engine(settings.database_url_sync, echo=False, future=True)
SessionLocalSync = sessionmaker(bind=sync_engine, autoflush=False, autocommit=False)
