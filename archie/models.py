"""Pydantic models for LLM replies. Kept flat so a small model can follow them."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    model_config = ConfigDict(extra="forbid")


# 0 = does not matter, 5 = very important
Weight = Annotated[int, Field(ge=0, le=5)]


class AttributeAnalysis(StrictModel):
    performance: Weight
    scalability: Weight
    availability: Weight
    security: Weight
    modifiability: Weight
    testability: Weight
    interoperability: Weight
    simplicity: Weight


Attribute = Literal[ATTRIBUTES]


class TopAttributes(StrictModel):
    """Reply to the attribute prompt: the three most important attributes."""

    first: Attribute
    second: Attribute
    third: Attribute

    @model_validator(mode="after")
    def check_different(self) -> "TopAttributes":
        if len({self.first, self.second, self.third}) < 3:
            raise ValueError("the three attributes must be different")
        return self

    def to_weights(self) -> AttributeAnalysis:
        weights = dict.fromkeys(ATTRIBUTES, 0)
        weights.update({self.first: 5, self.second: 4, self.third: 3})
        return AttributeAnalysis(**weights)


class SignalAnalysis(StrictModel):
    request_response: bool
    event_stream: bool
    scheduled_batch: bool
    small_team: bool
    independent_teams: bool
    many_legacy_systems: bool
    third_party_plugins: bool
    central_control: bool


MAX_POINTS = 3


class Justification(StrictModel):
    reasons: list[str] = Field(min_length=1, max_length=MAX_POINTS)
    trade_offs: list[str] = Field(min_length=1, max_length=MAX_POINTS)
    risks: list[str] = Field(min_length=1, max_length=MAX_POINTS)


class RunnerUpExplanation(StrictModel):
    style: str = Field(min_length=1)
    why_not_chosen: str = Field(min_length=1)


class Component(StrictModel):
    name: str = Field(min_length=1)
    responsibility: str = Field(min_length=1)


class Connection(StrictModel):
    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    label: str = ""


class Design(StrictModel):
    components: list[Component] = Field(min_length=1)
    connections: list[Connection] = []
