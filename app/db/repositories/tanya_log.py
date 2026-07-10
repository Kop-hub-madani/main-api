import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TABLE_DDL = """
CREATE TABLE IF NOT EXISTS tanya_log (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    koperasi_ref TEXT NOT NULL,
    nama_koperasi TEXT,
    pertanyaan TEXT NOT NULL,
    jawaban TEXT NOT NULL,
    confidence DOUBLE PRECISION,
    sumber_data JSONB,
    model TEXT,
    dibuat_pada TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tanya_log_koperasi ON tanya_log (koperasi_ref, dibuat_pada DESC);
"""


class TanyaLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ensure_table(self) -> None:
        for statement in TABLE_DDL.split(";"):
            if statement.strip():
                await self.session.execute(text(statement))
        await self.session.commit()

    async def insert_log(
        self,
        *,
        koperasi_ref: str,
        nama_koperasi: str | None,
        pertanyaan: str,
        jawaban: str,
        confidence: float | None,
        sumber_data: list[str],
        model: str | None,
    ) -> None:
        await self.session.execute(
            text(
                """
                INSERT INTO tanya_log
                    (koperasi_ref, nama_koperasi, pertanyaan, jawaban, confidence, sumber_data, model)
                VALUES
                    (:koperasi_ref, :nama_koperasi, :pertanyaan, :jawaban, :confidence,
                     CAST(:sumber_data AS JSONB), :model)
                """
            ),
            {
                "koperasi_ref": koperasi_ref,
                "nama_koperasi": nama_koperasi,
                "pertanyaan": pertanyaan,
                "jawaban": jawaban,
                "confidence": confidence,
                "sumber_data": json.dumps(sumber_data),
                "model": model,
            },
        )
        await self.session.commit()

    async def list_by_koperasi(
        self,
        koperasi_ref: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        count_result = await self.session.execute(
            text("SELECT COUNT(*) FROM tanya_log WHERE koperasi_ref = :koperasi_ref"),
            {"koperasi_ref": koperasi_ref},
        )
        total = int(count_result.scalar_one())

        result = await self.session.execute(
            text(
                """
                SELECT * FROM tanya_log
                WHERE koperasi_ref = :koperasi_ref
                ORDER BY dibuat_pada DESC
                LIMIT :limit OFFSET :offset
                """
            ),
            {"koperasi_ref": koperasi_ref, "limit": limit, "offset": offset},
        )
        return [dict(row) for row in result.mappings().all()], total
