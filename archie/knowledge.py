"""Loads the YAML knowledge base and rejects missing or invalid data."""

from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, Field, ValidationError

from archie.models import ATTRIBUTES, SIGNALS, StrictModel

KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"

Rating = Annotated[int, Field(ge=1, le=5)]


class KnowledgeError(Exception):
    pass


class Ratings(StrictModel):
    performance: Rating
    scalability: Rating
    availability: Rating
    security: Rating
    modifiability: Rating
    testability: Rating
    interoperability: Rating
    simplicity: Rating


class Style(StrictModel):
    id: str
    name: str
    summary: str
    ratings: Ratings
    use_when: list[str]
    avoid_when: list[str]
    strengths: list[str]
    weaknesses: list[str]
    typical_components: list[str]
    sources: list[str]


class Tactic(StrictModel):
    id: str
    name: str
    attribute: str
    description: str
    cost: str
    sources: list[str]


class Signal(StrictModel):
    id: str
    meaning: str
    adjustments: dict[str, float]


class KnowledgeBase(BaseModel):
    styles: list[Style]
    tactics: list[Tactic]
    signals: list[Signal]

    def tactics_for(self, attributes: list[str]) -> list[Tactic]:
        return [tactic for tactic in self.tactics if tactic.attribute in attributes]


def load_knowledge(directory: Path = KNOWLEDGE_DIR) -> KnowledgeBase:
    styles = _load_entries(directory / "styles.yaml", "styles", Style)
    tactics = _load_entries(directory / "tactics.yaml", "tactics", Tactic)
    signals = _load_entries(directory / "signals.yaml", "signals", Signal)

    for tactic in tactics:
        if tactic.attribute not in ATTRIBUTES:
            raise KnowledgeError(
                f"tactics.yaml, entry '{tactic.id}': unknown attribute '{tactic.attribute}'"
            )

    style_ids = {style.id for style in styles}
    for signal in signals:
        if signal.id not in SIGNALS:
            raise KnowledgeError(f"signals.yaml, entry '{signal.id}': unknown signal")
        for style_id in signal.adjustments:
            if style_id not in style_ids:
                raise KnowledgeError(
                    f"signals.yaml, entry '{signal.id}': unknown style '{style_id}'"
                )

    missing = set(SIGNALS) - {signal.id for signal in signals}
    if missing:
        raise KnowledgeError(f"signals.yaml: missing signals {sorted(missing)}")

    return KnowledgeBase(styles=styles, tactics=tactics, signals=signals)


def _load_entries(path: Path, key: str, model: type[StrictModel]) -> list:
    """Validate each entry of one YAML list, naming the file and entry in errors."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise KnowledgeError(f"{path.name}: file not found") from None
    if not isinstance(data, dict) or not isinstance(data.get(key), list):
        raise KnowledgeError(f"{path.name}: expected a '{key}' list")

    entries = []
    seen_ids = set()
    for number, raw in enumerate(data[key], start=1):
        label = raw.get("id", f"#{number}") if isinstance(raw, dict) else f"#{number}"
        try:
            entry = model.model_validate(raw)
        except ValidationError as error:
            first = error.errors()[0]
            field = ".".join(str(part) for part in first["loc"])
            raise KnowledgeError(
                f"{path.name}, entry '{label}': {field}: {first['msg']}"
            ) from None
        if entry.id in seen_ids:
            raise KnowledgeError(f"{path.name}, entry '{entry.id}': duplicate id")
        seen_ids.add(entry.id)
        entries.append(entry)
    return entries
