"""Carrega a aparência das figuras nativas sem alterar a configuração Plotly."""

from functools import lru_cache
from pathlib import Path

import streamlit as st

_ROOT = Path(__file__).parent


@lru_cache
def javascript_tema_graficos():
    return (_ROOT / "tema_graficos.js").read_text(encoding="utf-8")


@st.cache_resource
def _componente_tema():
    return st.components.v2.component(
        "lce_tema_graficos_nativos", html='<span hidden></span>',
        js=javascript_tema_graficos() + "\n" +
        (_ROOT / "tema_graficos_nativos.js").read_text(encoding="utf-8"),
        isolate_styles=False,
    )


def aplicar_tema_graficos_nativos():
    _componente_tema()(key="lce_tema_graficos_nativos", width="content", height="content")
