from abc import ABC, abstractmethod
from typing import Tuple, Dict, Any, Optional


class BaseLLMAdapter(ABC):
    def __init__(self, name: str, model_name: str):
        self.name = name
        self.model_name = model_name

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if this adapter has the required API key or endpoint configured."""
        pass

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str,
        schema: Optional[Dict[str, Any]] = None,
        temperature: float = 0.7,
        timeout: float = 30.0,
        task: str = "",
    ) -> Tuple[Dict[str, Any], int]:
        """
        Execute request against the provider.
        Returns a tuple: (parsed_json_dict, estimated_or_actual_token_count).
        Raises an exception on failure (timeout, HTTP error, invalid format).
        """
        pass
