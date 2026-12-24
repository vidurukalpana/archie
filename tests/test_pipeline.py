from archie.knowledge import load_knowledge
from archie.llm import LLMError
from archie.models import SIGNALS, AttributeAnalysis, SignalAnalysis, TopAttributes
from archie.pipeline import analyse, recommend, top_attributes
from tests.fake_provider import FakeProvider, recommend_replies

REQUIREMENTS = "Students sit online exams."
EXAM_SIGNALS = SignalAnalysis(
    **{name: name in ("request_response", "small_team", "central_control") for name in SIGNALS}
)


def test_normal_run():
    provider = FakeProvider(
        [TopAttributes(first="availability", second="security", third="scalability"), EXAM_SIGNALS]
        + recommend_replies()
    )
    analysis = analyse(REQUIREMENTS, provider)
    result = recommend(REQUIREMENTS, analysis.weights, analysis.signals, provider, load_knowledge())

    assert analysis.weights.availability == 5
    assert result.ranking.styles[0].style_id == "layered"
    assert result.justification is not None and result.design is not None
    # Runner-up ids come from the ranking, not from the model's reply
    assert [r.style for r in result.runner_ups] == ["modular_monolith", "serverless"]
    assert result.errors == []


def test_weights_edited_by_user_change_the_winner():
    weights = AttributeAnalysis(
        performance=0, scalability=0, availability=0, security=0,
        modifiability=5, testability=3, interoperability=0, simplicity=3,
    )
    signals = SignalAnalysis(**{name: name == "third_party_plugins" for name in SIGNALS})
    result = recommend(REQUIREMENTS, weights, signals, FakeProvider(recommend_replies()), load_knowledge())
    assert result.ranking.styles[0].style_id == "microkernel"


def test_failed_explanation_keeps_the_rest():
    replies = recommend_replies()
    replies[1] = LLMError("Ollama is not running.")
    weights = TopAttributes(first="availability", second="security", third="scalability").to_weights()
    result = recommend(REQUIREMENTS, weights, EXAM_SIGNALS, FakeProvider(replies), load_knowledge())

    assert result.ranking.styles[0].style_id == "layered"
    assert result.runner_ups[0] is None
    assert result.runner_ups[1] is not None
    assert result.design is not None
    assert len(result.errors) == 1 and "Ollama is not running" in result.errors[0]


def test_top_attributes_include_ties_with_the_third():
    weights = AttributeAnalysis(
        performance=3, scalability=0, availability=5, security=4,
        modifiability=3, testability=0, interoperability=0, simplicity=1,
    )
    assert top_attributes(weights) == ["availability", "security", "performance", "modifiability"]
