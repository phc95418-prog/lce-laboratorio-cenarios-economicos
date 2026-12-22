"""Contrato editorial e catálogo compartilhado de consultas econômicas."""

from dataclasses import dataclass
from functools import cache
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Termo:
    identificador: str
    rotulo: str
    latex: str = ""


class Prosa(str):
    """Texto compatível com os consumidores atuais, com marcação editorial explícita."""

    __slots__ = ("partes",)

    def __new__(cls, *partes: str | Termo):
        texto = super().__new__(cls, "".join(p.rotulo if isinstance(p, Termo) else p for p in partes))
        texto.partes = partes
        return texto


def anotar(texto, termos):
    """Anota apenas as grafias declaradas para este bloco de prosa."""
    if not termos:
        return texto
    padrao = re.compile(r"(?<!\w)(" + "|".join(
        re.escape(grafia) for grafia in sorted(termos, key=len, reverse=True)
    ) + r")(?!\w)")
    partes = padrao.split(texto)
    return Prosa(*(termos[parte] if indice % 2 else parte
                   for indice, parte in enumerate(partes)))


def _objeto_sem_duplicatas(pares):
    resultado = {}
    for chave, valor in pares:
        if chave in resultado:
            raise ValueError(f"Chave duplicada no catálogo GEI: {chave}")
        resultado[chave] = valor
    return resultado


def validar_catalogo(dados):
    """Valida o esquema local, permitindo grafias iguais em modelos distintos."""
    if not isinstance(dados, dict) or set(dados) != {"versao", "definicoes"}:
        raise ValueError("Campos raiz do catálogo GEI inválidos.")
    if type(dados["versao"]) is not int or dados["versao"] != 1:
        raise ValueError("Versão do catálogo GEI incompatível.")
    definicoes = dados["definicoes"]
    if not isinstance(definicoes, dict) or not definicoes:
        raise ValueError("Catálogo GEI vazio ou inválido.")
    obrigatorios = {"formas", "nome", "breve", "contexto", "fonte"}
    permitidos = obrigatorios | {"unidade", "relacao"}
    for identificador, definicao in definicoes.items():
        if not re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+", identificador):
            raise ValueError(f"Identificador GEI inválido: {identificador}")
        if not isinstance(definicao, dict) or not obrigatorios <= definicao.keys() <= permitidos:
            raise ValueError(f"Campos GEI inválidos: {identificador}")
        for campo in definicao.keys() - {"formas"}:
            if not isinstance(definicao[campo], str) or not definicao[campo].strip():
                raise ValueError(f"Campo GEI inválido: {identificador}.{campo}")
        formas = definicao["formas"]
        if (not isinstance(formas, list) or not formas
                or any(not isinstance(forma, str) or not forma.strip() for forma in formas)
                or len(set(formas)) != len(formas)):
            raise ValueError(f"Grafias GEI inválidas: {identificador}")
    return definicoes


@cache
def catalogo():
    arquivo = Path(__file__).with_name("catalogo.json")
    dados = json.loads(arquivo.read_text(encoding="utf-8"), object_pairs_hook=_objeto_sem_duplicatas)
    return validar_catalogo(dados)
