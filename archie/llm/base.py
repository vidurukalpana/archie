"""The interface that every LLM provider follows.

The rest of Archie only talks to this interface, never to Ollama directly.
To support another model service later, write a new class that follows
LLMProvider; nothing else in the app has to change.
"""

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

# Stands for whichever reply model is passed in (for example AttributeAnalysis),
# so the return type matches it.
ReplyModel = TypeVar("ReplyModel", bound=BaseModel)


class LLMError(Exception):
    """Raised when the model cannot be reached or gives no valid reply.

    The message is written for the user, so the app can show it as it is.
    """


class LLMProvider(ABC):
    """Asks a language model a question and returns checked, structured data."""

    # How many retries the last generate() call needed (0 or 1).
    # The model check script reads this.
    last_retry_count: int = 0

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        reply_model: type[ReplyModel],
    ) -> ReplyModel:
        """Send the prompts and return the reply as an instance of reply_model."""
