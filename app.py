"""Archie: Streamlit user interface. All logic lives in the archie/ package."""

from pathlib import Path

import streamlit as st

from archie.config import ConfigError, get_provider, load_config
from archie.knowledge import load_knowledge
from archie.llm import LLMError
from archie.pipeline import analyse

EXAMPLES_DIR = Path(__file__).parent / "examples"
EXAMPLES = {
    "Online exams for 5,000 students": "online_exam.txt",
    "IoT sensor monitoring": "iot_monitoring.txt",
    "Monthly payroll": "payroll.txt",
}
NO_EXAMPLE = "Write my own"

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
    st.session_state.pop("analysis", None)


def run_analysis(provider) -> None:
    text = st.session_state.requirements.strip()
    if not text:
        st.warning("Please describe your system first, or pick an example.")
        return
    with st.spinner("Reading your requirements... this takes a few seconds."):
        try:
            st.session_state.analysis = analyse(text, provider)
        except LLMError as error:
            st.error(str(error))


def show_analysis(analysis, knowledge) -> None:
    st.subheader("2. What Archie found")
    st.caption(f"Analysed in {analysis.seconds:.1f} seconds.")

    left, right = st.columns(2)
    with left:
        st.markdown("**Most important quality attributes**")
        weights = sorted(
            ((name, weight) for name, weight in analysis.weights.model_dump().items() if weight),
            key=lambda item: item[1],
            reverse=True,
        )
        for name, weight in weights:
            st.progress(weight / 5, text=f"{name.capitalize()}: {weight} / 5")
    with right:
        st.markdown("**Facts about the system**")
        found = [s for s in knowledge.signals if getattr(analysis.signals, s.id)]
        for signal in found:
            st.badge(signal.meaning, icon=":material/check:", color="blue")
        if not found:
            st.caption("No facts found.")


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
        show_analysis(st.session_state.analysis, knowledge)

st.caption(f"Runs locally with {config.model} through Ollama.")
