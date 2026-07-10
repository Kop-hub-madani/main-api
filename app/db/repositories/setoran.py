from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.ref import generate_ref
from app.db.tables import table_name


@dataclass
class AnggotaRecord:
    anggota_ref: str
    koperasi_ref: str
    nama: str | None


@dataclass
class KoperasiRecord:
    koperasi_ref: str
    nama_koperasi: str | None
    status_registrasi: str | None


@dataclass
class ProdukRecord:
    produk_sample_id: str
    koperasi_ref: str
    nama_produk: str | None
    unit: str | None


@dataclass
class KomoditasRecord:
    komoditas_ref: str
    kode_wilayah: str
    nama_komoditas: str | None


@dataclass
class BarangMasukRecord:
    barang_masuk_ref: str
    produk_sample_id: str
    koperasi_ref: str
    nama_produk: str | None
    jumlah_masuk: float
    jumlah_tersedia: float
    status: str
    keterangan: str | None
    tanggal_masuk: datetime | None


class SetoranRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._profil = table_name("profil_koperasi", shared=True)
        self._anggota_shared = table_name("anggota_koperasi", shared=True)
        self._anggota_team = table_name("anggota_koperasi", shared=False)
        self._produk = table_name("produk_koperasi", shared=True)
        self._komoditas = table_name("referensi_komoditas_desa", shared=True)
        self._barang_masuk = table_name("barang_masuk_produk", shared=False)
        self._inventaris = table_name("inventaris_produk", shared=False)

    async def get_koperasi(self, koperasi_ref: str) -> KoperasiRecord | None:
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
        return KoperasiRecord(**row) if row else None

    async def get_anggota(self, anggota_ref: str, koperasi_ref: str) -> AnggotaRecord | None:
        for table in (self._anggota_shared, self._anggota_team):
            result = await self.session.execute(
                text(
                    f"""
                    SELECT anggota_ref, koperasi_ref, nama
                    FROM {table}
                    WHERE anggota_ref = :anggota_ref AND koperasi_ref = :koperasi_ref
                    LIMIT 1
                    """
                ),
                {"anggota_ref": anggota_ref, "koperasi_ref": koperasi_ref},
            )
            row = result.mappings().first()
            if row:
                return AnggotaRecord(**row)
        return None

    async def list_produk_by_koperasi(self, koperasi_ref: str) -> list[ProdukRecord]:
        result = await self.session.execute(
            text(
                f"""
                SELECT produk_sample_id, koperasi_ref, nama_produk, unit
                FROM {self._produk}
                WHERE koperasi_ref = :koperasi_ref
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        return [ProdukRecord(**row) for row in result.mappings().all()]

    async def list_komoditas(self) -> list[KomoditasRecord]:
        result = await self.session.execute(
            text(
                f"""
                SELECT komoditas_ref, kode_wilayah, nama_komoditas
                FROM {self._komoditas}
                """
            )
        )
        return [KomoditasRecord(**row) for row in result.mappings().all()]

    async def find_produk(
        self, koperasi_ref: str, komoditas: str, satuan: str | None = None
    ) -> ProdukRecord | None:
        products = await self.list_produk_by_koperasi(koperasi_ref)
        komoditas_lower = komoditas.lower()
        for product in products:
            name = (product.nama_produk or "").lower()
            if komoditas_lower in name or name in komoditas_lower:
                if satuan and product.unit and satuan.lower() not in product.unit.lower():
                    continue
                return product
        return products[0] if products else None

    async def get_inventaris_stok(self, koperasi_ref: str, produk_sample_id: str) -> float:
        result = await self.session.execute(
            text(
                f"""
                SELECT stok
                FROM {self._inventaris}
                WHERE koperasi_ref = :koperasi_ref AND produk_sample_id = :produk_sample_id
                LIMIT 1
                """
            ),
            {"koperasi_ref": koperasi_ref, "produk_sample_id": produk_sample_id},
        )
        row = result.mappings().first()
        return float(row["stok"] or 0) if row else 0.0

    async def get_barang_masuk(self, barang_masuk_ref: str, koperasi_ref: str) -> BarangMasukRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT barang_masuk_ref, produk_sample_id, koperasi_ref, nama_produk,
                       jumlah_masuk, jumlah_tersedia, status, keterangan, tanggal_masuk
                FROM {self._barang_masuk}
                WHERE barang_masuk_ref = :barang_masuk_ref AND koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"barang_masuk_ref": barang_masuk_ref, "koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        return BarangMasukRecord(**row) if row else None

    async def list_pending_by_koperasi(
        self, koperasi_ref: str, *, limit: int = 20, offset: int = 0
    ) -> tuple[list[BarangMasukRecord], int]:
        count_result = await self.session.execute(
            text(
                f"""
                SELECT COUNT(*) AS total
                FROM {self._barang_masuk}
                WHERE koperasi_ref = :koperasi_ref AND status = 'Pending Review'
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        total = int(count_result.mappings().first()["total"])

        result = await self.session.execute(
            text(
                f"""
                SELECT barang_masuk_ref, produk_sample_id, koperasi_ref, nama_produk,
                       jumlah_masuk, jumlah_tersedia, status, keterangan, tanggal_masuk
                FROM {self._barang_masuk}
                WHERE koperasi_ref = :koperasi_ref AND status = 'Pending Review'
                ORDER BY tanggal_masuk DESC
                LIMIT :limit OFFSET :offset
                """
            ),
            {"koperasi_ref": koperasi_ref, "limit": limit, "offset": offset},
        )
        rows = [BarangMasukRecord(**row) for row in result.mappings().all()]
        return rows, total

    async def create_pending_setoran(
        self,
        *,
        koperasi_ref: str,
        anggota_ref: str,
        produk_sample_id: str,
        nama_produk: str,
        jumlah_masuk: float,
        keterangan: dict[str, Any],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        barang_masuk_ref = generate_ref("BM")

        await self.session.execute(
            text(
                f"""
                INSERT INTO {self._barang_masuk} (
                    barang_masuk_ref, produk_sample_id, koperasi_ref,
                    nama_produk, nama_tampilan, jumlah_masuk, jumlah_tersedia,
                    keterangan, status, tanggal_masuk, dibuat_pada, diperbarui_pada
                ) VALUES (
                    :barang_masuk_ref, :produk_sample_id, :koperasi_ref,
                    :nama_produk, :nama_tampilan, :jumlah_masuk, :jumlah_tersedia,
                    :keterangan, :status, :tanggal_masuk, :dibuat_pada, :diperbarui_pada
                )
                """
            ),
            {
                "barang_masuk_ref": barang_masuk_ref,
                "produk_sample_id": produk_sample_id,
                "koperasi_ref": koperasi_ref,
                "nama_produk": nama_produk,
                "nama_tampilan": nama_produk,
                "jumlah_masuk": jumlah_masuk,
                "jumlah_tersedia": 0,
                "keterangan": json.dumps(keterangan, ensure_ascii=False),
                "status": "Pending Review",
                "tanggal_masuk": now,
                "dibuat_pada": now,
                "diperbarui_pada": now,
            },
        )

        inventaris_stok = await self.get_inventaris_stok(koperasi_ref, produk_sample_id)
        await self.session.commit()
        return {
            "barang_masuk_ref": barang_masuk_ref,
            "inventaris_stok": inventaris_stok,
            "anggota_ref": anggota_ref,
        }

    async def _increment_inventaris(
        self,
        *,
        koperasi_ref: str,
        produk_sample_id: str,
        nama_produk: str,
        jumlah_masuk: float,
        now: datetime,
    ) -> float:
        inventaris_ref = generate_ref("INV")
        existing = await self.session.execute(
            text(
                f"""
                SELECT inventaris_ref, stok
                FROM {self._inventaris}
                WHERE koperasi_ref = :koperasi_ref AND produk_sample_id = :produk_sample_id
                LIMIT 1
                """
            ),
            {"koperasi_ref": koperasi_ref, "produk_sample_id": produk_sample_id},
        )
        inv_row = existing.mappings().first()
        if inv_row:
            new_stok = float(inv_row["stok"] or 0) + jumlah_masuk
            await self.session.execute(
                text(
                    f"""
                    UPDATE {self._inventaris}
                    SET stok = :stok, diperbarui_pada = :diperbarui_pada
                    WHERE inventaris_ref = :inventaris_ref
                    """
                ),
                {
                    "stok": new_stok,
                    "diperbarui_pada": now,
                    "inventaris_ref": inv_row["inventaris_ref"],
                },
            )
            return new_stok

        await self.session.execute(
            text(
                f"""
                INSERT INTO {self._inventaris} (
                    inventaris_ref, produk_sample_id, koperasi_ref,
                    nama_produk, stok, dibuat_pada, diperbarui_pada
                ) VALUES (
                    :inventaris_ref, :produk_sample_id, :koperasi_ref,
                    :nama_produk, :stok, :dibuat_pada, :diperbarui_pada
                )
                """
            ),
            {
                "inventaris_ref": inventaris_ref,
                "produk_sample_id": produk_sample_id,
                "koperasi_ref": koperasi_ref,
                "nama_produk": nama_produk,
                "stok": jumlah_masuk,
                "dibuat_pada": now,
                "diperbarui_pada": now,
            },
        )
        return jumlah_masuk

    async def approve_setoran(self, barang_masuk_ref: str, koperasi_ref: str) -> dict[str, Any]:
        record = await self.get_barang_masuk(barang_masuk_ref, koperasi_ref)
        if not record:
            raise ValueError("Setoran tidak ditemukan")
        if record.status == "Approved":
            raise ValueError("Setoran sudah disetujui")
        if record.status == "Rejected":
            raise ValueError("Setoran sudah ditolak")

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.session.execute(
            text(
                f"""
                UPDATE {self._barang_masuk}
                SET status = 'Approved',
                    jumlah_tersedia = :jumlah_tersedia,
                    diperbarui_pada = :diperbarui_pada
                WHERE barang_masuk_ref = :barang_masuk_ref AND koperasi_ref = :koperasi_ref
                """
            ),
            {
                "jumlah_tersedia": record.jumlah_masuk,
                "diperbarui_pada": now,
                "barang_masuk_ref": barang_masuk_ref,
                "koperasi_ref": koperasi_ref,
            },
        )

        inventaris_stok = await self._increment_inventaris(
            koperasi_ref=koperasi_ref,
            produk_sample_id=record.produk_sample_id,
            nama_produk=record.nama_produk or "",
            jumlah_masuk=record.jumlah_masuk,
            now=now,
        )
        await self.session.commit()
        return {
            "barang_masuk_ref": barang_masuk_ref,
            "db_status": "Approved",
            "inventaris_stok": inventaris_stok,
        }

    async def reject_setoran(
        self, barang_masuk_ref: str, koperasi_ref: str, alasan: str | None = None
    ) -> dict[str, Any]:
        record = await self.get_barang_masuk(barang_masuk_ref, koperasi_ref)
        if not record:
            raise ValueError("Setoran tidak ditemukan")
        if record.status == "Approved":
            raise ValueError("Setoran sudah disetujui")
        if record.status == "Rejected":
            raise ValueError("Setoran sudah ditolak")

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        keterangan: dict[str, Any] = {}
        if record.keterangan:
            try:
                keterangan = json.loads(record.keterangan)
            except json.JSONDecodeError:
                keterangan = {"raw": record.keterangan}
        if alasan:
            keterangan["alasan_penolakan"] = alasan

        await self.session.execute(
            text(
                f"""
                UPDATE {self._barang_masuk}
                SET status = 'Rejected',
                    keterangan = :keterangan,
                    diperbarui_pada = :diperbarui_pada
                WHERE barang_masuk_ref = :barang_masuk_ref AND koperasi_ref = :koperasi_ref
                """
            ),
            {
                "keterangan": json.dumps(keterangan, ensure_ascii=False),
                "diperbarui_pada": now,
                "barang_masuk_ref": barang_masuk_ref,
                "koperasi_ref": koperasi_ref,
            },
        )
        await self.session.commit()
        return {
            "barang_masuk_ref": barang_masuk_ref,
            "db_status": "Rejected",
        }
