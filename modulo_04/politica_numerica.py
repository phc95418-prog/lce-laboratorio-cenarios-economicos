"""Contratos decimais próprios do M04; nenhuma dependência de interface.

Envelope candidato: zero ou 1e-24 <= abs(x) < 1e25. Não é domínio
econômico nem faixa homologada de controles. Ver README.md.
"""

import re
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction


class ErroEntrada(ValueError):
    """Formato, tipo, finitude ou precisão de entrada inválidos."""


class ErroDominio(ValueError):
    """Violação do domínio econômico."""


class LimiteOperacional(ValueError):
    """Entrada ou operação excede recursos/envelope preliminar."""


CONTEXTO = Context(prec=50, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999)
MAX_TEXTO = 128
MAX_COEFICIENTE = 64
MAX_EXPOENTE = 80
MIN_AJUSTADO = -24
MAX_AJUSTADO = 24
MAX_BITS_RESULTADO = 4096
_FORMATO = re.compile(r'[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)(?:[eE][+-]?[0-9]+)?\Z')


def decimal_entrada(valor: str | Decimal) -> Decimal:
    """Aceita apenas texto decimal ou Decimal finito; nunca float/int/bool.

    Vírgula decimal é normalizada, sem separador de milhares. Zeros finais
    redutíveis não contam para o limite de 20 significativos. Representação
    original é preservada no Decimal (não se usa normalize/contexto global).
    """
    if isinstance(valor, str):
        if len(valor) > MAX_TEXTO:
            raise LimiteOperacional('comprimento textual excede 128 caracteres')
        texto = valor.strip()
        if not _FORMATO.fullmatch(texto):
            raise ErroEntrada('esperado texto decimal completo e finito')
        partes = re.split('[eE]', texto)
        if len(partes) == 2:
            exp = partes[1].lstrip('+-').lstrip('0') or '0'
            if len(exp) > 2 or abs(int(partes[1])) > MAX_EXPOENTE:
                raise LimiteOperacional('expoente textual fora de [-80,80]')
        if sum(c.isdigit() for c in partes[0]) > MAX_COEFICIENTE:
            raise LimiteOperacional('coeficiente textual excede 64 algarismos')
        numero = Decimal(texto.replace(',', '.'))
    elif isinstance(valor, Decimal):
        numero = valor
    else:
        raise ErroEntrada('use str ou Decimal; float, int e bool não são canônicos')
    if not numero.is_finite():
        raise ErroEntrada('entrada não finita')
    _, digitos, expoente = numero.as_tuple()
    if len(digitos) > MAX_COEFICIENTE or abs(expoente) > MAX_EXPOENTE:
        raise LimiteOperacional('coeficiente/expoente excede recursos')
    significativos = ''.join(map(str, digitos)).lstrip('0').rstrip('0')
    if len(significativos) > 20:
        raise ErroEntrada('entrada excede 20 algarismos significativos')
    if numero and not MIN_AJUSTADO <= numero.adjusted() <= MAX_AJUSTADO:
        raise LimiteOperacional('magnitude fora do envelope preliminar [1e-24,1e25)')
    return numero


def entrada_dominio(valor, nome, *, positivo=False, probabilidade=False):
    numero = decimal_entrada(valor)
    if numero < 0 or (positivo and numero == 0):
        raise ErroDominio(f'{nome}: esperado valor {"> 0" if positivo else ">= 0"}')
    if probabilidade and numero > 1:
        raise ErroDominio(f'{nome}: esperado valor em [0,1]')
    return numero


def _fracao_limitada(numero: Decimal) -> Fraction:
    """Primitiva isolada para regressão de cancelamento, não parser público.

    Verifica recursos ANTES de Fraction; admite 1e-60 apenas no ensaio
    matemático isolado. Não amplia o envelope das entradas econômicas.
    """
    if not isinstance(numero, Decimal) or not numero.is_finite():
        raise ErroEntrada('primitiva exata requer Decimal finito')
    _, digitos, expoente = numero.as_tuple()
    if len(digitos) > 128 or abs(expoente) > 128:
        raise LimiteOperacional('expansão racional excede proteção de recursos')
    return Fraction(numero)


def _decimal_resultado(exato: Fraction) -> Decimal:
    if max(exato.numerator.bit_length(), exato.denominator.bit_length()) > MAX_BITS_RESULTADO:
        raise LimiteOperacional('resultado racional excede 4096 bits')
    # Contexto novo impede interferência de precisão, rounding, traps ou flags globais.
    with localcontext(CONTEXTO):
        resultado = Decimal(exato.numerator) / Decimal(exato.denominator)
    if not resultado.is_finite() or (exato and resultado == 0):
        raise LimiteOperacional('resultado não representável em Decimal')
    return resultado
