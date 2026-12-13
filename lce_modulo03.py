"""Entrypoint experimental independente do Módulo 03 e seus quatro ambientes."""

from pathlib import Path

import streamlit as st

from instrumentos_lce import aparencia, comando, comandos_auxiliares, observar_lateral

from fundacao_visual import aplicar_fundacao_visual

from modulo_03.interface_livre import render as render_livre
from modulo_03.interface_individual import render as render_individual
from modulo_03.interface_comparacao_consumidores import render as render_comparacao
from modulo_03.interface_experimento_b import render as render_experimento_b


PAGES = ("Exploração livre", "Experimento A · Escolha individual",
         "Experimento A · Comparação entre consumidores",
         "Experimento B · Mudanças na escolha ótima")
PREFIXES = ("m03_livre_", "m03_ai_", "m03_ac_", "m03_eb_")
RENDERERS = (render_livre, render_individual, render_comparacao,
             render_experimento_b)


def _switch_page() -> None:
    previous = st.session_state["m03_active_page"]
    new = st.session_state["m03_page"]
    old_prefix = PREFIXES[PAGES.index(previous)]
    st.session_state["m03_saved_" + previous] = {
        key: value for key, value in st.session_state.items()
        if key.startswith(old_prefix) and not key.endswith(("_graph", "_hint_button"))
    }
    for key, value in st.session_state.get("m03_saved_" + new, {}).items():
        st.session_state[key] = value
    st.session_state["m03_active_page"] = new


st.set_page_config(page_title="LCE · Módulo 03 — Decisões do Consumidor", layout="wide",
                   initial_sidebar_state="collapsed")
if not st.session_state.get("_lce_integrado", False):
    aplicar_fundacao_visual()

observar_lateral()

st.session_state.setdefault("m03_active_page", PAGES[0])
st.session_state.setdefault("m03_page", st.session_state["m03_active_page"])

AJUDA = (
    "Edite renda, preços e preferência. Informe uma cesta manual ou clique no gráfico "
    "para verificar se ela cabe no orçamento.",
    "Escolha o tipo de preferência e edite o orçamento. Compare a cesta manual "
    "com a solução ótima exibida no gráfico.",
    "Altere o orçamento comum e as preferências de A e B. Clique em um ótimo no gráfico "
    "para consultar a cesta do consumidor correspondente.",
    "Fixe a referência em Ações e altere as condições do cenário atual. "
    "Em Visualização você pode abrir as camadas para analisar os efeitos da mudança.",
)


def navegar():
    atual = PAGES.index(st.session_state["m03_page"])
    with comandos_auxiliares("m03"):
        with comando("Configurações", "m03_configuracoes"):
            st.subheader("Aparência", anchor=False)
            aparencia("m03_aparencia")
        with comando("Ajuda", "m03_ajuda"):
            st.write(AJUDA[atual])
            st.caption("Use Visualização para ajustar o gráfico e Ações para restaurar a investigação.")
            st.caption("Nos campos de texto, digite decimais com ponto, como 120.5. "
                       "O ícone do gráfico e o menu Exportar baixam o mesmo PNG.")
        with comando("Exportar", "m03_exportar"):
            exportacao = st.components.v2.component(
                "lce_m03_exportacao", isolate_styles=False,
                html='<button type="button" class="lce-m03-baixar">Baixar PNG</button><p role="status"></p>',
                js=Path(__file__).with_name("modulo_03").joinpath("exportacao.js").read_text(encoding="utf-8"),
            )
            exportacao(key="m03_exportacao_png", data={"prefixo": PREFIXES[atual]})
    st.radio("Ambiente de investigação", PAGES, horizontal=True, key="m03_page",
             on_change=_switch_page)


RENDERERS[PAGES.index(st.session_state["m03_page"])](navegar)
