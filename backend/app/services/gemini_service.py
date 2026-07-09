import base64
import logging
from typing import Optional
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = "gemini-2.0-flash-lite"
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    async def generate_caption(self, image_data: bytes, mime_type: str) -> Optional[str]:
        import httpx

        if not self.api_key:
            logger.warning("GEMINI_API_KEY not configured")
            return None

        b64 = base64.b64encode(image_data).decode("utf-8")

        url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "contents": [{
                "parts": [
                    {"inline_data": {"mime_type": mime_type, "data": b64}},
                    {"text": "Describe this image in English in 2-3 sentences. Focus on visible objects, text, people, actions, and setting. Be specific and factual."}
                ]
            }]
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()

            candidates = data.get("candidates", [])
            if not candidates:
                logger.warning("Gemini returned no candidates")
                return None

            text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            logger.info(f"Gemini caption: {text[:200]}")
            return text.strip() or None

        except Exception as e:
            logger.error(f"Gemini caption failed: {e}")
            return None

gemini_service = GeminiService()
