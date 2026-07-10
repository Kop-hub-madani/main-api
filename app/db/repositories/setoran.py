from dataclasses import dataclass
from datetime import datetime, timezone
import json
import secrets
import string
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import table_name


def _generate_ref(prefix: str, length: int = 12) -> str:
    alphabet = string.ascii_uppercase + string.digits
    suffix = "".join(secrets.choice(alphabet) for _ in range(length))
    return f"{prefix}-{suffix}"


@dataclass
class AnggotaRecord:
    anggota_ref: str
    koperasi_ref: str
    nama: str | None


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


class SetoranRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._anggota = table_name("anggota_koperasi", shared=True)
        self._produk = table_name("produk_koperasi", shared=True)
        self._komoditas = table_name("referensi_komoditas_desa", shared=True)
        self._barang_masuk = table_name("barang_masuk_produk", shared=False)
        self._inventaris = table_name("inventaris_produk", shared=False)

    async def get_anggota(self, anggota_ref: str, koperasi_ref: str) -> AnggotaRecord | None:
        result = await self.session.execute(
            text(
                f"""
                SELECT anggota_ref, koperasi_ref, nama
                FROM {self._anggota}
                WHERE anggota_ref = :anggota_ref AND koperasi_ref = :koperasi_ref
                LIMIT 1
                """
            ),
            {"anggota_ref": anggota_ref, "koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        if not row:
            return None
        return AnggotaRecord(**row)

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

    async def submit_setoran(
        self,
        *,
        koperasi_ref: str,
        anggota_ref: str,
        produk_sample_id: str,
        nama_produk: str,
        jumlah_masuk: float,
        status: str,
        keterangan: dict[str, Any],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        barang_masuk_ref = _generate_ref("BM")
        inventaris_ref = _generate_ref("INV")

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
                "jumlah_tersedia": jumlah_masuk,
                "keterangan": json.dumps(keterangan, ensure_ascii=False),
                "status": status,
                "tanggal_masuk": now,
                "dibuat_pada": now,
                "diperbarui_pada": now,
            },
        )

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
            inventaris_stok = new_stok
        else:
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
            inventaris_stok = jumlah_masuk

        await self.session.commit()
        return {
            "barang_masuk_ref": barang_masuk_ref,
            "inventaris_stok": inventaris_stok,
            "anggota_ref": anggota_ref,
        }
