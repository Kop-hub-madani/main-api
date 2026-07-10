# Kop-Hub Madani API

FastAPI backend for mobile cooperative deposit flow: **voice NLP → image ComVis → database submit**.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill DB + GEMINI_API_KEY
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

OpenAPI docs: http://localhost:8000/docs

## Shared database (hackathon)

The hackathon PostgreSQL server is shared by all teams. **You must set `TABLE_PREFIX`** in `.env` to your team name (e.g. `kop_hub_madani`).

- **Shared read tables** (no prefix): `anggota_koperasi`, `produk_koperasi`, `referensi_komoditas_desa`, etc.
- **Team write tables** (prefixed): `{TABLE_PREFIX}_barang_masuk_produk`, `{TABLE_PREFIX}_inventaris_produk`

Before first submit, create your team tables:

```bash
python scripts/init_team_tables.py
```

Google Cloud credit accounts were provided separately — use them for Gemini API keys and deployment.

## Environment

| Variable | Description |
|----------|-------------|
| `DB_*` | PostgreSQL hackathon connection (shared server) |
| `TABLE_PREFIX` | **Required.** Team table prefix, e.g. `kop_hub_madani` |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Model for voice/NLP (default `gemini-2.0-flash`) |
| `GEMINI_VISION_MODEL` | Model for image verification |
| `VERIFICATION_TOLERANCE` | Match threshold ratio (default `0.10`) |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) |

## API flow (mobile)

1. `POST /api/v1/setoran/voice` — audio → transcript + parsed JSON
2. `POST /api/v1/setoran/verify` — image + claim → visual count + status
3. `POST /api/v1/setoran/submit` — persist to `{TABLE_PREFIX}_barang_masuk_produk` + `{TABLE_PREFIX}_inventaris_produk`

See [docs/mobile_integration.md](docs/mobile_integration.md) for curl examples.

## REI coordination notes

- Verification metadata is stored in `{TABLE_PREFIX}_barang_masuk_produk.keterangan` as JSON (no new table for MVP).
- `anggota_ref` is included in `keterangan` JSON until schema extension.
- DB status values: `Approved` (match) or `Pending Review` (pending_review).
- `mismatch` submissions are rejected at API level (HTTP 422); mobile should prompt re-capture.

## Supported commodities (#SatgasProtein)

`telur`, `ayam`, `susu`, `ikan` — extend via `app/services/commodities.py` and `referensi_komoditas_desa` fuzzy match.
