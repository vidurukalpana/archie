"""Archie: Streamlit user interface. All logic lives in the archie/ package."""

from datetime import datetime
from pathlib import Path

import altair as alt
import streamlit as st

from archie.config import ConfigError, get_provider, load_config
from archie.knowledge import load_knowledge
from archie.llm import LLMError, ModelNotInstalledError, NotRunningError
from archie.diagram import to_graphviz
from archie.export import to_markdown
from archie.knowledge import KnowledgeBase, KnowledgeError
from archie.models import ATTRIBUTES, SIGNALS, AttributeAnalysis, Design, SignalAnalysis
from archie.pipeline import Recommendation, analyse, recommend
from archie.prompts import ATTRIBUTE_MEANINGS
from archie.scoring import CLOSE_CALL_LIMIT, Ranking, ScoringError

EXAMPLES_DIR = Path(__file__).parent / "examples"
EXAMPLES = {
    "Online exams for 5,000 students": "online_exam.txt",
    "IoT sensor monitoring": "iot_monitoring.txt",
    "Monthly payroll": "payroll.txt",
}
NO_EXAMPLE = "Write my own"
NOT_AVAILABLE = "Not available: the model did not give a valid reply. Click **Recommend** to try again."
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


def show_llm_error(error: LLMError) -> None:
    if isinstance(error, NotRunningError):
        st.error(
            "**Ollama is not running.** Start the Ollama app (or run `ollama serve` "
            "in a terminal), then click **Analyse** again.",
            icon=":material/power_off:",
        )
    elif isinstance(error, ModelNotInstalledError):
        st.error(
            f"**The model `{error.model}` is not installed.** "
            "Run this command in a terminal, then click **Analyse** again:",
            icon=":material/download:",
        )
        st.code(f"ollama pull {error.model}", language="bash")
    else:
        st.error(
            f"**The model could not give a usable answer.** Please try again.\n\nDetails: {error}",
            icon=":material/error:",
        )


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
        except ScoringError:
            st.warning(
                "All sliders are at 0. Move at least one quality above 0, "
                "then click **Recommend** again.",
                icon=":material/tune:",
            )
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


def show_recommendation(recommendation: Recommendation, knowledge: KnowledgeBase) -> None:
    ranking = recommendation.ranking
    winner = ranking.styles[0]
    style = next(s for s in knowledge.styles if s.id == winner.style_id)

    st.subheader("3. Recommended architecture")
    st.markdown(f"## :blue[{winner.name}]")
    st.caption(f"Score {winner.score:.2f}")
    st.write(style.summary)
    st.markdown(
        "**Chosen for:** "
        + " ".join(f":blue-badge[{name.capitalize()}]" for name in recommendation.top_attributes)
    )

    justification = recommendation.justification
    if justification:
        reasons, trade_offs, risks = st.tabs(["Reasons", "Trade-offs", "Risks"])
        for tab, points in [
            (reasons, justification.reasons),
            (trade_offs, justification.trade_offs),
            (risks, justification.risks),
        ]:
            tab.markdown("\n".join(f"- {point}" for point in points))
    else:
        st.warning(NOT_AVAILABLE, icon=":material/info:")

    st.markdown("#### Why not the others?")
    columns = st.columns(2, gap="medium")
    for column, runner_up, explanation in zip(
        columns, ranking.styles[1:3], recommendation.runner_ups
    ):
        with column.container(border=True):
            st.markdown(f"**{runner_up.name}**")
            st.caption(f"Score {runner_up.score:.2f}")
            if explanation:
                st.write(explanation.why_not_chosen)
            else:
                st.warning(NOT_AVAILABLE, icon=":material/info:")


def show_design(design: Design | None) -> None:
    st.subheader("4. Component diagram")
    if not design:
        st.warning(NOT_AVAILABLE, icon=":material/info:")
        return
    st.graphviz_chart(to_graphviz(design), width="stretch")
    st.dataframe(
        [{"Component": c.name, "Responsibility": c.responsibility} for c in design.components],
        hide_index=True,
        width="stretch",
    )


def show_ranking(ranking: Ranking) -> None:
    st.subheader("5. How the styles were ranked")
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


def show_download(recommendation: Recommendation, model: str) -> None:
    st.subheader("6. Save the result")
    text, weights, signals = st.session_state.recommended_with
    report = to_markdown(
        text, weights, signals, recommendation, model, st.session_state.analysis.seconds
    )
    st.download_button(
        "Download report (Markdown)",
        data=report,
        file_name=f"archie_report_{datetime.now():%Y%m%d-%H%M}.md",
        mime="text/markdown",
        type="primary",
        icon=":material/download:",
    )
    st.caption("The report contains everything above, with the diagram in Mermaid format.")


st.title(":blue[Archie]")
st.markdown("##### Your software architecture assistant")
st.write(
    "Describe your system in plain English. Archie suggests a suitable architecture, "
    "explains why it was chosen and why the alternatives were not."
)

try:
    config, provider, knowledge = get_services()
except (ConfigError, KnowledgeError) as error:
    st.error(f"**Archie could not start.** {error}", icon=":material/error:")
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
    if recommendation.errors:
        st.warning(
            "Some parts could not be created, so they show **Not available**. "
            "Check that Ollama is running, then click **Recommend** to try again.",
            icon=":material/warning:",
        )
        with st.expander("Details"):
            st.markdown("\n".join(f"- {error}" for error in recommendation.errors))
    with st.container(border=True):
        show_recommendation(recommendation, knowledge)
    with st.container(border=True):
        show_design(recommendation.design)
    with st.container(border=True):
        show_ranking(recommendation.ranking)
    with st.container(border=True):
        show_download(recommendation, config.model)

st.caption(f"Runs locally with {config.model} through Ollama.")
