#!/usr/bin/env python3
"""Create team-prefixed tables on the shared hackathon PostgreSQL database."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.db.tables import table_name  # noqa: E402


async def main() -> None:
    settings = get_settings()
    if not settings.table_prefix:
        print("ERROR: TABLE_PREFIX is not set in .env")
        sys.exit(1)

    barang_masuk = table_name("barang_masuk_produk", shared=False)
    inventaris = table_name("inventaris_produk", shared=False)
    prefix = settings.table_prefix

    engine = create_async_engine(settings.database_url, echo=True)
    async with engine.begin() as conn:
        await conn.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {barang_masuk} (
                    barang_masuk_ref TEXT PRIMARY KEY,
                    produk_sample_id TEXT NOT NULL,
                    koperasi_ref TEXT NOT NULL,
                    kode_barcode TEXT,
                    nama_produk TEXT,
                    nama_tampilan TEXT,
                    jumlah_masuk NUMERIC,
                    jumlah_tersedia NUMERIC,
                    harga_beli NUMERIC,
                    harga_jual NUMERIC,
                    total_biaya NUMERIC,
                    keterangan TEXT,
                    status TEXT,
                    tanggal_masuk TIMESTAMP WITHOUT TIME ZONE,
                    dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                    diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
                )
                """
            )
        )
        await conn.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {inventaris} (
                    inventaris_ref TEXT PRIMARY KEY,
                    produk_sample_id TEXT NOT NULL,
                    koperasi_ref TEXT NOT NULL,
                    nama_produk TEXT,
                    stok NUMERIC,
                    kode_barcode TEXT,
                    dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                    diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
                )
                """
            )
        )
        await conn.execute(
            text(
                f"""
                CREATE INDEX IF NOT EXISTS idx_{prefix}_barang_masuk_koperasi
                ON {barang_masuk} (koperasi_ref)
                """
            )
        )
        await conn.execute(
            text(
                f"""
                CREATE INDEX IF NOT EXISTS idx_{prefix}_inventaris_koperasi_produk
                ON {inventaris} (koperasi_ref, produk_sample_id)
                """
            )
        )

    await engine.dispose()
    print(f"OK: ensured tables {barang_masuk}, {inventaris}")


if __name__ == "__main__":
    asyncio.run(main())
