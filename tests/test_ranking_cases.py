"""The six test cases from guide section 5.4, using the real knowledge files."""

import pytest

from archie.knowledge import load_knowledge
from archie.scoring import ScoringError, rank_styles

CASES = [
    (
        "online_exam",
        {"availability": 5, "security": 5, "scalability": 4, "performance": 3, "simplicity": 3},
        ["request_response", "small_team", "central_control"],
        "layered",
    ),
    (
        "iot_monitoring",
        {"scalability": 5, "performance": 5, "availability": 4, "modifiability": 3},
        ["event_stream", "central_control"],
        "event_driven",
    ),
    (
        "monthly_payroll",
        {"security": 5, "testability": 4, "simplicity": 4, "availability": 2},
        ["scheduled_batch", "small_team", "central_control"],
        "batch_sequential",
    ),
    (
        "marketplace",
        {"scalability": 5, "availability": 5, "modifiability": 5},
        ["request_response", "independent_teams", "central_control"],
        "microservices",
    ),
    (
        "bank_legacy",
        {"interoperability": 5, "security": 4, "modifiability": 4},
        ["request_response", "many_legacy_systems", "central_control"],
        "soa",
    ),
    (
        "plugin_editor",
        {"modifiability": 5, "testability": 3, "simplicity": 3},
        ["third_party_plugins"],
        "microkernel",
    ),
]


@pytest.mark.parametrize(
    "weights, signals, expected_winner",
    [case[1:] for case in CASES],
    ids=[case[0] for case in CASES],
)
def test_expected_winner(weights, signals, expected_winner):
    ranking = rank_styles(weights, dict.fromkeys(signals, True), load_knowledge())
    assert ranking.styles[0].style_id == expected_winner


def test_online_exam_is_close_call_with_modular_monolith():
    weights, signals = CASES[0][1], CASES[0][2]
    ranking = rank_styles(weights, dict.fromkeys(signals, True), load_knowledge())
    assert ranking.close_call
    assert ranking.styles[1].style_id == "modular_monolith"


def test_all_zero_weights_raise_error():
    with pytest.raises(ScoringError, match="All weights are 0"):
        rank_styles(dict.fromkeys(["security", "simplicity"], 0), {}, load_knowledge())
