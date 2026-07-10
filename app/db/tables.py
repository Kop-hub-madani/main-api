import re

from app.config import get_settings

_SAFE_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]*$")

# Hackathon sample data — read-only, shared across all teams.
SHARED_TABLES = frozenset(
    {
        "akun_bank_koperasi",
        "anggota_koperasi",
        "aset_koperasi",
        "barang_keluar_produk",
        "barang_masuk_produk",
        "dokumen_koperasi",
        "gerai_koperasi",
        "inventaris_produk",
        "karyawan_koperasi",
        "kbli_koperasi",
        "modal_koperasi",
        "pengajuan_domain",
        "pengajuan_kemitraan",
        "pengajuan_pembiayaan",
        "pengajuan_rekening_bank",
        "pengurus_koperasi",
        "produk_koperasi",
        "profil_koperasi",
        "rat_koperasi",
        "referensi_dokumen_koperasi",
        "referensi_gerai_koperasi",
        "referensi_komoditas_desa",
        "referensi_koperasi_wilayah",
        "referensi_profil_desa",
        "referensi_wilayah",
        "simpanan_anggota",
        "transaksi_penjualan",
    }
)

# Team-owned tables — writes must use TABLE_PREFIX to avoid cross-team collisions.
PREFIXED_TABLES = frozenset(
    {
        "anggota_koperasi",
        "barang_masuk_produk",
        "inventaris_produk",
        "pengguna_app",
    }
)


def _sanitize_identifier(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_]", "_", value.lower().strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned or not _SAFE_IDENTIFIER.match(cleaned):
        raise ValueError(f"Invalid SQL identifier: {value!r}")
    return cleaned


def table_name(base: str, *, shared: bool | None = None) -> str:
    """Resolve a logical table name to the physical table on the shared DB."""
    base = _sanitize_identifier(base)
    if shared is None:
        shared = base in SHARED_TABLES

    if shared:
        return base

    prefix = get_settings().table_prefix
    if not prefix:
        raise ValueError(
            f"TABLE_PREFIX is required for team table '{base}'. "
            "Set TABLE_PREFIX to your team name in .env."
        )
    return f"{_sanitize_identifier(prefix)}_{base}"
