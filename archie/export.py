"""Builds the Markdown report of a full Archie result."""

from datetime import datetime

from archie.diagram import to_mermaid
from archie.models import AttributeAnalysis, SignalAnalysis
from archie.pipeline import Recommendation

NOT_AVAILABLE = "_Not available: the model did not give a valid reply._"


def _cell(text: str) -> str:
    """Make text safe inside a Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def to_markdown(
    requirements: str,
    weights: AttributeAnalysis,
    signals: SignalAnalysis,
    recommendation: Recommendation,
    model: str,
    analysis_seconds: float | None = None,
) -> str:
    ranking = recommendation.ranking
    winner = ranking.styles[0]
    lines = ["# Archie architecture report", "", "## Requirements", "", requirements.strip(), ""]

    lines += ["## Quality attributes and signals", "", "| Attribute | Weight |", "|---|---|"]
    for name, weight in weights.model_dump().items():
        if weight > 0:
            lines.append(f"| {name} | {weight} |")
    true_signals = [name for name, value in signals.model_dump().items() if value]
    lines += ["", "Signals: " + (", ".join(f"`{s}`" for s in true_signals) or "none"), ""]

    lines += [
        "## Ranking",
        "",
        "| Rank | Style | Score | From ratings | Signal adjustments |",
        "|---|---|---|---|---|",
    ]
    for rank, style in enumerate(ranking.styles, start=1):
        adjustments = ", ".join(f"{name} {value:+g}" for name, value in style.adjustments.items())
        lines.append(
            f"| {rank} | {style.name} | {style.score:.2f} | {style.rating_score:.2f} "
            f"| {adjustments or '-'} |"
        )
    if ranking.close_call:
        second = ranking.styles[1]
        lines += [
            "",
            f"**Close call:** {winner.name} and {second.name} are within 0.2 points. "
            f"{winner.name} is listed first because it is simpler.",
        ]
    lines.append("")

    lines += [
        f"## Recommendation: {winner.name}",
        "",
        f"Most important attributes: {', '.join(recommendation.top_attributes)}",
        "",
    ]
    justification = recommendation.justification
    if justification:
        lines += ["### Reasons", "", _bullets(justification.reasons), ""]
        lines += ["### Trade-offs", "", _bullets(justification.trade_offs), ""]
        lines += ["### Risks", "", _bullets(justification.risks), ""]
    else:
        lines += [NOT_AVAILABLE, ""]

    lines += ["## Runners-up", ""]
    for style, explanation in zip(ranking.styles[1:3], recommendation.runner_ups):
        lines += [f"### {style.name} ({style.score:.2f})", ""]
        lines += [explanation.why_not_chosen if explanation else NOT_AVAILABLE, ""]

    lines += ["## Component diagram", ""]
    design = recommendation.design
    if design:
        lines += ["```mermaid", to_mermaid(design), "```", ""]
        lines += ["| Component | Responsibility |", "|---|---|"]
        for component in design.components:
            lines.append(f"| {_cell(component.name)} | {_cell(component.responsibility)} |")
        lines.append("")
    else:
        lines += [NOT_AVAILABLE, ""]

    if recommendation.errors:
        lines += ["## Errors", "", _bullets(recommendation.errors), ""]

    timings = dict(recommendation.timings)
    if analysis_seconds is not None:
        timings = {"analysis": analysis_seconds} | timings
    lines += [
        "## Run details",
        "",
        f"- Model: {model}",
        f"- Date: {datetime.now():%Y-%m-%d %H:%M}",
        "- Timings: " + ", ".join(f"{name} {seconds:.1f} s" for name, seconds in timings.items()),
        f"- Total model time: {sum(timings.values()):.1f} s",
    ]
    return "\n".join(lines) + "\n"
