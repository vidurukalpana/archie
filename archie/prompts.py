"""Prompts sent to the LLM. Each function returns (system_prompt, user_prompt)."""

import json

from archie.knowledge import Style, Tactic
from archie.models import ATTRIBUTES, SIGNALS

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
    "request_response": "users click or send requests and wait on screen for the answer",
    "event_stream": "data arrives non-stop, such as sensor readings every few seconds",
    "scheduled_batch": "work runs at fixed times, such as nightly or monthly, while nobody waits",
    "small_team": "the text says the development or IT team is small",
    "independent_teams": "the text says several separate teams build and release their own parts",
    "many_legacy_systems": "the text says it must connect to many existing systems",
    "third_party_plugins": "the text says outside developers can add their own extensions",
    "central_control": "the text says one organisation must own or control the data",
}

# Shared example; deliberately not one of the test cases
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
    "third_party_plugins": False,
    "central_control": True,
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


# About a library, so its sentences cannot be reused for another system
EXAMPLE_JUSTIFICATION = {
    "reasons": ["Members searching for books and reserving them are simple requests that fit a layered website."],
    "trade_offs": ["Adding a mobile app for members later means changing every layer of the library site."],
    "risks": ["If the single library server fails, members cannot reserve books until it is fixed."],
}


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def _style_facts(style: Style) -> str:
    return f"""{style.name}: {style.summary}
Use when:
{_bullets(style.use_when)}
Avoid when:
{_bullets(style.avoid_when)}
Strengths:
{_bullets(style.strengths)}
Weaknesses:
{_bullets(style.weaknesses)}"""


def winner_prompts(
    requirements: str, top_attributes: list[str], style: Style, tactics: list[Tactic]
) -> tuple[str, str]:
    tactic_lines = _bullets(
        [f"{t.name} ({t.attribute}): {t.description} Cost: {t.cost}" for t in tactics]
    )
    system = f"""You explain why a software architecture style was chosen for a system.
The style has already been chosen by a scoring method. Do not suggest a different style.
Use only the facts below. Refer to the user's requirements in every point.
Write each point in your own words about this system: name something from the requirements,
such as its users, its data or what it must do. Do not copy the style facts or the example.
Give 2 to 4 short points in each list.

Chosen style:
{_style_facts(style)}

Most important quality attributes: {", ".join(top_attributes)}

Tactics that support these attributes:
{tactic_lines}

Reply only with JSON with the keys "reasons", "trade_offs" and "risks". Each is a list of short sentences.

Example reply for a different system:
{json.dumps(EXAMPLE_JUSTIFICATION)}"""

    user = f"""Requirements:
{requirements}

Explain why {style.name} fits these requirements."""
    return system, user


def runner_up_prompts(
    requirements: str,
    winner: Style,
    winner_score: float,
    runner_up: Style,
    runner_up_score: float,
) -> tuple[str, str]:
    example = {
        "style": "microservices",
        "why_not_chosen": "One developer cannot run many separate services for a small library site.",
    }
    system = f"""You explain why a software architecture style was not chosen for a system.
A scoring method ranked {winner.name} (score {winner_score:.2f}) above {runner_up.name} (score {runner_up_score:.2f}).
Use only the facts below. Refer to the user's requirements.

Chosen style:
{_style_facts(winner)}

Style not chosen:
{_style_facts(runner_up)}

Reply only with JSON with the keys "style" and "why_not_chosen".
"style" must be "{runner_up.id}". "why_not_chosen" is one or two sentences.

Example reply for a different system:
{json.dumps(example)}"""

    user = f"""Requirements:
{requirements}

Explain why {runner_up.name} was not chosen."""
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
