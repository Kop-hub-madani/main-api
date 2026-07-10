"""Buat tabel-tabel tim di Supabase. Jalankan sekali setelah SUPABASE_DB_URL diisi:

    .venv/bin/python scripts/init_supabase.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.repositories.tanya_log import TanyaLogRepository  # noqa: E402
from app.db.supabase import get_supabase_sessionmaker, supabase_configured  # noqa: E402


async def main() -> None:
    if not supabase_configured():
        raise SystemExit("SUPABASE_DB_URL belum diisi di .env")
    maker = get_supabase_sessionmaker()
    async with maker() as session:
        await TanyaLogRepository(session).ensure_table()
    print("Tabel tanya_log siap di Supabase.")


if __name__ == "__main__":
    asyncio.run(main())
