# Local development database

The hackathon shared PostgreSQL may **not** allow participants to `CREATE TABLE` in the `public` schema. Login and admin features need team-prefixed tables (`kop_hub_madani_*`). For local testing, use Docker Postgres and the seed script below.

## Quick start

```bash
cd main-api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Start Postgres
docker compose -f docker-compose.dev.yml up -d

# 2. Create tables + test data
DB_HOST=localhost DB_PORT=5433 DB_DATABASE=kop_hub_dev \
DB_USERNAME=kop_hub DB_PASSWORD=kop_hub_dev TABLE_PREFIX=kop_hub_madani \
python scripts/seed_local_dev.py

# 3. Run API against local DB
DB_HOST=localhost DB_PORT=5433 DB_DATABASE=kop_hub_dev \
DB_USERNAME=kop_hub DB_PASSWORD=kop_hub_dev TABLE_PREFIX=kop_hub_madani \
uvicorn app.main:app --reload --port 8000
```

Health check: http://localhost:8000/health

## Docker Compose

`docker-compose.dev.yml` runs Postgres 16 on **host port 5433**:

| Setting | Value |
|---------|--------|
| Host | `localhost` |
| Port | `5433` |
| Database | `kop_hub_dev` |
| User | `kop_hub` |
| Password | `kop_hub_dev` |

Stop/remove:

```bash
docker compose -f docker-compose.dev.yml down
docker compose -f docker-compose.dev.yml down -v   # also delete data volume
```

## Seed script (`scripts/seed_local_dev.py`)

Creates minimal **shared** tables (profil, pengurus, wilayah, …) and **team** tables (`kop_hub_madani_*`), then inserts:

| Data | Value |
|------|--------|
| Koperasi | `KOP-TEST00000001` — Koperasi Test Lokal |
| Operator NIK | `3201010101010001` |
| Password | `rahasia123` |
| Pending setoran | `BM-TESTPENDING1` (120 butir telur) |
| Inventaris | Telur Ayam, stok 45 |

Re-run anytime to reset test data (uses `ON CONFLICT` upserts).

## Test login (curl)

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "nik": "3201010101010001",
    "password": "rahasia123",
    "koperasi_ref": "KOP-TEST00000001"
  }'
```

Use the returned `access_token` as `Authorization: Bearer <token>` on protected routes.

## With main-web

1. Start API as above (port 8000).
2. In **main-web**: `npm run dev` → http://localhost:3000/admin/login
3. Log in with the seed credentials above.

See [main-web docs/LOCAL_DEV.md](https://github.com/Kop-hub-madani/main-web/blob/cursor/admin-api-integration/docs/LOCAL_DEV.md).

## Hackathon database (`init_team_tables.py`)

For the shared hackathon server, organizers must create team tables:

```bash
python scripts/init_team_tables.py
```

If you see `permission denied for schema public`, your account cannot create tables — use local Docker instead, or ask organizers to run `scripts/init_team_tables.sql` with admin credentials.

Creates:

- `kop_hub_madani_barang_masuk_produk`
- `kop_hub_madani_inventaris_produk`
- `kop_hub_madani_pengguna_app`
- `kop_hub_madani_anggota_koperasi`

## Auth fix (admin setoran routes)

`require_koperasi_operator` is a FastAPI dependency that reads `koperasi_ref` from the path parameter. Do not call it as `Depends(require_koperasi_operator(koperasi_ref))` at import time — use `Depends(require_koperasi_operator)`.

## Environment variables (local)

Override `.env` for local dev by exporting before `uvicorn`:

```bash
export DB_HOST=localhost
export DB_PORT=5433
export DB_DATABASE=kop_hub_dev
export DB_USERNAME=kop_hub
export DB_PASSWORD=kop_hub_dev
export TABLE_PREFIX=kop_hub_madani
```

Keep hackathon values in `.env` for remote DB; use exports only in the shell session for local Docker.
