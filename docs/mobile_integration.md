# Mobile Integration — Kop-Hub Madani API

Base URL: `http://localhost:8000` (dev)

## 0. Authentication

All setoran endpoints require a Bearer token from signup or login.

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
- `status_keanggotaan: "Requested"` — login/signup succeeds, but setoran returns **403** until admin approves.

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
  "db_status": "Approved",
  "message": "Setoran berhasil dikirim ke koperasi"
}
```

## Flutter notes

- Call `/api/v1/auth/signup` or `/api/v1/auth/login` first; store `access_token`.
- Send `Authorization: Bearer <token>` on all setoran requests.
- `anggota_ref` and `koperasi_ref` are taken from the JWT — do not send them on setoran calls.
- Use `multipart/form-data` for voice and verify endpoints.
- Keep voice/verify/submit as separate calls so each step can retry on poor connectivity.
- Show green checkmark after successful submit; `pending_review` still succeeds but admin must approve.
- On `mismatch` (422 on submit), prompt user to re-record voice or re-capture photo.
- On 403 from setoran, show message that membership is pending admin approval.

## Health check

```bash
curl http://localhost:8000/health
```
