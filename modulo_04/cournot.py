"""Núcleo B dimensional. Produção hipotética não implica venda observada."""

from dataclasses import dataclass
from fractions import Fraction

from .contratos import ParametrosB, Quantidades, Valor
from .politica_numerica import _fracao_limitada as F, entrada_dominio


def _parametros(parametros):
    return F(parametros.a), F(parametros.b), F(parametros.c_B)


def _br(a, b, c, q):
    return max(Fraction(0), (a - c - b * q) / (2 * b))


def melhor_resposta(parametros: ParametrosB, quantidade_adversaria) -> Valor:
    q = F(entrada_dominio(quantidade_adversaria, 'q_adversaria'))
    return Valor(_br(*_parametros(parametros), q))


def _eh_melhor_resposta(a, b, c, propria, outra):
    return a - c - b * outra <= 0 if propria == 0 else 2 * b * propria + b * outra == a - c


@dataclass(frozen=True)
class Resultado:
    quantidades: tuple[Valor, Valor]
    total: Valor
    preco_modelo: Valor
    lucros: tuple[Valor, Valor]
    fronteira_preco: str  # positivo, fronteira_zero, truncado
    sem_producao: bool
    natureza_preco: str  # intercepto_sem_transacao ou preco_do_modelo


def _resultado(a, b, c, qa, qb):
    total = qa + qb
    residual = a - b * total
    preco = max(Fraction(0), residual)
    return Resultado((Valor(qa), Valor(qb)), Valor(total), Valor(preco),
                     (Valor((preco - c) * qa), Valor((preco - c) * qb)),
                     'positivo' if residual > 0 else 'fronteira_zero' if residual == 0 else 'truncado',
                     total == 0, 'intercepto_sem_transacao' if total == 0 else 'preco_do_modelo')


@dataclass(frozen=True)
class PerfilManual:
    resultado: Resultado
    melhores_respostas: tuple[Valor, Valor]
    eh_melhor_resposta: tuple[bool, bool]
    eh_equilibrio: bool
    marcador_A: tuple[Valor, Valor]
    marcador_B: tuple[Valor, Valor]


def analisar(parametros: ParametrosB, quantidades: Quantidades) -> PerfilManual:
    a, b, c = _parametros(parametros)
    qa, qb = F(quantidades.q_A), F(quantidades.q_B)
    ra, rb = Valor(_br(a, b, c, qb)), Valor(_br(a, b, c, qa))
    condicoes = (_eh_melhor_resposta(a, b, c, qa, qb), _eh_melhor_resposta(a, b, c, qb, qa))
    return PerfilManual(_resultado(a, b, c, qa, qb), (ra, rb), condicoes, all(condicoes),
                        (ra, Valor(qb)), (Valor(qa), rb))


def equilibrio(parametros: ParametrosB) -> Resultado:
    """Objeto analítico calculado; não passa pelo contrato de entrada manual."""
    a, b, c = _parametros(parametros)
    q = max(Fraction(0), (a - c) / (3 * b))
    return _resultado(a, b, c, q, q)


@dataclass(frozen=True)
class Reacoes:
    """Geometria exata no plano (q_A horizontal, q_B vertical).

    Se positivo, ligar (intercepto,0) a (0,limiar) para A e
    (0,intercepto) a (limiar,0) para B. Completar com os raios:
    A: (0,t), B: (t,0), t >= limiar. No caso a<=c, somente raios.
    """
    intercepto: Valor
    limiar: Valor
    tem_trecho_positivo: bool


def reacoes(parametros: ParametrosB) -> Reacoes:
    a, b, c = _parametros(parametros)
    excesso = max(Fraction(0), a - c)
    return Reacoes(Valor(excesso / (2 * b)), Valor(excesso / b), a > c)
