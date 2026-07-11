from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.koperasi import KoperasiRepository
from app.db.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.koperasi import (
    GeraiKoperasi,
    KoperasiSupplyProduk,
    ProdukDropdownItem,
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
            gerai_map = await repo.list_gerai_by_koperasi_refs([koperasi_ref])
            item.gerai = [GeraiKoperasi.model_validate(g) for g in gerai_map.get(koperasi_ref, [])]
            return PaginatedResponse(items=[item], total=1, limit=limit, offset=offset)

        rows, total = await repo.list_koperasi(q=q, limit=limit, offset=offset)
        gerai_map = await repo.list_gerai_by_koperasi_refs(
            [row["koperasi_ref"] for row in rows if row.get("koperasi_ref")]
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    items: list[ProfilKoperasiPublic] = []
    for row in rows:
        item = ProfilKoperasiPublic.model_validate(row)
        item.gerai = [
            GeraiKoperasi.model_validate(g) for g in gerai_map.get(row["koperasi_ref"], [])
        ]
        items.append(item)
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/produk", response_model=PaginatedResponse[ProdukDropdownItem])
async def list_produk_dropdown(
    db: AsyncSession = Depends(get_db),
    q: str | None = None,
    koperasi_ref: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ProdukDropdownItem]:
    """Nama produk unik dari produk_koperasi — untuk dropdown/autocomplete.
    `q` untuk pencarian (ILIKE), `koperasi_ref` untuk membatasi ke satu koperasi."""
    repo = KoperasiRepository(db)
    try:
        rows, total = await repo.list_produk_unik(
            q=q, koperasi_ref=koperasi_ref, limit=limit, offset=offset
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ProdukDropdownItem.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/produk/supply-demand", response_model=PaginatedResponse[KoperasiSupplyProduk])
async def get_supply_demand_by_produk(
    produk: Annotated[str, Query(min_length=2, description="Nama produk, mis. 'Garam'")],
    db: AsyncSession = Depends(get_db),
    urutan: Annotated[str, Query(pattern="^(supply|demand)$")] = "supply",
    limit: Limit = 10,
    offset: Offset = 0,
) -> PaginatedResponse[KoperasiSupplyProduk]:
    """Ranking koperasi berdasarkan supply (stok + masuk − keluar) suatu produk.
    `urutan=demand` untuk ranking berdasarkan barang keluar terbanyak."""
    repo = KoperasiRepository(db)
    try:
        rows, total = await repo.get_supply_demand_by_produk(
            produk, urutan=urutan, limit=limit, offset=offset
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[KoperasiSupplyProduk.model_validate(row) for row in rows],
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
