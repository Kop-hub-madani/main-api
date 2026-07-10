# Mobile Integration — Kop-Hub Madani API

Base URL: `http://localhost:8000` (dev)

## 0. Authentication

All koperasi read, referensi, and setoran endpoints require a Bearer token from signup or login. Only `GET /health` and `POST /auth/signup` / `POST /auth/login` are public.

**Onboarding note:** Because koperasi and referensi GET routes require a token, the mobile app should collect `koperasi_ref` on the signup screen (e.g. pre-seeded or deep-linked) before the user can browse cooperatives or wilayah data.

### Signup (new member or claim existing anggota)

```bash
curl -X POST http://localhost:8000/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "koperasi_ref": "KOP-539EF09CDAAD",
    "nik": "3201010101010001",
    "password": "rahasia123",
    "nama": "Budi Santoso",
    "kode_wilayah": "11.03.04.2026",
    "jenis_kelamin": "LAKI-LAKI",
    "pekerjaan": "PETANI"
  }'
```

**Response:**

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "anggota_ref": "AGT-...",
  "koperasi_ref": "KOP-539EF09CDAAD",
  "nama": "Budi Santoso",
  "status_keanggotaan": "Requested"
}
```

- If NIK already exists in shared `anggota_koperasi` for that koperasi, the account is **claimed** (linked to existing `anggota_ref`).
- If NIK is new, a row is created in team-prefixed `anggota_koperasi` with `status_keanggotaan: "Requested"`.
- `kode_wilayah` must exist in `referensi_wilayah` and match `referensi_koperasi_wilayah` for the chosen koperasi.

### Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "nik": "3201010101010001",
    "password": "rahasia123",
    "koperasi_ref": "KOP-539EF09CDAAD"
  }'
```

### Current user profile

```bash
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### Membership gate

- `status_keanggotaan: "Approved"` — can use setoran endpoints.
- `status_keanggotaan: "Requested"` — login/signup succeeds; koperasi/referensi read and `/auth/me` work, but setoran returns **403** until admin approves.

## Koperasi Read APIs

All endpoints below require `Authorization: Bearer <access_token>`. List endpoints return paginated JSON:

```json
{ "items": [...], "total": 100, "limit": 50, "offset": 0 }
```

Query params: `limit` (1–100, default 50), `offset` (default 0).

### List and detail

```bash
# List cooperatives (optional search: ?q=MERAH)
curl "http://localhost:8000/api/v1/koperasi?limit=50&offset=0" \
  -H "Authorization: Bearer <access_token>"

# Single cooperative profile
curl "http://localhost:8000/api/v1/koperasi/KOP-78408FE6FFA4" \
  -H "Authorization: Bearer <access_token>"
```

### Nested resources (per koperasi)

Replace `{koperasi_ref}` with a valid `KOP-...` ref:

| Path suffix | DB table |
|---|---|
| `/akun-bank` | `akun_bank_koperasi` |
| `/anggota` | `anggota_koperasi` |
| `/anggota/{anggota_ref}` | `anggota_koperasi` (+ optional `?include=simpanan,wilayah`) |
| `/aset` | `aset_koperasi` |
| `/barang-keluar` | `barang_keluar_produk` |
| `/barang-masuk?source=shared\|team\|both` | `barang_masuk_produk` |
| `/dokumen` | `dokumen_koperasi` |
| `/gerai` | `gerai_koperasi` |
| `/inventaris?source=shared\|team\|both` | `inventaris_produk` |
| `/karyawan` | `karyawan_koperasi` |
| `/kbli` | `kbli_koperasi` |
| `/modal` | `modal_koperasi` |
| `/pengajuan-domain` | `pengajuan_domain` |
| `/pengajuan-kemitraan` | `pengajuan_kemitraan` |
| `/pengajuan-pembiayaan` | `pengajuan_pembiayaan` |
| `/pengajuan-rekening-bank` | `pengajuan_rekening_bank` |
| `/pengurus` | `pengurus_koperasi` |
| `/produk` | `produk_koperasi` |
| `/rat` | `rat_koperasi` |
| `/simpanan` | `simpanan_anggota` (optional `?anggota_ref=...`) |
| `/transaksi` | `transaksi_penjualan` |
| `/transaksi/{transaksi_sample_id}` | `transaksi_penjualan` + related barang keluar |
| `/wilayah` | `referensi_koperasi_wilayah` (joined with `referensi_wilayah`) |

Example:

```bash
curl "http://localhost:8000/api/v1/koperasi/KOP-78408FE6FFA4/pengurus?limit=50&offset=0" \
  -H "Authorization: Bearer <access_token>"
```

### Referensi lookups

```bash
curl "http://localhost:8000/api/v1/referensi/dokumen?limit=50&offset=0" \
  -H "Authorization: Bearer <access_token>"

curl "http://localhost:8000/api/v1/referensi/wilayah?kode_wilayah=11.03.04.2026" \
  -H "Authorization: Bearer <access_token>"
```

| Path | DB table |
|---|---|
| `/referensi/dokumen` | `referensi_dokumen_koperasi` |
| `/referensi/gerai` | `referensi_gerai_koperasi` |
| `/referensi/komoditas` | `referensi_komoditas_desa` (optional `?kode_wilayah=...`) |
| `/referensi/wilayah` | `referensi_wilayah` (optional `?kode_wilayah=...`) |
| `/referensi/profil-desa` | `referensi_profil_desa` (optional `?kode_wilayah=...`) |

Without a token, koperasi and referensi endpoints return **401**.

## 1. Voice deposit (NLP)

```bash
curl -X POST http://localhost:8000/api/v1/setoran/voice \
  -H "Authorization: Bearer <access_token>" \
  -F "audio=@sample.webm;type=audio/webm"
```

**Fallback (repeat audio as text):**

```bash
curl -X POST http://localhost:8000/api/v1/setoran/voice \
  -H "Authorization: Bearer <access_token>" \
  -F "text=setor 200 butir telur hari ini"
```

**Response:**

```json
{
  "transcript": "setor 200 butir telur hari ini",
  "parsed": {
    "komoditas": "telur",
    "jumlah": 200,
    "satuan": "butir",
    "intent": "setoran",
    "confidence": 0.92,
    "transcript": "setor 200 butir telur hari ini"
  },
  "confidence": 0.92
}
```

## 2. Image verification (ComVis)

```bash
curl -X POST http://localhost:8000/api/v1/setoran/verify \
  -H "Authorization: Bearer <access_token>" \
  -F "image=@telur_tray.jpg;type=image/jpeg" \
  -F "komoditas=telur" \
  -F "jumlah_klaim=200" \
  -F "satuan=butir"
```

**Response:**

```json
{
  "visual_count": 195,
  "status": "match",
  "confidence": 0.88,
  "notes": "Terlihat sekitar 195 butir telur pada tray"
}
```

Status values: `match` | `mismatch` | `pending_review`

## 3. Submit to cooperative

```bash
curl -X POST http://localhost:8000/api/v1/setoran/submit \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "parsed": {
      "komoditas": "telur",
      "jumlah": 200,
      "satuan": "butir",
      "intent": "setoran",
      "confidence": 0.92,
      "transcript": "setor 200 butir telur hari ini"
    },
    "verification": {
      "visual_count": 195,
      "status": "match",
      "confidence": 0.88,
      "notes": "Terlihat sekitar 195 butir telur pada tray"
    }
  }'
```

**Response:**

```json
{
  "barang_masuk_ref": "BM-A1B2C3D4E5F6",
  "verification_status": "match",
  "inventaris_stok": 550.0,
  "db_status": "Pending Review",
  "message": "Setoran menunggu verifikasi admin koperasi"
}
```

`inventaris_stok` reflects current stock (unchanged until admin approves).

## 4. Admin verify setoran (operator)

Operator must login with NIK matching `pengurus_koperasi` or `karyawan_koperasi` for the same `koperasi_ref`.

**List pending:**

```bash
curl http://localhost:8000/api/v1/koperasi/KOP-XXXX/setoran/pending \
  -H "Authorization: Bearer <operator_token>"
```

**Approve:**

```bash
curl -X POST http://localhost:8000/api/v1/koperasi/KOP-XXXX/setoran/BM-XXXX/approve \
  -H "Authorization: Bearer <operator_token>"
```

**Reject:**

```bash
curl -X POST http://localhost:8000/api/v1/koperasi/KOP-XXXX/setoran/BM-XXXX/reject \
  -H "Authorization: Bearer <operator_token>" \
  -H "Content-Type: application/json" \
  -d '{"alasan": "Foto tidak jelas"}'
```

## Flutter notes

- Call `/api/v1/auth/signup` or `/api/v1/auth/login` first; store `access_token`.
- Send `Authorization: Bearer <token>` on all koperasi, referensi, and setoran requests.
- `anggota_ref` and `koperasi_ref` are taken from the JWT for setoran — do not send them on setoran calls.
- Use `multipart/form-data` for voice and verify endpoints.
- Keep voice/verify/submit as separate calls so each step can retry on poor connectivity.
- Show success after submit with message that admin must verify; `db_status` is always `Pending Review`.
- On `mismatch` (422 on submit), prompt user to re-record voice or re-capture photo.
- On 403 from setoran, show message that membership is pending admin approval.

## Health check

```bash
curl http://localhost:8000/health
```
