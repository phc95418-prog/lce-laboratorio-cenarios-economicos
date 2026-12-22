"""Interface independente de investigação para o Núcleo A."""

from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import streamlit as st

from glossario.conteudo import Prosa, Termo
from glossario.interface import Consulta
from instrumentos_lce import acoes_laterais, aparencia, comando, comandos_auxiliares
from plotly.offline import get_plotlyjs

from .. import coordenacao as motor
from .apresentacao import (
    ProjecaoLimitada, grafico_barras, grafico_expectativas, numero, numero_editorial, percentual,
)
from ..contratos import ParametrosA
from ..politica_numerica import ErroDominio, ErroEntrada, LimiteOperacional


PREFIXO = "m04_a_"
_CUSTO = Termo("m04a.custo_investimento", "c_A", "c_A")
_GANHO = Termo("m04a.ganho", "G", "G")
_CRENCA = Termo("m04a.crenca", "p", "p")
_LIMIAR = Termo("m04a.limiar", "p_ind", r"p_{\mathrm{ind}}")
_VANTAGEM = Termo("m04a.diferenca_pagamento", "ΔU(p)", r"\Delta U(p)")
_A = Termo("m04a.firmas", "A", "A")
_B = Termo("m04a.firmas", "B", "B")
PASTA = Path(__file__).parent
PLOTLY_JS = (
    "if (window.Plotly?.version?.startsWith('4.')) window.__lcePlotlyNativo = window.Plotly;\n"
    + get_plotlyjs()
    + "\nexport default function() { window.dispatchEvent(new Event('m04-plotly')); }"
)
ESTADO = PREFIXO + "cenario"
INICIAL = motor.CenarioA(ParametrosA("10", "6"))
OPCOES = {"gesto": "Zoom por região", "respostas": False, "nash": False, "misto": False,
          "independentes": False, "zoom_roda": False}
GESTOS = ("Zoom por região", "Deslocar")
PAINEIS = ("expectativas", "eficiencia", "analise", "hipoteses")
ACOES = {"I": "Investir", "N": "Não investir"}
PARETO = {
    "II_domina_NN": "Investir em conjunto domina estritamente em Pareto.",
    "NN_domina_II": "Não investir em conjunto domina estritamente em Pareto.",
    "pagamentos_iguais": "Os dois perfis simétricos têm pagamentos iguais.",
}
RISCO = {
    "I": "(Investir, Investir) domina em risco.",
    "N": "(Não investir, Não investir) domina em risco.",
    "empate": "Há empate em dominância em risco.",
    None: "Dominância em risco aplica-se apenas quando $0 < c_A < G$.",
}
ERROS = {
    ErroEntrada: "Entrada inválida",
    ErroDominio: "Domínio econômico",
    LimiteOperacional: "Limite operacional",
}


@dataclass(frozen=True)
class Controle:
    chave: str
    rotulo: str
    origem: int
    fim: int
    casas: int

    def valor(self, indice):
        return Decimal(f"{self.origem + indice}e-{self.casas}")

    def posicao(self, valor):
        indice = round(Fraction(valor) * 10 ** self.casas - self.origem)
        return min(max(indice, 0), self.fim - self.origem)

    def rotulo_passo(self, indice):
        valor = self.valor(indice)
        return percentual(Fraction(valor)) if self.chave == "p" else numero(valor)

    def atual(self, cenario):
        return cenario.p if self.chave == "p" else getattr(cenario.parametros, self.chave)


G = Controle("G", "Benefício da coordenação G", 1, 300, 1)
CUSTO = Controle("c_A", "Custo do investimento $c_A$", 0, 300, 1)
CRENCA = Controle("p", "Crença p", 0, 100, 2)
CONTROLES = (G, CUSTO, CRENCA)


def _chave(controle, sufixo):
    return f"{PREFIXO}{controle.chave}_{sufixo}"


def chave_opcao(prefixo, nome):
    epoca = st.session_state.get(prefixo + "epoca", 0)
    return f"{prefixo}{nome}_{epoca}" if epoca else prefixo + nome


def _opcao(nome):
    return chave_opcao(PREFIXO, nome)


def _preferencia(nome):
    return st.session_state.get(_opcao(nome), OPCOES[nome])


def _texto_entrada(valor):
    return str(valor).replace(".", ",")


def _estado():
    return st.session_state[ESTADO]


def _atualizar(controle, valor):
    cenario = _estado()
    if controle is CRENCA:
        novo = replace(cenario, p=valor)
    else:
        parametros = replace(cenario.parametros, **{controle.chave: valor})
        novo = replace(cenario, parametros=parametros)
    st.session_state[ESTADO] = novo


def _slider_key(controle):
    sessao = st.session_state
    epoca = sessao[PREFIXO + "epoca"]
    revisao = sessao.get(_chave(controle, "revisao"), 0)
    return _chave(controle, f"malha_{epoca}_{revisao}")


def _aceitar_texto(controle):
    sessao = st.session_state
    erro_key = _chave(controle, "erro")
    try:
        _atualizar(controle, sessao[_chave(controle, "texto")])
    except (ErroEntrada, ErroDominio, LimiteOperacional) as erro:
        sessao[erro_key] = f"{ERROS[type(erro)]} · {erro}"
        return
    sessao.pop(erro_key, None)
    revisao = _chave(controle, "revisao")
    sessao[revisao] = sessao.get(revisao, 0) + 1


def _aceitar_passo(controle, slider_key):
    if slider_key != _slider_key(controle):
        return
    sessao = st.session_state
    indice = sessao.get(slider_key)
    if type(indice) is not int or not 0 <= indice <= controle.fim - controle.origem:
        return
    valor = controle.valor(indice)
    _atualizar(controle, valor)
    sessao[_chave(controle, "texto")] = _texto_entrada(valor)
    sessao.pop(_chave(controle, "erro"), None)


def _restaurar(*, integral=False):
    sessao = st.session_state
    sessao[ESTADO] = INICIAL if integral else replace(_estado(), parametros=INICIAL.parametros)
    for controle in CONTROLES if integral else (G, CUSTO):
        sessao[_chave(controle, "texto")] = _texto_entrada(controle.atual(INICIAL))
        sessao.pop(_chave(controle, "erro"), None)
        revisao = _chave(controle, "revisao")
        sessao[revisao] = sessao.get(revisao, 0) + 1
    if integral:
        # Uma nova identidade impede que o popover repita opções antigas ao remontar.
        sessao[PREFIXO + "epoca"] += 1
        _restaurar_vista()


def _confirmar(acao=None):
    sessao = st.session_state
    pendente = sessao.get(PREFIXO + "confirmacao")
    if acao is not None and acao != pendente:
        return
    sessao.pop(PREFIXO + "confirmacao", None)
    if acao is None:
        return
    if acao in ("substituir", "encerrar"):
        _referencia(acao == "substituir")
    else:
        _restaurar(integral=True)


def _controle(controle):
    sessao = st.session_state
    valor = controle.atual(_estado())
    posicao = controle.posicao(valor)
    texto_key = _chave(controle, "texto")
    sessao.setdefault(texto_key, _texto_entrada(valor))
    st.text_input(
        controle.rotulo, key=texto_key, on_change=_aceitar_texto,
        args=(controle,),
        help="Confirme com Enter ou ao sair do campo. Aceita vírgula decimal ou notação científica.",
    )
    erro = sessao.get(_chave(controle, "erro"))
    if erro:
        st.error(f"{erro}. Valor em uso: {numero(valor)}.")
    slider_key = _slider_key(controle)
    simbolo = "$c_A$" if controle is CUSTO else controle.chave
    st.select_slider(
        f"Explorar {simbolo}", options=range(controle.fim - controle.origem + 1),
        value=posicao, format_func=controle.rotulo_passo, key=slider_key,
        on_change=_aceitar_passo, args=(controle, slider_key),
    )
    if controle.valor(posicao) != valor:
        motivo = "fora da faixa exploratória" if (
            valor < controle.valor(0) or valor > controle.valor(controle.fim - controle.origem)
        ) else "entre passos da malha"
        st.caption(f"Valor em uso: {numero(valor)} ({motivo}). O slider indica o passo mais próximo.")
    if erro or controle.valor(posicao) != valor:
        st.button(
            f"Usar passo exibido de {simbolo}", key=_chave(controle, "usar_passo"),
            on_click=_aceitar_passo, args=(controle, slider_key),
        )


def _selecionar(a, b):
    st.session_state[ESTADO] = replace(_estado(), acao_A=a, acao_B=b)


def _referencia(fixar):
    cenario = _estado()
    st.session_state[ESTADO] = cenario.fixar_referencia() if fixar else cenario.encerrar_referencia()


def _perfil(a, b):
    return f"A {ACOES[a].lower()} · B {ACOES[b].lower()}"


def _parametros(parametros, *, custo="c<sub>A</sub>"):
    return f"G = {numero_editorial(parametros.G)} · {custo} = {numero_editorial(parametros.c_A)}"


def _contexto(cenarios, p):
    parametros = " | ".join(f"{titulo} · {_parametros(par, custo='c_A')}" for titulo, par, _ in cenarios)
    return f"{parametros} | p = {percentual(Fraction(p))} | {_perfil(_estado().acao_A, _estado().acao_B)}"


def _respostas(acoes):
    return " ou ".join(ACOES[acao].lower() for acao in acoes)


def _matriz(identificador, titulo, parametros, analise, selecao, respostas, nash):
    with st.container(key=PREFIXO + "matriz_" + identificador):
        st.subheader(titulo, anchor=False)
        st.caption(_parametros(parametros), unsafe_allow_html=True)
        equil = {eq.perfil: eq.tipo for eq in analise.equilibrios} if nash else {}
        st.caption("Colunas · Empresa B")
        with st.container(key=PREFIXO + "grade_colunas_" + identificador):
            for coluna, acao in zip(st.columns(2, gap="small"), motor.ACOES):
                coluna.markdown(f"**{ACOES[acao]}**")
        for a in motor.ACOES:
            st.caption(f"Empresa A · {ACOES[a]}")
            with st.container(key=f"{PREFIXO}grade_{identificador}_{a}"):
                for coluna, b in zip(st.columns(2, gap="small"), motor.ACOES):
                    with coluna:
                        valores = motor.pagamentos(parametros, a, b)
                        pagamentos = []
                        for valor, propria, adversaria in zip(valores, (a, b), (b, a)):
                            marca = " *↗ MR*" if respostas and propria in (
                                motor.melhores_respostas_puras(parametros, adversaria)
                            ) else ""
                            pagamentos.append(f"**{numero_editorial(valor.exato)}**{marca}")
                        linhas = ["(" + " ; ".join(pagamentos) + ")"]
                        selecionado = (a, b) == selecao
                        if selecionado:
                            linhas.append("Selecionado")
                        if (a, b) in equil:
                            linhas.append(f"⦿ Nash {equil[a, b]}")
                        st.button(
                            "  \n".join(linhas), key=f"{PREFIXO}celula_{identificador}_{a}{b}",
                            type="primary" if selecionado else "secondary",
                            width="stretch", on_click=_selecionar, args=(a, b),
                        )
        if respostas:
            a, b = selecao
            st.markdown("**Melhores respostas ao perfil selecionado**")
            br_a, br_b = analise.respostas_puras
            st.write(f"A contra B ({ACOES[b].lower()}): {_respostas(br_a)}.  \n"
                     f"B contra A ({ACOES[a].lower()}): {_respostas(br_b)}.")


def _resultado(identificador, titulo, analise, selecao):
    with st.container(key=PREFIXO + "pagamentos_" + identificador):
        if titulo:
            st.markdown(f"**{titulo}**")
        itens = "".join(
            f"<div><dt>Empresa {empresa} · {ACOES[acao]}</dt>"
            f"<dd>{numero_editorial(pagamento.exato)}</dd></div>"
            for empresa, acao, pagamento in zip("AB", selecao, analise.pagamentos)
        )
        st.html(f'<dl class="m04-pagamentos">{itens}</dl>')


def _colunas(quantidade):
    if quantidade == 1:
        return (st.container(),)
    return st.columns(quantidade, gap="medium")


def _area_investigativa(cenarios, selecao, respostas, nash):
    comparando = len(cenarios) > 1
    with st.container(key=PREFIXO + ("perfil_comparado" if comparando else "perfil_individual")):
        matriz, resultados = (st.container(), st.container()) if comparando else st.columns(2, gap="medium")
        with matriz, st.container(key=PREFIXO + "matrizes"):
            for identificador, coluna, (titulo, parametros, analise) in zip(
                ("atual", "referencia"), _colunas(len(cenarios)), cenarios
            ):
                with coluna:
                    _matriz(identificador, titulo, parametros, analise, selecao, respostas, nash)
        with resultados, st.container(key=PREFIXO + "resultados"):
            st.subheader("Combinação selecionada", anchor=False)
            for identificador, coluna, (titulo, _, analise) in zip(
                ("atual", "referencia"), _colunas(len(cenarios)), cenarios
            ):
                with coluna:
                    _resultado(identificador, titulo if comparando else None, analise, selecao)
            if comparando:
                atual, referencia = (analise for _, _, analise in cenarios)
                variacao_a, variacao_b = (
                    a.exato - b.exato for a, b in zip(atual.pagamentos, referencia.pagamentos)
                )
                st.caption(f"Variação do cenário atual em relação à referência · "
                           f"A {numero(variacao_a)} · B {numero(variacao_b)}")


def _grafico(construir, chave, *args, contexto):
    try:
        figura = construir(*args)
    except ProjecaoLimitada as erro:
        with st.container(border=True):
            st.info(f"Gráfico indisponível nesta escala. {erro} Os valores exatos estão acima.")
            if chave.startswith("grafico_p_"):
                casos, p = args
                for titulo, _, expectativa, limiar in casos:
                    distancia = Fraction(p) - limiar
                    lado = ("abaixo do limiar" if distancia < 0 else
                            "acima do limiar" if distancia > 0 else "no limiar")
                    st.markdown(f"**{titulo}** · Crença {lado}. Diferença exata p − pᵢₙd = "
                                f"{numero(distancia)}. Retorno esperado de investir "
                                f"**{numero(expectativa.investir.exato)}**. Melhor resposta "
                                f"**{_respostas(expectativa.melhores_respostas)}**.")
        return
    cenario = _estado()
    parametros = (cenario.parametros, cenario.referencia)
    if chave == "grafico_p_0":
        parametros = parametros[:1]
    elif chave == "grafico_p_1":
        parametros = parametros[1:]
    dominio = [[str(p.G), str(p.c_A)] for p in parametros if p is not None]
    figura.update_layout(meta=dict(contexto=contexto, chave=chave, dominio=dominio),
                         dragmode="pan" if _preferencia("gesto") == "Deslocar" else "zoom",
                         uirevision=st.session_state[PREFIXO + "vista"])
    st.plotly_chart(
        figura, key=f"{PREFIXO}{chave}_{figura.layout.uirevision}", width="stretch", theme=None,
        alt=f"{figura.layout.title.text}. {contexto} Os valores exatos estão no texto do painel.",
        config={"displayModeBar": False, "doubleClick": False, "showTips": False,
                "scrollZoom": _preferencia("zoom_roda")},
    )


def _mostrar_expectativas(cenarios, p):
    gei = "m04_a_expectativas"
    consulta = Consulta()
    with st.container(key=f"gei_raiz_{gei}"):
        consulta.paragrafo(Prosa("À crença ", _CRENCA, ", a vantagem esperada de investir é ",
            _VANTAGEM, ". Ela é zero no limiar ", _LIMIAR, " quando a razão está na faixa admissível."))
        consulta.montar(gei)
    casos = []
    with st.container(key=PREFIXO + "paineis_expectativas"):
        for coluna, (titulo, parametros, analise) in zip(_colunas(len(cenarios)), cenarios):
            with coluna:
                exp = analise.expectativa
                limiar = motor.limiar_crenca(parametros).exato
                st.subheader(titulo, anchor=False)
                st.write(f"Investir · **{numero(exp.investir.exato)}**  \n"
                         f"Não investir · **{numero(exp.nao_investir.exato)}**  \n"
                         f"Melhor resposta à crença · **{_respostas(exp.melhores_respostas)}**")
                if limiar > 1:
                    st.write("**Sem limiar admissível**. A razão $c_A/G$ supera 100% "
                             f"({percentual(limiar)}). Não investir é a melhor resposta em toda a faixa de crenças.")
                elif limiar == 0:
                    st.write("Limiar de indiferença · **0%**. Investir é a melhor resposta para p > 0.")
                elif limiar == 1:
                    st.write("Limiar de indiferença · **100%**. Não investir é a melhor resposta para p < 1.")
                else:
                    st.write(f"Limiar de indiferença · **{percentual(limiar)}**")
                if _preferencia("misto"):
                    st.write("Equilíbrio misto interior · **"
                             f"{percentual(analise.misto.exato)} para cada empresa**"
                             if analise.misto is not None
                             else "Sem equilíbrio misto interior neste cenário.")
                casos.append((titulo, parametros, exp, limiar))
    contexto = _contexto(cenarios, p)
    if len(casos) > 1 and casos[0][3] == casos[1][3] and 0 <= casos[0][3] <= 1:
        st.caption("Os dois cenários têm o mesmo limiar de indiferença.")
    if any(Fraction(p) == caso[3] for caso in casos):
        st.caption("Na indiferença, a marca da crença coincide com o limiar e os dois pagamentos esperados são iguais.")
    if len(casos) > 1 and casos[0][2].investir.exato == casos[1][2].investir.exato:
        st.caption("Na crença escolhida, o pagamento esperado de investir é igual nos dois cenários.")
    if len(casos) > 1 and _preferencia("independentes"):
        st.caption("Escalas e zoom independentes · compare pelos valores e pelas unidades dos eixos.")
        with st.container(key=PREFIXO + "graficos_expectativas"):
            for i, (coluna, caso) in enumerate(zip(_colunas(len(casos)), casos)):
                with coluna:
                    _grafico(grafico_expectativas, f"grafico_p_{i}", [caso], p,
                             contexto=contexto)
    else:
        if len(casos) > 1:
            st.caption("Escala e zoom comuns · a linha de não investir é compartilhada.")
        _grafico(grafico_expectativas, "grafico_p_comum", casos, p, contexto=contexto)


def _eficiencia(cenarios, p):
    grupos_pagamentos = []
    grupos_perdas = []
    with st.container(key=PREFIXO + "paineis_eficiencia"):
        for coluna, (titulo, parametros, analise) in zip(_colunas(len(cenarios)), cenarios):
            with coluna:
                st.subheader(titulo, anchor=False)
                st.write(PARETO[analise.pareto])
                pagamentos = []
                perdas = []
                for acao in motor.ACOES:
                    perfil = (acao, acao)
                    par = tuple(v.exato for v in motor.pagamentos(parametros, *perfil))
                    rotulo = ACOES[acao]
                    st.write(f"**{rotulo} em conjunto** · A {numero(par[0])} · B {numero(par[1])}")
                    pagamentos.extend((f"{rotulo} · {empresa}", valor) for empresa, valor in zip("AB", par))
                    if any(eq.perfil == perfil and eq.tipo == "estrito" for eq in analise.equilibrios):
                        outra = "N" if acao == "I" else "I"
                        # Diferenças entre pagamentos exatos já produzidos pelo motor.
                        perda_a = par[0] - motor.pagamentos(parametros, outra, acao)[0].exato
                        perda_b = par[1] - motor.pagamentos(parametros, acao, outra)[1].exato
                        st.write(f"Perda por desvio unilateral · A {numero(perda_a)} · B {numero(perda_b)}")
                        perdas.extend(((f"{rotulo} · A", perda_a), (f"{rotulo} · B", perda_b)))
                st.write(RISCO[analise.risco])
                grupos_pagamentos.append((titulo, pagamentos))
                grupos_perdas.append((titulo, perdas))
    st.caption("Eficiência e dominância em risco descrevem propriedades do jogo. "
               "A seleção efetiva depende de como as empresas formam expectativas e escolhem.")
    contexto = _contexto(cenarios, p)
    with st.container(key=PREFIXO + "graficos_eficiencia"):
        pagamentos_coluna, perdas_coluna = st.columns(2)
        with pagamentos_coluna:
            _grafico(grafico_barras, "grafico_pagamentos", grupos_pagamentos,
                     "Pagamentos dos perfis simétricos", "Pagamento", contexto=contexto)
        with perdas_coluna:
            _grafico(grafico_barras, "grafico_perdas", grupos_perdas,
                     "Perdas por desvio de equilíbrios estritos", "Perda por desvio", contexto=contexto)


def _analise(cenarios, selecao):
    gei = "m04_a_analise"
    with st.container(key=f"gei_raiz_{gei}"):
        _analise_com_consulta(cenarios, selecao, gei)


def _analise_com_consulta(cenarios, selecao, gei):
    consulta = Consulta()
    leitura, matematica, limites = st.tabs(("Leitura econômica", "Estrutura matemática", "Propriedades e limites"))
    with leitura:
        vistos = set()
        st.write(f"Na combinação escolhida, {_perfil(*selecao)}.")
        for titulo, _, analise in cenarios:
            a, b = analise.pagamentos
            consulta.paragrafo(Prosa(f"**{titulo}** · ", _A, f" recebe {numero(a.exato)} e ",
                _B, f" recebe {numero(b.exato)}."), vistos=vistos)
        consulta.paragrafo(Prosa("Cada empresa que investe assume o custo ", _CUSTO,
            ". O ganho bruto ", _GANHO, " depende do investimento conjunto."), vistos=vistos)
    with matematica:
        st.latex(r"u_i(I,I)=G-c_A,\quad u_i(I,N)=-c_A,\quad u_i(N,\cdot)=0")
        st.caption("Na expressão de uᵢ, a primeira ação é da empresa i.")
        st.latex(r"\Delta U(p)=pG-c_A,\qquad p_{\mathrm{ind}}=\frac{c_A}{G}")
        st.write("O limiar é admissível quando pertence a [0, 1]. Os indicadores usam os resultados exatos do motor.")
    with limites:
        st.write("O jogo é simultâneo e simétrico. As escolhas manuais podem representar qualquer perfil.")
        consulta.paragrafo(Prosa("Um equilíbrio de ", Termo("m04a.nash", "Nash"),
            " puro é estrito quando cada ação é a melhor resposta única à ação adversária. "
            "Num equilíbrio fraco, pelo menos uma empresa está indiferente a um desvio unilateral."))
        st.write("As entradas econômicas usam até 20 algarismos significativos. "
                 "O envelope preliminar aceita magnitudes não nulas de 1e−24 até abaixo de 1e25, "
                 "além de zero onde o domínio permite. Resultados derivados podem exceder esses limites.")
        st.write("As linhas e marcas dos gráficos usam coordenadas binárias de apresentação. "
                 "As comparações econômicas são feitas com valores exatos.")
    consulta.montar(gei)


def _painel(rotulo, sufixo):
    return st.expander(rotulo, key=f"{PREFIXO}{sufixo}_{st.session_state[PREFIXO + 'epoca']}",
                       on_change="rerun")


def _restaurar_vista():
    sessao = st.session_state
    sessao[PREFIXO + "vista"] += 1


def _lateral(cenario):
    pendente = st.session_state.get(PREFIXO + "confirmacao")
    with acoes_laterais(PREFIXO + "acoes"):
        st.markdown("**Cenário atual**")
        st.caption(_parametros(cenario.parametros), unsafe_allow_html=True)
        st.caption(f"{_perfil(cenario.acao_A, cenario.acao_B)} · p = {percentual(Fraction(cenario.p))}")
        if cenario.referencia is None:
            st.button("Fixar referência", key=PREFIXO + "fixar", disabled=bool(pendente),
                      on_click=_referencia, args=(True,), width="stretch")
            st.caption("Registra somente $G$ e $c_A$ da configuração atual.")
        else:
            st.markdown("**◌ Referência fixada**")
            st.caption(_parametros(cenario.referencia), unsafe_allow_html=True)
            st.caption("Estratégias e crença p compartilhadas.")
            _acao("Substituir referência", "substituir", pendente)
            _acao("Encerrar comparação", "encerrar", pendente)
        st.divider()
        st.button("Restaurar parâmetros econômicos", key=PREFIXO + "restaurar", width="stretch",
                  disabled=bool(pendente), on_click=_restaurar)
        st.caption("Recupera apenas $G = 10$ e $c_A = 6$ no cenário atual.")
        _acao("Reiniciar investigação", "reiniciar", pendente)
        st.caption("Reinicia o Núcleo A, incluindo referência, camadas e enquadramento.")
        if pendente:
            mensagens = {
                "substituir": "A referência anterior será trocada pelos $G$ e $c_A$ atuais. O cenário atual, as escolhas e a crença serão preservados.",
                "encerrar": "A referência fixada será descartada. Os parâmetros atuais, as escolhas e a crença serão preservados.",
                "reiniciar": "Recupera os parâmetros, o perfil, a crença, as camadas, os painéis e o enquadramento iniciais. "
                             "Descarta a referência e recupera a posição inicial do editor. O editor e a lateral serão fechados.",
            }
            with st.container(key=PREFIXO + "confirmar_" + pendente, border=True):
                titulos = {
                    "substituir": "Substituir referência?",
                    "encerrar": "Encerrar comparação?",
                    "reiniciar": "Reiniciar investigação?",
                }
                st.markdown(f"**{titulos[pendente]}**")
                st.write(mensagens[pendente])
                with st.container(horizontal=True, gap="small"):
                    st.button("Cancelar", key=PREFIXO + "cancelar", on_click=_confirmar)
                    st.button("Confirmar", key=PREFIXO + "confirmar", type="primary",
                              on_click=_confirmar, args=(pendente,))
        with _painel("Hipóteses e limites do modelo", "hipoteses") as hipoteses:
            if hipoteses.open:
                st.write("Duas empresas simétricas decidem simultaneamente se investem. "
                         "Investir tem custo individual. O benefício da coordenação depende do investimento conjunto.")
                st.write("A crença p representa a probabilidade subjetiva de investimento da outra empresa. "
                         "A análise distingue eficiência, dominância em risco e equilíbrio.")
                st.write("Os pagamentos estão em unidades do modelo. O envelope das entradas é operacional. "
                         "Consulte os limites numéricos no painel de análise.")


def _acao(rotulo, chave, pendente):
    st.button(rotulo, key=PREFIXO + chave, width="stretch", disabled=bool(pendente),
              on_click=st.session_state.__setitem__, args=(PREFIXO + "confirmacao", chave))


def _cabecalho():
    with st.container(key=PREFIXO + "cabecalho"):
        st.caption("LCE · LABORATÓRIO DE CENÁRIOS ECONÔMICOS")
        st.title("Coordenação estratégica", anchor=False)
        with comandos_auxiliares("m04_a"):
            with comando("Configurações", PREFIXO + "configuracoes"):
                st.subheader("Aparência", anchor=False)
                aparencia(PREFIXO + "aparencia")
            with comando("Ajuda", PREFIXO + "ajuda"):
                st.write("Use Ações para acessar a referência e restaurar a investigação. "
                         "Abra Alterar variáveis para editar $G$ e $c_A$.")
                st.write("Use Tab para navegar e Enter ou Espaço para acionar controles. "
                         "Confirme o campo com Enter ou ao sair dele. Escape fecha o editor com o foco dentro.")
                st.write("Selecione um perfil na matriz. As camadas estratégicas e os painéis de análise "
                         "podem ser abertos a qualquer momento.")
            with comando("Exportar", PREFIXO + "exportar"):
                st.write("Abra os painéis de expectativas ou de eficiência e risco para disponibilizar as figuras em PNG e SVG.")
                st.html("""
                    <div id="m04-exportacao" class="m04-exportacao">
                        <label for="m04-figura">Figura</label><select id="m04-figura"></select>
                        <label for="m04-tema-exportacao">Aparência do arquivo</label>
                        <select id="m04-tema-exportacao">
                            <option value="atual">Atual</option><option value="claro">Claro</option>
                            <option value="escuro">Escuro</option>
                        </select>
                        <div class="m04-exportacoes">
                            <button type="button" data-formato="png" disabled>Baixar PNG</button>
                            <button type="button" data-formato="svg" disabled>Baixar SVG</button>
                        </div>
                        <p role="status"></p>
                    </div>
                """)
        st.caption("Módulo 04 · Núcleo A · Coordenação de investimentos")
        st.write("Como a expectativa sobre a outra empresa altera o incentivo a investir?")


def _instrumentos(comparando):
    with st.container(horizontal=True, gap="small", key=PREFIXO + "ferramentas"):
        st.html('<button type="button" class="m04-alterar" aria-expanded="false" '
                'aria-controls="m04-editor">Alterar variáveis</button>', width="content")
        with st.popover("Visualização", key=PREFIXO + "visualizacao"):
            st.html(PASTA.parent / "alca_visualizacao.html")
            # O popover pode montar os controles só quando aberto. Reenvie os
            # valores vigentes também nos reruns com o popover fechado.
            for chave in ("gesto", "zoom_roda", "independentes"):
                st.session_state[_opcao(chave)] = _preferencia(chave)
            st.radio("Gestos nos gráficos", GESTOS, key=_opcao("gesto"))
            st.toggle("Zoom pela roda do mouse", key=_opcao("zoom_roda"))
            st.toggle("Escalas e zoom independentes nas expectativas", key=_opcao("independentes"),
                      disabled=not comparando)
            st.button("Restaurar visualização", key=PREFIXO + "restaurar_vista", on_click=_restaurar_vista)
            st.caption("O enquadramento é preservado ao explorar. Restaurar visualização "
                       "recupera a extensão padrão e preserva escolhas e parâmetros.")
    with st.container(key=PREFIXO + "editor"):
        st.html("""
            <header class="m04-editor-cabecalho">
                <button type="button" class="m04-mover">Alterar variáveis</button>
                <button type="button" class="m04-fechar" aria-label="Fechar editor de variáveis">×</button>
            </header>
        """)
        with st.container(key=PREFIXO + "editor_campos"):
            st.html("""
                <div class="m04-posicao">
                    <label for="m04-posicao">Posição da janela</label>
                    <select id="m04-posicao">
                        <option value="livre">Livre</option>
                        <option value="sd">Superior direita</option><option value="se">Superior esquerda</option>
                        <option value="id">Inferior direita</option><option value="ie">Inferior esquerda</option>
                    </select>
                    <p id="m04-mover-ajuda">Arraste o título ou use as setas com o título em foco. Escape fecha.</p>
                </div>
            """)
            for controle in (G, CUSTO):
                _controle(controle)
            st.caption("Passo de 0,1 · $G$ de 0,1 a 30 · $c_A$ de 0 a 30. "
                       "Confirme o texto com Enter ou ao sair do campo.")
            st.html('<button type="button" class="m04-ir-crenca">Ir à crença p nas expectativas</button>')


def renderizar(navegar=None):
    sessao = st.session_state
    sessao.setdefault(ESTADO, INICIAL)
    for chave in ("epoca", "vista"):
        sessao.setdefault(PREFIXO + chave, 0)
    cenario = _estado()
    atual, referencia = cenario.comparar()
    cenarios = [("Cenário atual", cenario.parametros, atual)]
    if referencia is not None:
        cenarios.append(("Referência", cenario.referencia, referencia))
    selecao = (cenario.acao_A, cenario.acao_B)
    st.html(PASTA / "estilo.css")
    _lateral(cenario)
    with st.container(key=PREFIXO + "raiz"):
        _cabecalho()
        if navegar is not None:
            navegar()
        interacao = st.components.v2.component(
            "lce_m04_edicao_editorial", js=PASTA.joinpath("interacao.js").read_text(encoding="utf-8"),
        )
        interacao(key=PREFIXO + "interacao", data={
            "epoca": sessao[PREFIXO + "epoca"],
            "vista": sessao[PREFIXO + "vista"],
            "sessao": sessao.get("m04_sessao_visual"),
        })
        _instrumentos(referencia is not None)
        st.html('<p class="m04-aviso-vista" role="status"></p>')
        st.header("Matriz de pagamentos", anchor=False)
        if referencia is not None:
            st.markdown("**◌ Comparação ativa** · $G$ e $c_A$ fixados na referência. Estratégias e crença p compartilhadas.")
        else:
            st.caption("Abra Ações → Fixar referência para comparar outros parâmetros com o cenário atual.")
        st.caption("Cada célula mostra o pagamento de A seguido pelo de B, em unidades do modelo.")
        with st.container(horizontal=True, gap="medium", key=PREFIXO + "camadas"):
            respostas = st.toggle("Mostrar melhores respostas", key=_opcao("respostas"))
            nash = st.toggle("Mostrar equilíbrios de Nash", key=_opcao("nash"))
        if respostas or nash:
            legenda = ["● Escolha manual"]
            if respostas:
                legenda.append("↗ MR Melhor resposta da empresa indicada")
            if nash:
                legenda.append("⦿ Nash Equilíbrio puro estrito ou fraco")
            st.caption(" · ".join(legenda))
        _area_investigativa(cenarios, selecao, respostas, nash)

        with st.container(key=PREFIXO + "expectativas_area"):
            with (painel := _painel("Expectativas e incerteza estratégica", "expectativas")):
                with st.container(key=PREFIXO + "crenca_controles"):
                    st.caption("Crença subjetiva de que a outra empresa investe. Digite $p$ entre 0 e 1.")
                    _controle(CRENCA)
                if painel.open:
                    st.write(f"Crença escolhida · **{percentual(Fraction(cenario.p))}**")
                    st.latex(r"\Delta U(p)=pG-c_A,\qquad p_{\mathrm{ind}}=\frac{c_A}{G}")
                # Mantém os widgets montados ao recolher o painel.
                elegivel = any(analise.misto is not None for _, _, analise in cenarios)
                st.checkbox("Analisar equilíbrio misto interior", key=_opcao("misto"), disabled=not elegivel)
                if painel.open:
                    _mostrar_expectativas(cenarios, cenario.p)
                expectativas_abertas = painel.open
        with (painel := _painel("Eficiência e risco estratégico", "eficiencia")):
            if painel.open:
                _eficiencia(cenarios, cenario.p)
            eficiencia_aberta = painel.open
        if expectativas_abertas or eficiencia_aberta:
            plotly = st.components.v2.component("lce_m04_plotly_local", js=PLOTLY_JS)
            plotly(key=PREFIXO + "plotly")
        with (painel := _painel("Análise econômica e matemática", "analise")):
            if painel.open:
                _analise(cenarios, selecao)
