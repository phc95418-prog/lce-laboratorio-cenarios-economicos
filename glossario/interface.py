"""Acopla a prosa explícita ao componente V2, sem eventos de widget."""

from hashlib import sha256
from html import escape
import logging
from os import environ
from pathlib import Path

import streamlit as st

from .conteudo import Prosa, Termo, catalogo

_PASTA = Path(__file__).parent
_LOG = logging.getLogger(__name__)


class Consulta:
    """Uma instância de apresentação por análise e por execução do script."""

    def __init__(self):
        self.definicoes = {}
        self.fragmentos = []
        try:
            self.catalogo = catalogo() if environ.get("LCE_GEI", "1") != "0" else {}
        except (OSError, ValueError) as erro:
            _LOG.error("GEI indisponível: %s", erro)
            self.catalogo = {}

    def paragrafo(self, texto, *, vistos=None):
        if isinstance(texto, Prosa) and self.catalogo:
            html = self._marcar(texto, vistos)
            if html is not None:
                self.fragmentos.append(html)
                st.markdown(html, unsafe_allow_html=True)
                return
        st.markdown(texto.replace("$", r"\$"))

    def _marcar(self, texto, vistos=None):
        termos = [p for p in texto.partes if isinstance(p, Termo)]
        for termo in termos:
            definicao = self.catalogo.get(termo.identificador)
            if definicao is None or termo.rotulo not in definicao["formas"]:
                _LOG.warning("Ocorrência GEI com ID ou grafia inválida: %s", termo.identificador)
                return None
        vistos = set() if vistos is None else vistos
        partes = []
        marcado = False
        for parte in texto.partes:
            if not isinstance(parte, Termo):
                partes.append(escape(parte))
                continue
            rotulo = escape(parte.rotulo)
            if parte.identificador in vistos:
                partes.append(rotulo)
                continue
            vistos.add(parte.identificador)
            marcado = True
            definicao = self.catalogo[parte.identificador]
            self.definicoes[parte.identificador] = {
                campo: definicao[campo]
                for campo in ("nome", "breve", "contexto", "unidade", "relacao")
                if campo in definicao
            }
            partes.append(f'<span data-lce-gei-termo="{escape(parte.identificador)}">{rotulo}</span>')
        if marcado:
            return '<p data-lce-gei-prosa="">' + "".join(partes) + "</p>"
        return None

    def montar(self, chave):
        if not self.definicoes:
            return
        with st.container(key=f"gei_motor_{chave}"):
            componente = st.components.v2.component(
                "lce_gei", isolate_styles=False,
                html='<div class="lce-gei-superficies"></div>',
                css=(_PASTA / "consulta.css").read_text(encoding="utf-8"),
                js=(_PASTA / "consulta.js").read_text(encoding="utf-8"),
            )
            revisao = sha256("\n".join(self.fragmentos).encode("utf-8")).hexdigest()
            componente(key=f"gei_ctrl_{chave}", data={
                "raiz": f"gei_raiz_{chave}", "definicoes": self.definicoes, "revisao": revisao,
            })
