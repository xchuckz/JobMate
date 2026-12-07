import json
import urllib.request
import urllib.error
import asyncio
from typing import Tuple, Dict, Any, Optional
from .base import BaseLLMAdapter

class OllamaAdapter(BaseLLMAdapter):
    def __init__(self, base_url: str = "http://localhost:11434", model_name: str = "llama3.2"):
        super().__init__("ollama", model_name)
        self.base_url = base_url.rstrip("/")

    def is_configured(self) -> bool:
        # Only configured if OLLAMA_ENABLED=true or OLLAMA_API_KEY / host explicitly enabled
        import os
        return os.getenv("OLLAMA_ENABLED", "false").lower() in ("true", "1", "yes")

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
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system": system_prompt + "\nOutput strictly valid JSON.",
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature}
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

        response_str = res.get("response", "{}")
        clean_text = response_str.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]

        parsed = json.loads(clean_text.strip())
        tokens = res.get("eval_count", 0) + res.get("prompt_eval_count", 0)
        return parsed, tokens
