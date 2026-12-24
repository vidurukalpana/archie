"""Ranks architectural styles with the formula in guide section 5.3:

score = sum(weight x rating) / sum(weights) + sum(signal adjustments)
"""

from pydantic import BaseModel

from archie.knowledge import KnowledgeBase
from archie.models import ATTRIBUTES


class ScoringError(Exception):
    pass


class StyleScore(BaseModel):
    style_id: str
    name: str
    rating_score: float
    adjustments: dict[str, float]  # signal id -> change to the score
    score: float


def rank_styles(
    weights: dict[str, int], signals: dict[str, bool], knowledge: KnowledgeBase
) -> list[StyleScore]:
    """Score every style and return them from best to worst."""
    total_weight = sum(weights.get(name, 0) for name in ATTRIBUTES)
    if total_weight == 0:
        raise ScoringError("All weights are 0. Set at least one attribute weight above 0.")

    active_signals = [signal for signal in knowledge.signals if signals.get(signal.id)]
    results = []
    for style in knowledge.styles:
        ratings = style.ratings.model_dump()
        weighted_sum = sum(weights.get(name, 0) * ratings[name] for name in ATTRIBUTES)
        rating_score = weighted_sum / total_weight
        adjustments = {
            signal.id: signal.adjustments[style.id]
            for signal in active_signals
            if style.id in signal.adjustments
        }
        results.append(
            StyleScore(
                style_id=style.id,
                name=style.name,
                rating_score=rating_score,
                adjustments=adjustments,
                score=rating_score + sum(adjustments.values()),
            )
        )

    return sorted(results, key=lambda result: result.score, reverse=True)
