import pytest

from archie.knowledge import load_knowledge
from archie.scoring import rank_styles


def test_score_matches_hand_calculation():
    # Online exam case, Layered style:
    # (5*3 avail + 5*4 sec + 4*3 scal + 3*3 perf + 3*5 simp) / 20 = 71 / 20 = 3.55
    # + request_response 1 + small_team 0.5 = 5.05
    weights = {"availability": 5, "security": 5, "scalability": 4, "performance": 3, "simplicity": 3}
    signals = {"request_response": True, "small_team": True, "central_control": True}

    ranking = rank_styles(weights, signals, load_knowledge())
    layered = next(result for result in ranking if result.style_id == "layered")

    assert layered.rating_score == pytest.approx(3.55)
    assert layered.adjustments == {"request_response": 1, "small_team": 0.5}
    assert layered.score == pytest.approx(5.05)
