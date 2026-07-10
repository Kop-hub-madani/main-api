# REI Coordination — Database Integration

## Scope split

| Owner | Responsibility |
|-------|----------------|
| Wilson (`main-api`) | Mobile API, NLP, ComVis, pending deposit writes, admin approve/reject API |
| REI | Web frontend, admin dashboard UI, broader DB design |

## MVP storage decision

No new `setoran_verifikasi` table in MVP. AI audit trail lives in:

`barang_masuk_produk.keterangan` (JSON):

```json
{
  "anggota_ref": "...",
  "anggota_nama": "...",
  "koperasi_ref": "...",
  "koperasi_nama": "...",
  "produk_sample_id": "...",
  "ai_verification_status": "match",
  "transcript": "...",
  "komoditas": "telur",
  "jumlah_klaim": 200,
  "satuan": "butir",
  "visual_count": 195,
  "nlp_confidence": 0.92,
  "cv_confidence": 0.88,
  "gemini_notes": "..."
}
```

## Status mapping

| ComVis `ai_verification_status` | `barang_masuk_produk.status` on submit | After admin approve | After admin reject |
|---------------------------------|----------------------------------------|---------------------|-------------------|
| `match` | `Pending Review` | `Approved` + inventaris +stok | `Rejected` |
| `pending_review` | `Pending Review` | `Approved` + inventaris +stok | `Rejected` |
| `mismatch` | — | Rejected at API (not written) | — |

Inventaris (`{TABLE_PREFIX}_inventaris_produk`) is **not** updated on submit. Stock increments only when admin calls the approve endpoint.

## Admin API (main-api)

Operator auth: Bearer JWT where `nik` matches `pengurus_koperasi` or `karyawan_koperasi` for the same `koperasi_ref`.

| Method | Path |
|--------|------|
| `GET` | `/api/v1/koperasi/{koperasi_ref}/setoran/pending` |
| `POST` | `/api/v1/koperasi/{koperasi_ref}/setoran/{barang_masuk_ref}/approve` |
| `POST` | `/api/v1/koperasi/{koperasi_ref}/setoran/{barang_masuk_ref}/reject` |

REI web dashboard can call these endpoints or query the same tables directly.

## Tables written by mobile API (team-prefixed)

1. **`{TABLE_PREFIX}_barang_masuk_produk`** — new deposit batch per submit (`Pending Review`, `jumlah_tersedia = 0`)
2. **`{TABLE_PREFIX}_inventaris_produk`** — `stok` incremented **only on admin approve**

Run `python scripts/init_team_tables.py` once to create these tables.

## Tables read (shared hackathon data, no prefix)

- `anggota_koperasi` — validate member
- `profil_koperasi` — validate koperasi registration status
- `produk_koperasi` — resolve `produk_sample_id`
- `referensi_komoditas_desa` — fuzzy commodity name enrichment
- `pengurus_koperasi` / `karyawan_koperasi` — operator auth for admin endpoints

## Open questions for REI

1. Can hackathon participants create `setoran_verifikasi` table, or existing tables only?
2. Should admin dashboard read `keterangan` JSON or do we add dedicated columns?
3. Confirm `Pending Review` / `Rejected` are the expected status strings for admin filters.
4. Product resolution: prefer `produk_koperasi` match or always create from `referensi_komoditas_desa`?

## Future extension

If REI approves a dedicated table:

```sql
CREATE TABLE setoran_verifikasi (
  setoran_ref TEXT PRIMARY KEY,
  barang_masuk_ref TEXT REFERENCES barang_masuk_produk(barang_masuk_ref),
  anggota_ref TEXT NOT NULL,
  verification_status TEXT NOT NULL,
  nlp_payload JSONB,
  cv_payload JSONB,
  dibuat_pada TIMESTAMP DEFAULT NOW()
);
```
