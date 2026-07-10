from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import table_name
from app.schemas.common import DataSource

_ROW_ID_ALIASES = {"__row_id": "row_id"}


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    return {_ROW_ID_ALIASES.get(key, key): value for key, value in row.items()}


class KoperasiRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _list_rows(
        self,
        table: str,
        *,
        where: str = "TRUE",
        params: dict[str, Any] | None = None,
        limit: int = 50,
        offset: int = 0,
        order_by: str = "1",
    ) -> tuple[list[dict[str, Any]], int]:
        params = dict(params or {})
        count_result = await self.session.execute(
            text(f"SELECT COUNT(*) AS total FROM {table} WHERE {where}"),
            params,
        )
        total = int(count_result.scalar_one())

        params["limit"] = limit
        params["offset"] = offset
        result = await self.session.execute(
            text(
                f"""
                SELECT * FROM {table}
                WHERE {where}
                ORDER BY {order_by}
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
        rows = [_normalize_row(dict(row)) for row in result.mappings().all()]
        return rows, total

    async def list_koperasi(
        self,
        *,
        q: str | None = None,
        only_approved: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        table = table_name("profil_koperasi", shared=True)
        conditions: list[str] = []
        params: dict[str, Any] = {}
        if q:
            conditions.append("nama_koperasi ILIKE :q")
            params["q"] = f"%{q}%"
        if only_approved:
            conditions.append("status_registrasi = :status_registrasi")
            params["status_registrasi"] = "Approved"
        where = " AND ".join(conditions) if conditions else "TRUE"
        return await self._list_rows(
            table,
            where=where,
            params=params,
            limit=limit,
            offset=offset,
            order_by="nama_koperasi",
        )

    async def get_koperasi(self, koperasi_ref: str) -> dict[str, Any] | None:
        table = table_name("profil_koperasi", shared=True)
        result = await self.session.execute(
            text(f"SELECT * FROM {table} WHERE koperasi_ref = :koperasi_ref LIMIT 1"),
            {"koperasi_ref": koperasi_ref},
        )
        row = result.mappings().first()
        return _normalize_row(dict(row)) if row else None

    async def list_by_koperasi(
        self,
        base_table: str,
        koperasi_ref: str,
        *,
        extra_where: str = "",
        extra_params: dict[str, Any] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        table = table_name(base_table, shared=True)
        where = "koperasi_ref = :koperasi_ref"
        params: dict[str, Any] = {"koperasi_ref": koperasi_ref}
        if extra_where:
            where = f"{where} AND {extra_where}"
        if extra_params:
            params.update(extra_params)
        return await self._list_rows(table, where=where, params=params, limit=limit, offset=offset)

    async def _list_team_rows(
        self,
        base_table: str,
        koperasi_ref: str,
        *,
        allow_missing: bool,
    ) -> list[dict[str, Any]]:
        team_table = table_name(base_table, shared=False)
        try:
            rows, _ = await self._list_rows(
                team_table,
                where="koperasi_ref = :koperasi_ref",
                params={"koperasi_ref": koperasi_ref},
                limit=10_000,
                offset=0,
            )
        except SQLAlchemyError:
            if allow_missing:
                return []
            raise
        for row in rows:
            row["source"] = "team"
        return rows

    async def list_barang_masuk(
        self,
        koperasi_ref: str,
        source: DataSource,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        rows: list[dict[str, Any]] = []
        if source in (DataSource.SHARED, DataSource.BOTH):
            shared_rows, _ = await self.list_by_koperasi(
                "barang_masuk_produk",
                koperasi_ref,
                limit=10_000,
                offset=0,
            )
            for row in shared_rows:
                row["source"] = "shared"
            rows.extend(shared_rows)

        if source in (DataSource.TEAM, DataSource.BOTH):
            team_rows = await self._list_team_rows(
                "barang_masuk_produk",
                koperasi_ref,
                allow_missing=source == DataSource.BOTH,
            )
            rows.extend(team_rows)

        total = len(rows)
        return rows[offset : offset + limit], total

    async def list_inventaris(
        self,
        koperasi_ref: str,
        source: DataSource,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        rows: list[dict[str, Any]] = []
        if source in (DataSource.SHARED, DataSource.BOTH):
            shared_rows, _ = await self.list_by_koperasi(
                "inventaris_produk",
                koperasi_ref,
                limit=10_000,
                offset=0,
            )
            for row in shared_rows:
                row["source"] = "shared"
            rows.extend(shared_rows)

        if source in (DataSource.TEAM, DataSource.BOTH):
            team_rows = await self._list_team_rows(
                "inventaris_produk",
                koperasi_ref,
                allow_missing=source == DataSource.BOTH,
            )
            rows.extend(team_rows)

        total = len(rows)
        return rows[offset : offset + limit], total

    async def get_anggota(
        self,
        koperasi_ref: str,
        anggota_ref: str,
        *,
        include: set[str] | None = None,
    ) -> dict[str, Any] | None:
        table = table_name("anggota_koperasi", shared=True)
        result = await self.session.execute(
            text(
                f"""
                SELECT * FROM {table}
                WHERE koperasi_ref = :koperasi_ref AND anggota_ref = :anggota_ref
                LIMIT 1
                """
            ),
            {"koperasi_ref": koperasi_ref, "anggota_ref": anggota_ref},
        )
        row = result.mappings().first()
        if not row:
            return None

        detail = _normalize_row(dict(row))
        include = include or set()

        if "simpanan" in include:
            simpanan_rows, _ = await self.list_by_koperasi(
                "simpanan_anggota",
                koperasi_ref,
                extra_where="anggota_ref = :anggota_ref",
                extra_params={"anggota_ref": anggota_ref},
                limit=10_000,
                offset=0,
            )
            detail["simpanan"] = simpanan_rows

        if "wilayah" in include and detail.get("kode_wilayah"):
            wilayah = await self.get_wilayah_by_kode(detail["kode_wilayah"])
            detail["wilayah"] = wilayah

        return detail

    async def get_transaksi_detail(
        self,
        koperasi_ref: str,
        transaksi_sample_id: str,
    ) -> dict[str, Any] | None:
        transaksi_table = table_name("transaksi_penjualan", shared=True)
        result = await self.session.execute(
            text(
                f"""
                SELECT * FROM {transaksi_table}
                WHERE koperasi_ref = :koperasi_ref
                  AND transaksi_sample_id = :transaksi_sample_id
                LIMIT 1
                """
            ),
            {"koperasi_ref": koperasi_ref, "transaksi_sample_id": transaksi_sample_id},
        )
        row = result.mappings().first()
        if not row:
            return None

        detail = _normalize_row(dict(row))
        barang_rows, _ = await self.list_by_koperasi(
            "barang_keluar_produk",
            koperasi_ref,
            extra_where="transaksi_sample_id = :transaksi_sample_id",
            extra_params={"transaksi_sample_id": transaksi_sample_id},
            limit=10_000,
            offset=0,
        )
        detail["barang_keluar"] = barang_rows
        return detail

    async def list_koperasi_wilayah(
        self,
        koperasi_ref: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        link_table = table_name("referensi_koperasi_wilayah", shared=True)
        wilayah_table = table_name("referensi_wilayah", shared=True)
        count_result = await self.session.execute(
            text(
                f"""
                SELECT COUNT(*) AS total
                FROM {link_table} l
                WHERE l.koperasi_ref = :koperasi_ref
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        total = int(count_result.scalar_one())

        result = await self.session.execute(
            text(
                f"""
                SELECT
                    l.koperasi_ref,
                    l.kode_wilayah,
                    w.provinsi,
                    w.kab_kota,
                    w.kecamatan,
                    w.desa_kelurahan,
                    l.dibuat_pada,
                    l.diperbarui_pada
                FROM {link_table} l
                LEFT JOIN {wilayah_table} w ON w.kode_wilayah = l.kode_wilayah
                WHERE l.koperasi_ref = :koperasi_ref
                ORDER BY l.kode_wilayah
                LIMIT :limit OFFSET :offset
                """
            ),
            {"koperasi_ref": koperasi_ref, "limit": limit, "offset": offset},
        )
        rows = [_normalize_row(dict(row)) for row in result.mappings().all()]
        return rows, total

    async def get_wilayah_by_kode(self, kode_wilayah: str) -> dict[str, Any] | None:
        table = table_name("referensi_wilayah", shared=True)
        result = await self.session.execute(
            text(f"SELECT * FROM {table} WHERE kode_wilayah = :kode_wilayah LIMIT 1"),
            {"kode_wilayah": kode_wilayah},
        )
        row = result.mappings().first()
        return _normalize_row(dict(row)) if row else None

    async def list_referensi(
        self,
        base_table: str,
        *,
        kode_wilayah: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        table = table_name(base_table, shared=True)
        if kode_wilayah:
            return await self._list_rows(
                table,
                where="kode_wilayah = :kode_wilayah",
                params={"kode_wilayah": kode_wilayah},
                limit=limit,
                offset=offset,
                order_by="kode_wilayah",
            )
        return await self._list_rows(table, limit=limit, offset=offset, order_by="1")
