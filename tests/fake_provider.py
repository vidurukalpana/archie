"""Provider that returns prepared replies, so tests never need Ollama."""

from pydantic import BaseModel

from archie.llm import LLMProvider


class FakeProvider(LLMProvider):
    def __init__(self, replies: list[BaseModel | Exception]):
        self.replies = list(replies)

    def generate(self, system_prompt, user_prompt, reply_model):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
