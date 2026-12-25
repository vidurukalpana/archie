from backend.export import to_markdown
from backend.knowledge import load_knowledge
from backend.llm import LLMError
from backend.models import SIGNALS, SignalAnalysis, TopAttributes
from backend.pipeline import recommend
from tests.fake_provider import FakeProvider, recommend_replies

REQUIREMENTS = "Students sit online exams."
WEIGHTS = TopAttributes(first="availability", second="security", third="scalability").to_weights()
SIGNALS_TRUE = SignalAnalysis(**{name: name == "request_response" for name in SIGNALS})


def report(replies) -> str:
    result = recommend(REQUIREMENTS, WEIGHTS, SIGNALS_TRUE, FakeProvider(replies), load_knowledge())
    return to_markdown(REQUIREMENTS, WEIGHTS, SIGNALS_TRUE, result, "llama3.2:1b", 1.0)


def test_report_contains_every_part():
    text = report(recommend_replies())
    for part in [
        REQUIREMENTS,
        "## Quality attributes and signals",
        "## Ranking",
        "## Recommendation:",
        "### Reasons",
        "## Runners-up",
        "```mermaid",
        "Model: llama3.2:1b",
        "Date:",
    ]:
        assert part in text


def test_failed_part_shows_not_available():
    replies = recommend_replies()
    replies[3] = LLMError("invalid reply twice")
    text = report(replies)
    assert "Not available" in text
    assert "## Errors" in text
