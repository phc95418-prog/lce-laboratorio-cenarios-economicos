"""Carrega a aparência das figuras nativas sem alterar a configuração Plotly."""

from functools import lru_cache
import json
from pathlib import Path

import streamlit as st

_ROOT = Path(__file__).parent

LOCALE_PLOTLY = {
    "locale": "pt-BR",
    "locales": {"pt-BR": {"dictionary": {
        "Download plot as a PNG": "Baixar gráfico como PNG",
        "Zoom": "Ampliar por região",
        "Pan": "Deslocar",
        "Zoom in": "Aproximar",
        "Zoom out": "Afastar",
        "Autoscale": "Escala automática",
        "Reset axes": "Restaurar eixos",
        "Box Select": "Selecionar por região",
        "Lasso Select": "Selecionar à mão livre",
    }, "format": {}}},
}


def javascript_locale_plotly():
    return "const localePlotlyLCE = " + json.dumps(LOCALE_PLOTLY, ensure_ascii=False) + ";\n"



@lru_cache
def javascript_tema_graficos():
    return javascript_locale_plotly() + (_ROOT / "tema_graficos.js").read_text(encoding="utf-8")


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
