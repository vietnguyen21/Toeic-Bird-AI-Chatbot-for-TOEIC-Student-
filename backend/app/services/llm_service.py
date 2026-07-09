import ollama
from backend.app.core.config import settings
import json
import logging
from typing import Union, Dict, Any

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.providers = [
            (
                ollama.Client(
                    host=settings.OLLAMA_CLOUD_HOST,
                    headers={'Authorization': f"Bearer {settings.OLLAMA_CLOUD_API_KEY}"} if settings.OLLAMA_CLOUD_API_KEY else {}
                ),
                settings.OLLAMA_CLOUD_MODEL,
                "Cloud1"
            ),
            (
                ollama.Client(
                    host=settings.OLLAMA_CLOUD2_HOST or settings.OLLAMA_CLOUD_HOST,
                    headers={'Authorization': f"Bearer {settings.OLLAMA_CLOUD2_API_KEY}"} if settings.OLLAMA_CLOUD2_API_KEY else {}
                ),
                settings.OLLAMA_CLOUD2_MODEL or settings.OLLAMA_CLOUD_MODEL,
                "Cloud2"
            ),
            (
                ollama.Client(host=settings.OLLAMA_LOCAL_HOST),
                settings.OLLAMA_LOCAL_MODEL,
                "Local"
            ),
        ]

    async def generate_answer(self, messages: list, mode: str = "auto", force_json: bool = False) -> tuple[Union[str, Dict[str, Any]], str]:
        logger.info(f"LLM request [{mode}]: {json.dumps(messages, ensure_ascii=False)[:500]}")

        last_error = None
        for client, model, source in self.providers:
            try:
                logger.info(f"Attempting {source} LLM: {model}")
                kwargs = {
                    "model": model,
                    "messages": messages,
                    "options": {
                        "temperature": settings.LLM_TEMPERATURE,
                        "num_predict": settings.LLM_MAX_TOKENS
                    }
                }
                if force_json:
                    kwargs["format"] = "json"

                response = client.chat(**kwargs)
                content = response['message']['content']

                logger.info(f"{source} LLM response: {content[:500]}")
                if force_json:
                    try:
                        return json.loads(content), source
                    except json.JSONDecodeError:
                        logger.warning(f"{source} LLM returned invalid JSON despite force_json=True, trying markdown extraction")
                        import re
                        m = re.search(r"```(?:json)?\s*(.*?)```", content, re.DOTALL)
                        if m:
                            try:
                                return json.loads(m.group(1)), source
                            except json.JSONDecodeError:
                                pass
                        raise ValueError(f"{source} LLM returned invalid JSON")

                return content, source

            except Exception as e:
                logger.warning(f"{source} LLM failed. Error: {e}")
                last_error = e

        logger.error(f"All LLM providers failed: {last_error}")
        return f"Error: All LLM providers are currently unavailable. {last_error}", "Error"

    def parse_llm_output(self, raw_text: str) -> dict:
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError:
            import re
            json_match = re.search(r"```json\s*(.*?)\s*```", raw_text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except json.JSONDecodeError:
                    pass
            return {
                "answer": raw_text,
                "structured_explanation": "No structured explanation provided.",
                "vocabulary": []
            }

llm_service = LLMService()
