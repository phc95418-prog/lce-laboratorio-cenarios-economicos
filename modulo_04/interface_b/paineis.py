"""Leituras investigativas e resultados textuais do Núcleo B."""

from fractions import Fraction
from html import escape

import streamlit as st

from glossario.conteudo import Prosa, Termo, anotar
from glossario.interface import Consulta
from .figuras import (
    RESULTADOS, compacto, exato, leitura_mercado, lucros, medida, mercado, valores,
)


HIPOTESES = (
    "Duas empresas escolhem quantidades simultaneamente e de forma independente. "
    "O produto é homogêneo. As duas empresas têm custo marginal comum (c) constante e custo fixo nulo. "
    "A demanda inversa é linear até o preço zero. Quantidades são não negativas."
)
_CUSTO = Termo("m04b.custo_comum", "c", "c")


def _numero(valor, *, distinguir=()):
    return escape(compacto(valor, distinguir=distinguir))


def _consulta(rotulos, linhas):
    if not any(compacto(v) != exato(v) for linha in linhas for v in linha):
        return ""
    itens = "".join(
        f"<li>{escape(rotulo)} · {' / '.join(escape(exato(v)) for v in linha)}</li>"
        for rotulo, linha in zip(rotulos, linhas)
    )
    return f'<details class="m04-b-consulta"><summary>Consultar valores exatos</summary><ul>{itens}</ul></details>'


def indicadores(resultado, parametros):
    st.header("Resultados da escolha", anchor=False)
    st.caption("Quantidade em unidades do modelo. Preço em unidades monetárias por unidade de produto. Lucro em unidades monetárias do modelo.")
    linhas = list(zip(RESULTADOS[2:6], valores(resultado)[2:6]))
    if resultado.sem_producao:
        linhas[1] = ("Intercepto da demanda", linhas[1][1])
    custo = Fraction(parametros.c_B)
    itens = "".join(
        f"<div><dt>{rotulo}</dt><dd>{_numero(valor, distinguir=(custo,) if i == 1 else ())}</dd></div>"
        for i, (rotulo, valor) in enumerate(linhas)
    )
    consulta = _consulta((r for r, _ in linhas), [(v,) for _, v in linhas])
    st.html(f'<dl class="m04-pagamentos m04-b-resultados" aria-live="polite">{itens}</dl>{consulta}')
    st.caption(leitura_mercado(resultado, parametros))


def coordenadas(pontos):
    itens = "".join(
        f"<li><strong>{escape(nome)}</strong> · ({escape(exato(qa))}; {escape(exato(qb))})</li>"
        for nome, (qa, qb) in pontos.items()
    )
    st.html(f'<details class="m04-b-consulta"><summary>Coordenadas exatas no plano (q<sub>A</sub>, q<sub>B</sub>)'
            f'</summary><ul>{itens}</ul></details>')


def respostas(perfil):
    st.caption("Com a quantidade da concorrente fixa, os segmentos tracejados ligam a escolha à alternativa unilateral.")
    linhas = []
    for i, empresa in enumerate(("A", "B")):
        q = perfil.resultado.quantidades[i].exato
        br = perfil.melhores_respostas[i].exato
        incentivo = "Ausente · já em melhor resposta" if perfil.eh_melhor_resposta[i] else "Presente"
        linhas.append(f'<tr><th scope="row">{empresa}</th><td>{_numero(q, distinguir=(br,))}</td>'
                       f'<td>{_numero(br, distinguir=(q,))}</td>'
                       f'<td>{incentivo}</td></tr>')
    consulta = _consulta(("Empresa A · produção atual / melhor resposta", "Empresa B · produção atual / melhor resposta"),
                         [(q.exato, br.exato) for q, br in zip(perfil.resultado.quantidades, perfil.melhores_respostas)])
    st.html('<table class="m04-b-tabela" aria-label="Melhores respostas condicionais"><thead><tr>'
            '<th scope="col">Empresa</th><th scope="col">Produção atual</th>'
            '<th scope="col">Melhor resposta</th><th scope="col">Incentivo unilateral</th></tr></thead>'
            f'<tbody>{"".join(linhas)}</tbody></table>{consulta}')


def comparacao(perfil, equilibrio, parametros, desenhar):
    if perfil.eh_equilibrio:
        st.write("A escolha manual coincide exatamente com o equilíbrio de Nash.")
    else:
        st.write("A escolha manual difere do equilíbrio de Nash sob os parâmetros atuais.")
    if perfil.resultado.sem_producao or equilibrio.sem_producao:
        cenarios = []
        if perfil.resultado.sem_producao:
            cenarios.append("a escolha manual")
        if equilibrio.sem_producao:
            cenarios.append("o equilíbrio")
        st.caption(f"Em {' e em '.join(cenarios)}, o preço do modelo indica o intercepto, sem transações.")
    linhas = [(m, n, n - m) for m, n in zip(valores(perfil.resultado), valores(equilibrio))]
    corpo = "".join(
        f'<tr><th scope="row">{rotulo}</th><td>{_numero(m, distinguir=(n,))}</td>'
        f'<td>{_numero(n, distinguir=(m,))}</td><td>{_numero(delta)}</td></tr>'
        for rotulo, (m, n, delta) in zip(RESULTADOS, linhas)
    )
    consulta = _consulta(RESULTADOS, linhas)
    st.html('<p class="m04-b-rolagem">Deslize a tabela para ver todas as colunas.</p>'
            '<div class="m04-b-area-tabela" role="region" aria-label="Tabela de comparação" tabindex="0">'
            '<table class="m04-b-tabela" aria-label="Comparação com o equilíbrio"><thead><tr>'
            '<th scope="col">Grandeza</th><th scope="col">Escolha manual</th><th scope="col">Equilíbrio</th>'
            '<th scope="col">Equilíbrio menos escolha</th></tr></thead>'
            f'<tbody>{corpo}</tbody></table></div>{consulta}')
    st.caption("Valores em unidades do modelo. Barras sólidas indicam a escolha e barras hachuradas indicam o equilíbrio.")
    desenhar(lucros, "lucros", perfil.resultado, equilibrio, parametros=parametros,
             manual=perfil.resultado, equilibrio=equilibrio)


def formacao(parametros, manual, equilibrio, desenhar):
    cenarios = [("Escolha manual", manual)]
    if equilibrio is not None:
        cenarios.append(("Equilíbrio", equilibrio))
    linhas = [(r.total.exato, r.preco_modelo.exato) for _, r in cenarios]
    quantidades, precos = zip(*linhas)
    custo = Fraction(parametros.c_B)
    saturacao = Fraction(parametros.a) / Fraction(parametros.b)
    for (nome, resultado), (q, p) in zip(cenarios, linhas):
        total = medida("Q", q, distinguir=(*quantidades, saturacao))
        preco = medida("P(Q)", p, distinguir=(*precos, custo))
        st.markdown(f"**{nome}** · {total} · {preco}.")
        st.caption(leitura_mercado(resultado, parametros))
    consulta = _consulta((f"{nome} · produção total / preço do modelo" for nome, _ in cenarios), linhas)
    if consulta:
        st.html(consulta)
    desenhar(mercado, "mercado", parametros, manual, equilibrio, parametros=parametros,
             manual=manual, equilibrio=equilibrio)


def analise():
    gei = "m04_b_analise"
    with st.container(key=f"gei_raiz_{gei}"):
        _analise_com_consulta(gei)


def _analise_com_consulta(gei):
    consulta = Consulta()
    vistos = set()
    st.subheader("Leitura econômica", anchor=False)
    consulta.paragrafo(Prosa("As produções ", Termo("m04b.quantidade_a", "q_A", "q_A"), " e ",
        Termo("m04b.quantidade_b", "q_B", "q_B"), " determinam o total ",
        Termo("m04b.quantidade_total", "Q", "Q"), " e o preço ",
        Termo("m04b.preco", "P(Q)", "P(Q)"), " que incide sobre as duas empresas."), vistos=vistos)
    consulta.paragrafo(Prosa("A melhor resposta ", Termo("m04b.reacao", "BR_i(q_j)", r"\mathrm{BR}_i(q_j)"),
        " maximiza o lucro individual ", Termo("m04b.lucro_individual", "πᵢ", r"\pi_i"),
        " com a quantidade da concorrente fixa. O custo marginal comum é ", _CUSTO,
        ". No equilíbrio de ", Termo("m04b.equilibrio", "Nash"),
        ", as duas escolhas satisfazem simultaneamente essa condição."), vistos=vistos)
    consulta.paragrafo(Prosa("Maximizar o ", Termo("m04b.lucros_totais", "lucro conjunto"),
        " usaria a soma dos lucros como objetivo e levaria em conta o efeito da produção de uma empresa "
        "sobre o lucro da outra."), vistos=vistos)
    st.subheader("Estrutura matemática", anchor=False)
    st.latex(r"Q=q_A+q_B,\qquad P(Q)=\max(0,a-bQ),\qquad \pi_i=(P(Q)-c)q_i.")
    st.write("No trecho de preço positivo, a condição interior de primeira ordem é "
             "$a-c-bq_j-2bq_i=0$. A segunda derivada é $-2b$. "
             "Quando $a-c-bq_j\\le 0$, a melhor resposta é produzir zero. Com preço truncado, "
             "uma produção positiva incorre em custo e gera receita nula.")
    st.latex(r"BR_i(q_j)=\max\{0,(a-c-bq_j)/(2b)\}.")
    st.write("O cruzamento das duas reações determina o equilíbrio. Quando o intercepto supera "
             "o custo marginal, a solução é simétrica e interior. Quando o intercepto "
             "é menor ou igual ao custo, as duas reações são nulas.")
    st.latex(r"q_A^*=q_B^*=\max\{0,(a-c)/(3b)\}.")
    st.subheader("Propriedades e limites", anchor=False)
    consulta.paragrafo(anotar(HIPOTESES + " Os pontos condicionais comparam alternativas mantendo a escolha da concorrente fixa. "
             "A comparação é estática. Onde a demanda está truncada, o modelo calcula o resultado "
             "da produção hipotética com receita nula. Em produção nula, o intercepto é um parâmetro da demanda.",
             {"c": _CUSTO}))
    consulta.montar(gei)
