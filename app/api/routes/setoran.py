from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import AuthenticatedUser, require_approved_member
from app.config import get_settings
from app.db.repositories.setoran import SetoranRepository
from app.db.session import get_db
from app.schemas.setoran import SubmitRequest, SubmitResponse, VerificationStatus, VerifyResponse, VoiceResponse
from app.services.catalog import CatalogService
from app.services.comvis.verify import ImageVerificationService
from app.services.nlp.transcribe import VoiceDepositService

router = APIRouter(prefix="/setoran", tags=["setoran"])
settings = get_settings()

AUDIO_MIME = {
    "audio/wav",
    "audio/x-wav",
    "audio/webm",
    "audio/ogg",
    "audio/mpeg",
    "audio/mp4",
    "audio/m4a",
}
IMAGE_MIME = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}


def _require_table_prefix() -> None:
    if not settings.table_prefix:
        raise HTTPException(
            status_code=500,
            detail="TABLE_PREFIX belum dikonfigurasi di .env (wajib untuk shared DB hackathon)",
        )


async def _read_upload(upload: UploadFile, max_bytes: int, allowed: set[str]) -> tuple[bytes, str]:
    content_type = upload.content_type or "application/octet-stream"
    if content_type not in allowed:
        raise HTTPException(status_code=400, detail=f"Tipe file tidak didukung: {content_type}")
    data = await upload.read()
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail="Ukuran file melebihi batas")
    if not data:
        raise HTTPException(status_code=400, detail="File kosong")
    return data, content_type


@router.post("/voice", response_model=VoiceResponse)
async def process_voice(
    audio: UploadFile | None = File(None),
    text: str | None = Form(None),
    user: AuthenticatedUser = Depends(require_approved_member),
    db: AsyncSession = Depends(get_db),
) -> VoiceResponse:
    repo = SetoranRepository(db)
    try:
        anggota = await repo.get_anggota(user.anggota_ref, user.koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
    if not anggota:
        raise HTTPException(status_code=404, detail="Anggota tidak ditemukan untuk koperasi ini")

    audio_bytes = b""
    mime_type = "audio/webm"
    if audio and audio.filename:
        audio_bytes, mime_type = await _read_upload(audio, settings.max_audio_bytes, AUDIO_MIME)
    elif not text:
        raise HTTPException(status_code=400, detail="Audio atau teks fallback diperlukan")

    if not settings.gemini_api_key:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY belum dikonfigurasi")

    service = VoiceDepositService()
    parsed = await service.process_voice(audio_bytes, mime_type, text)
    return VoiceResponse(
        transcript=parsed.transcript,
        parsed=parsed,
        confidence=parsed.confidence,
    )


@router.post("/verify", response_model=VerifyResponse)
async def verify_deposit_image(
    image: UploadFile = File(...),
    komoditas: str = Form(...),
    jumlah_klaim: float = Form(..., gt=0),
    satuan: str = Form(...),
    _: AuthenticatedUser = Depends(require_approved_member),
) -> VerifyResponse:
    if not settings.gemini_api_key:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY belum dikonfigurasi")

    image_bytes, mime_type = await _read_upload(image, settings.max_image_bytes, IMAGE_MIME)
    catalog = CatalogService()
    normalized = catalog.normalize_komoditas(komoditas)
    unit = catalog.normalize_satuan(normalized, satuan)

    service = ImageVerificationService()
    return await service.verify(image_bytes, mime_type, normalized, jumlah_klaim, unit)


@router.post("/submit", response_model=SubmitResponse)
async def submit_deposit(
    body: SubmitRequest,
    user: AuthenticatedUser = Depends(require_approved_member),
    db: AsyncSession = Depends(get_db),
) -> SubmitResponse:
    _require_table_prefix()
    repo = SetoranRepository(db)
    catalog = CatalogService()

    try:
        koperasi = await repo.get_koperasi(user.koperasi_ref)
        anggota = await repo.get_anggota(user.anggota_ref, user.koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    if not koperasi:
        raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")
    if koperasi.status_registrasi != "Approved":
        raise HTTPException(status_code=422, detail="Koperasi belum disetujui (status registrasi)")
    if not anggota:
        raise HTTPException(status_code=404, detail="Anggota tidak ditemukan untuk koperasi ini")

    if body.verification.status == VerificationStatus.MISMATCH:
        raise HTTPException(
            status_code=422,
            detail="Setoran ditolak: verifikasi visual tidak sesuai klaim suara",
        )

    try:
        products = await repo.list_produk_by_koperasi(user.koperasi_ref)
        komoditas_list = await repo.list_komoditas()
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    komoditas = catalog.normalize_komoditas(body.parsed.komoditas)
    enriched = catalog.enrich_from_komoditas_ref(komoditas_list, komoditas)
    if enriched:
        komoditas = catalog.normalize_komoditas(enriched)

    produk = catalog.match_produk(products, komoditas)
    if not produk:
        raise HTTPException(
            status_code=404,
            detail=f"Produk '{komoditas}' tidak ditemukan untuk koperasi {user.koperasi_ref}",
        )

    keterangan = {
        "anggota_ref": user.anggota_ref,
        "anggota_nama": anggota.nama,
        "koperasi_ref": user.koperasi_ref,
        "koperasi_nama": koperasi.nama_koperasi,
        "produk_sample_id": produk.produk_sample_id,
        "ai_verification_status": body.verification.status.value,
        "transcript": body.parsed.transcript,
        "komoditas": komoditas,
        "jumlah_klaim": body.parsed.jumlah,
        "satuan": body.parsed.satuan,
        "visual_count": body.verification.visual_count,
        "nlp_confidence": body.parsed.confidence,
        "cv_confidence": body.verification.confidence,
        "gemini_notes": body.verification.notes,
    }

    try:
        result = await repo.create_pending_setoran(
            koperasi_ref=user.koperasi_ref,
            anggota_ref=user.anggota_ref,
            produk_sample_id=produk.produk_sample_id,
            nama_produk=produk.nama_produk or komoditas,
            jumlah_masuk=body.parsed.jumlah,
            keterangan=keterangan,
        )
    except (SQLAlchemyError, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Gagal menyimpan setoran ke database") from exc

    return SubmitResponse(
        barang_masuk_ref=result["barang_masuk_ref"],
        verification_status=body.verification.status,
        inventaris_stok=result["inventaris_stok"],
        db_status="Pending Review",
    )
