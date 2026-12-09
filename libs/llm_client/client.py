import time
import json
import logging
import random
import asyncio
import urllib.error
from typing import Dict, Any, Optional, Type
from pydantic import BaseModel, ValidationError

from .config import config
from .sanitizer import strip_contact_info, INJECTION_GUARD_SYSTEM_PROMPT
from .cache import (
    compute_cache_key,
    get_cached_response,
    set_cached_response,
    get_daily_requests,
    increment_daily_requests,
)
from .adapters.base import BaseLLMAdapter
from .adapters.gemini import GeminiAdapter
from .adapters.groq import GroqAdapter
from .adapters.openrouter import OpenRouterAdapter
from .adapters.ollama import OllamaAdapter
from .adapters.mock import MockAdapter

logger = logging.getLogger("llm_client")


class LLMClient:
    def __init__(self):
        self.adapters: Dict[str, BaseLLMAdapter] = {
            "gemini": GeminiAdapter(api_key=config.gemini_api_key),
            "groq": GroqAdapter(api_key=config.groq_api_key),
            "openrouter": OpenRouterAdapter(api_key=config.openrouter_api_key),
            "ollama": OllamaAdapter(base_url=config.ollama_base_url),
            "mock": MockAdapter(),
        }

    async def generate(
        self,
        task: str,
        prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        pydantic_model: Optional[Type[BaseModel]] = None,
        use_cache: bool = True,
    ) -> Dict[str, Any]:
        """
        FR-LLM-1: Main entrypoint.
        Executes request with provider fallback, validation, caching, and prompt-injection defense.
        """
        # Privacy: Strip contact info before prompting or caching (FR-LLM-4, Privacy section)
        safe_prompt = strip_contact_info(prompt)
        combined_system = f"{INJECTION_GUARD_SYSTEM_PROMPT}\n{system_prompt or ''}".strip()

        schema_hash = json.dumps(schema or {}, sort_keys=True)
        cache_key = compute_cache_key(task, safe_prompt, schema_hash)

        if use_cache:
            cached = get_cached_response(cache_key)
            if cached is not None:
                # Validate cached content against pydantic if requested
                if pydantic_model:
                    try:
                        pydantic_model.model_validate(cached)
                        return cached
                    except ValidationError:
                        pass
                else:
                    return cached

        # Attempt providers in configured fallback order (FR-LLM-2, FR-LLM-3)
        total_attempts = 0
        last_error = None

        for provider_name in config.provider_order:
            adapter = self.adapters.get(provider_name)
            if not adapter or not adapter.is_configured():
                continue

            # FR-LLM-7: Daily limit check (stop using provider at 90% of configured daily limit)
            limit = config.daily_limits.get(provider_name, 999999)
            current_usage = get_daily_requests(provider_name)
            if current_usage >= (0.90 * limit) and provider_name != "mock":
                logger.warning(
                    f"Provider {provider_name} reached 90% daily budget ({current_usage}/{limit}), bypassing."
                )
                continue

            # Retries per provider (at most 2 retries with jittered backoff, at most 4 attempts total)
            provider_retries = 0
            while provider_retries <= config.max_retries_per_provider:
                if total_attempts >= config.max_total_attempts:
                    break

                total_attempts += 1
                start_time = time.time()
                status = "success"
                tokens = 0

                try:
                    raw_result, tokens = await adapter.generate(
                        prompt=safe_prompt,
                        system_prompt=combined_system,
                        schema=schema,
                        temperature=temperature,
                        timeout=config.request_timeout_seconds,
                        task=task,
                    )

                    # Validation (FR-LLM-5)
                    validated_dict = raw_result
                    if pydantic_model:
                        try:
                            validated_obj = pydantic_model.model_validate(raw_result)
                            validated_dict = validated_obj.model_dump()
                        except ValidationError as ve:
                            # 1 repair attempt
                            logger.info(f"Pydantic validation failed on {provider_name}. Attempting 1 repair.")
                            repair_prompt = f"The following JSON did not match the expected schema:\n{json.dumps(raw_result)}\nValidation error:\n{str(ve)}\nPlease fix the JSON and return only valid JSON."
                            repaired_raw, rep_tokens = await adapter.generate(
                                prompt=repair_prompt,
                                system_prompt=combined_system,
                                schema=schema,
                                temperature=0.1,
                                timeout=15.0,
                            )
                            tokens += rep_tokens
                            validated_obj = pydantic_model.model_validate(repaired_raw)
                            validated_dict = validated_obj.model_dump()

                    # FR-LLM-6: Log metadata without sensitive prompt content
                    latency_ms = int((time.time() - start_time) * 1000)
                    self._log_usage(
                        provider=adapter.name,
                        model=adapter.model_name,
                        task=task,
                        latency_ms=latency_ms,
                        tokens=tokens,
                        status="success",
                    )

                    # Update daily usage counter (FR-LLM-7)
                    increment_daily_requests(provider_name)

                    # Cache successful result (FR-LLM-4)
                    if use_cache:
                        set_cached_response(cache_key, validated_dict)

                    return validated_dict

                except Exception as e:
                    latency_ms = int((time.time() - start_time) * 1000)
                    status = f"error: {type(e).__name__}"
                    self._log_usage(
                        provider=adapter.name,
                        model=adapter.model_name,
                        task=task,
                        latency_ms=latency_ms,
                        tokens=0,
                        status=status,
                    )
                    last_error = e
                    provider_retries += 1

                    # Never waste user time retrying non-transient HTTP 4xx auth/bad-request errors
                    if isinstance(e, urllib.error.HTTPError) and e.code in (
                        400,
                        401,
                        403,
                        404,
                    ):
                        break

                    if provider_retries <= config.max_retries_per_provider:
                        # Compact jittered exponential backoff (0.2s - 0.6s)
                        sleep_time = (0.2 * provider_retries) + random.uniform(0.05, 0.2)
                        await asyncio.sleep(sleep_time)

        # Fallback to mock adapter if all upstream failed or keys weren't provided
        mock_adapter = self.adapters["mock"]
        try:
            res, _ = await mock_adapter.generate(
                prompt=safe_prompt,
                system_prompt=combined_system,
                schema=schema,
                task=task,
            )
            if pydantic_model:
                return pydantic_model.model_validate(res).model_dump()
            return res
        except Exception:
            raise RuntimeError(f"All LLM providers in fallback chain failed. Last error: {last_error}")

    def _log_usage(
        self,
        provider: str,
        model: str,
        task: str,
        latency_ms: int,
        tokens: int,
        status: str,
    ):
        """
        FR-LLM-6: Log provider, model, task, latency, token counts, and status.
        Never log prompt or resume content.
        """
        log_payload = {
            "provider": provider,
            "model": model,
            "task": task,
            "latency_ms": latency_ms,
            "tokens": tokens,
            "status": status,
            "timestamp": time.time(),
        }
        logger.info(f"LLM_USAGE: {json.dumps(log_payload)}")


# Singleton instance
default_llm_client = LLMClient()
