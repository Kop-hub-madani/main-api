from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import AuthenticatedUser, get_current_user
from app.config import get_settings
from app.core.security import create_access_token
from app.db.repositories.auth import AuthRepository
from app.db.session import get_db
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, UserProfile

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


def _require_table_prefix() -> None:
    if not settings.table_prefix:
        raise HTTPException(
            status_code=500,
            detail="TABLE_PREFIX belum dikonfigurasi di .env (wajib untuk shared DB hackathon)",
        )


def _build_token(pengguna_ref: str, anggota_ref: str, koperasi_ref: str, nik: str) -> str:
    return create_access_token(
        {
            "sub": pengguna_ref,
            "anggota_ref": anggota_ref,
            "koperasi_ref": koperasi_ref,
            "nik": nik,
        }
    )


def _token_response(pengguna_ref: str, anggota, nik: str) -> TokenResponse:
    return TokenResponse(
        access_token=_build_token(pengguna_ref, anggota.anggota_ref, anggota.koperasi_ref, nik),
        anggota_ref=anggota.anggota_ref,
        koperasi_ref=anggota.koperasi_ref,
        nama=anggota.nama,
        status_keanggotaan=anggota.status_keanggotaan,
    )


@router.post("/signup", response_model=TokenResponse, status_code=201)
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    _require_table_prefix()
    repo = AuthRepository(db)

    try:
        koperasi = await repo.get_koperasi(body.koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    if not koperasi:
        raise HTTPException(status_code=404, detail="Koperasi tidak ditemukan")
    if koperasi.get("status_registrasi") != "Approved":
        raise HTTPException(status_code=422, detail="Koperasi belum disetujui (status registrasi)")

    try:
        if not await repo.wilayah_exists(body.kode_wilayah):
            raise HTTPException(status_code=422, detail="Kode wilayah tidak valid")
        if not await repo.koperasi_has_wilayah(body.koperasi_ref, body.kode_wilayah):
            raise HTTPException(
                status_code=422,
                detail="Kode wilayah tidak sesuai dengan wilayah koperasi",
            )

        existing_pengguna = await repo.get_pengguna_by_nik(body.nik, body.koperasi_ref)
        if existing_pengguna:
            raise HTTPException(status_code=409, detail="NIK sudah terdaftar akun untuk koperasi ini")

        shared_anggota = await repo.find_shared_anggota_by_nik(body.nik, body.koperasi_ref)
        team_anggota = await repo.find_team_anggota_by_nik(body.nik, body.koperasi_ref)

        if shared_anggota:
            if shared_anggota.status_akun == "Punya Akun":
                raise HTTPException(status_code=409, detail="NIK sudah memiliki akun untuk anggota ini")
            existing_for_anggota = await repo.get_pengguna_by_anggota(shared_anggota.anggota_ref)
            if existing_for_anggota:
                raise HTTPException(status_code=409, detail="Anggota ini sudah memiliki akun")
            anggota = shared_anggota
        elif team_anggota:
            if team_anggota.status_akun == "Punya Akun":
                raise HTTPException(status_code=409, detail="NIK sudah memiliki akun untuk anggota ini")
            existing_for_anggota = await repo.get_pengguna_by_anggota(team_anggota.anggota_ref)
            if existing_for_anggota:
                raise HTTPException(status_code=409, detail="Anggota ini sudah memiliki akun")
            anggota = team_anggota
        else:
            anggota = await repo.create_team_anggota(
                koperasi_ref=body.koperasi_ref,
                nama=body.nama,
                nik=body.nik,
                kode_wilayah=body.kode_wilayah,
                jenis_kelamin=body.jenis_kelamin,
                pekerjaan=body.pekerjaan,
            )

        pengguna = await repo.create_pengguna(
            anggota_ref=anggota.anggota_ref,
            koperasi_ref=body.koperasi_ref,
            nik=body.nik,
            password=body.password,
        )
        await repo.commit()
    except HTTPException:
        raise
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    return _token_response(pengguna.pengguna_ref, anggota, body.nik)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    _require_table_prefix()
    repo = AuthRepository(db)

    try:
        pengguna = await repo.get_pengguna_by_nik(body.nik, body.koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    if not pengguna or not repo.check_password(body.password, pengguna):
        raise HTTPException(status_code=401, detail="NIK, password, atau koperasi tidak valid")

    try:
        anggota = await repo.get_anggota(pengguna.anggota_ref, pengguna.koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    if not anggota:
        raise HTTPException(status_code=404, detail="Data anggota tidak ditemukan")

    return _token_response(pengguna.pengguna_ref, anggota, pengguna.nik)


@router.get("/me", response_model=UserProfile)
async def me(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    repo = AuthRepository(db)
    try:
        anggota = await repo.get_anggota(user.anggota_ref, user.koperasi_ref)
    except (SQLAlchemyError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Database tidak tersedia") from exc

    if not anggota:
        raise HTTPException(status_code=404, detail="Data anggota tidak ditemukan")

    return UserProfile(
        pengguna_ref=user.pengguna_ref,
        anggota_ref=user.anggota_ref,
        koperasi_ref=user.koperasi_ref,
        nik=user.nik,
        nama=anggota.nama,
        kode_wilayah=anggota.kode_wilayah,
        jenis_kelamin=anggota.jenis_kelamin,
        status_keanggotaan=anggota.status_keanggotaan,
        status_akun=anggota.status_akun,
        pekerjaan=anggota.pekerjaan,
    )
