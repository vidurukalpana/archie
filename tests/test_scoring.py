import pytest

from backend.knowledge import load_knowledge
from backend.scoring import (
    ScoringError,
    StyleScore,
    apply_close_call,
    rank_styles,
    reasons_behind,
    reasons_for,
)

EXAM_WEIGHTS = {"availability": 5, "security": 5, "scalability": 4, "performance": 3, "simplicity": 3}
EXAM_SIGNALS = {"request_response": True, "small_team": True}
CLOSE_WEIGHTS = {"interoperability": 5, "simplicity": 3}

# (system, weights, true signals, expected winner)
CASES = [
    (
        "online_exam",
        {"availability": 5, "security": 5, "scalability": 4, "performance": 3, "simplicity": 3},
        ["request_response", "small_team"],
        "layered",
    ),
    (
        "iot_monitoring",
        {"scalability": 5, "performance": 5, "availability": 4, "modifiability": 3},
        ["event_stream"],
        "event_driven",
    ),
    (
        "monthly_payroll",
        {"security": 5, "testability": 4, "simplicity": 4, "availability": 2},
        ["scheduled_batch", "small_team"],
        "batch_sequential",
    ),
    (
        "marketplace",
        {"scalability": 5, "availability": 5, "modifiability": 5},
        ["request_response", "independent_teams"],
        "microservices",
    ),
    (
        "bank_legacy",
        {"interoperability": 5, "security": 4, "modifiability": 4},
        ["request_response", "many_legacy_systems"],
        "soa",
    ),
    (
        "video_processing",
        {"modifiability": 5, "performance": 4, "testability": 3},
        ["processing_steps", "small_team"],
        "pipe_and_filter",
    ),
    (
        "file_sharing",
        {"availability": 5, "scalability": 4, "performance": 3},
        ["no_central_server"],
        "peer_to_peer",
    ),
]


def style(style_id: str, score: float, simplicity: int) -> StyleScore:
    return StyleScore(
        style_id=style_id, name=style_id, rating_score=score,
        adjustments={}, score=score, simplicity=simplicity,
    )


def test_score_matches_hand_calculation():
    # Online exam case, Layered style:
    # (5*3 avail + 5*4 sec + 4*3 scal + 3*3 perf + 3*5 simp) / 20 = 71 / 20 = 3.55
    # + request_response 1 + small_team 0.5 = 5.05
    ranking = rank_styles(EXAM_WEIGHTS, EXAM_SIGNALS, load_knowledge())
    layered = next(result for result in ranking.styles if result.style_id == "layered")

    assert layered.rating_score == pytest.approx(3.55)
    assert layered.adjustments == {"request_response": 1, "small_team": 0.5}
    assert layered.score == pytest.approx(5.05)


def test_close_call_puts_simpler_style_first():
    # SOA scores 3.875 and Layered 3.75; Layered is simpler (5 vs 2)
    ranking = rank_styles(CLOSE_WEIGHTS, {}, load_knowledge())
    assert ranking.close_call
    assert [s.style_id for s in ranking.styles[:2]] == ["layered", "soa"]


def test_difference_below_limit_is_close_call():
    ranking = apply_close_call([style("complex", 5.0, 2), style("simple", 4.85, 4)])
    assert ranking.close_call
    assert ranking.styles[0].style_id == "simple"


def test_difference_above_limit_is_not_close_call():
    ranking = apply_close_call([style("complex", 5.0, 2), style("simple", 4.7, 4)])
    assert not ranking.close_call
    assert ranking.styles[0].style_id == "complex"


def test_reasons_behind_name_the_signal_that_decided():
    knowledge = load_knowledge()
    weights = {"security": 5, "testability": 4, "simplicity": 4, "availability": 2}
    signals = {"scheduled_batch": True, "small_team": True}
    batch, layered = rank_styles(weights, signals, knowledge).styles[:2]
    assert reasons_behind(batch, layered, weights, knowledge)[0].startswith("Work runs in scheduled batches")


def test_reasons_behind_a_close_call_give_simplicity_only():
    knowledge = load_knowledge()
    layered, soa = rank_styles(CLOSE_WEIGHTS, {}, knowledge).styles[:2]
    reasons = reasons_behind(layered, soa, CLOSE_WEIGHTS, knowledge)
    assert len(reasons) == 1 and "simpler" in reasons[0]


def test_reasons_for_winner_use_true_signals_and_strong_ratings():
    knowledge = load_knowledge()
    layered = rank_styles(EXAM_WEIGHTS, EXAM_SIGNALS, knowledge).styles[0]
    reasons = reasons_for(layered, EXAM_WEIGHTS, knowledge)
    assert len(reasons) == 3
    assert "Users send requests" in reasons[0] and "small development team" in reasons[1]
    assert reasons[2].startswith("Security")  # weight 5, rated 4; availability is only rated 3


@pytest.mark.parametrize(
    "weights, signals, expected_winner",
    [case[1:] for case in CASES],
    ids=[case[0] for case in CASES],
)
def test_expected_winner(weights, signals, expected_winner):
    ranking = rank_styles(weights, dict.fromkeys(signals, True), load_knowledge())
    assert ranking.styles[0].style_id == expected_winner


def test_peer_to_peer_needs_the_no_central_server_signal():
    weights = {"availability": 5, "scalability": 5}
    ranking = rank_styles(weights, {}, load_knowledge())
    assert "peer_to_peer" not in [s.style_id for s in ranking.styles[:2]]


def test_all_zero_weights_raise_error():
    with pytest.raises(ScoringError, match="All weights are 0"):
        rank_styles(dict.fromkeys(["security", "simplicity"], 0), {}, load_knowledge())
