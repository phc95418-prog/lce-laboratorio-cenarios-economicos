"""Estado econômico de Cournot e malhas decimais de exploração."""

from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction

from ..contratos import ParametrosB, Quantidades


@dataclass(frozen=True)
class Cenario:
    parametros: ParametrosB
    quantidades: Quantidades

    def editar(self, campo, texto):
        if campo in ("q_A", "q_B"):
            return replace(self, quantidades=replace(self.quantidades, **{campo: texto}))
        return replace(self, parametros=replace(self.parametros, **{campo: texto}))


INICIAL = Cenario(ParametrosB("100", "1", "20"), Quantidades("30", "20"))
QUANTIDADES = ("q_A", "q_B")
PARAMETROS = ("a", "b", "c_B")
SELECIONAR = "Selecionar combinação"
DESLOCAR = "Deslocar"
AMPLIAR = "Zoom por região"
MODOS = (SELECIONAR, DESLOCAR, AMPLIAR)
PADRAO = {"reacoes": True, "resposta_A": False, "resposta_B": False,
          "nash": False, "gesto": SELECIONAR, "zoom_roda": False}


@dataclass(frozen=True)
class Malha:
    expoente: int
    fim: int

    @property
    def passo(self):
        return Decimal(f"1e{self.expoente}")

    def valor(self, indice):
        if type(indice) is not int or not 0 <= indice <= self.fim:
            raise ValueError("Índice fora da malha exploratória.")
        return Decimal(f"{indice}e{self.expoente}")

    def posicao(self, valor):
        return min(max(round(Fraction(valor) / Fraction(self.passo)), 0), self.fim)

    def combinacao(self, indices):
        if not isinstance(indices, list) or len(indices) != 2:
            raise ValueError("A combinação exige dois índices da malha.")
        return Quantidades(*(self.valor(indice) for indice in indices))


def escala_demanda(parametros):
    """Interseção horizontal da demanda, usada para desenhar e escalar controles."""
    return Fraction(parametros.a) / Fraction(parametros.b)


def malha(limite):
    """Potência de dez que cobre a faixa com no máximo 2.000 intervalos."""
    # Limites de entrada aprovados no Gate 1. A restrição superior é estrita.
    alvo = min(max(Fraction(limite), Fraction(1, 10**24)), Fraction(10**25))
    por_passo = alvo / 2000
    expoente = max(-24, len(str(por_passo.numerator)) - len(str(por_passo.denominator)))
    passo = Fraction(10) ** expoente
    if passo / 10 >= por_passo and expoente > -24:
        expoente -= 1
        passo /= 10
    elif passo < por_passo:
        expoente += 1
        passo *= 10
    fim = min(alvo // passo, int(Fraction(10**25) / passo) - 1)
    return Malha(expoente, fim)
