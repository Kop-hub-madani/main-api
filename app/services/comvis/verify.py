from app.config import get_settings
from app.schemas.setoran import VerificationStatus, VerifyResponse
from app.services.commodities import VISION_PROMPTS
from app.services.gemini_client import GeminiClient


class ImageVerificationService:
    def __init__(self, gemini: GeminiClient | None = None) -> None:
        self.gemini = gemini or GeminiClient()
        self.settings = get_settings()

    def _resolve_status(
        self,
        visual_count: float,
        jumlah_klaim: float,
        confidence: float,
        image_quality: str,
    ) -> VerificationStatus:
        if image_quality == "unreadable" or confidence < self.settings.min_confidence:
            return VerificationStatus.PENDING_REVIEW

        if jumlah_klaim <= 0:
            return VerificationStatus.PENDING_REVIEW

        diff_ratio = abs(visual_count - jumlah_klaim) / jumlah_klaim
        if diff_ratio <= self.settings.verification_tolerance:
            return VerificationStatus.MATCH
        if image_quality == "poor":
            return VerificationStatus.PENDING_REVIEW
        return VerificationStatus.MISMATCH

    async def verify(
        self,
        image_bytes: bytes,
        mime_type: str,
        komoditas: str,
        jumlah_klaim: float,
        satuan: str,
    ) -> VerifyResponse:
        prompt = VISION_PROMPTS.get(
            komoditas,
            "Estimasi kuantitas komoditas protein yang terlihat pada foto.",
        )
        raw = await self.gemini.verify_image(
            image_bytes, mime_type, komoditas, jumlah_klaim, satuan, prompt
        )
        visual_count = float(raw.get("visual_count", 0))
        confidence = float(raw.get("confidence", 0))
        image_quality = str(raw.get("image_quality", "good"))
        status = self._resolve_status(visual_count, jumlah_klaim, confidence, image_quality)
        return VerifyResponse(
            visual_count=visual_count,
            status=status,
            confidence=confidence,
            notes=str(raw.get("notes", "")),
        )
