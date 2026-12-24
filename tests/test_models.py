"""Tests for the LLM reply models in archie/models.py."""

import pytest
from pydantic import ValidationError

from archie.models import (
    ATTRIBUTES,
    SIGNALS,
    AttributeAnalysis,
    Design,
    Justification,
    RunnerUpExplanation,
    SignalAnalysis,
)


def valid_weights() -> dict:
    return {
        "performance": 3,
        "scalability": 4,
        "availability": 5,
        "security": 5,
        "modifiability": 0,
        "testability": 0,
        "interoperability": 0,
        "simplicity": 3,
    }


def valid_signals() -> dict:
    return {name: False for name in SIGNALS} | {"request_response": True}


# --- Attribute weights ---


def test_valid_weights_are_accepted():
    analysis = AttributeAnalysis(**valid_weights())
    assert analysis.availability == 5


def test_weight_of_9_is_rejected():
    weights = valid_weights() | {"security": 9}
    with pytest.raises(ValidationError):
        AttributeAnalysis(**weights)


def test_negative_weight_is_rejected():
    weights = valid_weights() | {"security": -1}
    with pytest.raises(ValidationError):
        AttributeAnalysis(**weights)


def test_unknown_attribute_is_rejected():
    weights = valid_weights() | {"usability": 3}
    with pytest.raises(ValidationError):
        AttributeAnalysis(**weights)


def test_missing_attribute_is_rejected():
    weights = valid_weights()
    del weights["security"]
    with pytest.raises(ValidationError):
        AttributeAnalysis(**weights)


def test_attribute_fields_match_the_list():
    assert tuple(AttributeAnalysis.model_fields) == ATTRIBUTES


# --- Signals ---


def test_valid_signals_are_accepted():
    analysis = SignalAnalysis(**valid_signals())
    assert analysis.request_response is True
    assert analysis.event_stream is False


def test_unknown_signal_is_rejected():
    signals = valid_signals() | {"uses_blockchain": True}
    with pytest.raises(ValidationError):
        SignalAnalysis(**signals)


def test_signal_fields_match_the_list():
    assert tuple(SignalAnalysis.model_fields) == SIGNALS


# --- Justification and runner-up ---


def test_valid_justification_is_accepted():
    justification = Justification(
        reasons=["Simple to build for a small team"],
        trade_offs=["Harder to scale parts separately"],
        risks=["The database can become a bottleneck"],
    )
    assert len(justification.reasons) == 1


def test_justification_without_reasons_is_rejected():
    with pytest.raises(ValidationError):
        Justification(reasons=[], trade_offs=["x"], risks=["y"])


def test_valid_runner_up_is_accepted():
    runner_up = RunnerUpExplanation(
        style="modular_monolith", why_not_chosen="Slightly less simple."
    )
    assert runner_up.style == "modular_monolith"


# --- Design ---


def test_valid_design_is_accepted():
    design = Design(
        components=[
            {"name": "Web UI", "responsibility": "Shows exams to students"},
            {"name": "Exam service", "responsibility": "Runs exams"},
        ],
        connections=[{"source": "Web UI", "target": "Exam service", "label": "HTTP"}],
    )
    assert design.components[1].name == "Exam service"
    assert design.connections[0].label == "HTTP"


def test_design_without_components_is_rejected():
    with pytest.raises(ValidationError):
        Design(components=[], connections=[])


def test_connection_without_target_is_rejected():
    with pytest.raises(ValidationError):
        Design(
            components=[{"name": "A", "responsibility": "Does A"}],
            connections=[{"source": "A"}],
        )
