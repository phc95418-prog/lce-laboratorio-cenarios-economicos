"""Núcleo A. Crença subjetiva e probabilidade mista são objetos distintos."""

from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import product

from .contratos import ParametrosA, Valor
from .politica_numerica import ErroEntrada, _fracao_limitada as F, entrada_dominio

ACOES = ('I', 'N')
PERFIS = tuple(product(ACOES, repeat=2))


def _acao(acao):
    if acao not in ACOES:
        raise ErroEntrada('ação deve ser I ou N')
    return acao


def pagamentos(parametros: ParametrosA, acao_A: str, acao_B: str):
    _acao(acao_A)
    _acao(acao_B)
    G, c = F(parametros.G), F(parametros.c_A)
    return tuple(Valor((G if outra == 'I' else 0) - c if propria == 'I' else F(Decimal(0)))
                 for propria, outra in ((acao_A, acao_B), (acao_B, acao_A)))


@dataclass(frozen=True)
class Expectativa:
    investir: Valor
    nao_investir: Valor
    melhores_respostas: tuple[str, ...]


def expectativa(parametros: ParametrosA, p) -> Expectativa:
    crenca = entrada_dominio(p, 'p', probabilidade=True)
    diferenca = F(crenca) * F(parametros.G) - F(parametros.c_A)
    respostas = ('I',) if diferenca > 0 else ('N',) if diferenca < 0 else ACOES
    return Expectativa(Valor(diferenca), Valor(F(Decimal(0))), respostas)


def melhores_respostas_puras(parametros: ParametrosA, adversaria: str):
    return expectativa(parametros, '1' if _acao(adversaria) == 'I' else '0').melhores_respostas


@dataclass(frozen=True)
class EquilibrioPuro:
    perfil: tuple[str, str]
    tipo: str  # estrito ou fraco (não estrito)


def equilibrios_puros(parametros: ParametrosA):
    resultado = []
    for a, b in PERFIS:
        br_A = melhores_respostas_puras(parametros, b)
        br_B = melhores_respostas_puras(parametros, a)
        if a in br_A and b in br_B:
            resultado.append(EquilibrioPuro((a, b), 'estrito' if len(br_A) == len(br_B) == 1 else 'fraco'))
    return tuple(resultado)


def limiar_crenca(parametros: ParametrosA) -> Valor:
    """Pode superar 1: nesse caso nenhuma crença admissível favorece I."""
    return Valor(F(parametros.c_A) / F(parametros.G))


def equilibrio_misto(parametros: ParametrosA) -> Valor | None:
    if 0 < parametros.c_A < parametros.G:
        return limiar_crenca(parametros)
    return None


def dominancia_risco(parametros: ParametrosA) -> str | None:
    """Critério de risco; não prevê seleção de equilíbrio. None fora do domínio."""
    if not 0 < parametros.c_A < parametros.G:
        return None
    sinal = 2 * F(parametros.c_A) - F(parametros.G)
    return 'I' if sinal < 0 else 'N' if sinal > 0 else 'empate'


def comparacao_pareto(parametros: ParametrosA) -> str:
    diferenca = F(parametros.G) - F(parametros.c_A)
    return 'II_domina_NN' if diferenca > 0 else 'NN_domina_II' if diferenca < 0 else 'pagamentos_iguais'


@dataclass(frozen=True)
class AnaliseA:
    pagamentos: tuple[Valor, Valor]
    respostas_puras: tuple[tuple[str, ...], tuple[str, ...]]
    expectativa: Expectativa
    equilibrios: tuple[EquilibrioPuro, ...]
    misto: Valor | None
    risco: str | None
    pareto: str


def analisar(parametros: ParametrosA, acao_A: str, acao_B: str, p) -> AnaliseA:
    return AnaliseA(pagamentos(parametros, acao_A, acao_B),
                    (melhores_respostas_puras(parametros, acao_B), melhores_respostas_puras(parametros, acao_A)),
                    expectativa(parametros, p), equilibrios_puros(parametros),
                    equilibrio_misto(parametros), dominancia_risco(parametros), comparacao_pareto(parametros))


@dataclass(frozen=True)
class CenarioA:
    """Contrato puro de comparação; sem widgets, visibilidade ou navegação.

    replace() valida uma nova instância; falha não modifica o cenário anterior.
    Referência congela exclusivamente parâmetros, compartilhando ações e crença.
    """
    parametros: ParametrosA
    acao_A: str = 'I'
    acao_B: str = 'N'
    p: Decimal = Decimal('0.5')
    referencia: ParametrosA | None = None

    def __post_init__(self):
        if not isinstance(self.parametros, ParametrosA) or (self.referencia is not None and not isinstance(self.referencia, ParametrosA)):
            raise ErroEntrada('parâmetros e referência devem ser ParametrosA')
        _acao(self.acao_A)
        _acao(self.acao_B)
        object.__setattr__(self, 'p', entrada_dominio(self.p, 'p', probabilidade=True))

    def fixar_referencia(self):
        return replace(self, referencia=self.parametros)

    def encerrar_referencia(self):
        return replace(self, referencia=None)

    def comparar(self):
        atual = analisar(self.parametros, self.acao_A, self.acao_B, self.p)
        referencia = None if self.referencia is None else analisar(self.referencia, self.acao_A, self.acao_B, self.p)
        return atual, referencia
