"""Interface local de investigação do duopólio de Cournot."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import streamlit as st

from .. import cournot as motor
from ..interface_a import ERROS, PLOTLY_JS, _texto_entrada, chave_opcao
from ..interface_a.apresentacao import ProjecaoLimitada, numero
from . import figuras, paineis
from .estado import (
    AMPLIAR, DESLOCAR, INICIAL, MODOS, PADRAO, PARAMETROS, QUANTIDADES, SELECIONAR,
    escala_demanda, malha,
)


PREFIXO = "m04_b_"
ESTADO = PREFIXO + "cenario"
PASTA = Path(__file__).parent
COMPARTILHADO = PASTA.parent / "interface_a"
ESTILO = COMPARTILHADO.joinpath("estilo.css").read_text(encoding="utf-8").replace("m04_a_", PREFIXO)
EDITORIAL = (COMPARTILHADO.joinpath("interacao.js").read_text(encoding="utf-8")
             .replace("m04_a_", PREFIXO)
             .replace("export default function(", "function editorial(")
             .replace("return {dados, layout};",
                      "layout.annotations = original.annotations?.map(a => ({...a, bgcolor: fundo, "
                      "font: {...a.font, color: cor(a.font.color)}}));\n    return {dados, layout};")
             .replace("painelExportacao(figuras, modo);",
                      'painelExportacao(figuras, modo);\n        ajustarRotulo(figuras.find(g => g.layout.meta.chave === "plano"));')
             .replace('.replaceAll("c_A", "c<sub>A</sub>")',
                      '.replaceAll("c_B", "c<sub>B</sub>")'
                      '.replaceAll("q_A", "q<sub>A</sub>").replaceAll("q_B", "q<sub>B</sub>")'))
INTERACAO = EDITORIAL + "\n" + PASTA.joinpath("interacao.js").read_text(encoding="utf-8")
TEMA = {"Acompanhar sistema": "sistema", "Claro": "claro", "Escuro": "escuro"}
ROTULOS = {"a": "Intercepto da demanda a", "b": "Inclinação da demanda b",
           "c_B": "Custo marginal $c_B$", "q_A": "Produção de A ($q_A$)", "q_B": "Produção de B ($q_B$)"}
CAMADAS = {"reacoes": "Funções de melhor resposta", "resposta_A": "Melhor resposta condicional de A",
           "resposta_B": "Melhor resposta condicional de B", "nash": "Revelar equilíbrio de Nash"}
OPCOES = PADRAO
PAINEIS = ("respostas", "comparacao", "mercado", "analise", "hipoteses")


def _chave(campo, sufixo):
    return f"{PREFIXO}{campo}_{sufixo}"


def _opcao(nome):
    return chave_opcao(PREFIXO, nome)


def _preferencia(nome):
    return st.session_state.get(_opcao(nome), PADRAO[nome])


def _estado():
    return st.session_state[ESTADO]


def _atual(campo):
    cenario = _estado()
    return getattr(cenario.quantidades if campo in QUANTIDADES else cenario.parametros, campo)


def _invalidar_selecao():
    st.session_state[PREFIXO + "revisao"] += 1
    st.session_state.pop(PREFIXO + "erro_plano", None)


def _restaurar_vista():
    st.session_state[PREFIXO + "vista"] += 1
    st.session_state[PREFIXO + "revisao"] += 1


def _revisar(campo):
    sessao = st.session_state
    chave = _chave(campo, "revisao")
    sessao[chave] = sessao.get(chave, 0) + 1


def _sincronizar(campo):
    st.session_state[_chave(campo, "texto")] = _texto_entrada(_atual(campo))
    st.session_state.pop(_chave(campo, "erro"), None)


def _aceitar_texto(campo):
    sessao = st.session_state
    erro_key = _chave(campo, "erro")
    faixa_anterior = _faixa_quantidades() if campo in ("a", "b") else None
    try:
        sessao[ESTADO] = _estado().editar(campo, sessao[_chave(campo, "texto")])
    except tuple(ERROS) as erro:
        sessao[erro_key] = f"{ERROS[type(erro)]} · {erro}"
        return
    sessao.pop(erro_key, None)
    _revisar(campo)
    if faixa_anterior is not None and faixa_anterior != _faixa_quantidades():
        for quantidade in QUANTIDADES:
            _revisar(quantidade)
    _invalidar_selecao()


def _faixa_quantidades():
    return malha(2 * escala_demanda(_estado().parametros))


def _slider_key(campo, faixa):
    revisao = st.session_state.get(_chave(campo, "revisao"), 0)
    return _chave(campo, f"malha_{faixa.expoente}_{faixa.fim}_{revisao}")


def _aceitar_passo(campo, chave):
    faixa = _faixa_quantidades()
    if chave != _slider_key(campo, faixa):
        return
    try:
        valor = faixa.valor(st.session_state.get(chave))
    except ValueError:
        return
    st.session_state[ESTADO] = _estado().editar(campo, valor)
    _sincronizar(campo)
    _invalidar_selecao()


def _selecionar_plano():
    sessao = st.session_state
    evento = sessao[PREFIXO + "interacao"].escolha
    if (not isinstance(evento, dict) or evento.get("revisao") != sessao[PREFIXO + "revisao"]
            or _preferencia("gesto") != SELECIONAR or sessao.get("m04_ambiente") != "B"
            or sessao.get("m04_ambiente_anterior", "B") != "B"):
        return
    faixa = sessao.get(PREFIXO + "malha_plano")
    if faixa is None:
        return
    try:
        quantidades = faixa.combinacao(evento.get("indices"))
    except ValueError:
        sessao[PREFIXO + "erro_plano"] = ("Ponto fora da malha selecionável. Use os campos de precisão "
                                         "para inserir uma combinação no envelope operacional.")
        return
    sessao[ESTADO] = replace(_estado(), quantidades=quantidades)
    for campo in QUANTIDADES:
        _sincronizar(campo)
        _revisar(campo)
    _invalidar_selecao()


def _controle(campo, faixa=None):
    sessao = st.session_state
    valor = _atual(campo)
    chave = _chave(campo, "texto")
    sessao.setdefault(chave, _texto_entrada(valor))
    st.text_input(ROTULOS[campo], key=chave, on_change=_aceitar_texto, args=(campo,),
                  help="Confirme com Enter ou ao sair do campo. Aceita vírgula decimal ou notação científica.")
    erro = sessao.get(_chave(campo, "erro"))
    if erro:
        st.error(f"{erro}. Valor em uso: {numero(valor)}.")
    if faixa is None:
        return
    posicao = faixa.posicao(valor)
    slider = _slider_key(campo, faixa)
    simbolo = f"${campo}$"
    st.select_slider(f"Explorar {simbolo}", options=range(faixa.fim + 1), value=posicao, key=slider,
                     format_func=lambda indice: numero(Fraction(faixa.valor(indice))),
                     on_change=_aceitar_passo, args=(campo, slider))
    fora_da_malha = faixa.valor(posicao) != valor
    if fora_da_malha:
        motivo = "fora da faixa exploratória" if valor > faixa.valor(faixa.fim) else "entre passos da malha"
        st.caption(f"Valor em uso: {numero(valor)} ({motivo}). O slider indica o passo mais próximo.")
    if erro or fora_da_malha:
        st.button(f"Usar passo exibido de {simbolo}", key=_chave(campo, "usar_passo"),
                  on_click=_aceitar_passo, args=(campo, slider))


def _restaurar_parametros():
    sessao = st.session_state
    faixa_anterior = _faixa_quantidades()
    sessao[ESTADO] = replace(_estado(), parametros=INICIAL.parametros)
    for campo in PARAMETROS:
        _sincronizar(campo)
    if faixa_anterior != _faixa_quantidades():
        for campo in QUANTIDADES:
            _revisar(campo)
    _invalidar_selecao()


def _confirmar(acao=None):
    sessao = st.session_state
    pendente = sessao.pop(PREFIXO + "confirmacao", None)
    if acao is None or acao != pendente:
        return
    sessao[ESTADO] = INICIAL
    for campo in (*PARAMETROS, *QUANTIDADES):
        _sincronizar(campo)
        _revisar(campo)
    _invalidar_selecao()
    sessao[PREFIXO + "epoca"] += 1
    _restaurar_vista()


def _lateral(cenario):
    sessao = st.session_state
    pendente = sessao.get(PREFIXO + "confirmacao")
    with st.sidebar, st.container(key=PREFIXO + "acoes"):
        st.header("Ações da investigação", anchor=False)
        st.markdown("**Cenário atual**")
        st.caption(_contexto(cenario.parametros, None, None).replace("c_B", "c<sub>B</sub>"), unsafe_allow_html=True)
        st.caption(f"$q_A$ = {numero(cenario.quantidades.q_A)} · $q_B$ = {numero(cenario.quantidades.q_B)}")
        with _painel("Hipóteses do modelo", "hipoteses") as hipoteses:
            if hipoteses.open:
                st.write(paineis.HIPOTESES)
        st.divider()
        st.button("Restaurar parâmetros econômicos", key=PREFIXO + "restaurar", disabled=bool(pendente),
                  width="stretch", on_click=_restaurar_parametros)
        st.caption("Recupera apenas $a = 100$, $b = 1$ e $c_B = 20$. Mantém as quantidades escolhidas.")
        st.button("Restaurar visualização", on_click=_restaurar_vista, key=PREFIXO + "lateral_vista", width="stretch")
        st.caption("Recupera o enquadramento padrão. Mantém o cenário e as camadas.")
        st.button("Reiniciar investigação", key=PREFIXO + "reiniciar", disabled=bool(pendente), width="stretch",
                  on_click=sessao.__setitem__, args=(PREFIXO + "confirmacao", "reiniciar"))
        if pendente:
            with st.container(key=PREFIXO + "confirmar_" + pendente, border=True):
                st.markdown("**Reiniciar investigação?**")
                st.write("Recupera os parâmetros, as quantidades, as camadas, os painéis e o enquadramento iniciais. "
                         "Recupera a posição inicial do editor. O editor e a lateral serão fechados.")
                with st.container(horizontal=True, gap="small"):
                    st.button("Cancelar", key=PREFIXO + "cancelar", on_click=_confirmar)
                    st.button("Confirmar", key=PREFIXO + "confirmar", type="primary", on_click=_confirmar,
                              args=(pendente,))


def _cabecalho():
    with st.container(key=PREFIXO + "cabecalho"):
        st.caption("LCE · LABORATÓRIO DE CENÁRIOS ECONÔMICOS")
        with st.container(horizontal=True, gap="small", key=PREFIXO + "servicos"):
            with st.popover("Ajuda", key=PREFIXO + "ajuda"):
                st.write("Selecione no plano estratégico ou ajuste as quantidades pelos campos e sliders. "
                         "Os controles de Visualização alternam seleção, deslocamento e zoom por região.")
                st.write("Tab percorre os controles. Use as setas nos sliders e Enter para confirmar os campos. "
                         "Escape fecha o editor de variáveis com o foco dentro da janela.")
            with st.popover("Configurações", key=PREFIXO + "configuracoes"):
                tema = st.radio("Aparência", tuple(TEMA), key="m04_a_tema")
            with st.popover("Exportar", key=PREFIXO + "exportar"):
                st.caption("O plano estratégico e as figuras dos painéis abertos estão disponíveis em PNG e SVG.")
                st.html('''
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
                ''')
        st.title("Duopólio de Cournot", anchor=False)
        st.caption("Módulo 04 · Núcleo B · Competição em quantidades")
        st.write("Como as decisões individuais de produção determinam os resultados de mercado "
                 "e os incentivos estratégicos das empresas?")
    return TEMA[tema]


def _instrumentos():
    with st.container(horizontal=True, gap="small", key=PREFIXO + "ferramentas"):
        st.html('<button type="button" class="m04-alterar" aria-expanded="false" '
                'aria-controls="m04-editor">Alterar variáveis</button>', width="content")
        with st.popover("Visualização", key=PREFIXO + "visualizacao"):
            st.html(PASTA.parent / "alca_visualizacao.html")
            for chave, padrao in OPCOES.items():
                st.session_state.setdefault(_opcao(chave), padrao)
            st.radio("Interação com o plano", MODOS, key=_opcao("gesto"), on_change=_invalidar_selecao)
            for chave, rotulo in CAMADAS.items():
                st.toggle(rotulo, key=_opcao(chave), on_change=_invalidar_selecao)
            st.toggle("Zoom pela roda do mouse", key=_opcao("zoom_roda"))
            st.button("Enquadrar todos", key=PREFIXO + "enquadrar", on_click=_restaurar_vista)
            st.caption("Inclui os pontos e as funções visíveis. Use Deslocar após uma ampliação.")
    with st.container(key=PREFIXO + "editor"):
        st.html('''
            <header class="m04-editor-cabecalho">
                <button type="button" class="m04-mover">Alterar variáveis</button>
                <button type="button" class="m04-fechar" aria-label="Fechar editor de variáveis">×</button>
            </header>
        ''')
        with st.container(key=PREFIXO + "editor_campos"):
            st.html('''
                <div class="m04-posicao">
                    <label for="m04-posicao">Posição da janela</label>
                    <select id="m04-posicao">
                        <option value="livre">Livre</option>
                        <option value="sd">Superior direita</option><option value="se">Superior esquerda</option>
                        <option value="id">Inferior direita</option><option value="ie">Inferior esquerda</option>
                    </select>
                    <p id="m04-mover-ajuda">Arraste o título ou use as setas com o título em foco. Escape fecha.</p>
                </div>
            ''')
            for campo in PARAMETROS:
                _controle(campo)
            st.caption("Use valores positivos. A edição recalcula o cenário com as quantidades escolhidas.")


def _contexto(parametros, manual, equilibrio, chave="plano"):
    a, b, c = (numero(Fraction(getattr(parametros, campo))) for campo in PARAMETROS)
    linhas = [f"a = {a} · b = {b} · c_B = {c}"]
    cenarios = [(nome, figuras.valores(resultado))
                for nome, resultado in ((figuras.ESCOLHA, manual), (figuras.NASH, equilibrio))
                if resultado is not None]
    campos = {
        "plano": ((0, "q_A"), (1, "q_B")),
        "mercado": ((2, "Q"), (3, "P(Q)")),
        "lucros": ((4, "Lucro A"), (5, "Lucro B")),
    }[chave]
    for nome, valores in cenarios:
        par = " · ".join(
            figuras.medida(campo, valores[i])
            for i, campo in campos
        )
        linhas.append(f"{nome} · {par}")
    return " | ".join(linhas)


def _grafico(construir, chave, *args, parametros, manual, equilibrio):
    try:
        figura, avisos = construir(*args)
    except ProjecaoLimitada as erro:
        st.info(f"Limitação de visualização. {erro} Consulte os valores econômicos no painel.")
        return
    sessao = st.session_state
    estrategico = chave == "plano"
    modo = _preferencia("gesto")
    selecao = estrategico and modo == SELECIONAR
    gesto = {SELECIONAR: False, DESLOCAR: "pan", AMPLIAR: "zoom"}[modo]
    contexto = _contexto(parametros, manual, equilibrio, chave)
    figura.update_layout(meta=dict(contexto=contexto, chave=chave,
                                   dominio=[str(getattr(parametros, campo)) for campo in PARAMETROS],
                                   revisao=sessao[PREFIXO + "revisao"],
                                   selecao=selecao), dragmode=gesto if estrategico else False,
                         uirevision=sessao[PREFIXO + "vista"])
    st.plotly_chart(figura, key=f"{PREFIXO}grafico_{chave}_{sessao[PREFIXO + 'vista']}", theme=None,
                    height="stretch" if estrategico else "content",
                    alt=f"{figura.layout.title.text}. {contexto}. Os valores exatos estão no texto do painel.",
                    config={"displayModeBar": False, "doubleClick": False, "showTips": False,
                            "scrollZoom": estrategico and _preferencia("zoom_roda")})
    for aviso in avisos:
        st.caption(aviso)


def _area(perfil, pontos, reacoes, limites, parametros, equilibrio):
    sessao = st.session_state
    faixa_grafica = sessao[PREFIXO + "malha_plano"]
    with st.container(key=PREFIXO + "perfil_individual"):
        esquerda, direita = st.columns((1.8, 1), gap="large")
        with esquerda, st.container(key=PREFIXO + "plano"):
            passo = numero(Fraction(faixa_grafica.passo))
            faixa = numero(Fraction(faixa_grafica.valor(faixa_grafica.fim)))
            st.caption(f"**{_preferencia('gesto')}** · malha de 0 a {faixa} · passo {passo}")
            _grafico(figuras.plano, "plano", pontos, reacoes, limites, parametros=parametros,
                     manual=perfil.resultado, equilibrio=equilibrio)
            if erro := sessao.get(PREFIXO + "erro_plano"):
                st.warning(erro)
            paineis.coordenadas(pontos)
            faixa = _faixa_quantidades()
            with st.container(key=PREFIXO + "quantidades"):
                for coluna, campo in zip(st.columns(2), QUANTIDADES):
                    with coluna:
                        _controle(campo, faixa)
            st.caption(f"Sliders de 0 a {numero(Fraction(faixa.valor(faixa.fim)))} · passo "
                       f"{numero(Fraction(faixa.passo))}. Os campos de precisão aceitam toda a faixa operacional.")
        with direita, st.container(key=PREFIXO + "indicadores"):
            paineis.indicadores(perfil.resultado, parametros)


def _painel(rotulo, nome):
    return st.expander(rotulo, key=f"{PREFIXO}{nome}_{st.session_state[PREFIXO + 'epoca']}", on_change="rerun")


def renderizar(navegar=None):
    sessao = st.session_state
    sessao.setdefault(ESTADO, INICIAL)
    for chave in ("revisao", "epoca", "vista"):
        sessao.setdefault(PREFIXO + chave, 0)
    cenario = _estado()
    parametros = cenario.parametros
    perfil = motor.analisar(parametros, cenario.quantidades)
    equilibrio = motor.equilibrio(parametros) if _preferencia("nash") else None
    reacoes = motor.reacoes(parametros) if _preferencia("reacoes") else None
    pontos = figuras.pontos_estrategicos(perfil, equilibrio, _preferencia("resposta_A"), _preferencia("resposta_B"))
    limites = figuras.limites_plano(pontos, reacoes, parametros)
    sessao[PREFIXO + "malha_plano"] = faixa_grafica = malha(limites[1])

    st.html(f"<style>{ESTILO}\n{(PASTA / 'estilo.css').read_text(encoding='utf-8')}</style>")
    _lateral(cenario)
    with st.container(key=PREFIXO + "raiz"):
        tema = _cabecalho()
        if navegar is not None:
            navegar()
        st.components.v2.component("lce_m04_plotly_local", js=PLOTLY_JS)(key=PREFIXO + "plotly")
        interacao = st.components.v2.component("lce_m04_cournot", js=INTERACAO)
        interacao(key=PREFIXO + "interacao", data={
            "tema": tema, "epoca": sessao[PREFIXO + "epoca"], "revisao": sessao[PREFIXO + "revisao"],
            "vista": sessao[PREFIXO + "vista"],
            "sessao": sessao.get("m04_sessao_visual"),
            "passo": str(faixa_grafica.passo), "fim": faixa_grafica.fim,
            "selecao": _preferencia("gesto") == SELECIONAR,
        }, on_escolha_change=_selecionar_plano)
        _instrumentos()
        st.html('<p class="m04-aviso-vista" role="status"></p>')
        _area(perfil, pontos, reacoes, limites, parametros, equilibrio)
        with (painel := _painel("Melhores respostas condicionais", "respostas")):
            if painel.open:
                paineis.respostas(perfil)
        if equilibrio is not None:
            with (painel := _painel("Equilíbrio de Nash e comparação", "comparacao")):
                if painel.open:
                    paineis.comparacao(perfil, equilibrio, parametros, _grafico)
        with (painel := _painel("Formação do preço e mercado", "mercado")):
            if painel.open:
                paineis.formacao(parametros, perfil.resultado, equilibrio, _grafico)
        with (painel := _painel("Análise econômica e matemática", "analise")):
            if painel.open:
                paineis.analise()
