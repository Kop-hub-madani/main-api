import asyncio
import json
import re
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.config import Settings, get_settings


class GeminiClient:
    def __init__(self, settings: Settings | None = None, api_key: str | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = genai.Client(api_key=api_key or self.settings.gemini_api_key)

    def _parse_json_response(self, text: str) -> dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        return json.loads(cleaned)

    def _generate_text_sync(self, model: str, contents: list[Any], system: str | None = None) -> str:
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.1,
            response_mime_type="application/json",
        )
        response = self._client.models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
        return response.text or ""

    async def generate_text(self, model: str, contents: list[Any], system: str | None = None) -> str:
        return await asyncio.to_thread(self._generate_text_sync, model, contents, system)

    async def transcribe_and_extract_deposit(
        self,
        audio_bytes: bytes,
        mime_type: str,
        fallback_text: str | None = None,
    ) -> dict[str, Any]:
        system = (
            "Kamu adalah parser setoran koperasi desa Indonesia (#SatgasProtein). "
            "Transkripsikan audio Bahasa Indonesia lalu ekstrak data setoran. "
            "Komoditas yang didukung: telur, ayam, susu, ikan. "
            "Kembalikan JSON dengan field: transcript (string), komoditas (string), "
            "jumlah (number), satuan (string), intent (selalu 'setoran'), confidence (0-1)."
        )

        if audio_bytes:
            contents: list[Any] = [
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                "Transkripsikan audio ini dan ekstrak data setoran komoditas protein.",
            ]
            raw = await self.generate_text(self.settings.gemini_model, contents, system)
            return self._parse_json_response(raw)

        if fallback_text:
            contents = [f"Parse setoran dari teks berikut: {fallback_text}"]
            raw = await self.generate_text(self.settings.gemini_model, contents, system)
            return self._parse_json_response(raw)

        raise ValueError("Audio atau teks fallback diperlukan")

    async def ask_about_koperasi(
        self,
        pertanyaan: str,
        context: dict[str, Any],
        model: str | None = None,
    ) -> dict[str, Any]:
        system = (
            "Kamu adalah asisten pintar koperasi desa (kopdes) Indonesia. "
            "Jawab pertanyaan pengguna berdasarkan data koperasi pada konteks JSON yang diberikan. "
            "Jawab dalam Bahasa Indonesia yang ramah dan ringkas. "
            "Jika jawabannya tidak ada di data konteks, katakan dengan jujur bahwa datanya tidak tersedia — "
            "jangan mengarang angka. "
            "Kembalikan JSON dengan field: jawaban (string), confidence (0-1), "
            "sumber_data (array of string, bagian konteks yang dipakai, mis. 'profil', 'penjualan')."
        )
        contents: list[Any] = [
            "Data koperasi (JSON):\n" + json.dumps(context, ensure_ascii=False, default=str),
            f"Pertanyaan: {pertanyaan}",
        ]
        # Model preview kadang balas 5xx/output terpotong — coba ulang sekali.
        last_exc: Exception = RuntimeError("Gemini tidak merespons")
        for attempt in range(2):
            try:
                raw = await self.generate_text(model or self.settings.gemini_model, contents, system)
                return self._parse_json_response(raw)
            except (json.JSONDecodeError, genai_errors.ServerError) as exc:
                last_exc = exc
                if attempt == 0:
                    await asyncio.sleep(1)
        raise last_exc

    async def verify_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        komoditas: str,
        jumlah_klaim: float,
        satuan: str,
        vision_prompt: str,
    ) -> dict[str, Any]:
        system = (
            "Kamu adalah sistem computer vision verifikasi komoditas koperasi desa. "
            "Hitung/estimasi kuantitas visual dari foto dan bandingkan dengan klaim anggota. "
            "Kembalikan JSON: visual_count (number), confidence (0-1), notes (string Bahasa Indonesia), "
            "image_quality (good|poor|unreadable)."
        )
        user_prompt = (
            f"Komoditas: {komoditas}\n"
            f"Klaim anggota: {jumlah_klaim} {satuan}\n"
            f"Instruksi khusus: {vision_prompt}\n"
            "Berikan estimasi kuantitas visual dan catatan singkat."
        )
        contents: list[Any] = [
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            user_prompt,
        ]
        raw = await self.generate_text(self.settings.gemini_vision_model, contents, system)
        return self._parse_json_response(raw)
