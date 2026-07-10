from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.koperasi import KoperasiRepository
from app.db.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.koperasi import (
    ProfilKoperasiPublic,
    SupplyDemandKoperasi,
    SupplyDemandSummary,
)

router = APIRouter(prefix="/public", tags=["public"])

Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
TopN = Annotated[int, Query(ge=1, le=50)]


@router.get("/koperasi", response_model=PaginatedResponse[ProfilKoperasiPublic])
async def list_koperasi_public(
    db: AsyncSession = Depends(get_db),
    q: str | None = None,
    koperasi_ref: str | None = None,
    top: TopN = 5,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ProfilKoperasiPublic]:
    """List koperasi. Kalau `koperasi_ref` diisi, item koperasi tersebut dilengkapi
    analisis supply & demand (top surplus, top demand, komoditas desa wilayahnya)."""
    repo = KoperasiRepository(db)
    try:
        if koperasi_ref:
            analysis = await repo.get_supply_demand(koperasi_ref, top_n=top)
            if analysis is None:
                raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")
            item = ProfilKoperasiPublic.model_validate(analysis["koperasi"])
            item.supply_demand = SupplyDemandSummary.model_validate(analysis)
            return PaginatedResponse(items=[item], total=1, limit=limit, offset=offset)

        rows, total = await repo.list_koperasi(q=q, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ProfilKoperasiPublic.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/koperasi/{koperasi_ref}/supply-demand", response_model=SupplyDemandKoperasi)
async def get_koperasi_supply_demand(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    top: TopN = 5,
) -> SupplyDemandKoperasi:
    """Analisis supply & demand satu koperasi berdasarkan wilayahnya:
    stok inventaris + barang masuk vs barang keluar, dipetakan ke komoditas desa."""
    repo = KoperasiRepository(db)
    try:
        analysis = await repo.get_supply_demand(koperasi_ref, top_n=top)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    if analysis is None:
        raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")
    return SupplyDemandKoperasi.model_validate(analysis)
