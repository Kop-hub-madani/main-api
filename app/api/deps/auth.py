from dataclasses import dataclass

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.repositories.auth import AuthRepository
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedUser:
    pengguna_ref: str
    anggota_ref: str
    koperasi_ref: str
    nik: str
    nama: str | None
    status_keanggotaan: str | None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Token autentikasi diperlukan")

    try:
        payload = decode_access_token(credentials.credentials)
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Token tidak valid atau kedaluwarsa") from exc

    pengguna_ref = payload.get("sub")
    anggota_ref = payload.get("anggota_ref")
    koperasi_ref = payload.get("koperasi_ref")
    nik = payload.get("nik")
    if not all([pengguna_ref, anggota_ref, koperasi_ref, nik]):
        raise HTTPException(status_code=401, detail="Token tidak valid")

    repo = AuthRepository(db)
    try:
        anggota = await repo.get_anggota(anggota_ref, koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    if not anggota:
        raise HTTPException(status_code=401, detail="Anggota tidak ditemukan")

    return AuthenticatedUser(
        pengguna_ref=pengguna_ref,
        anggota_ref=anggota_ref,
        koperasi_ref=koperasi_ref,
        nik=nik,
        nama=anggota.nama,
        status_keanggotaan=anggota.status_keanggotaan,
    )


def require_approved_member(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    if user.status_keanggotaan != "Approved":
        raise HTTPException(
            status_code=403,
            detail="Keanggotaan belum disetujui. Menunggu persetujuan admin koperasi.",
        )
    return user


def require_koperasi_operator(koperasi_ref: str):
    async def _check(
        user: AuthenticatedUser = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> AuthenticatedUser:
        if user.koperasi_ref != koperasi_ref:
            raise HTTPException(
                status_code=403,
                detail="Akses ditolak: koperasi tidak sesuai dengan akun Anda",
            )
        repo = AuthRepository(db)
        try:
            is_operator = await repo.is_koperasi_operator(user.nik, koperasi_ref)
        except (SQLAlchemyError, OSError) as exc:
            raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc
        if not is_operator:
            raise HTTPException(
                status_code=403,
                detail="Akses ditolak: hanya pengurus atau karyawan koperasi yang dapat memverifikasi setoran",
            )
        return user

    return _check
