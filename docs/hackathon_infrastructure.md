# Hackathon Infrastructure

## Shared PostgreSQL (100 teams)

All teams connect to the same database server. **Every team must set `TABLE_PREFIX`** in `.env` to isolate their writes.

```
DB_HOST=34.101.155.200
DB_DATABASE=hackathon_2026
DB_USERNAME=hackathon_participant_2026
TABLE_PREFIX=kop_hub_madani
```

### Table naming

| Type | Example | Used for |
|------|---------|----------|
| Shared (read) | `anggota_koperasi` | Hackathon sample / reference data |
| Prefixed (write) | `kop_hub_madani_barang_masuk_produk` | Team deposit records |
| Prefixed (write) | `kop_hub_madani_inventaris_produk` | Team inventory stock |

### One-time setup

```bash
# After setting TABLE_PREFIX in .env
python scripts/init_team_tables.py
```

Or run the SQL template manually:

```bash
sed 's/{prefix}/kop_hub_madani/g' scripts/init_team_tables.sql | psql ...
```

## Google Cloud Credit ($60)

Hackathon GCP accounts were provided by email. Use them for:

- Gemini API key (AI endpoints)
- Cloud Run / Compute deployment (optional)

Change the default password on first login.

## REI / web team

Admin dashboard should query **prefixed** tables for team deposit data:

- `kop_hub_madani_barang_masuk_produk`
- `kop_hub_madani_inventaris_produk`

Shared reference tables remain unprefixed.
