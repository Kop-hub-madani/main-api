#!/usr/bin/env python3
"""Bootstrap a local Postgres with minimal shared + team tables and test operator data."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.security import hash_password  # noqa: E402

PREFIX = os.environ.get("TABLE_PREFIX", "kop_hub_madani")
KOPERASI_REF = "KOP-TEST00000001"
KODE_WILAYAH = "32.01.01.1001"
TEST_NIK = "3201010101010001"
TEST_PASSWORD = "rahasia123"
TEST_NAMA = "Admin Operator Test"


def database_url() -> str:
    host = os.environ.get("DB_HOST", "localhost")
    port = os.environ.get("DB_PORT", "5433")
    database = os.environ.get("DB_DATABASE", "kop_hub_dev")
    username = os.environ.get("DB_USERNAME", "kop_hub")
    password = os.environ.get("DB_PASSWORD", "kop_hub_dev")
    return f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{database}"


async def main() -> None:
    engine = create_async_engine(database_url(), echo=False)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    pengguna_ref = "USR-TESTADMIN01"
    anggota_ref = "AGT-TESTADMIN01"
    barang_ref = "BM-TESTPENDING1"
    inventaris_ref = "INV-TEST000001"
    password_hash = hash_password(TEST_PASSWORD)

    async with engine.begin() as conn:
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS profil_koperasi (
                    koperasi_ref TEXT PRIMARY KEY,
                    nama_koperasi TEXT,
                    status_registrasi TEXT
                )
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS referensi_wilayah (
                    kode_wilayah TEXT PRIMARY KEY,
                    nama_wilayah TEXT
                )
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS referensi_koperasi_wilayah (
                    koperasi_ref TEXT NOT NULL,
                    kode_wilayah TEXT NOT NULL,
                    PRIMARY KEY (koperasi_ref, kode_wilayah)
                )
                """
            )
        )
        # Columns used by the supply-demand endpoint (older local DBs miss them).
        for ddl in (
            "ALTER TABLE referensi_wilayah ADD COLUMN IF NOT EXISTS provinsi TEXT",
            "ALTER TABLE referensi_wilayah ADD COLUMN IF NOT EXISTS kab_kota TEXT",
            "ALTER TABLE referensi_wilayah ADD COLUMN IF NOT EXISTS kecamatan TEXT",
            "ALTER TABLE referensi_wilayah ADD COLUMN IF NOT EXISTS desa_kelurahan TEXT",
            "ALTER TABLE referensi_koperasi_wilayah ADD COLUMN IF NOT EXISTS dibuat_pada TIMESTAMP WITHOUT TIME ZONE",
            "ALTER TABLE referensi_koperasi_wilayah ADD COLUMN IF NOT EXISTS diperbarui_pada TIMESTAMP WITHOUT TIME ZONE",
        ):
            await conn.execute(text(ddl))
        for ddl in (
            """
            CREATE TABLE IF NOT EXISTS produk_koperasi (
                produk_sample_id TEXT PRIMARY KEY,
                koperasi_ref TEXT NOT NULL,
                kode_barcode TEXT,
                nama_produk TEXT,
                unit TEXT,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS inventaris_produk (
                inventaris_ref TEXT PRIMARY KEY,
                produk_sample_id TEXT,
                koperasi_ref TEXT NOT NULL,
                nama_produk TEXT,
                stok NUMERIC,
                kode_barcode TEXT,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS barang_masuk_produk (
                barang_masuk_ref TEXT PRIMARY KEY,
                produk_sample_id TEXT,
                koperasi_ref TEXT NOT NULL,
                nama_produk TEXT,
                jumlah_masuk NUMERIC,
                jumlah_tersedia NUMERIC,
                status TEXT,
                tanggal_masuk TIMESTAMP WITHOUT TIME ZONE,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS barang_keluar_produk (
                __row_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                transaksi_sample_id TEXT,
                produk_sample_id TEXT,
                koperasi_ref TEXT NOT NULL,
                nama_produk TEXT,
                jumlah_keluar NUMERIC,
                harga NUMERIC,
                total_nilai NUMERIC,
                tanggal_keluar TIMESTAMP WITHOUT TIME ZONE,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS referensi_komoditas_desa (
                komoditas_ref TEXT PRIMARY KEY,
                kode_wilayah TEXT,
                nama_komoditas TEXT,
                luas_area TEXT,
                volume TEXT,
                jumlah_sdm_terlibat INTEGER,
                nilai_potensi_desa NUMERIC,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
            )
            """,
        ):
            await conn.execute(text(ddl))
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS pengurus_koperasi (
                    pengurus_ref TEXT PRIMARY KEY,
                    koperasi_ref TEXT NOT NULL,
                    nik TEXT,
                    nama TEXT
                )
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS karyawan_koperasi (
                    karyawan_ref TEXT PRIMARY KEY,
                    koperasi_ref TEXT NOT NULL,
                    nik TEXT,
                    nama TEXT
                )
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS anggota_koperasi (
                    anggota_ref TEXT PRIMARY KEY,
                    koperasi_ref TEXT NOT NULL,
                    nama TEXT,
                    nik TEXT,
                    kode_wilayah TEXT,
                    jenis_kelamin TEXT,
                    status_keanggotaan TEXT,
                    status_akun TEXT,
                    pekerjaan TEXT
                )
                """
            )
        )

        barang = f"{PREFIX}_barang_masuk_produk"
        inventaris = f"{PREFIX}_inventaris_produk"
        pengguna = f"{PREFIX}_pengguna_app"
        anggota_team = f"{PREFIX}_anggota_koperasi"

        for ddl in (
            f"""
            CREATE TABLE IF NOT EXISTS {barang} (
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
            """,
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
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {pengguna} (
                pengguna_ref TEXT PRIMARY KEY,
                anggota_ref TEXT NOT NULL,
                koperasi_ref TEXT NOT NULL,
                nik TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS {anggota_team} (
                anggota_ref TEXT PRIMARY KEY,
                koperasi_ref TEXT NOT NULL,
                nama TEXT,
                nik TEXT,
                kode_wilayah TEXT,
                jenis_kelamin TEXT,
                status_keanggotaan TEXT,
                tanggal_terdaftar TIMESTAMP WITHOUT TIME ZONE,
                dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
                diperbarui_pada TIMESTAMP WITHOUT TIME ZONE,
                file_ktp TEXT,
                status_akun TEXT,
                pekerjaan TEXT
            )
            """,
        ):
            await conn.execute(text(ddl))

        await conn.execute(
            text(
                """
                INSERT INTO profil_koperasi (koperasi_ref, nama_koperasi, status_registrasi)
                VALUES (:koperasi_ref, :nama, 'Approved')
                ON CONFLICT (koperasi_ref) DO UPDATE
                SET nama_koperasi = EXCLUDED.nama_koperasi,
                    status_registrasi = EXCLUDED.status_registrasi
                """
            ),
            {
                "koperasi_ref": KOPERASI_REF,
                "nama": "Koperasi Test Lokal",
            },
        )
        await conn.execute(
            text(
                """
                INSERT INTO referensi_wilayah (
                    kode_wilayah, nama_wilayah, provinsi, kab_kota, kecamatan, desa_kelurahan
                )
                VALUES (:kode, 'Desa Test', 'Jawa Barat', 'Kab. Bogor', 'Cibinong', 'Desa Test')
                ON CONFLICT (kode_wilayah) DO UPDATE
                SET provinsi = EXCLUDED.provinsi,
                    kab_kota = EXCLUDED.kab_kota,
                    kecamatan = EXCLUDED.kecamatan,
                    desa_kelurahan = EXCLUDED.desa_kelurahan
                """
            ),
            {"kode": KODE_WILAYAH},
        )
        await conn.execute(
            text(
                """
                INSERT INTO referensi_koperasi_wilayah (koperasi_ref, kode_wilayah)
                VALUES (:koperasi_ref, :kode)
                ON CONFLICT DO NOTHING
                """
            ),
            {"koperasi_ref": KOPERASI_REF, "kode": KODE_WILAYAH},
        )
        await conn.execute(
            text(
                """
                INSERT INTO pengurus_koperasi (pengurus_ref, koperasi_ref, nik, nama)
                VALUES ('PGR-TEST0001', :koperasi_ref, :nik, :nama)
                ON CONFLICT (pengurus_ref) DO UPDATE
                SET nik = EXCLUDED.nik, nama = EXCLUDED.nama
                """
            ),
            {"koperasi_ref": KOPERASI_REF, "nik": TEST_NIK, "nama": TEST_NAMA},
        )
        await conn.execute(
            text(
                f"""
                INSERT INTO {anggota_team} (
                    anggota_ref, koperasi_ref, nama, nik, kode_wilayah,
                    jenis_kelamin, status_keanggotaan, status_akun, pekerjaan,
                    dibuat_pada, diperbarui_pada
                ) VALUES (
                    :anggota_ref, :koperasi_ref, :nama, :nik, :kode_wilayah,
                    'LAKI-LAKI', 'Approved', 'Punya Akun', 'Pengurus',
                    :now, :now
                )
                ON CONFLICT (anggota_ref) DO UPDATE
                SET nama = EXCLUDED.nama, nik = EXCLUDED.nik
                """
            ),
            {
                "anggota_ref": anggota_ref,
                "koperasi_ref": KOPERASI_REF,
                "nama": TEST_NAMA,
                "nik": TEST_NIK,
                "kode_wilayah": KODE_WILAYAH,
                "now": now,
            },
        )
        await conn.execute(
            text(
                f"""
                INSERT INTO {pengguna} (
                    pengguna_ref, anggota_ref, koperasi_ref, nik,
                    password_hash, dibuat_pada, diperbarui_pada
                ) VALUES (
                    :pengguna_ref, :anggota_ref, :koperasi_ref, :nik,
                    :password_hash, :now, :now
                )
                ON CONFLICT (pengguna_ref) DO UPDATE
                SET password_hash = EXCLUDED.password_hash, nik = EXCLUDED.nik
                """
            ),
            {
                "pengguna_ref": pengguna_ref,
                "anggota_ref": anggota_ref,
                "koperasi_ref": KOPERASI_REF,
                "nik": TEST_NIK,
                "password_hash": password_hash,
                "now": now,
            },
        )

        keterangan = json.dumps(
            {
                "anggota_ref": anggota_ref,
                "anggota_nama": "Budi Test",
                "koperasi_ref": KOPERASI_REF,
                "koperasi_nama": "Koperasi Test Lokal",
                "ai_verification_status": "pending_review",
                "transcript": "setor 120 butir telur",
                "komoditas": "telur",
                "jumlah_klaim": 120,
                "satuan": "butir",
                "visual_count": 118,
                "gemini_notes": "Data uji lokal",
            },
            ensure_ascii=False,
        )
        await conn.execute(
            text(
                f"""
                INSERT INTO {barang} (
                    barang_masuk_ref, produk_sample_id, koperasi_ref,
                    nama_produk, jumlah_masuk, jumlah_tersedia, keterangan,
                    status, tanggal_masuk, dibuat_pada, diperbarui_pada
                ) VALUES (
                    :ref, 'PROD-TELUR-001', :koperasi_ref,
                    'Telur Ayam', 120, 0, :keterangan,
                    'Pending Review', :now, :now, :now
                )
                ON CONFLICT (barang_masuk_ref) DO UPDATE
                SET status = EXCLUDED.status, keterangan = EXCLUDED.keterangan
                """
            ),
            {
                "ref": barang_ref,
                "koperasi_ref": KOPERASI_REF,
                "keterangan": keterangan,
                "now": now,
            },
        )
        await conn.execute(
            text(
                f"""
                INSERT INTO {inventaris} (
                    inventaris_ref, produk_sample_id, koperasi_ref,
                    nama_produk, stok, dibuat_pada, diperbarui_pada
                ) VALUES (
                    :ref, 'PROD-TELUR-001', :koperasi_ref,
                    'Telur Ayam', 45, :now, :now
                )
                ON CONFLICT (inventaris_ref) DO UPDATE
                SET stok = EXCLUDED.stok
                """
            ),
            {
                "ref": inventaris_ref,
                "koperasi_ref": KOPERASI_REF,
                "now": now,
            },
        )

        # Sample supply & demand data for /public/koperasi/{ref}/supply-demand.
        produk_samples = [
            # (produk_sample_id, nama, unit, stok, masuk, keluar)
            ("PROD-TELUR-001", "Telur Ayam", "butir", 200, 300, 180),
            ("PROD-BERAS-001", "Beras Premium", "kg", 30, 50, 160),
            ("PROD-KOPI-001", "Kopi Robusta", "kg", 150, 120, 40),
            ("PROD-CABAI-001", "Cabai Merah", "kg", 10, 20, 90),
            ("PROD-GULA-001", "Gula Pasir", "kg", 80, 40, 70),
            ("PROD-MINYAK-001", "Minyak Goreng", "liter", 60, 30, 20),
        ]
        for produk_id, nama, unit, stok, masuk, keluar in produk_samples:
            await conn.execute(
                text(
                    """
                    INSERT INTO produk_koperasi (
                        produk_sample_id, koperasi_ref, nama_produk, unit,
                        dibuat_pada, diperbarui_pada
                    ) VALUES (:produk_id, :koperasi_ref, :nama, :unit, :now, :now)
                    ON CONFLICT (produk_sample_id) DO UPDATE
                    SET nama_produk = EXCLUDED.nama_produk, unit = EXCLUDED.unit
                    """
                ),
                {
                    "produk_id": produk_id,
                    "koperasi_ref": KOPERASI_REF,
                    "nama": nama,
                    "unit": unit,
                    "now": now,
                },
            )
            await conn.execute(
                text(
                    """
                    INSERT INTO inventaris_produk (
                        inventaris_ref, produk_sample_id, koperasi_ref,
                        nama_produk, stok, dibuat_pada, diperbarui_pada
                    ) VALUES (:ref, :produk_id, :koperasi_ref, :nama, :stok, :now, :now)
                    ON CONFLICT (inventaris_ref) DO UPDATE
                    SET stok = EXCLUDED.stok
                    """
                ),
                {
                    "ref": f"INV-{produk_id}",
                    "produk_id": produk_id,
                    "koperasi_ref": KOPERASI_REF,
                    "nama": nama,
                    "stok": stok,
                    "now": now,
                },
            )
            await conn.execute(
                text(
                    """
                    INSERT INTO barang_masuk_produk (
                        barang_masuk_ref, produk_sample_id, koperasi_ref,
                        nama_produk, jumlah_masuk, status, tanggal_masuk,
                        dibuat_pada, diperbarui_pada
                    ) VALUES (:ref, :produk_id, :koperasi_ref, :nama, :masuk, 'Approved', :now, :now, :now)
                    ON CONFLICT (barang_masuk_ref) DO UPDATE
                    SET jumlah_masuk = EXCLUDED.jumlah_masuk
                    """
                ),
                {
                    "ref": f"BM-{produk_id}",
                    "produk_id": produk_id,
                    "koperasi_ref": KOPERASI_REF,
                    "nama": nama,
                    "masuk": masuk,
                    "now": now,
                },
            )
            await conn.execute(
                text(
                    """
                    DELETE FROM barang_keluar_produk
                    WHERE koperasi_ref = :koperasi_ref AND produk_sample_id = :produk_id
                    """
                ),
                {"koperasi_ref": KOPERASI_REF, "produk_id": produk_id},
            )
            await conn.execute(
                text(
                    """
                    INSERT INTO barang_keluar_produk (
                        transaksi_sample_id, produk_sample_id, koperasi_ref,
                        nama_produk, jumlah_keluar, tanggal_keluar,
                        dibuat_pada, diperbarui_pada
                    ) VALUES (:trx, :produk_id, :koperasi_ref, :nama, :keluar, :now, :now, :now)
                    """
                ),
                {
                    "trx": f"TRX-{produk_id}",
                    "produk_id": produk_id,
                    "koperasi_ref": KOPERASI_REF,
                    "nama": nama,
                    "keluar": keluar,
                    "now": now,
                },
            )

        komoditas_samples = [
            ("KOM-TELUR-001", "Telur", 500_000_000),
            ("KOM-KOPI-001", "Kopi", 750_000_000),
            ("KOM-PADI-001", "Padi", 300_000_000),
            ("KOM-CABAI-001", "Cabai", 200_000_000),
        ]
        for komoditas_ref, nama, potensi in komoditas_samples:
            await conn.execute(
                text(
                    """
                    INSERT INTO referensi_komoditas_desa (
                        komoditas_ref, kode_wilayah, nama_komoditas,
                        nilai_potensi_desa, dibuat_pada, diperbarui_pada
                    ) VALUES (:ref, :kode, :nama, :potensi, :now, :now)
                    ON CONFLICT (komoditas_ref) DO UPDATE
                    SET nilai_potensi_desa = EXCLUDED.nilai_potensi_desa
                    """
                ),
                {
                    "ref": komoditas_ref,
                    "kode": KODE_WILAYAH,
                    "nama": nama,
                    "potensi": potensi,
                    "now": now,
                },
            )

    await engine.dispose()

    print("OK: local dev database seeded")
    print()
    print("=== Login admin (http://localhost:3000/admin/login) ===")
    print(f"Kode koperasi : {KOPERASI_REF}")
    print(f"NIK           : {TEST_NIK}")
    print(f"Password      : {TEST_PASSWORD}")
    print()
    print("=== Sample data ===")
    print(f"Pending setoran : {barang_ref}")
    print(f"Inventaris stok : 45 butir telur")
    print()
    print("Restart main-api with local DB env:")
    print("  DB_HOST=localhost DB_PORT=5433 DB_DATABASE=kop_hub_dev")
    print("  DB_USERNAME=kop_hub DB_PASSWORD=kop_hub_dev TABLE_PREFIX=kop_hub_madani")


if __name__ == "__main__":
    asyncio.run(main())
