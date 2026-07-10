import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import AuthenticatedUser, require_koperasi_operator
from app.config import get_settings
from app.db.repositories.setoran import SetoranRepository
from app.db.session import get_db
from app.schemas.setoran import (
    ApproveSetoranResponse,
    PendingSetoranItem,
    PendingSetoranListResponse,
    RejectSetoranRequest,
    RejectSetoranResponse,
)

router = APIRouter(prefix="/koperasi", tags=["admin-setoran"])
settings = get_settings()


def _require_table_prefix() -> None:
    if not settings.table_prefix:
        raise HTTPException(
            status_code=500,
            detail="TABLE_PREFIX belum dikonfigurasi di .env (wajib untuk shared DB hackathon)",
        )


def _parse_keterangan(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {"raw": raw}
    except json.JSONDecodeError:
        return {"raw": raw}


def _to_pending_item(record) -> PendingSetoranItem:
    keterangan = _parse_keterangan(record.keterangan)
    return PendingSetoranItem(
        barang_masuk_ref=record.barang_masuk_ref,
        koperasi_ref=record.koperasi_ref,
        produk_sample_id=record.produk_sample_id,
        nama_produk=record.nama_produk,
        jumlah_masuk=record.jumlah_masuk,
        status=record.status,
        tanggal_masuk=record.tanggal_masuk,
        anggota_ref=keterangan.get("anggota_ref"),
        anggota_nama=keterangan.get("anggota_nama"),
        koperasi_nama=keterangan.get("koperasi_nama"),
        ai_verification_status=keterangan.get("ai_verification_status"),
        komoditas=keterangan.get("komoditas"),
        jumlah_klaim=keterangan.get("jumlah_klaim"),
        satuan=keterangan.get("satuan"),
        visual_count=keterangan.get("visual_count"),
        transcript=keterangan.get("transcript"),
        gemini_notes=keterangan.get("gemini_notes"),
        keterangan=keterangan or None,
    )


@router.get("/{koperasi_ref}/setoran/pending", response_model=PendingSetoranListResponse)
async def list_pending_setoran(
    koperasi_ref: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _: AuthenticatedUser = Depends(require_koperasi_operator(koperasi_ref)),
    db: AsyncSession = Depends(get_db),
) -> PendingSetoranListResponse:
    _require_table_prefix()
    repo = SetoranRepository(db)
    try:
        rows, total = await repo.list_pending_by_koperasi(koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    return PendingSetoranListResponse(
        items=[_to_pending_item(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{koperasi_ref}/setoran/{barang_masuk_ref}/approve",
    response_model=ApproveSetoranResponse,
)
async def approve_setoran(
    koperasi_ref: str,
    barang_masuk_ref: str,
    _: AuthenticatedUser = Depends(require_koperasi_operator(koperasi_ref)),
    db: AsyncSession = Depends(get_db),
) -> ApproveSetoranResponse:
    _require_table_prefix()
    repo = SetoranRepository(db)
    try:
        result = await repo.approve_setoran(barang_masuk_ref, koperasi_ref)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Gagal menyetujui setoran") from exc

    return ApproveSetoranResponse(
        barang_masuk_ref=result["barang_masuk_ref"],
        db_status=result["db_status"],
        inventaris_stok=result["inventaris_stok"],
    )


@router.post(
    "/{koperasi_ref}/setoran/{barang_masuk_ref}/reject",
    response_model=RejectSetoranResponse,
)
async def reject_setoran(
    koperasi_ref: str,
    barang_masuk_ref: str,
    body: RejectSetoranRequest | None = None,
    _: AuthenticatedUser = Depends(require_koperasi_operator(koperasi_ref)),
    db: AsyncSession = Depends(get_db),
) -> RejectSetoranResponse:
    _require_table_prefix()
    repo = SetoranRepository(db)
    alasan = body.alasan if body else None
    try:
        result = await repo.reject_setoran(barang_masuk_ref, koperasi_ref, alasan=alasan)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Gagal menolak setoran") from exc

    return RejectSetoranResponse(
        barang_masuk_ref=result["barang_masuk_ref"],
        db_status=result["db_status"],
    )
