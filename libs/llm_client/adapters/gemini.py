import json
import os
import urllib.request
import urllib.error
import asyncio
from typing import Tuple, Dict, Any, Optional
from .base import BaseLLMAdapter

class GeminiAdapter(BaseLLMAdapter):
    def __init__(self, api_key: str, model_name: Optional[str] = None):
        super().__init__("gemini", model_name or os.getenv("GEMINI_MODEL", "gemini-2.0-flash"))
        self.api_key = api_key

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    async def generate(
        self,
        prompt: str,
        system_prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        temperature: float = 0.7,
        timeout: float = 30.0,
        task: str = "",
        **kwargs
    ) -> Tuple[Dict[str, Any], int]:
        if not self.is_configured():
            raise ValueError("Gemini API key is not configured.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        
        system_instruction = {"parts": [{"text": system_prompt}]}
        contents = [{"parts": [{"text": prompt}]}]
        
        generation_config: Dict[str, Any] = {
            "temperature": temperature,
            "responseMimeType": "application/json"
        }
        if schema:
            generation_config["responseSchema"] = schema

        payload = {
            "systemInstruction": system_instruction,
            "contents": contents,
            "generationConfig": generation_config
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"}
        )

        def _do_request():
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)

        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(None, _do_request)

        # Parse candidates
        candidates = res.get("candidates", [])
        if not candidates:
            raise RuntimeError(f"Gemini returned no candidates: {res}")
        
        part_text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        # Remove markdown fences if model included them
        clean_text = part_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]

        parsed = json.loads(clean_text.strip())
        tokens = res.get("usageMetadata", {}).get("totalTokenCount", 0)
        return parsed, tokens
