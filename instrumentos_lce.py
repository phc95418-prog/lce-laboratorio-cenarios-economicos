"""Instrumentos de apresentação compartilhados pelos módulos do LCE."""
from contextlib import contextmanager
from pathlib import Path

import streamlit as st

_PASTA = Path(__file__).parent


def comandos_auxiliares(chave):
    return st.container(horizontal=True, horizontal_alignment="right",
                        gap="small", key=f"lce_aux_{chave}")


def comando(rotulo, chave):
    icones = {"Configurações": "settings", "Ajuda": "help_outline", "Exportar": "download"}
    return st.popover(rotulo, icon=f":material/{icones[rotulo]}:", key=chave)


def aparencia(chave):
    componente = st.components.v2.component(
        "lce_aparencia", isolate_styles=False,
        js=(_PASTA / "aparencia_modulo01.js").read_text(encoding="utf-8"),
    )
    componente(key=chave, data={})


def observar_lateral():
    js = (_PASTA / "lateral_nativa.js").read_text(encoding="utf-8")
    st.components.v2.component(
        "lce_lateral_nativa",
        js=js + "\nexport default ({parentElement}) => observarLateralNativa(parentElement);",
    )(key="lce_lateral_nativa", data={})


@contextmanager
def acoes_laterais(chave):
    with st.sidebar, st.container(key=chave):
        st.header("Ações da investigação", anchor=False)
        yield
