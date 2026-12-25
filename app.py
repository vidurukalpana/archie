"""Streamlit user interface."""

import time
from contextlib import contextmanager
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st

from backend.config import ConfigError, get_provider, load_config
from backend.diagram import to_graphviz, unique_components
from backend.export import to_markdown
from backend.knowledge import KnowledgeBase, KnowledgeError, load_knowledge
from backend.llm import LLMError, ModelNotInstalledError, NotRunningError
from backend.models import (
    ATTRIBUTES,
    SIGNALS,
    AttributeAnalysis,
    Design,
    SignalAnalysis,
)
from backend.pipeline import Recommendation, analyse, recommend
from backend.scoring import CLOSE_CALL_LIMIT, Ranking, ScoringError
from frontend.style import LOGO, STYLE

EXAMPLES_DIR = Path(__file__).parent / "examples"
EXAMPLES = {
    "Online exams": "online_exam.txt",
    "IoT monitoring": "iot_monitoring.txt",
    "Payroll": "payroll.txt",
}
STEPS = ("Requirements", "Review", "Recommendation")
WEIGHT_WORDS = ("Not needed", "Very low", "Low", "Medium", "High", "Very high")
QUALITY_HELP = {
    "performance": "It responds quickly",
    "scalability": "It copes with many more users",
    "availability": "The system stays up and data is safe",
    "security": "Only the right people get access",
    "modifiability": "It is easy to change later",
    "testability": "It is easy to check that it works",
    "interoperability": "It connects well with other systems",
    "simplicity": "It is easy to build and run",
}
SIGNAL_LABELS = {
    "request_response": "Users send requests and wait for replies",
    "small_team": "One small team builds it",
    "central_control": "One organisation controls the data",
    "event_stream": "Events or sensor data arrive all the time",
    "scheduled_batch": "Work runs in scheduled batches",
    "independent_teams": "Several teams release separately",
    "many_legacy_systems": "It connects many existing systems",
    "third_party_plugins": "Other people can add plug-ins",
}
SHORT_RANKING = 6
NOT_AVAILABLE = "Not available: the model did not give a valid reply."
INPUT_KEYS = (
    "requirements",
    "example",
    *(f"weight_{name}" for name in ATTRIBUTES),
    *(f"signal_{name}" for name in SIGNALS),
)

st.set_page_config(page_title="Archie", page_icon=LOGO, layout="wide")


# Cached across Streamlit reruns
@st.cache_resource
def get_services():
    config = load_config()
    return config, get_provider(config), load_knowledge()


def keep_inputs() -> None:
    """Preserve the values of inputs that are not on the current step."""
    st.session_state.setdefault("step", 1)
    st.session_state.setdefault("requirements", "")
    for key in INPUT_KEYS:
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]


def go_to(step: int) -> None:
    st.session_state.step = step


def start_again() -> None:
    for key in (*INPUT_KEYS, "analysis", "analysed_text", "recommendation", "recommended_with"):
        st.session_state.pop(key, None)
    go_to(1)


def load_example() -> None:
    choice = st.session_state.example
    if choice:
        path = EXAMPLES_DIR / EXAMPLES[choice]
        st.session_state.requirements = path.read_text(encoding="utf-8").strip()


def clear_example() -> None:
    st.session_state.example = None


def current_inputs() -> tuple[str, AttributeAnalysis, SignalAnalysis]:
    weights = AttributeAnalysis(**{n: st.session_state[f"weight_{n}"] for n in ATTRIBUTES})
    signals = SignalAnalysis(**{n: st.session_state[f"signal_{n}"] for n in SIGNALS})
    return st.session_state.requirements.strip(), weights, signals


def last_open_step() -> int:
    """Return the last step whose results match the current inputs."""
    if st.session_state.get("analysed_text") != st.session_state.requirements.strip():
        return 1
    if st.session_state.get("recommended_with") != current_inputs():
        return 2
    return 3


def show_header() -> None:
    current, last_open = st.session_state.step, last_open_step()
    with st.container(
        key="header", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"
    ):
        st.html(f'<div class="brand"><img src="{LOGO}" alt="">Archie</div>', width="content")
        with st.container(key="nav", horizontal=True, width="content"):
            for step, name in enumerate(STEPS, start=1):
                st.button(
                    f"{step}\\. {name}",
                    key=f"nav{step}_current" if step == current else f"nav{step}",
                    type="tertiary",
                    disabled=step > max(last_open, current),
                    on_click=go_to,
                    args=(step,),
                )


def scroll_to_top(step: int) -> None:
    """Reset the scroll position when the step changes."""
    st.html(
        f"<script>/* step {step} */ "
        "[0, 200].forEach(delay => setTimeout(() => "
        "document.querySelector('[data-testid=\"stMain\"]').scrollTo(0, 0), delay));</script>",
        unsafe_allow_javascript=True,
    )


def scroll_to_status() -> None:
        st.html(
        # Unique value forces the script to run on every click
        f"<script>/* {time.time_ns()} */ setTimeout(() => "
        "document.querySelector('.st-key-status')?.scrollIntoView("
        "{behavior: 'smooth', block: 'nearest'}), 150);</script>",
        unsafe_allow_javascript=True,
    )


@contextmanager
def status_area():
    """Container for loading text and messages, scrolled into view."""
    with st.container(key="status"):
        scroll_to_status()
        yield
        scroll_to_status()


def show_intro(title: str, text: str) -> None:
    st.html(f'<div class="intro"><h1>{title}</h1><p>{text}</p></div>')


def section_title(text: str) -> str:
    return f'<h2 class="section">{text}</h2>'


def show_llm_error(error: LLMError) -> None:
    if isinstance(error, NotRunningError):
        st.error(
            "**Ollama is not running.** Start the Ollama app (or run `ollama serve` "
            "in a terminal), then click **Analyse requirements** again."
        )
    elif isinstance(error, ModelNotInstalledError):
        st.error(
            f"**The model `{error.model}` is not installed.** "
            "Run this command in a terminal, then click **Analyse requirements** again:"
        )
        st.code(f"ollama pull {error.model}", language="bash")
    else:
        st.error(f"**The model could not give a usable answer.** Please try again.\n\nDetails: {error}")


def run_analysis(provider) -> None:
    text = st.session_state.requirements.strip()
    if not text:
        st.warning("Please describe your system first, or pick an example.")
        return
    with st.spinner("Reading your requirements... this takes a few seconds."):
        try:
            analysis = analyse(text, provider)
        except LLMError as error:
            show_llm_error(error)
            return
    st.session_state.analysis = analysis
    st.session_state.analysed_text = text
    # Initial values of the sliders and checkboxes
    for name in ATTRIBUTES:
        st.session_state[f"weight_{name}"] = getattr(analysis.weights, name)
    for name in SIGNALS:
        st.session_state[f"signal_{name}"] = getattr(analysis.signals, name)
    go_to(2)
    st.rerun()


def run_recommendation(provider, knowledge: KnowledgeBase) -> None:
    text, weights, signals = current_inputs()
    with st.spinner("Ranking styles and writing the explanation... this takes about 15 seconds."):
        try:
            recommendation = recommend(text, weights, signals, provider, knowledge)
        except ScoringError:
            st.warning("Every quality is set to Not needed. Raise at least one, then try again.")
            return
    st.session_state.recommendation = recommendation
    st.session_state.recommended_with = (text, weights, signals)
    go_to(3)
    st.rerun()


def show_requirements(provider) -> None:
    show_intro(
        "What do you want to build?",
        "Describe your system in plain English. Archie will suggest an architecture "
        "and explain why it fits.",
    )
    st.text_area(
        "Your requirements",
        key="requirements",
        height=280,
        on_change=clear_example,
        placeholder="For example: who uses the system, how many users, what must never fail, "
        "who builds it and where the data must be kept.",
    )
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html('<span class="note">Or try an example</span>', width="content")
        st.pills(
            "Examples",
            list(EXAMPLES),
            key="example",
            on_change=load_example,
            label_visibility="collapsed",
            width="content",
        )
    with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
        clicked = st.button("Analyse requirements", type="primary")
        st.html(
            '<span class="note">Next, you can check what Archie understood.</span>', width="content"
        )
    if clicked:
        with status_area():
            run_analysis(provider)


def show_review(provider, knowledge: KnowledgeBase) -> None:
    show_intro(
        "Did Archie understand you?",
        "Check what matters most for your system and correct anything that looks wrong. "
        "Your choices decide the ranking.",
    )

    st.html(section_title("How important is each quality?"))
    # Sorted by the original weights to keep the row order stable
    first_weights = st.session_state.analysis.weights
    names = sorted(ATTRIBUTES, key=lambda name: -getattr(first_weights, name))
    for pair in zip(names[::2], names[1::2]):
        for column, name in zip(st.columns(2, gap="large"), pair):
            weight = st.session_state[f"weight_{name}"]
            with column.container(gap=None):
                st.html(
                    f'<div class="quality"><span>{name.capitalize()}</span>'
                    f'<span class="value{"" if weight else " off"}">{WEIGHT_WORDS[weight]}</span></div>'
                    f'<div class="quality-help">{QUALITY_HELP[name]}</div>'
                )
                st.slider(
                    name.capitalize(), 0, 5, key=f"weight_{name}", label_visibility="collapsed"
                )

    st.html(section_title("What is true about your system?"))
    signals = list(SIGNAL_LABELS)
    for pair in zip(signals[::2], signals[1::2]):
        for column, name in zip(st.columns(2, gap="large"), pair):
            column.checkbox(SIGNAL_LABELS[name], key=f"signal_{name}")

    with st.container(
        key="review_actions", horizontal=True, vertical_alignment="center", gap="medium"
    ):
        clicked = st.button("Recommend an architecture", type="primary")
        st.button("Edit requirements", type="tertiary", on_click=go_to, args=(1,))
    if clicked:
        with status_area():
            run_recommendation(provider, knowledge)


def close_call_text(ranking: Ranking) -> str:
    winner, second = ranking.styles[0], ranking.styles[1]
    if f"{winner.score:.2f}" == f"{second.score:.2f}":
        text = f"{second.name} got the same score."
    else:
        text = f"{second.name} is within {CLOSE_CALL_LIMIT} points."
    if winner.simplicity > second.simplicity:
        text += f" {winner.name} comes first because it is simpler."
    return text


def show_winner(ranking: Ranking, knowledge: KnowledgeBase) -> None:
    winner = ranking.styles[0]
    summary = next(style.summary for style in knowledge.styles if style.id == winner.style_id)
    close_call = ""
    if ranking.close_call:
        close_call = (
            '<p class="close-call"><strong>This was a close call.</strong> '
            f"{escape(close_call_text(ranking))}</p>"
        )
    st.html(
        '<div class="result"><p class="lead">Archie recommends</p>'
        f"<h1>{escape(winner.name)}</h1><p>{escape(summary)}</p>{close_call}</div>"
    )


def show_points(recommendation: Recommendation) -> None:
    justification = recommendation.justification
    if not justification:
        st.html(section_title("Why it fits") + f'<p class="note">{NOT_AVAILABLE}</p>')
        return
    groups = [
        ("Why it fits", justification.reasons),
        ("Trade-offs", justification.trade_offs),
        ("Risks to manage", justification.risks),
    ]
    html = ""
    for title, points in groups:
        items = "".join(f"<li>{escape(point)}</li>" for point in points)
        html += f"<div>{section_title(title)}<ul>{items}</ul></div>"
    st.html(f'<div class="points">{html}</div>')


def show_ranking(ranking: Ranking) -> None:
    st.html(section_title("How the styles compare"))
    show_all = st.session_state.get("show_all", False)
    styles = ranking.styles if show_all else ranking.styles[:SHORT_RANKING]
    best = max(style.score for style in ranking.styles)
    bars = ""
    for index, style in enumerate(styles):
        # Scores can be negative
        width = max(style.score, 0) / best * 100 if best > 0 else 0
        bars += (
            f'<div class="bar{" first" if index == 0 else ""}">'
            f'<div class="bar-label"><span>{escape(style.name)}</span><span>{style.score:.2f}</span></div>'
            f'<div class="bar-track"><div style="width: {width:.0f}%"></div></div></div>'
        )
    st.html(f'<div class="bars">{bars}</div>')
    st.button(
        "Show fewer styles" if show_all else f"Show all {len(ranking.styles)} styles",
        type="tertiary",
        on_click=lambda: st.session_state.update(show_all=not show_all),
    )
    with st.expander("How each score was calculated"):
        st.markdown(
            "**Score = weighted average of the style's ratings + adjustments.** "
            "Each fact you ticked adds or removes points."
        )
        st.dataframe(
            [
                {
                    "Style": style.name,
                    "Score": round(style.score, 2),
                    "From ratings": round(style.rating_score, 2),
                    "Adjustments": ", ".join(
                        f"{name} {value:+g}" for name, value in style.adjustments.items()
                    ) or "none",
                }
                for style in ranking.styles
            ],
            hide_index=True,
        )


def show_design(design: Design | None) -> None:
    st.html(section_title("Main components"))
    if not design:
        st.html(f'<p class="note">{NOT_AVAILABLE}</p>')
        return
    st.graphviz_chart(to_graphviz(design), width="stretch")
    with st.expander("What each component does"):
        st.dataframe(
            [{"Component": c.name, "Responsibility": c.responsibility} for c in unique_components(design)],
            hide_index=True,
        )


def show_runners_up(recommendation: Recommendation) -> None:
    html = ""
    for style, explanation in zip(recommendation.ranking.styles[1:3], recommendation.runner_ups):
        text = explanation.why_not_chosen if explanation else NOT_AVAILABLE
        html += f"<div><h3>{escape(style.name)}</h3><p>{escape(text)}</p></div>"
    st.html(f'{section_title("Why not the others?")}<div class="others">{html}</div>')


def show_download(recommendation: Recommendation, model: str) -> None:
    text, weights, signals = st.session_state.recommended_with
    report = to_markdown(
        text, weights, signals, recommendation, model, st.session_state.analysis.seconds
    )
    st.download_button(
        "Download report",
        data=report,
        file_name=f"archie_report_{datetime.now():%Y%m%d-%H%M}.md",
        mime="text/markdown",
        type="primary",
        on_click="ignore",
    )


def show_recommendation(model: str, knowledge: KnowledgeBase) -> None:
    recommendation = st.session_state.recommendation
    show_winner(recommendation.ranking, knowledge)
    if recommendation.errors:
        with st.container():
            st.warning(
                "Some parts could not be created. Check that Ollama is running, then click "
                "**Change priorities** and **Recommend an architecture** to try again."
            )
            with st.expander("Details"):
                st.text("\n".join(recommendation.errors))
    show_points(recommendation)
    ranking_column, design_column = st.columns(2, gap="large")
    with ranking_column:
        show_ranking(recommendation.ranking)
    with design_column:
        show_design(recommendation.design)
    show_runners_up(recommendation)
    with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
        show_download(recommendation, model)
        st.button("Change priorities", type="tertiary", on_click=go_to, args=(2,))
        st.button("Start again", type="tertiary", on_click=start_again)


st.html(STYLE)

try:
    config, provider, knowledge = get_services()
except (ConfigError, KnowledgeError) as error:
    st.error(f"**Archie could not start.** {error}")
    st.stop()

keep_inputs()
show_header()

with st.container(key="main"):
    step = st.session_state.step
    with st.container(key=f"step{step}"):
        if step == 1:
            show_requirements(provider)
        elif step == 2:
            show_review(provider, knowledge)
        else:
            show_recommendation(config.model, knowledge)
    scroll_to_top(step)
