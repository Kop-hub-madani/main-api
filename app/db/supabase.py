"""Koneksi ke Supabase Postgres — DB tambahan milik tim.

Terpisah dari DB hackathon yang shared. Engine dibuat lazy supaya app tetap
jalan walau SUPABASE_DB_URL belum diisi (fitur Supabase saja yang nonaktif).
"""

from collections.abc import AsyncGenerator

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def supabase_configured() -> bool:
    return bool(get_settings().supabase_db_url.strip())


def get_supabase_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _engine, _sessionmaker
    if _sessionmaker is not None:
        return _sessionmaker

    settings = get_settings()
    url = settings.supabase_database_url
    if not url:
        raise RuntimeError("SUPABASE_DB_URL belum dikonfigurasi di .env")

    connect_args: dict = {}
    # Pooler Supabase (pgbouncer) tidak mendukung prepared statement cache asyncpg.
    if "pooler.supabase" in url or ":6543" in url:
        connect_args["statement_cache_size"] = 0

    _engine = create_async_engine(url, echo=False, pool_pre_ping=True, connect_args=connect_args)
    _sessionmaker = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    return _sessionmaker


async def get_supabase_db() -> AsyncGenerator[AsyncSession, None]:
    if not supabase_configured():
        raise HTTPException(status_code=500, detail="SUPABASE_DB_URL belum dikonfigurasi di .env")
    maker = get_supabase_sessionmaker()
    async with maker() as session:
        yield session
