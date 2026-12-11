"""Validação local conjunta: python -m streamlit run lce_integrado.py.

Os entrypoints individuais continuam executáveis sem este roteador.
"""
from pathlib import Path

import streamlit as st

from fundacao_visual import aplicar_fundacao_visual

st.set_page_config(page_title="LCE", page_icon="📈", layout="wide")
st.session_state["_lce_integrado"] = True

modulo01 = st.Page("app.py", title="Módulo 01 — Incidência Tributária, Elasticidades e Bem-Estar", default=True)
modulo02 = st.Page("lce_modulo02.py", title="Módulo 02 — Decisões da Firma e Estruturas de Mercado")
modulo03 = st.Page("lce_modulo03.py", title="Módulo 03 — Decisões do Consumidor")
modulo04 = st.Page("lce_modulo04.py", title="Módulo 04 — Interação estratégica")
modulos = (modulo01, modulo02, modulo03, modulo04)
pagina = st.navigation(modulos, position="hidden")
rotulos = (
    "01 · Incidência tributária",
    "02 · Decisões da firma",
    "03 · Decisões do consumidor",
    "04 · Interação estratégica",
)
ativo = next(indice for indice, modulo in enumerate(modulos, 1)
             if pagina.url_path == modulo.url_path)
aplicar_fundacao_visual()
with st.container(gap="small", key="lce_navegacao_modulos"):
    st.caption(f"MÓDULOS DO LCE · Em uso: Módulo {ativo:02}")
    with st.container(horizontal=True, gap="small", key="lce_destinos_modulos"):
        for indice, (modulo, rotulo) in enumerate(zip(modulos, rotulos), 1):
            atual = indice == ativo
            chave = "lce_modulo_atual" if atual else f"lce_destino_{indice}"
            with st.container(key=chave):
                st.page_link(modulo, label=f"{rotulo} · Atual" if atual else rotulo,
                             width="stretch")

# Escolhas usam persist_state; objetos econômicos já vivem na Session State.
# Não copiar resultados de componentes V2: são buffers de eventos, não escolhas.
modulo01_ativo = pagina.url_path == modulo01.url_path
modulo03_ativo = pagina.url_path == modulo03.url_path
if modulo01_ativo:
    # Expanders e abas não oferecem persist_state. Guardar apenas escolhas
    # visuais atuais; nunca eventos V2, resultados ou controles econômicos.
    for chave, aberto in st.session_state.get("_lce_paineis_modulo01", {}).items():
        if chave not in st.session_state:
            st.session_state[chave] = aberto
if modulo03_ativo:
    # Os widgets de páginas inativas são descartados pelo Streamlit.
    # Preservar escolhas, sem copiar buffers de eventos dos componentes v2.
    for chave, valor in st.session_state.get("_lce_paineis_modulo03", {}).items():
        if chave not in st.session_state:
            st.session_state[chave] = valor
modulo04_ativo = pagina.url_path == modulo04.url_path
modulo04_estava_ativo = st.session_state.get("_lce_modulo04_ativo", False)
if not modulo04_ativo and modulo04_estava_ativo:
    # Invalidar antes de o Streamlit voltar a receber eventos do plano.
    if st.session_state.get("m04_ambiente_anterior") == "B":
        st.session_state["m04_b_revisao"] += 1
st.session_state["_lce_modulo04_ativo"] = modulo04_ativo
st.session_state["_lce_modulo04_retorno"] = modulo04_ativo and not modulo04_estava_ativo
pagina.run()
if ativo in (1, 2):
    lateral_js = Path(__file__).with_name("lateral_nativa.js").read_text(encoding="utf-8")
    st.components.v2.component(
        "lce_lateral_nativa",
        js=lateral_js + "\nexport default ({parentElement}) => observarLateralNativa(parentElement);",
    )(key="lce_lateral_nativa", data={})
if modulo01_ativo:
    st.session_state["_lce_paineis_modulo01"] = {
        chave: st.session_state[chave] for chave in
        ("lce_abas_investigacao", "lce_analise_individual", "lce_analise_individual_dimensao",
         "lce_analise_comparativa_a", "lce_analise_comparativa_a_dimensao",
         "lce_analise_comparativa_b", "lce_analise_comparativa_b_dimensao",
         "lce_m01_sobre_modelo")
        if chave in st.session_state
    }
if modulo03_ativo:
    st.session_state["_lce_paineis_modulo03"] = {
        chave: valor for chave, valor in st.session_state.items()
        if (chave.startswith("m03_")
            and not chave.endswith(("_graph", "_hint_button"))
            # Sliders visuais são reconstituídos dos valores econômicos.
            and ("_slider_" not in chave or chave.endswith("_slider_epoch")))
    }
