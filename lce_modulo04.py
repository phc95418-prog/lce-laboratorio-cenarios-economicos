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
            arquivo.read_text(encoding="utf-8")
            for arquivo in (PASTA_MODULO.parent / "lateral_nativa.js",
                            PASTA_MODULO / "visualizacao.js",
                            PASTA_MODULO / "navegacao_local.js")
        )
        st.components.v2.component("lce_m04_lateral_local", js=navegacao_js)(
            key="m04_navegacao_lateral",
            data={"ambiente": ambiente, "epoca": sessao[f"m04_{ambiente.lower()}_epoca"],
                  "sessao": sessao["m04_sessao_visual"]},
        )


def escolhas_do_nucleo(ambiente):
    interface = interface_a if ambiente == "A" else interface_b
    prefixo = interface.PREFIXO
    epoca = sessao.get(prefixo + "epoca", 0)
    campos = (controle.chave for controle in interface_a.CONTROLES) if ambiente == "A" else interface_b.ROTULOS
    chaves = [f"{prefixo}{campo}_texto" for campo in campos]
    chaves.extend(interface_a.chave_opcao(prefixo, opcao) for opcao in interface.OPCOES)
    chaves.extend(f"{prefixo}{painel}_{epoca}" for painel in interface.PAINEIS)
    return {chave: sessao[chave] for chave in chaves if chave in sessao}


sessao = st.session_state
integrado = sessao.get("_lce_modulo04_ativo", False)
if sessao.get("_lce_modulo04_retorno"):
    for chave, valor in sessao.get("_lce_escolhas_modulo04", {}).items():
        sessao.setdefault(chave, valor)
if "m04_sessao_visual" not in sessao:
    sessao["m04_sessao_visual"] = uuid4().hex
ambiente = sessao.get("m04_ambiente", "A")
anterior = sessao.get("m04_ambiente_anterior", ambiente)
if anterior != ambiente:
    # Preserva somente entradas, opções e expansores locais desmontados.
    guardados = sessao.setdefault("m04_widgets_por_nucleo", {})
    guardados[anterior] = escolhas_do_nucleo(anterior)
    sessao.update(guardados.pop(ambiente, {}))
    if ambiente == "B":
        # Um gesto de uma montagem anterior do plano não pode editar a atual.
        sessao["m04_b_revisao"] = sessao.get("m04_b_revisao", 0) + 1
sessao["m04_ambiente_anterior"] = ambiente
(interface_a if ambiente == "A" else interface_b).renderizar(navegar)
if integrado:
    escolhas = escolhas_do_nucleo(ambiente)
    for chave in ("m04_ambiente", "m04_a_tema"):
        if chave in sessao:
            escolhas[chave] = sessao[chave]
    sessao["_lce_escolhas_modulo04"] = escolhas
