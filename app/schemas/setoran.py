from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse


class VerificationStatus(str, Enum):
    MATCH = "match"
    MISMATCH = "mismatch"
    PENDING_REVIEW = "pending_review"


class ParsedDeposit(BaseModel):
    komoditas: str
    jumlah: float = Field(gt=0)
    satuan: str
    intent: Literal["setoran"] = "setoran"
    confidence: float = Field(ge=0, le=1)
    transcript: str


class VoiceResponse(BaseModel):
    transcript: str
    parsed: ParsedDeposit
    confidence: float


class VerifyResponse(BaseModel):
    visual_count: float
    status: VerificationStatus
    confidence: float
    notes: str


class SubmitRequest(BaseModel):
    parsed: ParsedDeposit
    verification: VerifyResponse


class SubmitResponse(BaseModel):
    barang_masuk_ref: str
    verification_status: VerificationStatus
    inventaris_stok: float
    db_status: str
    message: str = "Setoran menunggu verifikasi admin koperasi"


class PendingSetoranItem(BaseModel):
    barang_masuk_ref: str
    koperasi_ref: str
    produk_sample_id: str
    nama_produk: str | None
    jumlah_masuk: float
    status: str
    tanggal_masuk: datetime | None
    anggota_ref: str | None = None
    anggota_nama: str | None = None
    koperasi_nama: str | None = None
    ai_verification_status: str | None = None
    komoditas: str | None = None
    jumlah_klaim: float | None = None
    satuan: str | None = None
    visual_count: float | None = None
    transcript: str | None = None
    gemini_notes: str | None = None
    keterangan: dict[str, Any] | None = None


class PendingSetoranListResponse(PaginatedResponse[PendingSetoranItem]):
    pass


class ApproveSetoranResponse(BaseModel):
    barang_masuk_ref: str
    db_status: str
    inventaris_stok: float
    message: str = "Setoran disetujui dan stok inventaris diperbarui"


class RejectSetoranRequest(BaseModel):
    alasan: str | None = None


class RejectSetoranResponse(BaseModel):
    barang_masuk_ref: str
    db_status: str
    message: str = "Setoran ditolak"
