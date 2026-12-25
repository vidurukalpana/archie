from backend.knowledge import load_knowledge
from backend.llm import LLMError
from backend.models import SIGNALS, AttributeAnalysis, SignalAnalysis, TopAttributes
from backend.pipeline import analyse, recommend, top_attributes
from backend.prompts import (
    attribute_prompts,
    design_prompts,
    runner_up_prompts,
    signal_prompts,
    winner_prompts,
)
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
    assert len(result.runner_ups) == 2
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


def test_prompts_contain_the_requirements_and_reasons():
    winner, runner_up = load_knowledge().styles[:2]
    reasons = ["It is simpler."]
    for _, user in [
        attribute_prompts(REQUIREMENTS),
        signal_prompts(REQUIREMENTS),
        design_prompts(REQUIREMENTS, winner),
        winner_prompts(REQUIREMENTS, reasons, winner),
    ]:
        assert REQUIREMENTS in user
    assert reasons[0] in winner_prompts(REQUIREMENTS, reasons, winner)[1]
    assert reasons[0] in runner_up_prompts(winner, runner_up, reasons)[1]
