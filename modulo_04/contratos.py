"""Objetos imutáveis: entradas validadas e resultados exatos/derivados."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

from .politica_numerica import _decimal_resultado, entrada_dominio


@dataclass(frozen=True)
class Valor:
    """Valor analítico racional; .decimal é apresentação numérica de 50 dígitos.

    Nunca reutilizar .decimal de divisão periódica para decidir igualdade.
    """
    exato: Fraction

    def __post_init__(self):
        if not isinstance(self.exato, Fraction):
            raise TypeError('Valor requer Fraction')
        _decimal_resultado(self.exato)

    @property
    def decimal(self) -> Decimal:
        return _decimal_resultado(self.exato)


@dataclass(frozen=True)
class ParametrosA:
    G: Decimal
    c_A: Decimal

    def __post_init__(self):
        object.__setattr__(self, 'G', entrada_dominio(self.G, 'G', positivo=True))
        object.__setattr__(self, 'c_A', entrada_dominio(self.c_A, 'c_A'))


@dataclass(frozen=True)
class ParametrosB:
    a: Decimal
    b: Decimal
    c_B: Decimal

    def __post_init__(self):
        for nome in ('a', 'b', 'c_B'):
            object.__setattr__(self, nome, entrada_dominio(getattr(self, nome), nome, positivo=True))


@dataclass(frozen=True)
class Quantidades:
    q_A: Decimal
    q_B: Decimal

    def __post_init__(self):
        for nome in ('q_A', 'q_B'):
            object.__setattr__(self, nome, entrada_dominio(getattr(self, nome), nome))
