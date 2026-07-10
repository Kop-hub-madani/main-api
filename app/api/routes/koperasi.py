import logging
from datetime import date
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query
from google.genai import errors as genai_errors
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.config import get_settings
from app.db.repositories.koperasi import KoperasiRepository
from app.db.session import get_db
from app.schemas.common import DataSource, PaginatedResponse
from app.schemas.koperasi import (
    AkunBankKoperasi,
    AnggotaDetail,
    AnggotaKoperasi,
    AsetKoperasi,
    BarangKeluarProduk,
    BarangMasukProduk,
    DokumenKoperasi,
    GeraiKoperasi,
    InventarisProduk,
    KaryawanKoperasi,
    KbliKoperasi,
    KoperasiWilayah,
    ModalKoperasi,
    PengajuanDomain,
    PengajuanKemitraan,
    PengajuanPembiayaan,
    PengajuanRekeningBank,
    PengurusKoperasi,
    PenjualanHarian,
    ProdukKoperasi,
    ProfilKoperasi,
    RatKoperasi,
    SimpananAnggota,
    TanyaKoperasiRequest,
    TanyaKoperasiResponse,
    TanyaLogEntry,
    TransaksiDetail,
    TransaksiPenjualan,
)
from app.db.repositories.tanya_log import TanyaLogRepository
from app.db.supabase import get_supabase_db, get_supabase_sessionmaker, supabase_configured
from app.services.gemini_client import GeminiClient

router = APIRouter(prefix="/koperasi", tags=["koperasi"], dependencies=[Depends(get_current_user)])
# Router tanpa auth — prefix sama, khusus endpoint yang memang publik (tanya AI).
public_router = APIRouter(prefix="/koperasi", tags=["koperasi"])
settings = get_settings()
logger = logging.getLogger(__name__)

T = TypeVar("T")

Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


def _repo(db: AsyncSession) -> KoperasiRepository:
    return KoperasiRepository(db)


def _paginated(items: list, total: int, limit: int, offset: int, model: type[T]) -> PaginatedResponse[T]:
    return PaginatedResponse(
        items=[model.model_validate(row) for row in items],
        total=total,
        limit=limit,
        offset=offset,
    )


async def _ensure_koperasi(repo: KoperasiRepository, koperasi_ref: str) -> None:
    koperasi = await repo.get_koperasi(koperasi_ref)
    if not koperasi:
        raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")


def _require_table_prefix_for_team(source: DataSource) -> None:
    if source in (DataSource.TEAM, DataSource.BOTH) and not settings.table_prefix:
        raise HTTPException(
            status_code=500,
            detail="TABLE_PREFIX belum dikonfigurasi di .env (wajib untuk source=team atau both)",
        )


@router.get("", response_model=PaginatedResponse[ProfilKoperasi])
async def list_koperasi(
    db: AsyncSession = Depends(get_db),
    q: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ProfilKoperasi]:
    repo = _repo(db)
    try:
        rows, total = await repo.list_koperasi(q=q, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, ProfilKoperasi)


@router.get("/{koperasi_ref}", response_model=ProfilKoperasi)
async def get_koperasi(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
) -> ProfilKoperasi:
    repo = _repo(db)
    try:
        row = await repo.get_koperasi(koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    if not row:
        raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")
    return ProfilKoperasi.model_validate(row)


@router.get("/{koperasi_ref}/akun-bank", response_model=PaginatedResponse[AkunBankKoperasi])
async def list_akun_bank(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[AkunBankKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("akun_bank_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, AkunBankKoperasi)


@router.get("/{koperasi_ref}/anggota", response_model=PaginatedResponse[AnggotaKoperasi])
async def list_anggota(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[AnggotaKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("anggota_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, AnggotaKoperasi)


@router.get("/{koperasi_ref}/anggota/{anggota_ref}", response_model=AnggotaDetail)
async def get_anggota_detail(
    koperasi_ref: str,
    anggota_ref: str,
    db: AsyncSession = Depends(get_db),
    include: str | None = None,
) -> AnggotaDetail:
    repo = _repo(db)
    include_set = {part.strip() for part in include.split(",") if part.strip()} if include else set()
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        row = await repo.get_anggota(koperasi_ref, anggota_ref, include=include_set)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    if not row:
        raise HTTPException(status_code=404, detail="Anggota tidak ditemukan")
    return AnggotaDetail.model_validate(row)


@router.get("/{koperasi_ref}/aset", response_model=PaginatedResponse[AsetKoperasi])
async def list_aset(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[AsetKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("aset_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, AsetKoperasi)


@router.get("/{koperasi_ref}/barang-keluar", response_model=PaginatedResponse[BarangKeluarProduk])
async def list_barang_keluar(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    transaksi_sample_id: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[BarangKeluarProduk]:
    repo = _repo(db)
    extra_where = ""
    extra_params: dict[str, str] = {}
    if transaksi_sample_id:
        extra_where = "transaksi_sample_id = :transaksi_sample_id"
        extra_params["transaksi_sample_id"] = transaksi_sample_id
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi(
            "barang_keluar_produk",
            koperasi_ref,
            extra_where=extra_where,
            extra_params=extra_params,
            limit=limit,
            offset=offset,
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, BarangKeluarProduk)


@router.get("/{koperasi_ref}/barang-masuk", response_model=PaginatedResponse[BarangMasukProduk])
async def list_barang_masuk(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    source: DataSource = DataSource.BOTH,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[BarangMasukProduk]:
    _require_table_prefix_for_team(source)
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_barang_masuk(koperasi_ref, source, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, BarangMasukProduk)


@router.get("/{koperasi_ref}/dokumen", response_model=PaginatedResponse[DokumenKoperasi])
async def list_dokumen(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[DokumenKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("dokumen_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, DokumenKoperasi)


@router.get("/{koperasi_ref}/gerai", response_model=PaginatedResponse[GeraiKoperasi])
async def list_gerai(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[GeraiKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("gerai_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, GeraiKoperasi)


@router.get("/{koperasi_ref}/inventaris", response_model=PaginatedResponse[InventarisProduk])
async def list_inventaris(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    source: DataSource = DataSource.BOTH,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[InventarisProduk]:
    _require_table_prefix_for_team(source)
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_inventaris(koperasi_ref, source, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, InventarisProduk)


@router.get("/{koperasi_ref}/karyawan", response_model=PaginatedResponse[KaryawanKoperasi])
async def list_karyawan(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[KaryawanKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("karyawan_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, KaryawanKoperasi)


@router.get("/{koperasi_ref}/kbli", response_model=PaginatedResponse[KbliKoperasi])
async def list_kbli(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[KbliKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("kbli_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, KbliKoperasi)


@router.get("/{koperasi_ref}/modal", response_model=PaginatedResponse[ModalKoperasi])
async def list_modal(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ModalKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("modal_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, ModalKoperasi)


@router.get("/{koperasi_ref}/pengajuan-domain", response_model=PaginatedResponse[PengajuanDomain])
async def list_pengajuan_domain(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[PengajuanDomain]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("pengajuan_domain", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, PengajuanDomain)


@router.get("/{koperasi_ref}/pengajuan-kemitraan", response_model=PaginatedResponse[PengajuanKemitraan])
async def list_pengajuan_kemitraan(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[PengajuanKemitraan]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("pengajuan_kemitraan", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, PengajuanKemitraan)


@router.get("/{koperasi_ref}/pengajuan-pembiayaan", response_model=PaginatedResponse[PengajuanPembiayaan])
async def list_pengajuan_pembiayaan(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[PengajuanPembiayaan]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("pengajuan_pembiayaan", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, PengajuanPembiayaan)


@router.get("/{koperasi_ref}/pengajuan-rekening-bank", response_model=PaginatedResponse[PengajuanRekeningBank])
async def list_pengajuan_rekening_bank(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[PengajuanRekeningBank]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi(
            "pengajuan_rekening_bank", koperasi_ref, limit=limit, offset=offset
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, PengajuanRekeningBank)


@router.get("/{koperasi_ref}/pengurus", response_model=PaginatedResponse[PengurusKoperasi])
async def list_pengurus(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[PengurusKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("pengurus_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, PengurusKoperasi)


@router.get("/{koperasi_ref}/produk", response_model=PaginatedResponse[ProdukKoperasi])
async def list_produk(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[ProdukKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("produk_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, ProdukKoperasi)


@router.get("/{koperasi_ref}/rat", response_model=PaginatedResponse[RatKoperasi])
async def list_rat(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[RatKoperasi]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("rat_koperasi", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, RatKoperasi)


@router.get("/{koperasi_ref}/simpanan", response_model=PaginatedResponse[SimpananAnggota])
async def list_simpanan(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    anggota_ref: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[SimpananAnggota]:
    repo = _repo(db)
    extra_where = ""
    extra_params: dict[str, str] = {}
    if anggota_ref:
        extra_where = "anggota_ref = :anggota_ref"
        extra_params["anggota_ref"] = anggota_ref
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi(
            "simpanan_anggota",
            koperasi_ref,
            extra_where=extra_where,
            extra_params=extra_params,
            limit=limit,
            offset=offset,
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, SimpananAnggota)


@router.get("/{koperasi_ref}/transaksi", response_model=PaginatedResponse[TransaksiPenjualan])
async def list_transaksi(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[TransaksiPenjualan]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_by_koperasi("transaksi_penjualan", koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, TransaksiPenjualan)


@router.get("/{koperasi_ref}/penjualan-harian", response_model=PenjualanHarian)
async def get_penjualan_harian(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    tanggal: Annotated[
        date | None,
        Query(description="Tanggal penjualan (YYYY-MM-DD), default hari ini"),
    ] = None,
    riwayat_days: Annotated[int, Query(ge=1, le=90)] = 7,
) -> PenjualanHarian:
    repo = _repo(db)
    target = tanggal or date.today()
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        data = await repo.get_penjualan_harian(koperasi_ref, target, riwayat_days=riwayat_days)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return PenjualanHarian.model_validate(data)


@public_router.post("/{koperasi_ref}/tanya", response_model=TanyaKoperasiResponse)
async def tanya_koperasi(
    koperasi_ref: str,
    payload: TanyaKoperasiRequest,
    db: AsyncSession = Depends(get_db),
) -> TanyaKoperasiResponse:
    api_key = settings.gemini_api_key_rei or settings.gemini_api_key
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY_REI / GEMINI_API_KEY belum dikonfigurasi di .env",
        )
    tanya_model = settings.gemini_tanya_model

    repo = _repo(db)
    try:
        context = await repo.get_koperasi_context(koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    if not context:
        raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")

    gemini = GeminiClient(settings, api_key=api_key)
    try:
        raw = await gemini.ask_about_koperasi(payload.pertanyaan, context, model=tanya_model)
    except genai_errors.APIError as exc:
        if exc.code == 429:
            detail = "Kuota Gemini habis, coba lagi nanti atau ganti GEMINI_API_KEY_REI"
        elif exc.code == 403:
            detail = f"API key Gemini tidak punya akses ke model {tanya_model}"
        else:
            detail = "Layanan AI tidak tersedia, coba lagi"
        raise HTTPException(status_code=502, detail=detail) from exc
    except Exception as exc:  # noqa: BLE001 — jaga-jaga error non-API (parse JSON dll.)
        raise HTTPException(status_code=502, detail="Layanan AI tidak tersedia, coba lagi") from exc

    sumber_data = raw.get("sumber_data")
    response = TanyaKoperasiResponse(
        koperasi_ref=koperasi_ref,
        nama_koperasi=context["profil"].get("nama_koperasi"),
        pertanyaan=payload.pertanyaan,
        jawaban=str(raw.get("jawaban", "")),
        confidence=float(raw["confidence"]) if raw.get("confidence") is not None else None,
        sumber_data=[str(item) for item in sumber_data] if isinstance(sumber_data, list) else [],
        model=tanya_model,
    )
    await _log_tanya_to_supabase(response)
    return response


async def _log_tanya_to_supabase(response: TanyaKoperasiResponse) -> None:
    """Catat riwayat tanya AI ke Supabase — best effort, jangan gagalkan request."""
    if not supabase_configured():
        return
    try:
        maker = get_supabase_sessionmaker()
        async with maker() as session:
            await TanyaLogRepository(session).insert_log(
                koperasi_ref=response.koperasi_ref,
                nama_koperasi=response.nama_koperasi,
                pertanyaan=response.pertanyaan,
                jawaban=response.jawaban,
                confidence=response.confidence,
                sumber_data=response.sumber_data,
                model=response.model,
            )
    except Exception:  # noqa: BLE001
        logger.warning("Gagal mencatat tanya_log ke Supabase", exc_info=True)


@public_router.get("/{koperasi_ref}/tanya/riwayat", response_model=PaginatedResponse[TanyaLogEntry])
async def list_tanya_riwayat(
    koperasi_ref: str,
    supabase_db: AsyncSession = Depends(get_supabase_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[TanyaLogEntry]:
    try:
        rows, total = await TanyaLogRepository(supabase_db).list_by_koperasi(
            koperasi_ref, limit=limit, offset=offset
        )
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database Supabase tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, TanyaLogEntry)


@router.get("/{koperasi_ref}/transaksi/{transaksi_sample_id}", response_model=TransaksiDetail)
async def get_transaksi_detail(
    koperasi_ref: str,
    transaksi_sample_id: str,
    db: AsyncSession = Depends(get_db),
) -> TransaksiDetail:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        row = await repo.get_transaksi_detail(koperasi_ref, transaksi_sample_id)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    if not row:
        raise HTTPException(status_code=404, detail="Transaksi tidak ditemukan")
    return TransaksiDetail.model_validate(row)


@router.get("/{koperasi_ref}/wilayah", response_model=PaginatedResponse[KoperasiWilayah])
async def list_wilayah(
    koperasi_ref: str,
    db: AsyncSession = Depends(get_db),
    limit: Limit = 50,
    offset: Offset = 0,
) -> PaginatedResponse[KoperasiWilayah]:
    repo = _repo(db)
    try:
        await _ensure_koperasi(repo, koperasi_ref)
        rows, total = await repo.list_koperasi_wilayah(koperasi_ref, limit=limit, offset=offset)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    return _paginated(rows, total, limit, offset, KoperasiWilayah)
