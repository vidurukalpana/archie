"""The LLM provider for a local Ollama server."""

import ollama
from pydantic import ValidationError

from archie.llm.base import LLMError, LLMProvider, ReplyModel


class OllamaProvider(LLMProvider):
    """Sends prompts to Ollama and checks each reply with Pydantic."""

    def __init__(self, model: str, temperature: float, num_ctx: int, keep_alive: str):
        self.model = model
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.keep_alive = keep_alive
        self.client = ollama.Client()

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        reply_model: type[ReplyModel],
    ) -> ReplyModel:
        self.last_retry_count = 0
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # First try.
        reply_text = self._chat(messages, reply_model)
        try:
            return reply_model.model_validate_json(reply_text)
        except ValidationError as error:
            first_error = error

        # One retry: show the model its reply and what was wrong with it.
        self.last_retry_count = 1
        messages.append({"role": "assistant", "content": reply_text})
        messages.append(
            {
                "role": "user",
                "content": "Your reply was not valid: "
                + describe_errors(first_error)
                + ". Reply again with JSON that follows the schema exactly.",
            }
        )
        reply_text = self._chat(messages, reply_model)
        try:
            return reply_model.model_validate_json(reply_text)
        except ValidationError as error:
            raise LLMError(
                f"The model '{self.model}' gave an invalid reply twice "
                f"({reply_model.__name__}): {describe_errors(error)}"
            ) from None

    def _chat(self, messages: list[dict], reply_model: type[ReplyModel]) -> str:
        """Make one call to Ollama and return the reply text."""
        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                # The JSON schema makes Ollama reply in the shape of reply_model.
                format=reply_model.model_json_schema(),
                options={"temperature": self.temperature, "num_ctx": self.num_ctx},
                keep_alive=self.keep_alive,
            )
        except ConnectionError:
            raise LLMError(
                "Ollama is not running. Start the Ollama app "
                "(or run 'ollama serve' in a terminal) and try again."
            ) from None
        except ollama.ResponseError as error:
            if error.status_code == 404:
                raise LLMError(
                    f"The model '{self.model}' is not installed. "
                    f"Install it with: ollama pull {self.model}"
                ) from None
            raise LLMError(f"Ollama returned an error: {error.error}") from None
        return response.message.content or ""


def describe_errors(error: ValidationError) -> str:
    """Turn a Pydantic error into one short line, e.g. 'security: must be <= 5'."""
    parts = []
    for item in error.errors():
        place = ".".join(str(part) for part in item["loc"]) or "reply"
        parts.append(f"{place}: {item['msg']}")
    return "; ".join(parts)
