"""Archie: Streamlit user interface. All logic lives in the archie/ package."""

import time
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st

from archie.config import ConfigError, get_provider, load_config
from archie.diagram import to_graphviz
from archie.export import to_markdown
from archie.knowledge import KnowledgeBase, KnowledgeError, load_knowledge
from archie.llm import LLMError, ModelNotInstalledError, NotRunningError
from archie.models import ATTRIBUTES, SIGNALS, AttributeAnalysis, Design, SignalAnalysis
from archie.pipeline import Recommendation, analyse, recommend
from archie.scoring import CLOSE_CALL_LIMIT, Ranking, ScoringError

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
LOGO = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='28'%3E"
    "%3Cpath d='M3 26V14a11 11 0 0 1 22 0v12h-6V14a5 5 0 0 0-10 0v12z' fill='%231B6B43'/%3E%3C/svg%3E"
)
INPUT_KEYS = (
    "requirements",
    "example",
    *(f"weight_{name}" for name in ATTRIBUTES),
    *(f"signal_{name}" for name in SIGNALS),
)

# Page styling that the theme in .streamlit/config.toml cannot set
STYLE = """
<style>
[data-testid="stHeader"] { display: none; }
/* Pale arches from the logo in the bottom corners; they stay still while the page scrolls */
[data-testid="stAppViewContainer"] {
    background-image:
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 440 400' fill='none' stroke-width='44'%3E%3Cpath d='M22 400V240a198 198 0 0 1 396 0v160' stroke='%23F1F8F3'/%3E%3Cpath d='M94 400V240a126 126 0 0 1 252 0v160' stroke='%23E6F2EA'/%3E%3Cpath d='M166 400V240a54 54 0 0 1 108 0v160' stroke='%23F1F8F3'/%3E%3C/svg%3E"),
        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 260' fill='none' stroke-width='44'%3E%3Cpath d='M22 260V150a128 128 0 0 1 256 0v110' stroke='%23F1F8F3'/%3E%3Cpath d='M94 260V150a56 56 0 0 1 112 0v110' stroke='%23E6F2EA'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right -90px bottom, left -110px bottom;
    background-size: 300px auto, 220px auto;
}
[data-testid="stMainBlockContainer"] { padding: 24px 40px 64px; max-width: none; }

/* Header */
.brand { display: flex; align-items: center; gap: 10px; font-size: 22px; font-weight: 700; }
.brand img { width: 28px; height: 28px; }
.st-key-header { margin-bottom: 16px; }
.st-key-nav { gap: 8px 28px; }
.st-key-nav button { padding: 10px 0; min-height: 0; border-radius: 0; color: #1B6B43; }
.st-key-nav button p { font-size: 15px; }
.st-key-nav button:disabled { color: #56665C; }
.st-key-nav [class*="_current"] button { color: #1B6B43; border-bottom: 2px solid #1B6B43; }
.st-key-nav [class*="_current"] button p { font-weight: 600; }

/* One centred column per step */
.st-key-step1, .st-key-step2, .st-key-step3 { margin: 0 auto; }
.st-key-step1 { max-width: 752px; gap: 28px; padding-top: 24px; }
.st-key-step2 { max-width: 992px; gap: 20px; }
.st-key-step3 { max-width: 992px; gap: 52px; }

.intro h1 {
    margin: 0 0 12px; padding: 0; font-size: 38px; line-height: 1.15;
    font-weight: 600; letter-spacing: -0.02em;
}
.st-key-step1 .intro h1 { font-size: 44px; }
.intro p { margin: 0; font-size: 18px; line-height: 1.55; color: #56665C; max-width: 620px; }
.section { margin: 0; padding: 0; font-size: 20px; font-weight: 600; line-height: 1.3; }
.st-key-step2 .section { margin-top: 20px; }
.note { font-size: 15px; color: #56665C; }

/* Buttons */
.st-key-main button[kind="primary"] {
    min-height: 52px; padding: 0 32px; border-radius: 10px;
}
.st-key-main button[kind="primary"] p { font-size: 17px; font-weight: 600; }
.st-key-main button[kind="tertiary"] { color: #1B6B43; min-height: 44px; padding: 0; }
.st-key-main button[kind="tertiary"] p {
    font-size: 16px; font-weight: 500; text-decoration: underline;
}
.st-key-main button[kind="tertiary"]:hover { color: #124D30; }
.stButton button:focus-visible, .stDownloadButton button:focus-visible {
    outline: 3px solid #8CCBA6; outline-offset: 2px;
}

/* Keeps room for the loading text, which appears a moment after the scroll */
.st-key-status { min-height: 64px; scroll-margin-bottom: 24px; }

/* Step 1 */
.st-key-requirements label p { font-size: 15px; font-weight: 600; }
.st-key-requirements [data-testid="stTextAreaRootElement"], .st-key-requirements [data-baseweb="textarea"] { border-radius: 12px; }
.st-key-requirements textarea { padding: 20px; font-size: 17px; line-height: 1.6; }
.st-key-example button {
    min-height: 44px; padding: 0 18px; border-radius: 22px;
    color: #1B6B43; border: 1px solid #B9D3C3; background: #FFFFFF;
}
.st-key-example button p { font-size: 15px; font-weight: 500; }
.st-key-example button[kind="pillsActive"], .st-key-example button[aria-checked="true"],
.st-key-example [data-testid="stBaseButton-pillsActive"] { background: #DDEFE4; border-color: #B9D3C3; }
.st-key-example [role="radiogroup"], .st-key-example [data-baseweb="button-group"] { gap: 10px; }

/* Step 2 */
.st-key-step2 [data-testid="stHorizontalBlock"] { row-gap: 20px; }
.st-key-review_actions { margin-top: 20px; }
.quality { display: flex; justify-content: space-between; align-items: baseline; font-size: 16px; font-weight: 600; }
.quality .value { font-size: 15px; color: #1B6B43; }
.quality .value.off { color: #56665C; }
.quality-help { font-size: 14px; color: #56665C; }
/* The word next to the name replaces the slider's own number */
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBar"] { display: none; }
.stCheckbox label p { font-size: 16px; }

/* Step 3 */
.result { background: #E9F5ED; border-radius: 16px; padding: 40px; }
.result .lead { margin: 0 0 14px; font-size: 16px; font-weight: 500; color: #1B6B43; }
.result h1 {
    margin: 0 0 14px; padding: 0; font-size: 44px; line-height: 1.12;
    font-weight: 600; letter-spacing: -0.02em;
}
.result p { margin: 0; font-size: 18px; line-height: 1.55; max-width: 640px; }
.result .close-call { margin-top: 20px; font-size: 16px; color: #3F5247; }
.result strong { font-weight: 600; color: #15251C; }

.points { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr)); gap: 32px 44px; }
.points ul { margin: 12px 0 0; padding-left: 20px; }
.points li { margin: 0 0 8px; padding: 0; font-size: 16px; line-height: 1.55; }

.bars { display: flex; flex-direction: column; gap: 14px; margin-top: 4px; }
.bar-label { display: flex; justify-content: space-between; margin-bottom: 5px; font-size: 15px; font-variant-numeric: tabular-nums; }
.bar-track { height: 10px; background: #EDF3EF; border-radius: 5px; }
.bar-track div { height: 10px; background: #8CBFA2; border-radius: 5px; }
.bar.first .bar-label span:first-child { font-weight: 600; }
.bar.first .bar-track div { background: #1B6B43; }

.others { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 24px 56px; margin-top: 16px; }
.others h3 { margin: 0 0 4px; padding: 0; font-size: 16px; font-weight: 600; }
.others p { margin: 0; font-size: 16px; line-height: 1.55; color: #3F5247; }

@media (max-width: 640px) {
    [data-testid="stAppViewContainer"] { background-size: 200px auto, 0 0; }
    [data-testid="stMainBlockContainer"] { padding: 24px 20px 48px; }
    .result { padding: 28px 24px; }
}
</style>
"""

st.set_page_config(page_title="Archie", page_icon=LOGO, layout="wide")


# Loaded once and shared, because Streamlit reruns this file after every click
@st.cache_resource
def get_services():
    config = load_config()
    return config, get_provider(config), load_knowledge()


def keep_inputs() -> None:
    """Streamlit forgets inputs that are not on screen; setting them again keeps them."""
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
    """Later steps close again when the inputs they were based on change."""
    if st.session_state.get("analysed_text") != st.session_state.requirements.strip():
        return 1
    if "analysis" not in st.session_state:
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
    """Without this, a new step opens at the scroll position of the previous one."""
    st.html(
        f"<script>/* step {step} */ "
        "[0, 200].forEach(delay => setTimeout(() => "
        "document.querySelector('[data-testid=\"stMain\"]').scrollTo(0, 0), delay));</script>",
        unsafe_allow_javascript=True,
    )


def scroll_to_status() -> None:
    """Bring the loading text or message below a button into view, if it is off screen."""
    st.html(
        # The changing number makes the browser run the script again on every click
        f"<script>/* {time.time_ns()} */ setTimeout(() => "
        "document.querySelector('.st-key-status')?.scrollIntoView("
        "{behavior: 'smooth', block: 'nearest'}), 150);</script>",
        unsafe_allow_javascript=True,
    )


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
    # Fill the sliders and checkboxes with the model's answer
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
        with st.container(key="status"):
            scroll_to_status()
            run_analysis(provider)
            scroll_to_status()


def show_review(provider, knowledge: KnowledgeBase) -> None:
    show_intro(
        "Did Archie understand you?",
        "Check what matters most for your system and correct anything that looks wrong. "
        "Your choices decide the ranking.",
    )

    st.html(section_title("How important is each quality?"))
    # Ordered by the model's answer, so rows stay still while a slider moves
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
        with st.container(key="status"):
            scroll_to_status()
            run_recommendation(provider, knowledge)
            scroll_to_status()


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
        # Signal adjustments can push a score below 0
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
    # Same rule as the diagram: one row per component name
    components = {}
    for component in design.components:
        components.setdefault(" ".join(component.name.lower().split()), component)
    with st.expander("What each component does"):
        st.dataframe(
            [{"Component": c.name, "Responsibility": c.responsibility} for c in components.values()],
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
