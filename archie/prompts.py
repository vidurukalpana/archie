"""Prompts sent to the LLM. Each function returns (system_prompt, user_prompt)."""

import json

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
