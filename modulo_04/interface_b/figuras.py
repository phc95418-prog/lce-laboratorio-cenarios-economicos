"""Adapta resultados exatos do motor para apresentação e figuras de Cournot."""

from fractions import Fraction
from itertools import combinations

import plotly.graph_objects as go

from ..interface_a.apresentacao import (
    AZUL, COBRE, GRAFITE, VIOLETA, _layout, numero_editorial, projetar,
)
from .estado import escala_demanda


ZERO = Fraction(0)
ESCOLHA = "Escolha manual"
NASH = "Equilíbrio de Nash"
RESPOSTA_A = "Melhor resposta de A"
RESPOSTA_B = "Melhor resposta de B"
RESULTADOS = ("Produção de A", "Produção de B", "Produção total", "Preço do modelo",
              "Lucro de A", "Lucro de B", "Lucro conjunto")


def exato(valor):
    return numero_editorial(valor)


def _arredondar(valor, casas):
    escala = Fraction(10) ** casas
    return Fraction(round(valor * escala)) / escala


def compacto(valor, *, distinguir=()):
    """Formata a fração para leitura, com precisão extra para valores vizinhos."""
    valor = Fraction(valor)
    if not valor:
        return "0"
    magnitude = abs(valor)
    expoente = len(str(magnitude.numerator)) - len(str(magnitude.denominator))
    if magnitude < Fraction(10) ** expoente:
        expoente -= 1
    cientifico = expoente < -2 or expoente >= 9
    casas = 5 - expoente if cientifico else 2
    vizinhos = set(distinguir) - {valor}
    arredondado = _arredondar(valor, casas)
    # A consulta exata continua disponível quando a distinção exige mais dígitos.
    ate = max(casas, 21 - expoente) if vizinhos else casas
    while casas < ate and any(_arredondar(v, casas) == arredondado for v in vizinhos):
        casas += 1
        arredondado = _arredondar(valor, casas)
    prefixo = "≈ " if arredondado != valor else ""
    if cientifico:
        mantissa = arredondado / Fraction(10) ** expoente
        if abs(mantissa) >= 10:
            mantissa /= 10
            expoente += 1
        # A mantissa precisa permanecer em decimal mesmo com muitos dígitos.
        texto = _fixo(mantissa, casas + expoente)
        return f"{prefixo}{texto}e{expoente}".replace("-", "−")
    return prefixo + _fixo(arredondado, casas)


def _fixo(valor, casas):
    escala = 10 ** casas
    inteiro, resto = divmod(int(abs(valor) * escala), escala)
    decimal = f"{resto:0{casas}d}".rstrip("0")
    sinal = "−" if valor < 0 else ""
    agrupado = f"{inteiro:,}".replace(",", ".")
    return sinal + agrupado + (f",{decimal}" if decimal else "")


def coordenada(ponto, pares=()):
    qa, qb = ponto
    return f"({compacto(qa, distinguir=[a for a, _ in pares])}; {compacto(qb, distinguir=[b for _, b in pares])})"


def medida(rotulo, valor, *, distinguir=()):
    texto = compacto(valor, distinguir=distinguir)
    return f"{rotulo} {texto}" if texto.startswith("≈") else f"{rotulo} = {texto}"


def valores(resultado):
    qa, qb = (v.exato for v in resultado.quantidades)
    la, lb = (v.exato for v in resultado.lucros)
    return qa, qb, resultado.total.exato, resultado.preco_modelo.exato, la, lb, la + lb


def leitura_mercado(resultado, parametros):
    if resultado.sem_producao:
        return "Produção total nula. O valor indicado é o intercepto da demanda, sem transações."
    if resultado.fronteira_preco != "positivo":
        fronteira = "alcança" if resultado.fronteira_preco == "fronteira_zero" else "ultrapassa"
        return (f"A produção {fronteira} o ponto em que a demanda chega a zero. "
                "O cenário é de produção hipotética, com receita nula e custos incorridos. "
                "A quantidade produzida, por si só, não demonstra vendas realizadas.")
    preco, custo = resultado.preco_modelo.exato, Fraction(parametros.c_B)
    if preco < custo:
        return "Preço positivo abaixo do custo marginal comum (c). Cada empresa que produz incorre em prejuízo."
    if preco == custo:
        return "Preço igual ao custo marginal comum (c). As receitas cobrem exatamente os custos do modelo."
    return "Preço acima do custo marginal comum (c). Cada empresa que produz obtém lucro positivo."


def pontos_estrategicos(perfil, equilibrio, resposta_a, resposta_b):
    pontos = {ESCOLHA: tuple(v.exato for v in perfil.resultado.quantidades)}
    if resposta_a:
        pontos[RESPOSTA_A] = tuple(v.exato for v in perfil.marcador_A)
    if resposta_b:
        pontos[RESPOSTA_B] = tuple(v.exato for v in perfil.marcador_B)
    if equilibrio is not None:
        pontos[NASH] = tuple(v.exato for v in equilibrio.quantidades)
    return pontos


def limites_plano(pontos, reacoes, parametros):
    maior = max((v for ponto in pontos.values() for v in ponto), default=ZERO)
    if reacoes is not None:
        maior = max(maior, reacoes.limiar.exato)
    if not maior:
        maior = escala_demanda(parametros)
    return -maior / 24, maior * Fraction(11, 10)


def _avisos_pontos(pontos, larguras):
    avisos = []
    coincidentes = {}
    for nome, ponto in pontos.items():
        coincidentes.setdefault(ponto, []).append(nome)
    for nomes in coincidentes.values():
        if len(nomes) > 1:
            avisos.append(f"Coincidência exata · {', '.join(nomes)}.")
    for (nome, ponto), (outro, destino) in combinations(pontos.items(), 2):
        if ponto != destino and all(abs(a - b) * 180 < escala for a, b, escala in zip(ponto, destino, larguras)):
            avisos.append(f"Sobreposição visual possível · {nome} e {outro} têm coordenadas distintas.")
    if any(0 < abs(v) * 180 < escala for ponto in pontos.values()
           for v, escala in zip(ponto, larguras)):
        avisos.append("Há coordenadas positivas junto aos eixos na escala atual. Consulte os valores exatos.")
    return avisos


def _linha(figura, pontos, nome, cor, *, traco="solid", legenda=True):
    figura.add_scatter(x=[float(x) for x, _ in pontos], y=[float(y) for _, y in pontos],
                       mode="lines", name=nome, showlegend=legenda,
                       line=dict(color=cor, dash=traco, width=2.3), hoverinfo="skip")


def _marcador(figura, ponto, nome, cor, simbolo, tamanho, pares=()):
    figura.add_scatter(x=[float(ponto[0])], y=[float(ponto[1])], mode="markers", name=nome,
                       marker=dict(color=cor, symbol=simbolo, size=tamanho, line=dict(color=cor, width=1.5)),
                       text=[coordenada(ponto, pares)],
                       hovertemplate="%{text}<extra>%{fullData.name}</extra>", cliponaxis=False)


def _validar_coordenadas(*grupos):
    # Checa cada coordenada antes da conversão. Colisões entre objetos são
    # tratadas separadamente para manter curvas e símbolos na sua posição.
    for valor in {valor for grupo in grupos for valor in grupo}:
        projetar([valor], resolucao=None)


def _moldura(figura, titulo, eixo_x, eixo_y, *, altura):
    _layout(figura, titulo, eixo_y)
    figura.update_layout(height=altura, showlegend=True, hoverlabel=dict(namelength=-1),
                         margin=dict(l=48, r=18, t=55, b=100),
                         legend=dict(y=.015, font=dict(size=12)))
    figura.update_xaxes(title=eixo_x, exponentformat="e", separatethousands=True)
    figura.update_yaxes(zerolinewidth=1, separatethousands=True)


def plano(pontos, reacoes, limites):
    figura = go.Figure()
    inferior, superior = limites
    avisos = _avisos_pontos(pontos, (superior - inferior,) * 2)
    coordenadas = [*limites, *(v for ponto in pontos.values() for v in ponto)]
    if reacoes is not None:
        intercepto, limiar = reacoes.intercepto.exato, reacoes.limiar.exato
        coordenadas.extend((intercepto, limiar))
        if 0 < intercepto * 180 < superior - inferior:
            avisos.append("O trecho positivo das reações fica comprimido junto à origem nesta escala.")
    _validar_coordenadas(coordenadas)
    if reacoes is not None:
        caminho_a = [(ZERO, limiar), (ZERO, superior)]
        caminho_b = [(limiar, ZERO), (superior, ZERO)]
        if reacoes.tem_trecho_positivo:
            caminho_a.insert(0, (intercepto, ZERO))
            caminho_b.insert(0, (ZERO, intercepto))
        _linha(figura, caminho_a, "Função de reação de A", AZUL)
        _linha(figura, caminho_b, "Função de reação de B", COBRE, traco="longdash")
    manual = pontos[ESCOLHA]
    for nome, cor in ((RESPOSTA_A, AZUL), (RESPOSTA_B, COBRE)):
        if nome in pontos and pontos[nome] != manual:
            _linha(figura, (manual, pontos[nome]), nome, cor, traco="dash", legenda=False)
    if NASH in pontos:
        _marcador(figura, pontos[NASH], NASH, GRAFITE, "circle-open-dot", 26, pontos.values())
    if RESPOSTA_A in pontos:
        _marcador(figura, pontos[RESPOSTA_A], RESPOSTA_A, AZUL, "diamond-open", 19, pontos.values())
    if RESPOSTA_B in pontos:
        _marcador(figura, pontos[RESPOSTA_B], RESPOSTA_B, COBRE, "square-open", 13, pontos.values())
    _marcador(figura, manual, ESCOLHA, VIOLETA, "circle", 7, pontos.values())
    _moldura(figura, "Plano estratégico de Cournot", "q<sub>A</sub> · quantidade",
             "q<sub>B</sub> · quantidade", altura=615)
    figura.update_layout(margin=dict(l=60, r=12, t=34, b=98))
    direita = manual[0] <= (inferior + superior) / 2
    acima = manual[1] <= (inferior + superior) / 2
    figura.add_annotation(x=float(manual[0]), y=float(manual[1]), text=coordenada(manual),
                         showarrow=False, captureevents=False, bgcolor="#FFFFFF", borderpad=2,
                         font=dict(color=VIOLETA, size=13),
                         xanchor="left" if direita else "right", xshift=16 if direita else -16,
                         yanchor="bottom" if acima else "top", yshift=8 if acima else -8)
    faixa = list(map(float, limites))
    figura.update_xaxes(range=faixa, minallowed=faixa[0], maxallowed=faixa[1], constrain="domain")
    figura.update_yaxes(range=faixa, minallowed=faixa[0], maxallowed=faixa[1], constrain="domain",
                        scaleanchor="x", scaleratio=1)
    return figura, avisos


def mercado(parametros, manual, equilibrio):
    intercepto = Fraction(parametros.a)
    custo = Fraction(parametros.c_B)
    saturacao = escala_demanda(parametros)
    pontos = {ESCOLHA: (manual.total.exato, manual.preco_modelo.exato)}
    if equilibrio is not None:
        pontos[NASH] = (equilibrio.total.exato, equilibrio.preco_modelo.exato)
    alcance = max(saturacao, *(q for q, _ in pontos.values())) * Fraction(11, 10)
    teto = max(intercepto, custo) * Fraction(11, 10)
    _validar_coordenadas((intercepto, custo, saturacao, alcance, teto), *pontos.values())
    figura = go.Figure()
    _linha(figura, ((ZERO, intercepto), (saturacao, ZERO), (alcance, ZERO)), "Demanda inversa", AZUL)
    _linha(figura, ((ZERO, custo), (alcance, custo)), "Custo marginal comum (c)", COBRE, traco="longdash")
    if NASH in pontos:
        _marcador(figura, pontos[NASH], NASH, GRAFITE, "circle-open-dot", 18,
                  (*pontos.values(), (saturacao, custo)))
    _marcador(figura, pontos[ESCOLHA], ESCOLHA, VIOLETA, "circle", 8,
              (*pontos.values(), (saturacao, custo)))
    _moldura(figura, "Formação do preço e mercado", "Q · produção total", "Preço e custo por unidade", altura=390)
    figura.update_xaxes(range=[float(-alcance / 35), float(alcance)], fixedrange=True)
    figura.update_yaxes(range=[float(-teto / 35), float(teto)], fixedrange=True)
    avisos = _avisos_pontos(pontos, (alcance, teto))
    if saturacao * 180 < alcance or intercepto * 180 < teto or custo * 180 < teto:
        avisos.append("A demanda ou o custo marginal perde resolução na escala comum do gráfico.")
    if any(0 < abs(p - custo) * 180 < teto or 0 < abs(q - saturacao) * 180 < alcance
           for q, p in pontos.values()):
        avisos.append("A escala aproxima pontos da linha de custo ou da fronteira de preço. Consulte a leitura exata do cenário.")
    return figura, avisos


def lucros(manual, equilibrio):
    figura = go.Figure()
    series = {ESCOLHA: [v.exato for v in manual.lucros], NASH: [v.exato for v in equilibrio.lucros]}
    todos = [ZERO, *(v for par in series.values() for v in par)]
    _validar_coordenadas(todos)
    for nome, par in series.items():
        cores = [AZUL, COBRE]
        figura.add_bar(x=["Empresa A", "Empresa B"], y=list(map(float, par)), name=nome,
                       marker=dict(color=cores, line=dict(color=cores, width=1.4), pattern=dict(
                           shape="/" if nome == NASH else "", fillmode="replace", fgcolor=cores,
                       )), text=[compacto(v, distinguir=p) for v, p in zip(par, zip(*series.values()))],
                       textposition="none",
                       hovertemplate="%{x} · %{text}<extra>%{fullData.name}</extra>")
    _moldura(figura, "Comparação dos lucros individuais", "Empresa", "Lucro (unid. do modelo)", altura=380)
    baixo, alto = min(todos), max(todos)
    amplitude = alto - baixo
    margem = (amplitude or 1) / 10
    figura.update_layout(barmode="group")
    figura.update_xaxes(fixedrange=True)
    figura.update_yaxes(range=[float(baixo - margem), float(alto + margem)], fixedrange=True)
    avisos = []
    if any(0 < abs(v) * 180 < amplitude for v in todos) or any(
        0 < abs(a - b) * 180 < amplitude for a, b in zip(*series.values())
    ):
        avisos.append("A escala comum pode ocultar barras ou diferenças pequenas. Consulte a tabela exata.")
    return figura, avisos
