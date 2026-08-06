from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import async_engine, Base
from app.routers import auth, datasets, share, billing


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Prototype convenience: create tables on startup if they don't exist.
    # In production, manage schema changes with Alembic migrations instead.
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Analysta API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(datasets.router)
app.include_router(share.router)
app.include_router(billing.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
