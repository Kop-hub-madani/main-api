# Kop-Hub Madani API

FastAPI backend for **Kop-Hub Madani** — middleware agregasi dan verifikasi pasokan #SatgasProtein untuk Koperasi Desa/Kelurahan Merah Putih (KDMP).

**Owner (AI & Mobile API):** Gregorius Willson  
**Stack:** FastAPI · PostgreSQL · Google Gemini (NLP + ComVis)

---

## Table of contents

1. [System overview](#system-overview)
2. [Mobile deposit flow](#mobile-deposit-flow)
3. [Database architecture](#database-architecture)
4. [Team responsibilities](#team-responsibilities)
5. [Step-by-step: take over this repo](#step-by-step-take-over-this-repo)
6. [Step-by-step: Flutter mobile team](#step-by-step-flutter-mobile-team)
7. [Step-by-step: REI web / admin team](#step-by-step-rei-web--admin-team)
8. [API reference](#api-reference)
9. [Project structure](#project-structure)
10. [Further docs](#further-docs)

---

## System overview

```mermaid
flowchart TB
    subgraph clients [Clients]
        Flutter[Flutter Mobile App]
        NextJS[Next.js Web Admin]
    end

    subgraph api [Kop-Hub Madani API - this repo]
        FastAPI[FastAPI Backend]
        NLP[NLP Service]
        ComVis[ComVis Service]
        Catalog[Commodity Catalog]
        Repo[Setoran Repository]
    end

    subgraph ai [Google Cloud AI]
        Gemini[Gemini 2.0 Flash]
    end

    subgraph db [Shared PostgreSQL - hackathon]
        Shared[(Shared read tables)]
        Prefixed[(kop_hub_madani_* write tables)]
    end

    Flutter -->|voice / image / submit| FastAPI
    NextJS -.->|reads prefixed tables| Prefixed
    FastAPI --> NLP
    FastAPI --> ComVis
    FastAPI --> Catalog
    FastAPI --> Repo
    NLP --> Gemini
    ComVis --> Gemini
    Repo --> Shared
    Repo --> Prefixed
```

**What this API does**

| Layer | Function |
|-------|----------|
| **NLP** | Farmer speaks → audio transcribed → structured JSON (`komoditas`, `jumlah`, `satuan`) |
| **ComVis** | Farmer photographs commodity → visual count vs voice claim → `match` / `mismatch` / `pending_review` |
| **Submit** | Pending deposit written to team-prefixed `barang_masuk_produk`; inventaris updated only after admin approve |

---

## Mobile deposit flow

End-to-end sequence from the farmer pressing **"Lapor Setoran"** to **"Kirim Koperasi"**:

```mermaid
sequenceDiagram
    participant Farmer as Farmer
    participant Mobile as Flutter App
    participant API as FastAPI
    participant Gemini as Gemini AI
    participant DB as PostgreSQL

    Farmer->>Mobile: Hold button, speak deposit
    Mobile->>API: POST /api/v1/setoran/voice
    API->>Gemini: Transcribe audio + extract JSON
    Gemini-->>API: transcript + komoditas/jumlah/satuan
    API-->>Mobile: Parsed deposit preview

    Farmer->>Mobile: Capture commodity photo
    Mobile->>API: POST /api/v1/setoran/verify
    API->>Gemini: Vision count + compare claim
    Gemini-->>API: visual_count + status
    API-->>Mobile: match / mismatch / pending_review

    alt status is match or pending_review
        Farmer->>Mobile: Tap Kirim Koperasi
        Mobile->>API: POST /api/v1/setoran/submit
        API->>DB: INSERT barang_masuk (Pending Review)
        API-->>Mobile: Success + barang_masuk_ref
        Mobile-->>Farmer: Menunggu verifikasi admin

        Note over API,DB: Admin approves via API
        API->>DB: UPDATE status Approved + increment inventaris
    else status is mismatch
        Mobile-->>Farmer: Prompt re-record or re-capture
    end
```

### Verification decision logic

```mermaid
flowchart TD
    Start[Image received] --> Gemini[Gemini counts visual quantity]
    Gemini --> Quality{Image readable?}
    Quality -->|unreadable or low confidence| Pending[pending_review]
    Quality -->|OK| Compare{abs visual - claim / claim <= 10%?}
    Compare -->|yes| Match[match]
    Compare -->|no, image OK| Mismatch[mismatch → rejected 422]
    Compare -->|poor image| Pending
    Match --> SubmitPending[submit → Pending Review]
    Pending --> SubmitPending
```

| Status | Meaning | DB `status` on submit | After admin approve | Mobile UX |
|--------|---------|----------------------|---------------------|-----------|
| `match` | Visual count within 10% of claim | `Pending Review` | `Approved` + inventaris +stok | Allow submit → waiting admin |
| `pending_review` | Low confidence / unclear image | `Pending Review` | `Approved` + inventaris +stok | Allow submit → waiting admin |
| `mismatch` | Count differs too much | *(not saved)* | — | Block submit → retry voice/photo |

---

## Database architecture

Shared hackathon DB used by **100 teams**. Writes **must** use `TABLE_PREFIX` to avoid collisions.

```mermaid
flowchart LR
    API[FastAPI API]

    subgraph shared [Shared tables - READ only]
        ANG[anggota_koperasi]
        PROD[produk_koperasi]
        KOM[referensi_komoditas_desa]
    end

    subgraph team [kop_hub_madani_* - READ + WRITE]
        BM[kop_hub_madani_barang_masuk_produk]
        INV[kop_hub_madani_inventaris_produk]
    end

    API -->|validate member| ANG
    API -->|resolve product ID| PROD
    API -->|fuzzy commodity match| KOM
    API -->|insert pending deposit| BM
    API -->|increment stok on approve| INV
```

AI audit trail is stored in `keterangan` (JSON) on each deposit row:

```json
{
  "anggota_ref": "ANG-...",
  "anggota_nama": "...",
  "koperasi_ref": "KOP-...",
  "koperasi_nama": "...",
  "produk_sample_id": "PROD-...",
  "ai_verification_status": "match",
  "transcript": "setor 200 butir telur hari ini",
  "komoditas": "telur",
  "jumlah_klaim": 200,
  "satuan": "butir",
  "visual_count": 195,
  "nlp_confidence": 0.92,
  "cv_confidence": 0.88,
  "gemini_notes": "Terlihat sekitar 195 butir telur"
}
```

---

## Team responsibilities

```mermaid
flowchart LR
    subgraph wilson [Wilson - this repo]
        W1[NLP voice to JSON]
        W2[ComVis verification]
        W3[Mobile API endpoints]
        W4[Geospatial - planned]
    end

    subgraph rei [REI]
        R1[Next.js web UI]
        R2[Admin dashboard]
        R3[Database design]
        R4[Web backend logic]
    end

    subgraph mobile_team [Mobile team]
        M1[Flutter app UI]
        M2[Camera + mic integration]
        M3[API client calls]
    end

    M1 --> M3
    M3 --> W1
    M3 --> W2
    M3 --> W3
    R2 --> BM[(kop_hub_madani_barang_masuk_produk)]
```

| Person | Scope | Repo |
|--------|-------|------|
| **Wilson** | NLP, ComVis, Mobile API, geospatial | `main-api` (this) |
| **REI** | Web frontend, admin UI, DB, web API | separate web repo |
| **Mobile** | Flutter farmer app | separate mobile repo |

---

## Step-by-step: take over this repo

For a new developer picking up Wilson's backend work.

### Step 1 — Clone and install

```bash
git clone https://github.com/Kop-hub-madani/main-api.git
cd main-api
git checkout cursor/kop-hub-fastapi-ai-api   # or main after merge

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2 — Configure environment

```bash
cp .env.example .env
```

Edit `.env` with these values:

| Variable | Value | Notes |
|----------|-------|-------|
| `DB_HOST` | `34.101.155.200` | Shared hackathon server |
| `DB_DATABASE` | `hackathon_2026` | |
| `DB_USERNAME` | `hackathon_participant_2026` | |
| `DB_PASSWORD` | *(from hackathon email)* | Contains `@` — already URL-encoded in code |
| `TABLE_PREFIX` | `kop_hub_madani` | **Do not change** unless team name changes |
| `GEMINI_API_KEY` | *(from GCP console)* | Required for voice + verify endpoints |

Get Gemini API key:

1. Login to hackathon GCP account (`hackaton.group40a/b/c@pendamping.kop.id`)
2. Go to [Google AI Studio](https://aistudio.google.com/apikey) → Create API key
3. Paste into `GEMINI_API_KEY` in `.env`

### Step 3 — Create team tables (one time)

```bash
python scripts/init_team_tables.py
```

Expected output:

```
OK: ensured tables kop_hub_madani_barang_masuk_produk, kop_hub_madani_inventaris_produk
```

### Step 4 — Run the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify:

```bash
curl http://localhost:8000/health
# → {"status":"ok","table_prefix":"kop_hub_madani"}
```

Interactive docs: **http://localhost:8000/docs**

> **Local Docker database:** If hackathon `init_team_tables.py` fails with `permission denied for schema public`, use **[docs/LOCAL_DEV.md](docs/LOCAL_DEV.md)** — Docker Postgres on port 5433 + `scripts/seed_local_dev.py` with test operator credentials.

### Step 5 — Smoke test the 3-step flow

Use text fallback (no mic needed):

```bash
# 1. Voice (NLP)
curl -X POST http://localhost:8000/api/v1/setoran/voice \
  -F "anggota_ref=<real_anggota_ref>" \
  -F "koperasi_ref=<real_koperasi_ref>" \
  -F "text=setor 200 butir telur hari ini"

# 2. Verify (ComVis) — replace with a real image path
curl -X POST http://localhost:8000/api/v1/setoran/verify \
  -F "image=@telur.jpg;type=image/jpeg" \
  -F "komoditas=telur" \
  -F "jumlah_klaim=200" \
  -F "satuan=butir"

# 3. Submit — paste parsed + verification JSON from steps 1 & 2
curl -X POST http://localhost:8000/api/v1/setoran/submit \
  -H "Content-Type: application/json" \
  -d @docs/sample_submit.json
```

> Get real `anggota_ref` / `koperasi_ref` from shared table `anggota_koperasi` in the database.

---

## Step-by-step: Flutter mobile team

What you need from this API to build the farmer app.

### Your 3 API calls (in order)

```
┌─────────────────────────────────────────────────────────┐
│  Screen 1: "Lapor Setoran" button                       │
│  → POST /api/v1/setoran/voice                           │
│  → Show parsed preview: "200 butir telur"               │
├─────────────────────────────────────────────────────────┤
│  Screen 2: Camera auto-opens                            │
│  → POST /api/v1/setoran/verify                          │
│  → Show status badge: ✓ match / ⚠ pending / ✗ mismatch│
├─────────────────────────────────────────────────────────┤
│  Screen 3: "Kirim Koperasi" button                      │
│  → POST /api/v1/setoran/submit                          │
│  → Full-page green checkmark on success                 │
└─────────────────────────────────────────────────────────┘
```

### Request formats

| Step | Method | Content-Type | Key fields |
|------|--------|--------------|------------|
| Voice | `POST` | `multipart/form-data` | `audio` (file), `anggota_ref`, `koperasi_ref` |
| Voice fallback | `POST` | `multipart/form-data` | `text`, `anggota_ref`, `koperasi_ref` |
| Verify | `POST` | `multipart/form-data` | `image` (file), `komoditas`, `jumlah_klaim`, `satuan` |
| Submit | `POST` | `application/json` | Full body — see [docs/mobile_integration.md](docs/mobile_integration.md) |

### Error handling cheat sheet

| HTTP | Meaning | Mobile action |
|------|---------|---------------|
| `200` | Success | Continue to next step |
| `404` | Anggota/produk not found | Show error, check refs |
| `422` | Mismatch on submit | Re-record voice or re-capture photo |
| `503` | DB or Gemini unavailable | Show retry button |

### Dev base URL

```
http://<wilson-machine-ip>:8000
```

Set `ALLOWED_ORIGINS` in `.env` to include your Flutter dev origin if needed.

**Full curl examples:** [docs/mobile_integration.md](docs/mobile_integration.md)  
**Postman collection:** [docs/kop-hub-madani.postman_collection.json](docs/kop-hub-madani.postman_collection.json)

---

## Step-by-step: REI web / admin team

What you need to read deposit data for the admin dashboard.

### Tables to query

| Table | Access | Purpose |
|-------|--------|---------|
| `kop_hub_madani_barang_masuk_produk` | Read | All deposit submissions |
| `kop_hub_madani_inventaris_produk` | Read | Current stock per product |
| `anggota_koperasi` | Read (shared) | Member names |
| `produk_koperasi` | Read (shared) | Product catalog |

### Status filter for admin review queue

```sql
SELECT barang_masuk_ref, koperasi_ref, nama_produk, jumlah_masuk, status, keterangan, tanggal_masuk
FROM kop_hub_madani_barang_masuk_produk
WHERE status = 'Pending Review'
ORDER BY tanggal_masuk DESC;
```

Parse `keterangan` JSON for AI audit fields (`ai_verification_status`, `transcript`, `visual_count`, `gemini_notes`).

### Admin API endpoints (main-api)

Operator must be logged in with NIK matching `pengurus_koperasi` or `karyawan_koperasi` for the same `koperasi_ref`.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/koperasi/{koperasi_ref}/setoran/pending` | List pending deposits |
| `POST` | `/api/v1/koperasi/{koperasi_ref}/setoran/{barang_masuk_ref}/approve` | Approve + update inventaris |
| `POST` | `/api/v1/koperasi/{koperasi_ref}/setoran/{barang_masuk_ref}/reject` | Reject (optional `alasan`) |

### Status mapping

| `keterangan.ai_verification_status` | `status` on submit | After admin approve | After admin reject |
|-------------------------------------|-------------------|---------------------|-------------------|
| `match` | `Pending Review` | `Approved` + inventaris +stok | `Rejected` |
| `pending_review` | `Pending Review` | `Approved` + inventaris +stok | `Rejected` |
| `mismatch` | *(never saved)* | — | — |

**Full coordination notes:** [docs/rei_coordination.md](docs/rei_coordination.md)

---

## API reference

| Method | Path | Input | Output |
|--------|------|-------|--------|
| `GET` | `/health` | — | `{ status, table_prefix }` |
| `POST` | `/api/v1/setoran/voice` | `audio` + refs (or `text` fallback) | `transcript`, `parsed`, `confidence` |
| `POST` | `/api/v1/setoran/verify` | `image` + `komoditas` + `jumlah_klaim` + `satuan` | `visual_count`, `status`, `confidence`, `notes` |
| `POST` | `/api/v1/setoran/submit` | JSON: `parsed` + `verification` | `barang_masuk_ref`, `inventaris_stok`, `db_status` |
| `GET` | `/api/v1/koperasi/{koperasi_ref}/setoran/pending` | Bearer (operator) | Paginated pending deposits |
| `POST` | `/api/v1/koperasi/{koperasi_ref}/setoran/{barang_masuk_ref}/approve` | Bearer (operator) | `barang_masuk_ref`, `inventaris_stok` |
| `POST` | `/api/v1/koperasi/{koperasi_ref}/setoran/{barang_masuk_ref}/reject` | Bearer (operator), optional `alasan` | `barang_masuk_ref`, `db_status` |

### NLP output schema (`parsed`)

```json
{
  "komoditas": "telur",
  "jumlah": 200,
  "satuan": "butir",
  "intent": "setoran",
  "confidence": 0.92,
  "transcript": "setor 200 butir telur hari ini"
}
```

### Supported commodities (#SatgasProtein)

| Komoditas | Default units | Config file |
|-----------|---------------|-------------|
| `telur` | butir, tray | `app/services/commodities.py` |
| `ayam` | ekor, kg | |
| `susu` | liter, botol | |
| `ikan` | kg, ekor | |

---

## Project structure

```
main-api/
├── app/
│   ├── main.py                    # FastAPI entry, CORS
│   ├── config.py                  # .env settings
│   ├── api/routes/
│   │   ├── health.py              # GET /health
│   │   ├── setoran.py             # voice / verify / submit
│   │   └── admin_setoran.py       # admin pending / approve / reject
│   ├── schemas/setoran.py         # Pydantic request/response models
│   ├── services/
│   │   ├── gemini_client.py       # Gemini SDK wrapper
│   │   ├── catalog.py             # Commodity name matching
│   │   ├── commodities.py         # #SatgasProtein config
│   │   ├── nlp/transcribe.py      # Audio → structured JSON
│   │   └── comvis/verify.py       # Image → count + status
│   └── db/
│       ├── tables.py              # TABLE_PREFIX resolver
│       ├── session.py             # Async SQLAlchemy
│       └── repositories/setoran.py
├── scripts/
│   ├── init_team_tables.py        # One-time DB setup
│   └── init_team_tables.sql       # SQL template
├── docs/
│   ├── mobile_integration.md      # Flutter curl examples
│   ├── rei_coordination.md        # Admin DB notes
│   └── hackathon_infrastructure.md
├── requirements.txt
├── .env.example
└── README.md                      # ← you are here
```

---

## Further docs

| Doc | Audience | Content |
|-----|----------|---------|
| [docs/LOCAL_DEV.md](docs/LOCAL_DEV.md) | Web / local testing | Docker Postgres, seed script, test login |
| [docs/mobile_integration.md](docs/mobile_integration.md) | Flutter team | curl examples, error codes |
| [docs/rei_coordination.md](docs/rei_coordination.md) | REI / web team | DB schema, status enums |
| [docs/hackathon_infrastructure.md](docs/hackathon_infrastructure.md) | Everyone | Shared DB, GCP credits |
| [docs/kop-hub-madani.postman_collection.json](docs/kop-hub-madani.postman_collection.json) | QA / testing | Import into Postman |
| [system_requirements.md](system_requirements.md) | Product | Full system spec |
| [Ideated_Final_Kopdes.md](Ideated_Final_Kopdes.md) | Judges / product | Problem statement & solution |

---

## Environment variables (full list)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DB_HOST` | yes | — | PostgreSQL host |
| `DB_PORT` | no | `5432` | PostgreSQL port |
| `DB_DATABASE` | yes | — | Database name |
| `DB_USERNAME` | yes | — | DB user |
| `DB_PASSWORD` | yes | — | DB password |
| `TABLE_PREFIX` | yes | — | Team table prefix (`kop_hub_madani`) |
| `GEMINI_API_KEY` | yes* | — | Google Gemini API key |
| `GEMINI_MODEL` | no | `gemini-2.0-flash` | NLP model |
| `GEMINI_VISION_MODEL` | no | `gemini-2.0-flash` | ComVis model |
| `VERIFICATION_TOLERANCE` | no | `0.10` | Match threshold (10%) |
| `MIN_CONFIDENCE` | no | `0.50` | Below → `pending_review` |
| `ALLOWED_ORIGINS` | no | `localhost:3000,8080` | CORS origins |

*Required for `/voice` and `/verify`. `/health` works without it.
