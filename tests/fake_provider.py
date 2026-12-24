"""Provider that returns prepared replies, so tests never need Ollama."""

from pydantic import BaseModel

from archie.llm import LLMProvider
from archie.models import Design, Justification, RunnerUpExplanation


class FakeProvider(LLMProvider):
    def __init__(self, replies: list[BaseModel | Exception]):
        self.replies = list(replies)

    def generate(self, system_prompt, user_prompt, reply_model):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def recommend_replies() -> list[BaseModel]:
    """Valid replies for one recommend() call, in the order it asks for them."""
    return [
        Justification(reasons=["Fits a small team"], trade_offs=["One unit"], risks=["Load peaks"]),
        RunnerUpExplanation(style="wrong_id", why_not_chosen="Less simple."),
        RunnerUpExplanation(style="wrong_id", why_not_chosen="Data must stay on site."),
        Design(
            components=[
                {"name": "Exam pages", "responsibility": "Show exams"},
                {"name": "Exam database", "responsibility": "Store answers"},
            ],
            connections=[{"source": "Exam pages", "target": "Exam database", "label": "answers"}],
        ),
    ]
