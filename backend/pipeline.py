"""Runs the analysis and recommendation steps."""

import time
from typing import Callable, TypeVar

from pydantic import BaseModel

from backend.knowledge import KnowledgeBase
from backend.llm import LLMError, LLMProvider
from backend.models import (
    ATTRIBUTES,
    AttributeAnalysis,
    Design,
    Justification,
    RunnerUpExplanation,
    SignalAnalysis,
    TopAttributes,
)
from backend.prompts import (
    attribute_prompts,
    design_prompts,
    runner_up_prompts,
    signal_prompts,
    winner_prompts,
)
from backend.scoring import Ranking, rank_styles, reasons_behind, reasons_for

T = TypeVar("T")


class Analysis(BaseModel):
    weights: AttributeAnalysis
    signals: SignalAnalysis
    seconds: float


class Recommendation(BaseModel):
    ranking: Ranking
    top_attributes: list[str]
    # None if the step failed; see errors
    justification: Justification | None
    runner_ups: list[RunnerUpExplanation | None]  # same order as ranking.styles[1:3]
    design: Design | None
    errors: list[str]
    timings: dict[str, float]  # step name -> seconds


def analyse(requirements: str, provider: LLMProvider) -> Analysis:
    if not requirements.strip():
        raise ValueError("The requirements text is empty.")
    start = time.perf_counter()
    top = provider.generate(*attribute_prompts(requirements), TopAttributes)
    signals = provider.generate(*signal_prompts(requirements), SignalAnalysis)
    return Analysis(
        weights=top.to_weights(), signals=signals, seconds=time.perf_counter() - start
    )


def top_attributes(weights: AttributeAnalysis) -> list[str]:
    """The three highest-weighted attributes, plus any tied with the third."""
    ranked = sorted(
        (name for name in ATTRIBUTES if getattr(weights, name) > 0),
        key=lambda name: getattr(weights, name),
        reverse=True,
    )
    if len(ranked) <= 3:
        return ranked
    third_weight = getattr(weights, ranked[2])
    return [name for name in ranked if getattr(weights, name) >= third_weight]


def recommend(
    requirements: str,
    weights: AttributeAnalysis,
    signals: SignalAnalysis,
    provider: LLMProvider,
    knowledge: KnowledgeBase,
) -> Recommendation:
    errors: list[str] = []
    timings: dict[str, float] = {}

    weight_values = weights.model_dump()
    ranking = rank_styles(weight_values, signals.model_dump(), knowledge)
    styles = {style.id: style for style in knowledge.styles}
    winner = ranking.styles[0]
    winner_style = styles[winner.style_id]

    justification = _run_step(
        "justification",
        lambda: provider.generate(
            *winner_prompts(
                requirements, reasons_for(winner, weight_values, knowledge), winner_style
            ),
            Justification,
        ),
        errors,
        timings,
    )

    runner_ups = []
    for runner_up in ranking.styles[1:3]:
        explanation = _run_step(
            f"runner-up {runner_up.name}",
            lambda: provider.generate(
                *runner_up_prompts(
                    winner_style,
                    styles[runner_up.style_id],
                    reasons_behind(winner, runner_up, weight_values, knowledge),
                ),
                RunnerUpExplanation,
            ),
            errors,
            timings,
        )
        runner_ups.append(explanation)

    design = _run_step(
        "design",
        lambda: provider.generate(*design_prompts(requirements, winner_style), Design),
        errors,
        timings,
    )

    return Recommendation(
        ranking=ranking,
        top_attributes=top_attributes(weights),
        justification=justification,
        runner_ups=runner_ups,
        design=design,
        errors=errors,
        timings=timings,
    )


def _run_step(
    name: str, call: Callable[[], T], errors: list[str], timings: dict[str, float]
) -> T | None:
    """Run one LLM step. Return None and record the error on failure."""
    start = time.perf_counter()
    try:
        return call()
    except LLMError as error:
        errors.append(f"{name}: {error}")
        return None
    finally:
        timings[name] = time.perf_counter() - start
