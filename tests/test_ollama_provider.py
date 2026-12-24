from types import SimpleNamespace

import httpx
import pytest
from pydantic import BaseModel

from archie.llm import LLMError, OllamaProvider


class Answer(BaseModel):
    answer: str


def make_provider(replies: list[str | Exception]) -> OllamaProvider:
    """Ollama provider whose network call returns the given replies in order."""
    provider = OllamaProvider("llama3.2:1b", 0.2, 4096, "5m", num_predict=1024, timeout=120)

    def fake_chat(**kwargs):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(message=SimpleNamespace(content=reply))

    provider.client.chat = fake_chat
    return provider


def test_valid_first_reply():
    provider = make_provider(['{"answer": "Paris"}'])
    assert provider.generate("system", "user", Answer).answer == "Paris"
    assert provider.last_retry_count == 0


def test_invalid_then_valid_reply_uses_one_retry():
    provider = make_provider(['{"wrong": 1}', '{"answer": "Paris"}'])
    assert provider.generate("system", "user", Answer).answer == "Paris"
    assert provider.last_retry_count == 1


def test_invalid_reply_twice_raises_error():
    provider = make_provider(["not json", '{"wrong": 1}'])
    with pytest.raises(LLMError, match="invalid reply twice"):
        provider.generate("system", "user", Answer)


def test_ollama_not_running_raises_clear_error():
    provider = make_provider([ConnectionError()])
    with pytest.raises(LLMError, match="Ollama is not running"):
        provider.generate("system", "user", Answer)


def test_slow_reply_raises_clear_error():
    provider = make_provider([httpx.ReadTimeout("timed out")])
    with pytest.raises(LLMError, match="longer than 120 seconds"):
        provider.generate("system", "user", Answer)
