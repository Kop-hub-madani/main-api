# Mobile Integration — Kop-Hub Madani API

Base URL: `http://localhost:8000` (dev)

## 1. Voice deposit (NLP)

```bash
curl -X POST http://localhost:8000/api/v1/setoran/voice \
  -F "anggota_ref=ANG-EXAMPLE123" \
  -F "koperasi_ref=KOP-539EF09CDAAD" \
  -F "audio=@sample.webm;type=audio/webm"
```

**Fallback (repeat audio as text):**

```bash
curl -X POST http://localhost:8000/api/v1/setoran/voice \
  -F "anggota_ref=ANG-EXAMPLE123" \
  -F "koperasi_ref=KOP-539EF09CDAAD" \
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
  -H "Content-Type: application/json" \
  -d '{
    "anggota_ref": "ANG-EXAMPLE123",
    "koperasi_ref": "KOP-539EF09CDAAD",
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

- Use `multipart/form-data` for voice and verify endpoints.
- Keep voice/verify/submit as separate calls so each step can retry on poor connectivity.
- Show green checkmark after successful submit; `pending_review` still succeeds but admin must approve.
- On `mismatch` (422 on submit), prompt user to re-record voice or re-capture photo.

## Health check

```bash
curl http://localhost:8000/health
```
