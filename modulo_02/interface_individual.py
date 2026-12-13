"""Renderização de A individual. Executar pelo ponto de entrada lce_modulo02.py."""

import streamlit as st

from tema_graficos import LOCALE_PLOTLY
from .janela_variaveis import janela, campo as descritor, eventos

from .estado_individual import (
    EstadoIndividual, FOCOS, LIMITES, PERSPECTIVAS, aplicar_evento_sessao, selecionar_otimo,
    selecionar_vista, revalidar_sessao, restaurar_experimento, alterar_zoom, chave_visualizacao,
)
from .explicacoes_individual import (
    numero, resumo_economico,
)
from .estrutura_visual import cabecalho, lateral, ferramenta, barra_ferramentas
from .graficos_individual import grafico_individual
from .modelo_firma import avaliar_firma

def janela_a(estado,chave):
    p=estado.escolha.parametros
    geracao=st.session_state.get("m02_a_geracao",0)
    ciclo=estado.ciclo_comparacao
    c=estado.comparacao
    campos=[]
    if c is None:
        campos.append(descritor("q","Quantidade produzida Q (unidades)",estado.escolha.q,
            (0,p.q_max,.1),estado.sequencias.get("q",0),estado.erros.get("q","")))
    elif c.perspectiva=="Quantidade fixa":
        from .estado_comparacao import dominio_comum
        campos.append(descritor("q_comparacao","Quantidade comum Q da comparação (unidades)",c.q_fixa,
            (0,dominio_comum(estado),.1),c.sequencia,c.erro))
    rotulos={"a":"a · intercepto da demanda (u.m./unidade)","b":"b · inclinação da demanda",
             "c":"c · custo marginal inicial (u.m./unidade)","s":"s · inclinação do custo marginal",
             "cf":"CF · custo fixo inevitável (u.m.)"}
    for nome,rotulo in rotulos.items():
        campos.append(descritor(nome,rotulo,getattr(p,nome),LIMITES[nome],estado.sequencias.get(nome,0),
            estado.erros.get(nome,""),"Parâmetros de demanda" if nome in ("a","b") else "Parâmetros de custos"))
    def receber():
        atual=st.session_state.m02_a_individual
        if geracao!=st.session_state.get("m02_a_geracao",0) or atual.ciclo_comparacao!=ciclo or (atual.comparacao is None)!=(c is None): return
        for evento in eventos(st.session_state.get(chave)):
            if evento.get("campo")=="q_comparacao":
                from .estado_comparacao import aplicar_quantidade
                if aplicar_quantidade(atual,evento): atual.em_interacao=evento.get("fase")=="live"
            else: aplicar_evento_sessao(st.session_state,geracao,evento.get("campo"),evento)
    descricao=(f"Domínio de Q: 0 a {numero(p.q_max)}. " if c is None else
        "Somente o Atual é editável; a Referência permanece congelada. "+
        ("Quantidade fixa usa o domínio comum. " if c.perspectiva=="Quantidade fixa" else "Decisões ótimas consulta os máximos próprios, sem substituir quantidades armazenadas. "))
    janela(chave,campos,receber,descricao=descricao+"Enter ou perda de foco confirma o campo; a precisão digitada é preservada.")


def renderizar_individual(*, acoes_cabecalho=None):
    if "m02_a_individual" not in st.session_state:
        st.session_state.m02_a_individual = EstadoIndividual()
    estado = revalidar_sessao(st.session_state.m02_a_individual)
    if estado.comparacao is not None:
        from .estado_comparacao import revalidar_comparacao
        estado.comparacao = revalidar_comparacao(estado.comparacao)
    st.session_state.m02_a_individual = estado
    geracao = st.session_state.get("m02_a_geracao", 0)
    def chave(nome):
        return f"m02_a_{nome}_g{geracao}"
    cabecalho("Comparação controlada" if estado.comparacao else "Investigação individual", acoes=acoes_cabecalho)
    def restaurar():
        restaurar_experimento(st.session_state)
    def fixar():
        from .estado_comparacao import fixar_referencia
        fixar_referencia(st.session_state.m02_a_individual)
    acoes = [] if estado.comparacao else [
        ("Restaurar experimento",restaurar,"Reinicia parâmetros, Q, perspectivas, ótimos e aprofundamentos."),
        ("Fixar cenário de referência",fixar,"Congela os parâmetros atuais e inicia uma comparação controlada."),
    ]

    if estado.comparacao is not None:
        from .interface_comparacao import renderizar_comparacao
        renderizar_comparacao(estado, janela_a)
        return

    lateral(estado,acoes)

    def mudar_vista():
        if geracao == st.session_state.get("m02_a_geracao", 0):
            selecionar_vista(st.session_state.m02_a_individual, st.session_state[chave("perspectiva")])
    def mudar_foco():
        if geracao == st.session_state.get("m02_a_geracao",0):
            atual = st.session_state.m02_a_individual
            selecionar_vista(atual,atual.perspectiva,st.session_state[chave("foco")])
    def zoom():
        alterar_zoom(st.session_state.m02_a_individual,"restaurar")

    def mudar_otimos():
        if geracao == st.session_state.get("m02_a_geracao", 0):
            st.session_state.m02_a_individual.mostrar_otimos = st.session_state[chave("otimos")]

    def ir_ao_otimo():
        selecionar_otimo(st.session_state.m02_a_individual)

    with barra_ferramentas():
        with ferramenta("Perspectivas",":material/view_carousel:",chave("ferramenta_perspectivas")):
            st.radio("Perspectiva",PERSPECTIVAS,key=chave("perspectiva"),
                     index=PERSPECTIVAS.index(estado.perspectiva),on_change=mudar_vista)
        janela_a(estado,chave("janela_variaveis"))
        with ferramenta("Visualização",":material/visibility:",chave("ferramenta_visualizacao")):
            if estado.perspectiva == PERSPECTIVAS[0]:
                st.radio("Foco do gráfico",FOCOS,key=chave("foco"),on_change=mudar_foco,
                         index=FOCOS.index(estado.foco))
            else:
                st.caption("Análise Marginal apresenta RMg e CMg conjuntamente, sem seletor de foco.")
            st.checkbox("Mostrar pontos ótimos", key=chave("otimos"), value=estado.mostrar_otimos,
                        on_change=mudar_otimos, help="Mostra os pontos calculados e mantém a quantidade escolhida.")
            st.button("Restaurar visualização",on_click=zoom,
                      help="Recupera a escala original desta perspectiva e foco, sem alterar a simulação.")
            st.checkbox("Zoom pela roda do mouse",key=chave("roda"),
                        persist_state="session" if st.session_state.get("_lce_integrado", False) else None,
                        help="Desativado inicialmente para preservar a rolagem da página.")
            st.caption("Arraste uma região para ampliar. O modo de deslocamento move o enquadramento. A roda, quando ativada, amplia no gráfico e continua rolando a página fora dele.")

    st.caption("Modelo teórico linear-quadrático de uma firma monopolista. Valores monetários em unidades hipotéticas (u.m.).")
    vista = chave_visualizacao(estado)
    st.plotly_chart(grafico_individual(estado),
                    key=chave(f"grafico_{vista}_{estado.escolha.parametros}_{estado.zoom.get(vista,0)}"),
                    width="stretch", config={**LOCALE_PLOTLY,"displayModeBar":True,"displaylogo":False,
                    "responsive":True,"locale":"pt-BR","scrollZoom":st.session_state.get(chave("roda"),False),
                    "toImageButtonOptions":{"filename":"lce-experimento-a-individual"},
                    "modeBarButtonsToRemove":["select2d","lasso2d","autoScale2d","zoomIn2d","zoomOut2d"]})
    st.caption("Os círculos preenchidos marcam a quantidade escolhida. A barra do gráfico oferece zoom e deslocamento. Alterar a simulação ou a perspectiva reinicia o enquadramento.")
    st.button("Ir para lucro máximo", on_click=ir_ao_otimo,
              help="Altera Q para a quantidade que maximiza o lucro.")
    if estado.mostrar_otimos:
        r = avaliar_firma(estado.escolha.q, estado.escolha.parametros)
        st.caption(f"Receita máxima em $Q_R$ = {numero(r.otimos.q_receita)} unidades. "
                   f"Lucro máximo em $Q_M$ = {numero(r.otimos.q_lucro)} unidades. "
                   "As guias também localizam essas quantidades nas curvas de custo.")

    if estado.aviso_dominio:
        st.warning("Atenção: " + estado.aviso_dominio, icon="⚠️")
        def dispensar_aviso():
            st.session_state.m02_a_individual.aviso_dominio = ""
        st.button("Dispensar aviso de ajuste", on_click=dispensar_aviso)
    r = avaliar_firma(estado.escolha.q, estado.escolha.parametros)
    c = r.curvas
    indicadores = [("Quantidade (unidades)",c.q),("Preço da demanda (u.m./unidade)",c.preco_demanda)]
    if estado.perspectiva == "Resultados Totais":
        indicadores += [("Receita total (u.m.)",c.receita_total),("Custo total (u.m.)",r.custo_total),("Lucro (u.m.)",r.lucro)]
    else:
        diferenca = r.diferenca_marginal
        if r.otimos.tipo_lucro == "interior" and c.q == r.otimos.q_lucro:
            # Igualdade analítica no ótimo selecionado. O resultado do motor conserva o resíduo.
            diferenca = 0.0
        indicadores += [("Receita marginal (u.m./unidade)", c.receita_marginal),
                        ("Custo marginal (u.m./unidade)", c.custo_marginal),
                        ("RMg − CMg (u.m./unidade)", diferenca)]
    with st.container(key="m02_a_indicadores", horizontal=True):
        for rotulo, valor in indicadores:
            st.metric(rotulo, numero(valor), width=200)
    with st.container(key="m02_a_sintese"):
        if not estado.em_interacao:
            st.header("Síntese econômica", anchor=False)
            st.write(resumo_economico(estado))
    if estado.em_interacao:
        st.html('<p role="status" aria-live="polite">Atualizando gráfico e indicadores; síntese ao terminar.</p>')
    from .interface_analise import renderizar_analise
    renderizar_analise(estado,chave)
