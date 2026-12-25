"""LLM prompts. Each function returns (system_prompt, user_prompt)."""

import json

from backend.knowledge import Style
from backend.models import ATTRIBUTES, SIGNALS

ATTRIBUTE_MEANINGS = {
    "performance": "responds fast and handles work quickly",
    "scalability": "copes with many more users or much more data",
    "availability": "keeps running and does not lose data when something fails",
    "security": "protects data and allows only the right people in",
    "modifiability": "is easy to change and extend",
    "testability": "is easy to test and check for mistakes",
    "interoperability": "works together with other existing systems",
    "simplicity": "is easy to build, understand and maintain",
}

SIGNAL_MEANINGS = {
    "request_response": "users work with the system on screen and wait for an answer after each click",
    "event_stream": "sensors or devices send small readings or events non-stop, every few seconds",
    "scheduled_batch": "work runs at fixed times, such as nightly or monthly, while nobody waits",
    "small_team": "the text says the development or IT team is small",
    "independent_teams": "the text says several separate development teams build and release their own parts",
    "many_legacy_systems": "the text says it must connect to many existing systems",
    "processing_steps": (
        "the main work is to change files or data in a fixed chain, "
        "where the output of one step is the input of the next step"
    ),
    "no_central_server": "the text says there is no central server and computers connect directly to each other",
}

# Example used in the attribute and signal prompts
EXAMPLE_REQUIREMENTS = (
    "A town library wants a website where members search for books and reserve "
    "them. Pages should open quickly. Member details must be kept private. "
    "One developer will build and maintain it, so it must stay simple."
)

EXAMPLE_TOP_ATTRIBUTES = {"first": "simplicity", "second": "security", "third": "performance"}

EXAMPLE_SIGNALS = {
    "request_response": True,
    "event_stream": False,
    "scheduled_batch": False,
    "small_team": True,
    "independent_teams": False,
    "many_legacy_systems": False,
    "processing_steps": False,
    "no_central_server": False,
}


def _meaning_list(meanings: dict[str, str]) -> str:
    return "\n".join(f"- {name}: {meaning}" for name, meaning in meanings.items())


def attribute_prompts(requirements: str) -> tuple[str, str]:
    system = f"""You read software requirements and choose the three most important quality attributes.
"first" is the most important, then "second", then "third". Choose three different attributes.

Attributes:
{_meaning_list({name: ATTRIBUTE_MEANINGS[name] for name in ATTRIBUTES})}

Reply only with JSON with the keys "first", "second" and "third".

Example requirements:
{EXAMPLE_REQUIREMENTS}

Example reply:
{json.dumps(EXAMPLE_TOP_ATTRIBUTES)}"""

    user = f"""Requirements:
{requirements}

Choose the three most important attributes."""
    return system, user


def signal_prompts(requirements: str) -> tuple[str, str]:
    system = f"""You read software requirements and decide whether each statement is true or false.
Answer true only if the requirements clearly say or imply it.
If the requirements do not mention it, answer false.

Statements:
{_meaning_list({name: SIGNAL_MEANINGS[name] for name in SIGNALS})}

Reply only with JSON that has exactly these keys.

Example requirements:
{EXAMPLE_REQUIREMENTS}

Example reply:
{json.dumps(EXAMPLE_SIGNALS)}"""

    user = f"""Requirements:
{requirements}

Decide true or false for each statement."""
    return system, user


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def winner_prompts(requirements: str, reasons: list[str], style: Style) -> tuple[str, str]:
    system = f"""You explain to the user why the {style.name} architecture style was chosen for their system.
A scoring method has already chosen it and worked out the reasons.

{style.name}: {style.summary}
Strengths:
{_bullets(style.strengths)}
Weaknesses:
{_bullets(style.weaknesses)}

Reply only with JSON with three lists of short sentences:
- "reasons": one full sentence for each deciding fact, in the same order. Keep the meaning of the
  fact and link it to the matching part of the requirements. Add no other reasons or benefits.
- "trade_offs": 2 or 3 weaknesses of {style.name} and what each one means for this system.
- "risks": 2 or 3 things that could go wrong for the users or the team because of those
  weaknesses. Start each one with "If". Do not suggest solutions.
Do not only repeat the requirements. Do not write about systems in general."""

    user = f"""Requirements:
{requirements}

Facts that decided the choice:
{_bullets(reasons)}"""
    return system, user


def runner_up_prompts(winner: Style, runner_up: Style, reasons: list[str]) -> tuple[str, str]:
    """Requirements are excluded to prevent unsupported reasons."""
    system = f"""You explain in simple words why one software architecture style was ranked below another.
The reasons have already been worked out. Use only the reasons given.
Do not add other reasons, facts or numbers.
Write about what {winner.name} does better. Do not say what {runner_up.name} cannot do.

Reply only with JSON with the keys "style" and "why_not_chosen".
"style" must be "{runner_up.id}". "why_not_chosen" is one or two short sentences
that start with "{winner.name} ranked higher because"."""

    user = f"""Chosen style: {winner.name}
Style ranked below it: {runner_up.name}
Reasons:
{_bullets(reasons)}

Explain why {runner_up.name} was ranked below {winner.name}."""
    return system, user


EXAMPLE_DESIGN = {
    "components": [
        {"name": "Catalogue web pages", "responsibility": "Lets members search for books"},
        {"name": "Reservation logic", "responsibility": "Checks and stores book reservations"},
        {"name": "Member login", "responsibility": "Checks who the member is"},
        {"name": "Library database", "responsibility": "Stores books, members and reservations"},
    ],
    "connections": [
        {"source": "Catalogue web pages", "target": "Member login", "label": "log in"},
        {"source": "Catalogue web pages", "target": "Reservation logic", "label": "reserve book"},
        {"source": "Reservation logic", "target": "Library database", "label": "save reservation"},
    ],
}


def design_prompts(requirements: str, style: Style) -> tuple[str, str]:
    system = f"""You design the main components of a software system that uses the {style.name} architecture style.
{style.summary}

Typical components of this style:
{_bullets(style.typical_components)}

Adapt these components to the system in the requirements. Give each one a name that fits
this system, not a general name. Give 4 to 8 components, each with a short responsibility.
Then list the connections between them. "source" and "target" must be names from your
component list. "label" says what is sent, in 1 to 3 words.

Reply only with JSON with the keys "components" and "connections".

Example reply for a library website:
{json.dumps(EXAMPLE_DESIGN)}"""

    user = f"""Requirements:
{requirements}

Design the components and connections for this system."""
    return system, user
