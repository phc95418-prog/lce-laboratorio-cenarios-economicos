"""Formatação exata e projeções gráficas do Núcleo A."""

from decimal import Decimal
from fractions import Fraction
from math import isfinite

import plotly.graph_objects as go

from ..coordenacao import expectativa


def numero(valor: Decimal | Fraction) -> str:
    """Decimais finitos completos e frações exatas para dízimas."""
    if isinstance(valor, Fraction):
        denominador = valor.denominator
        fatores = []
        for base in (2, 5):
            quantidade = 0
            while denominador % base == 0:
                denominador //= base
                quantidade += 1
            fatores.append(quantidade)
        if denominador != 1:
            return f"{valor.numerator}/{valor.denominator}".replace("-", "−")
        dois, cinco = fatores
        casas = max(fatores)
        coeficiente = abs(valor.numerator) * 2 ** (casas - dois) * 5 ** (casas - cinco)
        digitos = tuple(int(digito) for digito in str(coeficiente))
        valor = Decimal((int(valor < 0), digitos, -casas))
    if not valor:
        return "0"
    return str(valor).replace(".", ",").replace("-", "−")


def percentual(p: Fraction) -> str:
    valor = numero(p * 100)
    return f"({valor})%" if "/" in valor else f"{valor}%"


class ProjecaoLimitada(ValueError):
    """A visualização perderia coordenadas relevantes."""


def projetar(valores, *, resolucao):
    """Verifica a conversão e a separação em uma faixa visual conservadora."""
    distintos = sorted(set(valores))
    try:
        mapa = {valor: float(valor) for valor in distintos}
    except OverflowError as erro:
        raise ProjecaoLimitada("Coordenada fora da faixa gráfica.") from erro
    if any(not isfinite(coord) or (valor and coord == 0) for valor, coord in mapa.items()):
        raise ProjecaoLimitada("Coordenada sem representação numérica no gráfico.")
    if len(set(mapa.values())) != len(distintos):
        raise ProjecaoLimitada("Valores exatos distintos coincidem na conversão gráfica.")
    if resolucao and len(distintos) > 1:
        extensao = distintos[-1] - distintos[0]
        if any((b - a) * resolucao < extensao for a, b in zip(distintos, distintos[1:])):
            raise ProjecaoLimitada("Valores exatos distintos ficariam indistinguíveis na escala do gráfico.")
    return mapa


AZUL = "#355D80"
COBRE = "#B77B4E"
VIOLETA = "#79658C"
GRAFITE = "#273746"


def numero_editorial(valor: Decimal | Fraction) -> str:
    texto = numero(valor)
    if "E" in texto or "/" in texto:
        return texto
    inteiro, virgula, casas = texto.partition(",")
    sinal = "−" if inteiro.startswith("−") else ""
    inteiro = inteiro.removeprefix("−")
    return sinal + f"{int(inteiro):,}".replace(",", ".") + virgula + casas


def grafico_expectativas(casos, p):
    p_exato = Fraction(p)
    resultados = [
        (titulo, analise, limiar, expectativa(par, "0"), expectativa(par, "1"))
        for titulo, par, analise, limiar in casos
    ]
    x = projetar([Fraction(0), p_exato, Fraction(1),
                  *(r[2] for r in resultados if 0 <= r[2] <= 1)], resolucao=180)
    valores = [v.exato for _, analise, _, inicial, final in resultados
               for v in (inicial.investir, final.investir, analise.investir, analise.nao_investir)]
    y = projetar(valores, resolucao=140)
    figura = go.Figure()
    zero = resultados[0][1].nao_investir.exato
    figura.add_scatter(
        x=[x[0], x[1]], y=[y[zero], y[zero]], mode="lines",
        name="Não investir · compartilhado" if len(casos) > 1 else "Não investir",
        line=dict(color=COBRE, width=2.5), hoverinfo="skip",
    )
    for titulo, analise, limiar, inicial, final in resultados:
        referencia = titulo == "Referência"
        figura.add_scatter(
            x=[x[0], x[1]], y=[y[inicial.investir.exato], y[final.investir.exato]],
            mode="lines", name=f"Investir · {titulo}",
            line=dict(color=AZUL, dash="dash" if referencia else "solid", width=2.5),
            hoverinfo="skip",
        )
        if limiar in x:
            figura.add_scatter(
                x=[x[limiar]], y=[y[zero]], mode="markers",
                marker=dict(symbol="circle-open-dot", size=15 if referencia else 18, color=GRAFITE),
                name=f"Indiferença · {titulo}", text=[percentual(limiar)],
                hovertemplate="%{text}<extra>%{fullData.name}</extra>",
            )
        if referencia:
            figura.add_shape(
                type="circle", xref="x", yref="y", xsizemode="pixel", ysizemode="pixel",
                xanchor=x[p_exato], yanchor=y[analise.investir.exato],
                x0=-11, x1=11, y0=-11, y1=11,
                line=dict(color=GRAFITE, width=2, dash="dot"),
                showlegend=True, name="Pagamento na referência",
            )
        else:
            figura.add_scatter(
                x=[x[p_exato]], y=[y[analise.investir.exato]], mode="markers",
                marker=dict(symbol="circle", size=8, color=VIOLETA), name="Crença escolhida",
                text=[f"{percentual(p_exato)} · {numero_editorial(analise.investir.exato)}"],
                hovertemplate="%{text}<extra>Crença escolhida</extra>",
            )
    figura.add_vline(x=x[p_exato], line_dash="dot", line_color=VIOLETA)
    figura.update_xaxes(title="Crença p", tickformat=".0%", range=[-.03, 1.03])
    titulo = ("Expectativas · escala comum" if len(casos) > 1
              else f"Expectativas · {casos[0][0]}")
    _layout(figura, titulo, "Pagamento esperado (unid. do modelo)")
    figura.update_layout(height=480)
    return figura


def grafico_barras(grupos, titulo, eixo):
    valores = [valor for _, itens in grupos for _, valor in itens]
    if not valores:
        raise ProjecaoLimitada("Os cenários não têm perdas por desvio de equilíbrios estritos.")
    coordenadas = projetar([Fraction(0), *valores], resolucao=140)
    figura = go.Figure()
    for nome, itens in grupos:
        cores = [AZUL if rotulo.endswith(" · A") else COBRE for rotulo, _ in itens]
        figura.add_bar(
            x=[rotulo for rotulo, _ in itens], y=[coordenadas[v] for _, v in itens],
            name=nome, marker=dict(color=cores, pattern=dict(
                shape="/" if nome == "Referência" else "", fillmode="replace", fgcolor=cores,
            ), line=dict(color=cores, width=1)),
            text=[numero_editorial(v) for _, v in itens], textposition="none",
            hovertemplate="%{x} · %{text}<extra>%{fullData.name}</extra>",
        )
    figura.update_layout(barmode="group")
    categorias = list(dict.fromkeys(rotulo for _, itens in grupos for rotulo, _ in itens))
    figura.update_xaxes(title="Perfil simétrico e empresa", tickangle=0, tickmode="array",
                        tickfont=dict(size=11), tickvals=categorias,
                        ticktext=[r.replace(" · ", "<br>") for r in categorias])
    _layout(figura, titulo, f"{eixo} (unid. do modelo)")
    return figura


def _layout(figura, titulo, eixo_y):
    figura.update_layout(
        template="none", height=430, margin=dict(l=24, r=20, t=58, b=72),
        title=dict(text=titulo, x=.03, xanchor="left", font=dict(size=15)),
        font=dict(family='"Source Sans", system-ui, Arial, sans-serif', size=13, color=GRAFITE),
        legend=dict(orientation="h", x=0, y=.025, yref="container", yanchor="bottom",
                    font=dict(size=13, color=GRAFITE), bgcolor="#FFFFFF", itemclick=False, itemdoubleclick=False),
        modebar=dict(bgcolor="#FFFFFF", color="#5B6A77", activecolor=AZUL),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", separators=",.",
    )
    figura.update_xaxes(automargin=True, showgrid=True, gridcolor="#DFE3E6", tickcolor="#778697",
                        tickfont_color="#5B6A77", title_standoff=10)
    figura.update_yaxes(title=dict(text=eixo_y, standoff=10, font=dict(size=12)),
                        rangemode="tozero", exponentformat="e", automargin=True,
                        showgrid=True, gridcolor="#DFE3E6", tickcolor="#778697", tickfont_color="#5B6A77", zerolinecolor="#778697")
