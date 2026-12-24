"""Archie: Streamlit user interface.

This file only builds the page. All logic lives in the archie/ package.
"""

import streamlit as st

st.set_page_config(page_title="Archie")

st.title("Archie")
st.subheader("Your software architecture assistant")
st.write(
    "Describe your system's requirements in plain English, and Archie will "
    "suggest a suitable software architecture, explain why it was chosen "
    "and why the alternatives were not."
)
