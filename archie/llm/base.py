"""Interface for all LLM providers. New providers subclass LLMProvider."""

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

ReplyModel = TypeVar("ReplyModel", bound=BaseModel)


class LLMError(Exception):
    """Model unreachable or no valid reply. The message is shown to the user."""


class NotRunningError(LLMError):
    """The model service cannot be reached."""


class ModelNotInstalledError(LLMError):
    def __init__(self, message: str, model: str):
        super().__init__(message)
        self.model = model


class LLMProvider(ABC):
    # Retries used by the last generate() call (0 or 1)
    last_retry_count: int = 0

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        reply_model: type[ReplyModel],
    ) -> ReplyModel:
        """Return the model's reply as a validated instance of reply_model."""
