from archie.knowledge import load_knowledge
from archie.models import ATTRIBUTES, SIGNALS
from archie.prompts import (
    attribute_prompts,
    design_prompts,
    runner_up_prompts,
    signal_prompts,
    winner_prompts,
)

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


def test_winner_prompts_contain_requirements_style_and_tactics():
    knowledge = load_knowledge()
    style = knowledge.styles[0]
    tactics = knowledge.tactics_for(["security"])
    system, user = winner_prompts(REQUIREMENTS, ["security"], style, tactics)
    assert REQUIREMENTS in user
    assert style.name in system
    for tactic in tactics:
        assert tactic.name in system


def test_runner_up_prompts_contain_both_styles_and_scores():
    knowledge = load_knowledge()
    winner, runner_up = knowledge.styles[0], knowledge.styles[1]
    system, user = runner_up_prompts(REQUIREMENTS, winner, 5.05, runner_up, 4.9)
    assert REQUIREMENTS in user
    assert winner.name in system and runner_up.name in system
    assert "5.05" in system and "4.90" in system


def test_design_prompts_contain_requirements_style_and_typical_components():
    style = load_knowledge().styles[0]
    system, user = design_prompts(REQUIREMENTS, style)
    assert REQUIREMENTS in user
    assert style.name in system
    for component in style.typical_components:
        assert component in system
