"""Ranks architectural styles:

score = sum(weight x rating) / sum(weights) + sum(signal adjustments)
"""

from pydantic import BaseModel

from backend.knowledge import KnowledgeBase
from backend.models import ATTRIBUTES, MAX_POINTS

CLOSE_CALL_LIMIT = 0.2
MAX_REASONS = 2
STRONG_RATING = 4


class ScoringError(Exception):
    pass


class StyleScore(BaseModel):
    style_id: str
    name: str
    rating_score: float
    adjustments: dict[str, float]  # signal id -> change to the score
    score: float
    simplicity: int


class Ranking(BaseModel):
    styles: list[StyleScore]  # best first
    close_call: bool


def rank_styles(
    weights: dict[str, int], signals: dict[str, bool], knowledge: KnowledgeBase
) -> Ranking:
    """Score all styles, best first."""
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
                simplicity=style.ratings.simplicity,
            )
        )

    # Ties: simpler style first
    results.sort(key=lambda result: (-result.score, -result.simplicity))
    return apply_close_call(results)


def is_close(a: StyleScore, b: StyleScore) -> bool:
    # Rounding avoids floating-point errors
    return round(abs(a.score - b.score), 9) <= CLOSE_CALL_LIMIT


def apply_close_call(styles: list[StyleScore]) -> Ranking:
    """Mark a close call and put the simpler of the top two first."""
    first, second = styles[0], styles[1]
    close_call = is_close(first, second)
    if close_call and second.simplicity > first.simplicity:
        styles[0], styles[1] = second, first
    return Ranking(styles=styles, close_call=close_call)


def reasons_behind(
    winner: StyleScore, runner_up: StyleScore, weights: dict[str, int], knowledge: KnowledgeBase
) -> list[str]:
    """Return the main reasons the winner outranks the runner-up."""
    ratings = {style.id: style.ratings.model_dump() for style in knowledge.styles}
    winner_ratings, runner_up_ratings = ratings[winner.style_id], ratings[runner_up.style_id]
    total_weight = sum(weights.values())

    effects = []
    for name in ATTRIBUTES:
        high, low = winner_ratings[name], runner_up_ratings[name]
        effect = weights.get(name, 0) * (high - low) / total_weight
        effects.append(
            (effect, f"{winner.name} is rated {high} out of 5 for {name}, {runner_up.name} only {low}.")
        )
    for signal in knowledge.signals:
        effect = winner.adjustments.get(signal.id, 0) - runner_up.adjustments.get(signal.id, 0)
        effects.append((effect, f"{signal.meaning}. This suits {winner.name} better than {runner_up.name}."))
    effects.sort(key=lambda item: -item[0])
    reasons = [text for effect, text in effects if effect > 0][:MAX_REASONS]

    if is_close(winner, runner_up):
        close = "The two styles scored almost the same, so both are good options."
        if winner.simplicity > runner_up.simplicity:
            close += f" {winner.name} comes first because it is simpler."
            reasons = []
        reasons.insert(0, close)
    return reasons


def reasons_for(winner: StyleScore, weights: dict[str, int], knowledge: KnowledgeBase) -> list[str]:
    """Return the signals and ratings that raised the winner's score."""
    ratings = next(s for s in knowledge.styles if s.id == winner.style_id).ratings.model_dump()
    signals = sorted(
        (signal for signal in knowledge.signals if winner.adjustments.get(signal.id, 0) > 0),
        key=lambda signal: -winner.adjustments[signal.id],
    )
    reasons = [f"{signal.meaning}. {winner.name} suits this well." for signal in signals[:MAX_REASONS]]

    important = sorted(
        (name for name in ATTRIBUTES if weights.get(name, 0) > 0),
        key=lambda name: -weights[name] * ratings[name],
    )
    strong = [name for name in important if ratings[name] >= STRONG_RATING]
    if not reasons and not strong:
        strong = important[:1]
    for name in strong[: MAX_POINTS - len(reasons)]:
        reasons.append(f"{name.capitalize()} is important. {winner.name} is rated {ratings[name]} out of 5 for it.")
    return reasons
