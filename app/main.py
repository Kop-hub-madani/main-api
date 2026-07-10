from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin_setoran, auth, health, koperasi, public, referensi, setoran
from app.config import get_settings
from app.db.session import engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await engine.dispose()


settings = get_settings()

app = FastAPI(
    title="Kop-Hub Madani API",
    description="Mobile API for AI-powered cooperative deposit verification (NLP + ComVis)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(public.router, prefix="/api/v1")
app.include_router(koperasi.router, prefix="/api/v1")
app.include_router(koperasi.public_router, prefix="/api/v1")
app.include_router(referensi.router, prefix="/api/v1")
app.include_router(setoran.router, prefix="/api/v1")
app.include_router(admin_setoran.router, prefix="/api/v1")
