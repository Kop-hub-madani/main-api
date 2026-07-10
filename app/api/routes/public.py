from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.koperasi import KoperasiRepository
from app.db.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.koperasi import ProfilKoperasi

router = APIRouter(prefix="/public", tags=["public"])

Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/koperasi", response_model=PaginatedResponse[ProfilKoperasi])
async def list_koperasi_public(
    db: AsyncSession = Depends(get_db),
    q: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ProfilKoperasi]:
    repo = KoperasiRepository(db)
    try:
        rows, total = await repo.list_koperasi(q=q, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ProfilKoperasi.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
