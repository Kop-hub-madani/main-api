


from typing import Literal

from pydantic import BaseModel, Field, field_validator


class SignupRequest(BaseModel):
    koperasi_ref: str = Field(..., pattern=r"^KOP-[A-Z0-9]+$")
    nik: str = Field(..., pattern=r"^\d{16}$")
    password: str = Field(..., min_length=8)
    nama: str = Field(..., min_length=2)
    kode_wilayah: str = Field(..., min_length=1)
    jenis_kelamin: Literal["LAKI-LAKI", "PEREMPUAN"]
    pekerjaan: str | None = None

    @field_validator("nama")
    @classmethod
    def strip_nama(cls, value: str) -> str:
        return value.strip()


class LoginRequest(BaseModel):
    nik: str = Field(..., pattern=r"^\d{16}$")
    password: str = Field(..., min_length=1)
    koperasi_ref: str = Field(..., pattern=r"^KOP-[A-Z0-9]+$")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    anggota_ref: str
    koperasi_ref: str
    nama: str | None = None
    status_keanggotaan: str | None = None


class UserProfile(BaseModel):
    pengguna_ref: str
    anggota_ref: str
    koperasi_ref: str
    nik: str
    nama: str | None = None
    kode_wilayah: str | None = None
    jenis_kelamin: str | None = None
    status_keanggotaan: str | None = None
    status_akun: str | None = None
    pekerjaan: str | None = None
