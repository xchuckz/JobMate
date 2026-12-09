import json
import os
import urllib.request
import urllib.error
import asyncio
from typing import Tuple, Dict, Any, Optional
from .base import BaseLLMAdapter


class OpenRouterAdapter(BaseLLMAdapter):
    def __init__(self, api_key: str, model_name: Optional[str] = None):
        super().__init__(
            "openrouter",
            model_name or os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
        )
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
        **kwargs,
    ) -> Tuple[Dict[str, Any], int]:
        if not self.is_configured():
            raise ValueError("OpenRouter API key is not configured.")

        url = "https://openrouter.ai/api/v1/chat/completions"
        messages = [
            {
                "role": "system",
                "content": system_prompt + "\nRespond with valid RFC 8259 JSON only.",
            },
            {"role": "user", "content": prompt},
        ]

        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "HTTP-Referer": "https://github.com/career-platform",
                "X-Title": "Career Platform",
            },
        )

        def _do_request():
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)

        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(None, _do_request)

        choices = res.get("choices", [])
        if not choices:
            raise RuntimeError(f"OpenRouter returned no choices: {res}")

        content = choices[0].get("message", {}).get("content", "")
        clean_text = content.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]

        parsed = json.loads(clean_text.strip())
        tokens = res.get("usage", {}).get("total_tokens", 0)
        return parsed, tokens
