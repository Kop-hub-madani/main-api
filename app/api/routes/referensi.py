from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.db.repositories.koperasi import KoperasiRepository
from app.db.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.koperasi import (
    ReferensiDokumenKoperasi,
    ReferensiGeraiKoperasi,
    ReferensiKomoditasDesa,
    ReferensiProfilDesa,
    ReferensiWilayah,
)

router = APIRouter(prefix="/referensi", tags=["referensi"], dependencies=[Depends(get_current_user)])

Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


def _repo(db: AsyncSession) -> KoperasiRepository:
    return KoperasiRepository(db)


@router.get("/dokumen", response_model=PaginatedResponse[ReferensiDokumenKoperasi])
async def list_referensi_dokumen(
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ReferensiDokumenKoperasi]:
    repo = _repo(db)
    try:
        rows, total = await repo.list_referensi("referensi_dokumen_koperasi", limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ReferensiDokumenKoperasi.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/gerai", response_model=PaginatedResponse[ReferensiGeraiKoperasi])
async def list_referensi_gerai(
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ReferensiGeraiKoperasi]:
    repo = _repo(db)
    try:
        rows, total = await repo.list_referensi("referensi_gerai_koperasi", limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ReferensiGeraiKoperasi.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/komoditas", response_model=PaginatedResponse[ReferensiKomoditasDesa])
async def list_referensi_komoditas(
    db: AsyncSession = Depends(get_db),
    kode_wilayah: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ReferensiKomoditasDesa]:
    repo = _repo(db)
    try:
        rows, total = await repo.list_referensi(
            "referensi_komoditas_desa",
            kode_wilayah=kode_wilayah,
            limit=limit,
            offset=offset,
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ReferensiKomoditasDesa.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/wilayah", response_model=PaginatedResponse[ReferensiWilayah])
async def list_referensi_wilayah(
    db: AsyncSession = Depends(get_db),
    kode_wilayah: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ReferensiWilayah]:
    repo = _repo(db)
    try:
        rows, total = await repo.list_referensi(
            "referensi_wilayah",
            kode_wilayah=kode_wilayah,
            limit=limit,
            offset=offset,
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ReferensiWilayah.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/profil-desa", response_model=PaginatedResponse[ReferensiProfilDesa])
async def list_referensi_profil_desa(
    db: AsyncSession = Depends(get_db),
    kode_wilayah: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ReferensiProfilDesa]:
    repo = _repo(db)
    try:
        rows, total = await repo.list_referensi(
            "referensi_profil_desa",
            kode_wilayah=kode_wilayah,
            limit=limit,
            offset=offset,
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PaginatedResponse(
        items=[ReferensiProfilDesa.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
