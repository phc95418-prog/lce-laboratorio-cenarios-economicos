"""Entrada independente dos ambientes de investigação do Módulo 04."""

from pathlib import Path
from uuid import uuid4

import streamlit as st

from modulo_04 import interface_a, interface_b


PASTA_MODULO = Path(__file__).with_name("modulo_04")


st.set_page_config(
    page_title="LCE · Módulo 04 — Interação estratégica",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.html('''
    <style>
        .st-key-m04_navegacao { max-width: 1160px; margin-inline: auto; }
        .st-key-m04_navegacao_lateral { display: none; }
        html .st-key-m04_navegacao button {
            border-color: var(--m04-controle); background: var(--m04-superficie); color: var(--m04-texto);
        }
        html .st-key-m04_navegacao button[data-selected="true"] {
            border-color: var(--m04-ativo) !important;
            background: var(--m04-selecao) !important;
        }
    </style>
''')


def navegar():
    with st.container(key="m04_navegacao"):
        st.segmented_control("Ambiente de investigação", ("A", "B"), default="A", required=True,
                             format_func={"A": "Coordenação Estratégica", "B": "Duopólio de Cournot"}.get,
                             key="m04_ambiente")
        navegacao_js = "\n".join(
            (PASTA_MODULO / arquivo).read_text(encoding="utf-8")
            for arquivo in ("visualizacao.js", "navegacao_local.js")
        )
        st.components.v2.component("lce_m04_lateral_local", js=navegacao_js)(
            key="m04_navegacao_lateral",
            data={"ambiente": ambiente, "epoca": sessao[f"m04_{ambiente.lower()}_epoca"],
                  "sessao": sessao["m04_sessao_visual"]},
        )


sessao = st.session_state
if "m04_sessao_visual" not in sessao:
    sessao["m04_sessao_visual"] = uuid4().hex
ambiente = sessao.get("m04_ambiente", "A")
anterior = sessao.get("m04_ambiente_anterior", ambiente)
if anterior != ambiente:
    # Preserva somente entradas, opções e expansores locais desmontados.
    prefixo = f"m04_{anterior.lower()}_"
    guardados = sessao.setdefault("m04_widgets_por_nucleo", {})
    epoca = sessao.get(prefixo + "epoca", 0)
    interface_anterior = interface_a if anterior == "A" else interface_b
    locais = {interface_a.chave_opcao(prefixo, opcao) for opcao in interface_anterior.OPCOES}
    locais.update(f"{prefixo}{painel}_{epoca}" for painel in interface_anterior.PAINEIS)
    guardados[anterior] = {
        chave: valor for chave, valor in sessao.items()
        if chave.startswith(prefixo) and (chave.endswith("_texto") or chave in locais)
    }
    sessao.update(guardados.pop(ambiente, {}))
    if ambiente == "B":
        # Um gesto de uma montagem anterior do plano não pode editar a atual.
        sessao["m04_b_revisao"] = sessao.get("m04_b_revisao", 0) + 1
sessao["m04_ambiente_anterior"] = ambiente
(interface_a if ambiente == "A" else interface_b).renderizar(navegar)
