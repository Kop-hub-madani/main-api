from app.schemas.setoran import ParsedDeposit
from app.services.catalog import CatalogService
from app.services.gemini_client import GeminiClient


class VoiceDepositService:
    def __init__(
        self,
        gemini: GeminiClient | None = None,
        catalog: CatalogService | None = None,
    ) -> None:
        self.gemini = gemini or GeminiClient()
        self.catalog = catalog or CatalogService()

    async def process_voice(
        self,
        audio_bytes: bytes,
        mime_type: str,
        fallback_text: str | None = None,
    ) -> ParsedDeposit:
        raw = await self.gemini.transcribe_and_extract_deposit(
            audio_bytes, mime_type, fallback_text
        )
        komoditas = self.catalog.normalize_komoditas(str(raw.get("komoditas", "")))
        satuan = self.catalog.normalize_satuan(komoditas, raw.get("satuan"))
        return ParsedDeposit(
            komoditas=komoditas,
            jumlah=float(raw.get("jumlah", 0)),
            satuan=satuan,
            intent="setoran",
            confidence=float(raw.get("confidence", 0.5)),
            transcript=str(raw.get("transcript", fallback_text or "")),
        )
