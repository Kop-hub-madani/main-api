from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.db.ref import generate_ref
from app.db.tables import table_name


def _nik_matches(stored: str | None, provided: str) -> bool:
    if not stored:
        return False
    if stored == provided:
        return True
    if "*" in stored and len(stored) == 16 and len(provided) == 16:
        prefix = stored[:6]
        return provided.startswith(prefix) and stored[6:].replace("*", "") == ""
    return False


@dataclass
class PenggunaRecord:
    pengguna_ref: str
    anggota_ref: str
    koperasi_ref: str
    nik: str
    password_hash: str


@dataclass
class AnggotaAuthRecord:
    anggota_ref: str
    koperasi_ref: str
    nama: str | None
    nik: str | None
    kode_wilayah: str | None
    jenis_kelamin: str | None
    status_keanggotaan: str | None
    status_akun: str | None
    pekerjaan: str | None
    source: str


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._profil = table_name("profil_koperasi", shared=True)
        self._wilayah = table_name("referensi_wilayah", shared=True)
        self._koperasi_wilayah = table_name("referensi_koperasi_wilayah", shared=True)
        self._anggota_shared = table_name("anggota_koperasi", shared=True)
        self._anggota_team = table_name("anggota_koperasi", shared=False)
        self._pengguna = table_name("pengguna_app", shared=False)
        self._pengurus = table_name("pengurus_koperasi", shared=True)
        self._karyawan = table_name("karyawan_koperasi", shared=True)

    async def get_koperasi(self, koperasi_ref: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT koperasi_ref, nama_koperasi, status_registrasi
                FROM {self._profil}
                WHERE koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def wilayah_exists(self, kode_wilayah: str) -> bool:
        result = await self.session.execute(
            text(
                f"""
                SELECT 1 FROM {self._wilayah}
                WHERE kode_wilayah = :kode_wilayah
                LIMIT 1
                """
            ),
            {"kode_wilayah": kode_wilayah},
        )
        return result.first() is not None

    async def koperasi_has_wilayah(self, koperasi_ref: str, kode_wilayah: str) -> bool:
        result = await self.session.execute(
            text(
                f"""
                SELECT 1 FROM {self._koperasi_wilayah}
                WHERE koperasi_ref = :koperasi_ref AND kode_wilayah = :kode_wilayah
                LIMIT 1
                """
            ),
            {"koperasi_ref": koperasi_ref, "kode_wilayah": kode_wilayah},
        )
        return result.first() is not None

    async def get_pengguna_by_nik(self, nik: str, koperasi_ref: str) -> PenggunaRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT pengguna_ref, anggota_ref, koperasi_ref, nik, password_hash
                FROM {self._pengguna}
                WHERE nik = :nik AND koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"nik": nik, "koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        return PenggunaRecord(**row) if row else None

    async def get_pengguna_by_anggota(self, anggota_ref: str) -> PenggunaRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT pengguna_ref, anggota_ref, koperasi_ref, nik, password_hash
                FROM {self._pengguna}
                WHERE anggota_ref = :anggota_ref
                LIMIT 1
                """
            ),
            {"anggota_ref": anggota_ref},
        )
        row = result.mappings().first()
        return PenggunaRecord(**row) if row else None

    async def find_shared_anggota_by_nik(self, nik: str, koperasi_ref: str) -> AnggotaAuthRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT anggota_ref, koperasi_ref, nama, nik, kode_wilayah,
                       jenis_kelamin, status_keanggotaan, status_akun, pekerjaan
                FROM {self._anggota_shared}
                WHERE koperasi_ref = :koperasi_ref
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        for row in result.mappings().all():
            if _nik_matches(row["nik"], nik):
                return AnggotaAuthRecord(**row, source="shared")
        return None

    async def find_team_anggota_by_nik(self, nik: str, koperasi_ref: str) -> AnggotaAuthRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT anggota_ref, koperasi_ref, nama, nik, kode_wilayah,
                       jenis_kelamin, status_keanggotaan, status_akun, pekerjaan
                FROM {self._anggota_team}
                WHERE nik = :nik AND koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"nik": nik, "koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        return AnggotaAuthRecord(**row, source="team") if row else None

    async def get_anggota(self, anggota_ref: str, koperasi_ref: str) -> AnggotaAuthRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT anggota_ref, koperasi_ref, nama, nik, kode_wilayah,
                       jenis_kelamin, status_keanggotaan, status_akun, pekerjaan
                FROM {self._anggota_shared}
                WHERE anggota_ref = :anggota_ref AND koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"anggota_ref": anggota_ref, "koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        if row:
            return AnggotaAuthRecord(**row, source="shared")

        result = await self.session.execute(
            text(
                f"""
                SELECT anggota_ref, koperasi_ref, nama, nik, kode_wilayah,
                       jenis_kelamin, status_keanggotaan, status_akun, pekerjaan
                FROM {self._anggota_team}
                WHERE anggota_ref = :anggota_ref AND koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"anggota_ref": anggota_ref, "koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        return AnggotaAuthRecord(**row, source="team") if row else None

    async def create_team_anggota(
        self,
        *,
        koperasi_ref: str,
        nama: str,
        nik: str,
        kode_wilayah: str,
        jenis_kelamin: str,
        pekerjaan: str | None,
    ) -> AnggotaAuthRecord:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        anggota_ref = generate_ref("AGT")
        await self.session.execute(
            text(
                f"""
                INSERT INTO {self._anggota_team} (
                    anggota_ref, koperasi_ref, nama, nik, kode_wilayah,
                    jenis_kelamin, status_keanggotaan, status_akun, pekerjaan,
                    dibuat_pada, diperbarui_pada
                ) VALUES (
                    :anggota_ref, :koperasi_ref, :nama, :nik, :kode_wilayah,
                    :jenis_kelamin, :status_keanggotaan, :status_akun, :pekerjaan,
                    :dibuat_pada, :diperbarui_pada
                )
                """
            ),
            {
                "anggota_ref": anggota_ref,
                "koperasi_ref": koperasi_ref,
                "nama": nama,
                "nik": nik,
                "kode_wilayah": kode_wilayah,
                "jenis_kelamin": jenis_kelamin,
                "status_keanggotaan": "Requested",
                "status_akun": "Punya Akun",
                "pekerjaan": pekerjaan,
                "dibuat_pada": now,
                "diperbarui_pada": now,
            },
        )
        return AnggotaAuthRecord(
            anggota_ref=anggota_ref,
            koperasi_ref=koperasi_ref,
            nama=nama,
            nik=nik,
            kode_wilayah=kode_wilayah,
            jenis_kelamin=jenis_kelamin,
            status_keanggotaan="Requested",
            status_akun="Punya Akun",
            pekerjaan=pekerjaan,
            source="team",
        )

    async def create_pengguna(
        self,
        *,
        anggota_ref: str,
        koperasi_ref: str,
        nik: str,
        password: str,
    ) -> PenggunaRecord:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        pengguna_ref = generate_ref("USR")
        password_hash = hash_password(password)
        await self.session.execute(
            text(
                f"""
                INSERT INTO {self._pengguna} (
                    pengguna_ref, anggota_ref, koperasi_ref, nik,
                    password_hash, dibuat_pada, diperbarui_pada
                ) VALUES (
                    :pengguna_ref, :anggota_ref, :koperasi_ref, :nik,
                    :password_hash, :dibuat_pada, :diperbarui_pada
                )
                """
            ),
            {
                "pengguna_ref": pengguna_ref,
                "anggota_ref": anggota_ref,
                "koperasi_ref": koperasi_ref,
                "nik": nik,
                "password_hash": password_hash,
                "dibuat_pada": now,
                "diperbarui_pada": now,
            },
        )
        return PenggunaRecord(
            pengguna_ref=pengguna_ref,
            anggota_ref=anggota_ref,
            koperasi_ref=koperasi_ref,
            nik=nik,
            password_hash=password_hash,
        )

    def check_password(self, plain_password: str, pengguna: PenggunaRecord) -> bool:
        return verify_password(plain_password, pengguna.password_hash)

    async def is_koperasi_operator(self, nik: str, koperasi_ref: str) -> bool:
        for table in (self._pengurus, self._karyawan):
            result = await self.session.execute(
                text(
                    f"""
                    SELECT nik
                    FROM {table}
                    WHERE koperasi_ref = :koperasi_ref
                    """
                ),
                {"koperasi_ref": koperasi_ref},
            )
            for row in result.mappings().all():
                if _nik_matches(row["nik"], nik):
                    return True
        return False

    async def commit(self) -> None:
        await self.session.commit()
