"""Carrega a camada editorial nos entrypoints independentes e no integrador."""

from pathlib import Path

import streamlit as st


def aplicar_fundacao_visual():
    st.html(Path(__file__).with_name("fundacao_visual.css"))
