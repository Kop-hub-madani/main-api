from datetime import date, timedelta
from typing import Any

from sqlalchemy import bindparam, text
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

    async def get_penjualan_harian(
        self,
        koperasi_ref: str,
        tanggal: date,
        *,
        riwayat_days: int = 7,
    ) -> dict[str, Any]:
        """Ringkasan penjualan harian dari transaksi_penjualan.

        Kalau tidak ada transaksi pada tanggal yang diminta, jatuh ke tanggal
        terakhir yang punya transaksi (is_fallback=True).
        """
        transaksi_table = table_name("transaksi_penjualan", shared=True)
        barang_table = table_name("barang_keluar_produk", shared=True)

        # Tanggal terakhir yang punya transaksi <= tanggal diminta;
        # kalau belum ada sama sekali, pakai transaksi paling baru.
        result = await self.session.execute(
            text(
                f"""
                SELECT COALESCE(
                    MAX(DATE(tanggal_dibuat)) FILTER (WHERE DATE(tanggal_dibuat) <= :tanggal),
                    MAX(DATE(tanggal_dibuat))
                )
                FROM {transaksi_table}
                WHERE koperasi_ref = :koperasi_ref AND tanggal_dibuat IS NOT NULL
                """
            ),
            {"koperasi_ref": koperasi_ref, "tanggal": tanggal},
        )
        tanggal_data = result.scalar()

        summary: dict[str, Any] = {
            "koperasi_ref": koperasi_ref,
            "tanggal_diminta": tanggal,
            "tanggal_data": tanggal_data,
            "is_fallback": tanggal_data is not None and tanggal_data != tanggal,
            "ringkasan": {
                "jumlah_transaksi": 0,
                "total_penjualan": 0,
                "total_item_terjual": 0,
            },
            "produk_terjual": [],
            "transaksi": [],
            "riwayat_harian": [],
        }
        if tanggal_data is None:
            return summary

        result = await self.session.execute(
            text(
                f"""
                SELECT * FROM {transaksi_table}
                WHERE koperasi_ref = :koperasi_ref
                  AND DATE(tanggal_dibuat) = :tanggal_data
                ORDER BY tanggal_dibuat
                """
            ),
            {"koperasi_ref": koperasi_ref, "tanggal_data": tanggal_data},
        )
        transaksi_rows = [_normalize_row(dict(row)) for row in result.mappings().all()]
        summary["transaksi"] = transaksi_rows
        summary["ringkasan"]["jumlah_transaksi"] = len(transaksi_rows)
        summary["ringkasan"]["total_penjualan"] = float(
            sum(row.get("total_pembayaran") or 0 for row in transaksi_rows)
        )

        result = await self.session.execute(
            text(
                f"""
                SELECT
                    MAX(b.produk_sample_id) AS produk_sample_id,
                    MAX(b.nama_produk) AS nama_produk,
                    SUM(COALESCE(b.jumlah_keluar, 0)) AS jumlah_terjual,
                    SUM(COALESCE(b.total_nilai, 0)) AS total_nilai
                FROM {barang_table} b
                JOIN {transaksi_table} t
                  ON t.transaksi_sample_id = b.transaksi_sample_id
                 AND t.koperasi_ref = b.koperasi_ref
                WHERE b.koperasi_ref = :koperasi_ref
                  AND DATE(t.tanggal_dibuat) = :tanggal_data
                GROUP BY COALESCE(b.produk_sample_id, b.nama_produk)
                ORDER BY jumlah_terjual DESC
                """
            ),
            {"koperasi_ref": koperasi_ref, "tanggal_data": tanggal_data},
        )
        produk_rows = [dict(row) for row in result.mappings().all()]
        summary["produk_terjual"] = produk_rows
        summary["ringkasan"]["total_item_terjual"] = float(
            sum(row.get("jumlah_terjual") or 0 for row in produk_rows)
        )

        riwayat_start = tanggal - timedelta(days=riwayat_days - 1)
        result = await self.session.execute(
            text(
                f"""
                SELECT
                    DATE(tanggal_dibuat) AS tanggal,
                    COUNT(*) AS jumlah_transaksi,
                    COALESCE(SUM(total_pembayaran), 0) AS total_penjualan
                FROM {transaksi_table}
                WHERE koperasi_ref = :koperasi_ref
                  AND DATE(tanggal_dibuat) BETWEEN :riwayat_start AND :tanggal
                GROUP BY DATE(tanggal_dibuat)
                ORDER BY tanggal DESC
                """
            ),
            {"koperasi_ref": koperasi_ref, "riwayat_start": riwayat_start, "tanggal": tanggal},
        )
        summary["riwayat_harian"] = [dict(row) for row in result.mappings().all()]
        return summary

    async def _count_by_koperasi(self, base_table: str, koperasi_ref: str) -> int:
        table = table_name(base_table, shared=True)
        result = await self.session.execute(
            text(f"SELECT COUNT(*) FROM {table} WHERE koperasi_ref = :koperasi_ref"),
            {"koperasi_ref": koperasi_ref},
        )
        return int(result.scalar_one())

    async def get_koperasi_context(self, koperasi_ref: str) -> dict[str, Any] | None:
        """Kumpulkan data koperasi sebagai konteks untuk asisten AI (tanya kopdes)."""
        profil = await self.get_koperasi(koperasi_ref)
        if not profil:
            return None

        wilayah_rows, _ = await self.list_koperasi_wilayah(koperasi_ref, limit=20, offset=0)
        produk_rows, _ = await self.list_by_koperasi("produk_koperasi", koperasi_ref, limit=50, offset=0)

        transaksi_table = table_name("transaksi_penjualan", shared=True)
        result = await self.session.execute(
            text(
                f"""
                SELECT
                    COUNT(*) AS total_transaksi,
                    COALESCE(SUM(total_pembayaran), 0) AS total_nilai,
                    MIN(DATE(tanggal_dibuat)) AS transaksi_pertama,
                    MAX(DATE(tanggal_dibuat)) AS transaksi_terakhir
                FROM {transaksi_table}
                WHERE koperasi_ref = :koperasi_ref
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        penjualan = dict(result.mappings().one())

        barang_table = table_name("barang_keluar_produk", shared=True)
        result = await self.session.execute(
            text(
                f"""
                SELECT
                    MAX(nama_produk) AS nama_produk,
                    SUM(COALESCE(jumlah_keluar, 0)) AS jumlah_terjual,
                    SUM(COALESCE(total_nilai, 0)) AS total_nilai
                FROM {barang_table}
                WHERE koperasi_ref = :koperasi_ref
                GROUP BY COALESCE(produk_sample_id, nama_produk)
                ORDER BY jumlah_terjual DESC
                LIMIT 10
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        produk_terlaris = [dict(row) for row in result.mappings().all()]

        return {
            "profil": profil,
            "wilayah": wilayah_rows,
            "jumlah_anggota": await self._count_by_koperasi("anggota_koperasi", koperasi_ref),
            "jumlah_karyawan": await self._count_by_koperasi("karyawan_koperasi", koperasi_ref),
            "jumlah_gerai": await self._count_by_koperasi("gerai_koperasi", koperasi_ref),
            "produk": [
                {
                    "produk_sample_id": row.get("produk_sample_id"),
                    "nama_produk": row.get("nama_produk"),
                    "unit": row.get("unit"),
                }
                for row in produk_rows
            ],
            "penjualan": penjualan,
            "produk_terlaris": produk_terlaris,
        }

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

    async def list_produk_unik(
        self,
        *,
        q: str | None = None,
        koperasi_ref: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """Nama produk unik dari produk_koperasi — untuk dropdown."""
        table = table_name("produk_koperasi", shared=True)
        conditions = ["nama_produk IS NOT NULL", "TRIM(nama_produk) <> ''"]
        params: dict[str, Any] = {}
        if q:
            conditions.append("nama_produk ILIKE :q")
            params["q"] = f"%{q}%"
        if koperasi_ref:
            conditions.append("koperasi_ref = :koperasi_ref")
            params["koperasi_ref"] = koperasi_ref
        where = " AND ".join(conditions)

        count_result = await self.session.execute(
            text(f"SELECT COUNT(DISTINCT nama_produk) FROM {table} WHERE {where}"),
            params,
        )
        total = int(count_result.scalar_one())

        result = await self.session.execute(
            text(
                f"""
                SELECT
                    nama_produk,
                    MODE() WITHIN GROUP (ORDER BY unit) AS unit,
                    COUNT(DISTINCT koperasi_ref) AS jumlah_koperasi
                FROM {table}
                WHERE {where}
                GROUP BY nama_produk
                ORDER BY nama_produk
                LIMIT :limit OFFSET :offset
                """
            ),
            {**params, "limit": limit, "offset": offset},
        )
        return [dict(row) for row in result.mappings().all()], total

    async def get_supply_demand_by_produk(
        self,
        produk: str,
        *,
        urutan: str = "supply",
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """Ranking koperasi berdasarkan supply/demand suatu produk (match nama ILIKE)."""
        inventaris = table_name("inventaris_produk", shared=True)
        masuk = table_name("barang_masuk_produk", shared=True)
        keluar = table_name("barang_keluar_produk", shared=True)
        profil = table_name("profil_koperasi", shared=True)

        union = f"""
            SELECT koperasi_ref, nama_produk,
                   COALESCE(stok, 0) AS stok, 0 AS masuk, 0 AS keluar
            FROM {inventaris} WHERE nama_produk ILIKE :produk
            UNION ALL
            SELECT koperasi_ref, nama_produk,
                   0, COALESCE(jumlah_masuk, 0), 0
            FROM {masuk} WHERE nama_produk ILIKE :produk
            UNION ALL
            SELECT koperasi_ref, nama_produk,
                   0, 0, COALESCE(jumlah_keluar, 0)
            FROM {keluar} WHERE nama_produk ILIKE :produk
        """
        params: dict[str, Any] = {"produk": f"%{produk}%"}

        count_result = await self.session.execute(
            text(f"SELECT COUNT(DISTINCT koperasi_ref) FROM ({union}) t"),
            params,
        )
        total = int(count_result.scalar_one())

        order_by = "total_keluar DESC" if urutan == "demand" else "supply DESC"
        result = await self.session.execute(
            text(
                f"""
                SELECT
                    t.koperasi_ref,
                    p.nama_koperasi,
                    p.alamat_lengkap,
                    ARRAY_AGG(DISTINCT t.nama_produk) AS produk_cocok,
                    SUM(t.stok) AS stok,
                    SUM(t.masuk) AS total_masuk,
                    SUM(t.keluar) AS total_keluar,
                    SUM(t.stok) + SUM(t.masuk) - SUM(t.keluar) AS supply
                FROM ({union}) t
                LEFT JOIN {profil} p ON p.koperasi_ref = t.koperasi_ref
                GROUP BY t.koperasi_ref, p.nama_koperasi, p.alamat_lengkap
                ORDER BY {order_by}
                LIMIT :limit OFFSET :offset
                """
            ),
            {**params, "limit": limit, "offset": offset},
        )
        rows = []
        for row in result.mappings().all():
            item = dict(row)
            supply = float(item.get("supply") or 0)
            item["status"] = "surplus" if supply > 0 else "defisit" if supply < 0 else "seimbang"
            rows.append(item)
        return rows, total

    async def list_gerai_by_koperasi_refs(
        self, koperasi_refs: list[str]
    ) -> dict[str, list[dict[str, Any]]]:
        """Gerai untuk banyak koperasi sekaligus, dikelompokkan per koperasi_ref."""
        if not koperasi_refs:
            return {}
        table = table_name("gerai_koperasi", shared=True)
        stmt = text(
            f"SELECT * FROM {table} WHERE koperasi_ref IN :koperasi_refs ORDER BY koperasi_ref"
        ).bindparams(bindparam("koperasi_refs", expanding=True))
        result = await self.session.execute(stmt, {"koperasi_refs": koperasi_refs})
        grouped: dict[str, list[dict[str, Any]]] = {}
        for row in result.mappings().all():
            normalized = _normalize_row(dict(row))
            grouped.setdefault(normalized["koperasi_ref"], []).append(normalized)
        return grouped

    async def _table_exists(self, table: str) -> bool:
        result = await self.session.execute(
            text("SELECT to_regclass(:table_name) IS NOT NULL"),
            {"table_name": table},
        )
        return bool(result.scalar())

    async def list_komoditas_by_wilayah(self, kode_wilayah_list: list[str]) -> list[dict[str, Any]]:
        table = table_name("referensi_komoditas_desa", shared=True)
        if not kode_wilayah_list or not await self._table_exists(table):
            return []
        stmt = text(
            f"""
            SELECT * FROM {table}
            WHERE kode_wilayah IN :kode_wilayah_list
            ORDER BY nilai_potensi_desa DESC NULLS LAST
            """
        ).bindparams(bindparam("kode_wilayah_list", expanding=True))
        result = await self.session.execute(stmt, {"kode_wilayah_list": kode_wilayah_list})
        return [_normalize_row(dict(row)) for row in result.mappings().all()]

    async def _aggregate_produk_flow(self, koperasi_ref: str) -> list[dict[str, Any]]:
        """Combine stok (inventaris), inflow (barang masuk) and outflow (barang keluar) per product."""
        select_exprs = {
            "stok": ("COALESCE(stok, 0)", "0", "0"),
            "masuk": ("0", "COALESCE(jumlah_masuk, 0)", "0"),
            "keluar": ("0", "0", "COALESCE(jumlah_keluar, 0)"),
        }
        candidates: list[tuple[str, str]] = [
            (table_name("inventaris_produk", shared=True), "stok"),
            (table_name("barang_masuk_produk", shared=True), "masuk"),
            (table_name("barang_keluar_produk", shared=True), "keluar"),
        ]
        # Team-prefixed tables also feed the numbers when TABLE_PREFIX is configured.
        try:
            candidates.append((table_name("inventaris_produk", shared=False), "stok"))
            candidates.append((table_name("barang_masuk_produk", shared=False), "masuk"))
        except ValueError:
            pass

        parts: list[str] = []
        for table, kind in candidates:
            if not await self._table_exists(table):
                continue
            stok_expr, masuk_expr, keluar_expr = select_exprs[kind]
            parts.append(
                f"""
                SELECT COALESCE(produk_sample_id, nama_produk) AS pid,
                       produk_sample_id,
                       nama_produk,
                       {stok_expr} AS stok,
                       {masuk_expr} AS masuk,
                       {keluar_expr} AS keluar
                FROM {table}
                WHERE koperasi_ref = :koperasi_ref
                """
            )
        if not parts:
            return []

        union = " UNION ALL ".join(parts)
        result = await self.session.execute(
            text(
                f"""
                SELECT
                    pid,
                    MAX(produk_sample_id) AS produk_sample_id,
                    MAX(nama_produk) AS nama_produk,
                    SUM(stok) AS stok,
                    SUM(masuk) AS total_masuk,
                    SUM(keluar) AS total_keluar
                FROM ({union}) t
                WHERE pid IS NOT NULL
                GROUP BY pid
                """
            ),
            {"koperasi_ref": koperasi_ref},
        )
        return [dict(row) for row in result.mappings().all()]

    async def get_supply_demand(
        self,
        koperasi_ref: str,
        *,
        top_n: int = 5,
    ) -> dict[str, Any] | None:
        koperasi = await self.get_koperasi(koperasi_ref)
        if not koperasi:
            return None

        wilayah_rows: list[dict[str, Any]] = []
        link_table = table_name("referensi_koperasi_wilayah", shared=True)
        wilayah_table = table_name("referensi_wilayah", shared=True)
        if await self._table_exists(link_table) and await self._table_exists(wilayah_table):
            try:
                wilayah_rows, _ = await self.list_koperasi_wilayah(koperasi_ref, limit=100, offset=0)
            except SQLAlchemyError:
                await self.session.rollback()
                wilayah_rows = []

        kode_wilayah_list = [row["kode_wilayah"] for row in wilayah_rows if row.get("kode_wilayah")]
        komoditas_rows = await self.list_komoditas_by_wilayah(kode_wilayah_list)

        produk_map: dict[str, dict[str, Any]] = {}
        produk_table = table_name("produk_koperasi", shared=True)
        if await self._table_exists(produk_table):
            produk_rows, _ = await self.list_by_koperasi(
                "produk_koperasi",
                koperasi_ref,
                limit=10_000,
                offset=0,
            )
            produk_map = {
                row["produk_sample_id"]: row
                for row in produk_rows
                if row.get("produk_sample_id")
            }

        def _norm(value: Any) -> str:
            return str(value or "").strip().lower()

        komoditas_by_name = [
            (_norm(row.get("nama_komoditas")), row)
            for row in komoditas_rows
            if _norm(row.get("nama_komoditas"))
        ]

        produk_list: list[dict[str, Any]] = []
        for agg in await self._aggregate_produk_flow(koperasi_ref):
            produk_ref = produk_map.get(agg.get("produk_sample_id") or "", {})
            nama_produk = agg.get("nama_produk") or produk_ref.get("nama_produk")
            stok = float(agg.get("stok") or 0)
            total_masuk = float(agg.get("total_masuk") or 0)
            total_keluar = float(agg.get("total_keluar") or 0)
            surplus = stok + total_masuk - total_keluar

            nama_norm = _norm(nama_produk)
            komoditas_match = next(
                (
                    row
                    for nama_komoditas, row in komoditas_by_name
                    if nama_norm and (nama_komoditas in nama_norm or nama_norm in nama_komoditas)
                ),
                None,
            )

            if surplus > 0:
                status = "surplus"
            elif surplus < 0:
                status = "defisit"
            else:
                status = "seimbang"

            produk_list.append(
                {
                    "produk_sample_id": agg.get("produk_sample_id"),
                    "nama_produk": nama_produk,
                    "unit": produk_ref.get("unit"),
                    "stok": stok,
                    "total_masuk": total_masuk,
                    "total_keluar": total_keluar,
                    "surplus": surplus,
                    "status": status,
                    "is_komoditas_desa": komoditas_match is not None,
                    "nilai_potensi_desa": (
                        float(komoditas_match["nilai_potensi_desa"])
                        if komoditas_match and komoditas_match.get("nilai_potensi_desa") is not None
                        else None
                    ),
                }
            )

        top_surplus = sorted(
            (p for p in produk_list if p["surplus"] > 0),
            key=lambda p: p["surplus"],
            reverse=True,
        )[:top_n]
        top_demand = sorted(
            (p for p in produk_list if p["total_keluar"] > 0),
            key=lambda p: p["total_keluar"],
            reverse=True,
        )[:top_n]

        return {
            "koperasi": koperasi,
            "wilayah": wilayah_rows,
            "total_produk": len(produk_list),
            "top_surplus": top_surplus,
            "top_demand": top_demand,
            "komoditas_desa": komoditas_rows,
        }
