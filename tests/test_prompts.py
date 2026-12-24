from archie.models import ATTRIBUTES, SIGNALS
from archie.prompts import attribute_prompts, signal_prompts

REQUIREMENTS = "Students sit online exams at the same time."


def test_attribute_prompts_contain_requirements_and_all_attributes():
    system, user = attribute_prompts(REQUIREMENTS)
    assert REQUIREMENTS in user
    for name in ATTRIBUTES:
        assert name in system


def test_signal_prompts_contain_requirements_and_all_signals():
    system, user = signal_prompts(REQUIREMENTS)
    assert REQUIREMENTS in user
    for name in SIGNALS:
        assert name in system
