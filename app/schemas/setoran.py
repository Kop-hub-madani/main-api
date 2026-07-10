from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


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
    anggota_ref: str
    koperasi_ref: str
    parsed: ParsedDeposit
    verification: VerifyResponse


class SubmitResponse(BaseModel):
    barang_masuk_ref: str
    verification_status: VerificationStatus
    inventaris_stok: float
    db_status: str
    message: str
