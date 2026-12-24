"""Pydantic models for the replies the LLM gives.

Each model describes the JSON shape of one kind of reply. Pydantic checks every
reply against its model, so bad data (a weight of 9, an unknown attribute name)
is rejected before the rest of the app sees it.

The models are kept flat (one level of fields where possible), because a small
model such as llama3.2:1b follows simple JSON shapes more reliably.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# The 8 quality attributes from guide section 5.1.
ATTRIBUTES = (
    "performance",
    "scalability",
    "availability",
    "security",
    "modifiability",
    "testability",
    "interoperability",
    "simplicity",
)

# The 8 signals from guide section 5.2.
SIGNALS = (
    "request_response",
    "event_stream",
    "scheduled_batch",
    "small_team",
    "independent_teams",
    "many_legacy_systems",
    "third_party_plugins",
    "central_control",
)


class StrictModel(BaseModel):
    """Base class for all reply models: unknown fields are rejected."""

    model_config = ConfigDict(extra="forbid")


# A weight from 0 (does not matter) to 5 (very important).
Weight = Annotated[int, Field(ge=0, le=5)]


class AttributeAnalysis(StrictModel):
    """Reply to the first Analyse prompt: a weight for each attribute."""

    performance: Weight
    scalability: Weight
    availability: Weight
    security: Weight
    modifiability: Weight
    testability: Weight
    interoperability: Weight
    simplicity: Weight


class SignalAnalysis(StrictModel):
    """Reply to the second Analyse prompt: true or false for each signal."""

    request_response: bool
    event_stream: bool
    scheduled_batch: bool
    small_team: bool
    independent_teams: bool
    many_legacy_systems: bool
    third_party_plugins: bool
    central_control: bool


class Justification(StrictModel):
    """Why the winning style was chosen."""

    reasons: list[str] = Field(min_length=1)
    trade_offs: list[str] = Field(min_length=1)
    risks: list[str] = Field(min_length=1)


class RunnerUpExplanation(StrictModel):
    """Why one runner-up style was not chosen."""

    style: str = Field(min_length=1)
    why_not_chosen: str = Field(min_length=1)


class Component(StrictModel):
    """One part of the designed system."""

    name: str = Field(min_length=1)
    responsibility: str = Field(min_length=1)


class Connection(StrictModel):
    """A link from one component to another."""

    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    label: str = ""


class Design(StrictModel):
    """Reply to the Design prompt: components and their connections."""

    components: list[Component] = Field(min_length=1)
    connections: list[Connection] = []
