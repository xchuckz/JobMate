import os
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class LLMConfig:
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    openrouter_api_key: str = field(default_factory=lambda: os.getenv("OPENROUTER_API_KEY", ""))
    ollama_base_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    redis_url: str = field(
        default_factory=lambda: os.getenv("REDIS_URL", os.getenv("VALKEY_URL", "redis://localhost:6379/0"))
    )

    # Configurable fallback order
    provider_order: List[str] = field(
        default_factory=lambda: [
            p.strip().lower()
            for p in os.getenv("LLM_PROVIDER_ORDER", "gemini,groq,openrouter,ollama,mock").split(",")
            if p.strip()
        ]
    )

    # Daily request limits (FR-LLM-7)
    daily_limits: Dict[str, int] = field(
        default_factory=lambda: {
            "gemini": int(os.getenv("LIMIT_GEMINI", "1500")),
            "groq": int(os.getenv("LIMIT_GROQ", "14400")),
            "openrouter": int(os.getenv("LIMIT_OPENROUTER", "200")),
            "ollama": int(os.getenv("LIMIT_OLLAMA", "999999")),
            "mock": 999999,
        }
    )

    request_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT", "10.0"))
    max_retries_per_provider: int = int(os.getenv("LLM_MAX_RETRIES", "1"))
    max_total_attempts: int = int(os.getenv("LLM_MAX_ATTEMPTS", "4"))
    cache_ttl_seconds: int = 7 * 24 * 3600  # 7 days


config = LLMConfig()
