"""Archie: Streamlit user interface. All logic lives in the archie/ package."""

from datetime import datetime
from pathlib import Path

import altair as alt
import streamlit as st

from archie.config import ConfigError, get_provider, load_config
from archie.diagram import to_graphviz
from archie.export import to_markdown
from archie.knowledge import KnowledgeBase, KnowledgeError, load_knowledge
from archie.llm import LLMError, ModelNotInstalledError, NotRunningError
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
DARK_TEXT = "#14213D"

# Page styling that the theme in .streamlit/config.toml cannot set
STYLE = """
<style>
[data-testid="stMainBlockContainer"] { padding-top: 1.5rem; }
.archie-hero {
    background: linear-gradient(120deg, #1F4FD8 0%, #3B7BF6 100%);
    border-radius: 16px; padding: 26px 34px; color: #FFFFFF;
    display: flex; justify-content: space-between; align-items: center; gap: 24px;
}
.archie-hero h1 { color: #FFFFFF; margin: 0; padding: 0; font-size: 2.6rem; }
.archie-hero .tagline { font-size: 1.15rem; font-weight: 600; margin: 2px 0 6px; }
.archie-hero p { color: #E3EBFF; margin: 0; }
.archie-steps { display: flex; gap: 10px; margin-top: 16px; flex-wrap: wrap; }
.archie-step {
    background: rgba(255, 255, 255, 0.15); border: 1px solid rgba(255, 255, 255, 0.4);
    border-radius: 999px; padding: 4px 14px; font-size: 0.9rem;
}
.archie-model {
    background: #FFFFFF; color: #1F4FD8; border-radius: 12px;
    padding: 10px 16px; font-size: 0.9rem; white-space: nowrap;
}
</style>
"""

st.set_page_config(page_title="Archie", page_icon=":material/architecture:", layout="wide")


# Loaded once and shared, because Streamlit reruns this file after every click
@st.cache_resource
def get_services():
    config = load_config()
    return config, get_provider(config), load_knowledge()


def show_hero(model: str) -> None:
    st.html(
        STYLE
        + f"""
<div class="archie-hero">
  <div>
    <h1>Archie</h1>
    <div class="tagline">Your software architecture assistant</div>
    <p>Describe your system in plain English. Archie suggests a suitable architecture,
    explains why it was chosen and why the alternatives were not.</p>
    <div class="archie-steps">
      <span class="archie-step">1&nbsp; Describe your system</span>
      <span class="archie-step">2&nbsp; Check what Archie found</span>
      <span class="archie-step">3&nbsp; Get your recommendation</span>
    </div>
  </div>
  <div class="archie-model">Runs locally<br><b>{model}</b> via Ollama</div>
</div>
"""
    )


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


def show_review(knowledge: KnowledgeBase) -> None:
    analysis = st.session_state.analysis
    st.subheader(":material/tune: 2. Check and adjust")
    st.caption(
        f"Archie read your requirements in {analysis.seconds:.1f} seconds. "
        "A small model can make mistakes, so please check its answer and correct it."
    )

    st.markdown("**How important is each quality?** &nbsp; :gray[0 = does not matter, 5 = critical]")
    columns = st.columns(2, gap="large")
    for index, name in enumerate(ATTRIBUTES):
        columns[index % 2].slider(
            name.capitalize(),
            min_value=0,
            max_value=5,
            key=f"weight_{name}",
            help=f"The system {ATTRIBUTE_MEANINGS[name]}.",
        )

    st.markdown("**Which facts are true for the system?** &nbsp; :gray[These move some styles up or down]")
    columns = st.columns(2, gap="large")
    for index, signal in enumerate(knowledge.signals):
        columns[index % 2].checkbox(signal.meaning, key=f"signal_{signal.id}")


def show_summary(recommendation: Recommendation) -> None:
    ranking = recommendation.ranking
    winner, runner_up = ranking.styles[0], ranking.styles[1]
    gap = winner.score - runner_up.score
    # Every card has a second line, so all four have the same height
    cards = [
        ("Recommended", winner.name, f"score {winner.score:.2f}", ":material/verified:"),
        ("Runner-up", runner_up.name, f"score {runner_up.score:.2f}", ":material/compare_arrows:"),
        (
            "Result",
            "Close call" if ranking.close_call else "Clear winner",
            f"{gap:.2f} points apart",
            ":material/balance:",
        ),
        (
            "Time to recommend",
            f"{sum(recommendation.timings.values()):.1f} s",
            f"{len(recommendation.timings)} model calls",
            ":material/timer:",
        ),
    ]
    for column, (label, value, note, icon) in zip(st.columns(4), cards):
        column.metric(
            label, value, note, delta_color="off", delta_arrow="off", icon=icon, border=True
        )


def show_recommendation(recommendation: Recommendation, knowledge: KnowledgeBase) -> None:
    winner = recommendation.ranking.styles[0]
    style = next(s for s in knowledge.styles if s.id == winner.style_id)

    st.subheader(":material/verified: 3. Recommended architecture")
    st.markdown(f"## :blue[{winner.name}]")
    st.write(style.summary)
    st.markdown(
        "**Chosen for:** "
        + " ".join(f":blue-badge[{name.capitalize()}]" for name in recommendation.top_attributes)
    )

    justification = recommendation.justification
    if justification:
        reasons, trade_offs, risks = st.tabs(
            [":material/thumb_up: Reasons", ":material/balance: Trade-offs", ":material/warning: Risks"]
        )
        for tab, points in [
            (reasons, justification.reasons),
            (trade_offs, justification.trade_offs),
            (risks, justification.risks),
        ]:
            tab.markdown("\n".join(f"- {point}" for point in points))
    else:
        st.warning(NOT_AVAILABLE, icon=":material/info:")


def show_runners_up(recommendation: Recommendation) -> None:
    st.subheader(":material/compare_arrows: 4. Why not the others?")
    for runner_up, explanation in zip(
        recommendation.ranking.styles[1:3], recommendation.runner_ups
    ):
        with st.container(border=True):
            st.markdown(f"**{runner_up.name}** &nbsp; :gray[score {runner_up.score:.2f}]")
            if explanation:
                st.write(explanation.why_not_chosen)
            else:
                st.warning(NOT_AVAILABLE, icon=":material/info:")


def show_design(design: Design | None) -> None:
    st.subheader(":material/account_tree: 5. Component diagram")
    if not design:
        st.warning(NOT_AVAILABLE, icon=":material/info:")
        return
    # Same rule as the diagram: one row per component name
    components = {}
    for component in design.components:
        components.setdefault(component.name.strip().lower(), component)

    diagram, table = st.columns([3, 2], gap="large")
    diagram.graphviz_chart(to_graphviz(design), width="stretch")
    table.dataframe(
        [{"Component": c.name, "Responsibility": c.responsibility} for c in components.values()],
        hide_index=True,
        width="stretch",
    )


def show_ranking(ranking: Ranking) -> None:
    st.subheader(":material/leaderboard: 6. How the styles were ranked")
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
    bars = alt.Chart(alt.Data(values=rows)).mark_bar(cornerRadiusEnd=4, height=20).encode(
        x=alt.X("Score:Q", title="Score"),
        y=alt.Y("Style:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13)),
        color=alt.condition(alt.datum.Rank == 1, alt.value(BLUE), alt.value(LIGHT_BLUE)),
        tooltip=["Rank:O", "Style:N", "Score:Q", "From ratings:Q", "Signal adjustments:N"],
    )
    labels = bars.mark_text(align="left", dx=6, fontSize=13, fontWeight="bold").encode(
        text=alt.Text("Score:Q", format=".2f"),
        color=alt.value(DARK_TEXT),
    )
    st.altair_chart((bars + labels).properties(height=340), width="stretch")

    with st.expander("How each score was calculated", icon=":material/calculate:"):
        st.markdown(
            "**Score = weighted average of the style's ratings + signal adjustments.** "
            "Each style is rated 1 to 5 for every quality. The ratings are averaged "
            "using your weights, then each true fact adds or removes points."
        )
        st.dataframe(rows, hide_index=True, width="stretch")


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
        icon=":material/download:",
        width="stretch",
        help="A Markdown file with everything shown below, including the diagram.",
    )


try:
    config, provider, knowledge = get_services()
except (ConfigError, KnowledgeError) as error:
    st.error(f"**Archie could not start.** {error}", icon=":material/error:")
    st.stop()

show_hero(config.model)

describe_column, review_column = st.columns(2, gap="medium")

with describe_column.container(border=True):
    st.subheader(":material/edit_note: 1. Describe your system")
    st.selectbox(
        "Start from an example",
        [NO_EXAMPLE, *EXAMPLES],
        key="example",
        on_change=load_example,
    )
    st.text_area(
        "Requirements",
        key="requirements",
        height=400,
        placeholder="For example: who uses the system, how many users, what must never fail, "
        "who builds it and where the data must be kept.",
    )
    if st.button("Analyse", type="primary", icon=":material/search:", width="stretch"):
        run_analysis(provider)

with review_column.container(border=True):
    if "analysis" in st.session_state:
        show_review(knowledge)
        if st.button("Recommend", type="primary", icon=":material/auto_awesome:", width="stretch"):
            run_recommendation(provider, knowledge)
    else:
        st.subheader(":material/tune: 2. Check and adjust")
        st.info(
            "Describe your system on the left, or pick an example, then click **Analyse**.",
            icon=":material/arrow_back:",
        )
        st.markdown(
            "**What happens next**\n\n"
            "1. :material/psychology: Archie reads your text and picks the most important "
            "qualities, such as security or scalability.\n"
            "2. :material/fact_check: It finds facts about your system, such as a small team "
            "or data that arrives non-stop.\n"
            "3. :material/tune: You check these here and correct anything that is wrong.\n"
            "4. :material/leaderboard: Archie scores 10 architecture styles and explains the "
            "best one, why the others lost, and draws its components."
        )

if "recommendation" in st.session_state:
    recommendation = st.session_state.recommendation
    st.write("")
    title, download = st.columns([4, 1], vertical_alignment="center")
    title.header(":blue[Your recommendation]")
    with download:
        show_download(recommendation, config.model)

    if st.session_state.recommended_with != current_inputs():
        st.info(
            "You changed the requirements or the values above, so this recommendation "
            "is out of date. Click **Recommend** to update it.",
            icon=":material/update:",
        )
    if recommendation.errors:
        st.warning(
            "Some parts could not be created, so they show **Not available**. "
            "Check that Ollama is running, then click **Recommend** to try again.",
            icon=":material/warning:",
        )
        with st.expander("Details"):
            st.markdown("\n".join(f"- {error}" for error in recommendation.errors))

    show_summary(recommendation)

    recommendation_column, runners_up_column = st.columns(2, gap="medium")
    with recommendation_column.container(border=True):
        show_recommendation(recommendation, knowledge)
    with runners_up_column.container(border=True):
        show_runners_up(recommendation)
    with st.container(border=True):
        show_design(recommendation.design)
    with st.container(border=True):
        show_ranking(recommendation.ranking)
