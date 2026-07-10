-- Kop-Hub Madani: create team-prefixed tables on the shared hackathon database.
-- Replace {prefix} with your TABLE_PREFIX value (e.g. kop_hub_madani).
--
-- Usage:
--   sed 's/{prefix}/kop_hub_madani/g' scripts/init_team_tables.sql | psql ...

CREATE TABLE IF NOT EXISTS {prefix}_barang_masuk_produk (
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
);

CREATE TABLE IF NOT EXISTS {prefix}_inventaris_produk (
    inventaris_ref TEXT PRIMARY KEY,
    produk_sample_id TEXT NOT NULL,
    koperasi_ref TEXT NOT NULL,
    nama_produk TEXT,
    stok NUMERIC,
    kode_barcode TEXT,
    dibuat_pada TIMESTAMP WITHOUT TIME ZONE,
    diperbarui_pada TIMESTAMP WITHOUT TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_{prefix}_barang_masuk_koperasi
    ON {prefix}_barang_masuk_produk (koperasi_ref);

CREATE INDEX IF NOT EXISTS idx_{prefix}_inventaris_koperasi_produk
    ON {prefix}_inventaris_produk (koperasi_ref, produk_sample_id);
