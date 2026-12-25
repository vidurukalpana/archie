import pytest
from pydantic import ValidationError

from backend.models import (
    AttributeAnalysis,
    Design,
    TopAttributes,
)

WEIGHTS = {
    "performance": 3,
    "scalability": 4,
    "availability": 5,
    "security": 5,
    "modifiability": 0,
    "testability": 0,
    "interoperability": 0,
    "simplicity": 3,
}


def test_weight_of_9_is_rejected():
    with pytest.raises(ValidationError):
        AttributeAnalysis(**WEIGHTS | {"security": 9})


def test_unknown_attribute_is_rejected():
    with pytest.raises(ValidationError):
        AttributeAnalysis(**WEIGHTS | {"usability": 3})


def test_design_without_components_is_rejected():
    with pytest.raises(ValidationError):
        Design(components=[], connections=[])


def test_top_attributes_become_weights_5_4_3():
    top = TopAttributes(first="security", second="testability", third="simplicity")
    weights = top.to_weights()
    assert (weights.security, weights.testability, weights.simplicity) == (5, 4, 3)
    assert weights.performance == 0


def test_repeated_top_attribute_is_rejected():
    with pytest.raises(ValidationError):
        TopAttributes(first="security", second="security", third="simplicity")
