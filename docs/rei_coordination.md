# REI Coordination — Database Integration

## Scope split

| Owner | Responsibility |
|-------|----------------|
| Wilson (`main-api`) | Mobile API, NLP, ComVis, writes to inventory tables |
| REI | Web frontend, admin dashboard, broader DB design |

## MVP storage decision

No new `setoran_verifikasi` table in MVP. AI audit trail lives in:

`barang_masuk_produk.keterangan` (JSON):

```json
{
  "anggota_ref": "...",
  "transcript": "...",
  "komoditas": "telur",
  "jumlah_klaim": 200,
  "satuan": "butir",
  "visual_count": 195,
  "verification_status": "match",
  "nlp_confidence": 0.92,
  "cv_confidence": 0.88,
  "gemini_notes": "..."
}
```

## Status mapping

| API verification | `barang_masuk_produk.status` | Admin action |
|------------------|------------------------------|--------------|
| `match` | `Approved` | Auto-approved |
| `pending_review` | `Pending Review` | Manual review in admin portal |
| `mismatch` | — | Rejected at API (not written) |

## Tables written by mobile API (team-prefixed)

1. **`{TABLE_PREFIX}_barang_masuk_produk`** — new deposit batch per submit
2. **`{TABLE_PREFIX}_inventaris_produk`** — `stok` incremented (insert if missing)

Run `python scripts/init_team_tables.py` once to create these tables.

## Tables read (shared hackathon data, no prefix)

- `anggota_koperasi` — validate member
- `produk_koperasi` — resolve `produk_sample_id`
- `referensi_komoditas_desa` — fuzzy commodity name enrichment

## Open questions for REI

1. Can hackathon participants create `setoran_verifikasi` table, or existing tables only?
2. Should admin dashboard read `keterangan` JSON or do we add dedicated columns?
3. Confirm `Pending Review` is the expected status string for admin filters.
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
