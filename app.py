"""Archie: Streamlit user interface. All logic lives in the archie/ package."""

from pathlib import Path

import altair as alt
import streamlit as st

from archie.config import ConfigError, get_provider, load_config
from archie.knowledge import load_knowledge
from archie.llm import LLMError
from archie.models import ATTRIBUTES, SIGNALS, AttributeAnalysis, SignalAnalysis
from archie.pipeline import analyse, recommend
from archie.prompts import ATTRIBUTE_MEANINGS
from archie.scoring import CLOSE_CALL_LIMIT, Ranking, ScoringError

EXAMPLES_DIR = Path(__file__).parent / "examples"
EXAMPLES = {
    "Online exams for 5,000 students": "online_exam.txt",
    "IoT sensor monitoring": "iot_monitoring.txt",
    "Monthly payroll": "payroll.txt",
}
NO_EXAMPLE = "Write my own"
BLUE = "#1F4FD8"
LIGHT_BLUE = "#A9C1F5"

st.set_page_config(page_title="Archie", page_icon=":material/architecture:")


# Loaded once and shared, because Streamlit reruns this file after every click
@st.cache_resource
def get_services():
    config = load_config()
    return config, get_provider(config), load_knowledge()


def load_example() -> None:
    choice = st.session_state.example
    if choice != NO_EXAMPLE:
        path = EXAMPLES_DIR / EXAMPLES[choice]
        st.session_state.requirements = path.read_text(encoding="utf-8").strip()
    for key in ("analysis", "recommendation", "recommended_with"):
        st.session_state.pop(key, None)


def run_analysis(provider) -> None:
    text = st.session_state.requirements.strip()
    if not text:
        st.warning("Please describe your system first, or pick an example.")
        return
    with st.spinner("Reading your requirements... this takes a few seconds."):
        try:
            analysis = analyse(text, provider)
        except LLMError as error:
            st.error(str(error))
            return
    st.session_state.analysis = analysis
    # Fill the sliders and checkboxes with the model's answer
    for name in ATTRIBUTES:
        st.session_state[f"weight_{name}"] = getattr(analysis.weights, name)
    for name in SIGNALS:
        st.session_state[f"signal_{name}"] = getattr(analysis.signals, name)
    st.session_state.pop("recommendation", None)


def current_inputs() -> tuple[str, AttributeAnalysis, SignalAnalysis]:
    weights = AttributeAnalysis(**{n: st.session_state[f"weight_{n}"] for n in ATTRIBUTES})
    signals = SignalAnalysis(**{n: st.session_state[f"signal_{n}"] for n in SIGNALS})
    return st.session_state.requirements.strip(), weights, signals


def run_recommendation(provider, knowledge) -> None:
    text, weights, signals = current_inputs()
    with st.spinner("Ranking styles and writing the explanation... this takes about 10 seconds."):
        try:
            st.session_state.recommendation = recommend(text, weights, signals, provider, knowledge)
        except ScoringError as error:
            st.warning(str(error))
            return
    st.session_state.recommended_with = (text, weights, signals)


def show_review(knowledge) -> None:
    analysis = st.session_state.analysis
    st.subheader("2. Check and adjust")
    st.caption(
        f"Archie read your requirements in {analysis.seconds:.1f} seconds. "
        "A small model can make mistakes, so please check its answer and correct it."
    )

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**How important is each quality?**")
        st.caption("0 = does not matter, 5 = critical")
        for name in ATTRIBUTES:
            st.slider(
                name.capitalize(),
                min_value=0,
                max_value=5,
                key=f"weight_{name}",
                help=f"The system {ATTRIBUTE_MEANINGS[name]}.",
            )
    with right:
        st.markdown("**Which facts are true for the system?**")
        st.caption("These facts move some styles up or down.")
        for signal in knowledge.signals:
            st.checkbox(signal.meaning, key=f"signal_{signal.id}")


def show_ranking(ranking: Ranking) -> None:
    st.subheader("3. Ranking of all styles")
    winner = ranking.styles[0]
    if ranking.close_call:
        runner_up = ranking.styles[1]
        st.info(
            f"**Close call:** {winner.name} and {runner_up.name} are within "
            f"{CLOSE_CALL_LIMIT} points of each other. {winner.name} is listed first "
            "because it is simpler. Both are good options.",
            icon=":material/balance:",
        )

    rows = [
        {
            "Rank": rank,
            "Style": style.name,
            "Score": round(style.score, 2),
            "From ratings": round(style.rating_score, 2),
            "Signal adjustments": ", ".join(
                f"{name} {value:+g}" for name, value in style.adjustments.items()
            ) or "none",
        }
        for rank, style in enumerate(ranking.styles, start=1)
    ]
    order = [row["Style"] for row in rows]
    bars = alt.Chart(alt.Data(values=rows)).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("Score:Q", title="Score"),
        y=alt.Y("Style:N", sort=order, title=None),
        color=alt.condition(
            alt.datum.Rank == 1, alt.value(BLUE), alt.value(LIGHT_BLUE)
        ),
        tooltip=["Rank:O", "Style:N", "Score:Q", "From ratings:Q", "Signal adjustments:N"],
    )
    labels = bars.mark_text(align="left", dx=4, color="#14213D").encode(
        text=alt.Text("Score:Q", format=".2f")
    )
    st.altair_chart((bars + labels).properties(height=360), width="stretch")

    with st.expander("How each score was calculated", icon=":material/calculate:"):
        st.markdown(
            "**Score = weighted average of the style's ratings + signal adjustments.** "
            "Each style is rated 1 to 5 for every quality. The ratings are averaged "
            "using your weights, then each true fact adds or removes points."
        )
        st.dataframe(rows, hide_index=True, width="stretch")


st.title(":blue[Archie]")
st.markdown("##### Your software architecture assistant")
st.write(
    "Describe your system in plain English. Archie suggests a suitable architecture, "
    "explains why it was chosen and why the alternatives were not."
)

try:
    config, provider, knowledge = get_services()
except ConfigError as error:
    st.error(str(error))
    st.stop()

with st.container(border=True):
    st.subheader("1. Describe your system")
    st.selectbox(
        "Start from an example",
        [NO_EXAMPLE, *EXAMPLES],
        key="example",
        on_change=load_example,
    )
    st.text_area(
        "Requirements",
        key="requirements",
        height=260,
        placeholder="For example: who uses the system, how many users, what must never fail, "
        "who builds it and where the data must be kept.",
    )
    if st.button("Analyse", type="primary", icon=":material/search:"):
        run_analysis(provider)

if "analysis" in st.session_state:
    with st.container(border=True):
        show_review(knowledge)
        if st.button("Recommend", type="primary", icon=":material/auto_awesome:"):
            run_recommendation(provider, knowledge)

if "recommendation" in st.session_state:
    if st.session_state.recommended_with != current_inputs():
        st.info(
            "You changed the requirements or the values above, so this recommendation "
            "is out of date. Click **Recommend** to update it.",
            icon=":material/update:",
        )
    recommendation = st.session_state.recommendation
    winner = recommendation.ranking.styles[0]
    st.success(f"Recommended architecture: **{winner.name}**", icon=":material/check_circle:")
    with st.container(border=True):
        show_ranking(recommendation.ranking)

st.caption(f"Runs locally with {config.model} through Ollama.")
