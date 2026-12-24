import pytest

from archie.knowledge import load_knowledge
from archie.scoring import StyleScore, apply_close_call, rank_styles

EXAM_WEIGHTS = {"availability": 5, "security": 5, "scalability": 4, "performance": 3, "simplicity": 3}
EXAM_SIGNALS = {"request_response": True, "small_team": True, "central_control": True}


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


def test_tie_is_close_call_with_simpler_style_first():
    # Layered and Modular monolith both score 5.05; Layered is simpler (5 vs 4)
    ranking = rank_styles(EXAM_WEIGHTS, EXAM_SIGNALS, load_knowledge())
    assert ranking.close_call
    assert [s.style_id for s in ranking.styles[:2]] == ["layered", "modular_monolith"]


def test_difference_below_limit_is_close_call():
    ranking = apply_close_call([style("complex", 5.0, 2), style("simple", 4.85, 4)])
    assert ranking.close_call
    assert ranking.styles[0].style_id == "simple"


def test_difference_above_limit_is_not_close_call():
    ranking = apply_close_call([style("complex", 5.0, 2), style("simple", 4.7, 4)])
    assert not ranking.close_call
    assert ranking.styles[0].style_id == "complex"
