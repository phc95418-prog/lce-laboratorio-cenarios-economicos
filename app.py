"""Interface do Laboratorio de Cenarios Economicos (LCE), modulo 01.

Inicie com: python -m streamlit run app.py
Todos os resultados economicos sao calculados por modelo_mercado.py.
"""

import streamlit as st

from instrumentos_lce import acoes_laterais, observar_lateral

from fundacao_visual import aplicar_fundacao_visual
from tema_graficos import LOCALE_PLOTLY, aplicar_tema_graficos_nativos

# A execução individual mantém a política original de descarte dos widgets.
_PERSISTENCIA_MODULOS = "session" if st.session_state.get("_lce_integrado", False) else None

from modelo_mercado import simular_mercado, parametros_por_elasticidades
from experimentos import (
    cenarios_experimento_a, cenarios_experimento_b, resultados_cenarios,
)
from visualizacoes import (
    grafico_mercado, grafico_composicao_excedente,
    grafico_reparticao, grafico_distorcao,
)
from analise_modulo01 import (
    analisar_exploracao, analisar_experimento_a, analisar_experimento_b,
)
from interface_analise_modulo01 import renderizar_analise
from interface_recursos_modulo01 import renderizar_acoes
from exportacao_modulo01 import catalogo_exportacao


st.set_page_config(
    page_title="LCE | Laboratório de Cenários Econômicos",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if not st.session_state.get("_lce_integrado", False):
    aplicar_fundacao_visual()

aplicar_tema_graficos_nativos()
observar_lateral()

with st.container(key="lce_m01_root"):
    st.markdown("""
    <style>
      .st-key-lce_m01_root .lce-eyebrow {font-size:0.80rem;font-weight:700;letter-spacing:0.12em;color:var(--lce-texto);}
      .st-key-lce_m01_root .lce-subtitle {max-width:72ch; color:var(--lce-texto); font-size:1rem; line-height:1.5;}
      .st-key-lce_m01_root .lce-note {background:var(--lce-superficie);padding:var(--lce-espaco-4);
         border-left:3px solid var(--lce-ativo);border-radius:var(--lce-raio-superficie);line-height:1.5;}
      .st-key-lce_m01_root .lce-caption {font-size:0.88rem;color:var(--lce-texto);}
      .st-key-lce_m01_root div[data-testid="stMetric"] {border:1px solid var(--lce-divisoria);
         border-radius:var(--lce-raio-superficie); padding:var(--lce-espaco-3);
         background:var(--lce-superficie);}
      .st-key-lce_m01_root div[data-testid="stMetricValue"] {font-size:1.55rem;}
      .st-key-lce_m01_root .textpoint text {fill:var(--lce-texto,var(--text-color));}
      /* Os cartões devem caber na área disponível. */
      .st-key-lce_indicadores [data-testid="stColumn"] {
         min-width:min(100%, 9.5rem);}
      .st-key-lce_bem_estar [data-testid="stColumn"] {
         min-width:min(100%, 12rem);}
      :is(.st-key-lce_indicadores, .st-key-lce_bem_estar)
         [data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"],
      :is(.st-key-lce_indicadores, .st-key-lce_bem_estar)
         [data-testid="stMetricLabel"] p {white-space:normal;}
      .st-key-lce_m01_root div[data-testid="stTabs"] {margin-top:0.4rem;}
    </style>
    """, unsafe_allow_html=True)


    def numero(valor, casas=2):
        """Formata um valor para leitura em portugues (sem alterar os calculos)."""
        if valor is None:
            return "—"
        valor = 0.0 if valor == 0 else valor
        return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


    def moeda(valor):
        return "—" if valor is None else f"R$ {numero(valor)}"


    def percentual(fracao):
        return "—" if fracao is None else f"{numero(100 * fracao, 1)}%"


    padroes_elasticidades = {
        "lce_preco_inicial": 60.0, "lce_quantidade_inicial": 40.0,
        "lce_elasticidade_demanda": 1.5, "lce_elasticidade_oferta": 1.5,
    }
    padroes_equacoes = {
        "lce_demanda_a": 100.0, "lce_demanda_b": 1.0,
        "lce_oferta_c": 20.0, "lce_oferta_d": 1.0,
    }
    imposto_inicial = 20.0


    def restaurar_parametros(chaves):
        for chave, valor in chaves.items():
            st.session_state[chave] = valor
        st.session_state["lce_m01_rev_vista"] = st.session_state.get("lce_m01_rev_vista", 0) + 1


    def fixar_referencia(parametros):
        st.session_state["lce_m01_referencia"] = parametros.copy()


    def entradas_livres():
        modo = st.radio(
            "Forma de entrada",
            ["Exploratório · elasticidades", "Avançado · equações"],
            help="Os dois modos utilizam exatamente o mesmo modelo econômico.",
            key="lce_forma_entrada", persist_state=_PERSISTENCIA_MODULOS,
        )
        if modo.startswith("Exploratório"):
            st.caption("Elasticidades avaliadas no equilíbrio inicial.")
            p0 = st.number_input("Preço inicial (R$/un.)", min_value=0.01, value=padroes_elasticidades["lce_preco_inicial"], step=5.0, key="lce_preco_inicial", persist_state=_PERSISTENCIA_MODULOS)
            q0 = st.number_input("Quantidade inicial (un./período)", min_value=0.01, value=padroes_elasticidades["lce_quantidade_inicial"], step=5.0, key="lce_quantidade_inicial", persist_state=_PERSISTENCIA_MODULOS)
            ed = st.number_input("Elasticidade da demanda · módulo", min_value=0.01,
                                 value=padroes_elasticidades["lce_elasticidade_demanda"], step=0.1, format="%.2f", key="lce_elasticidade_demanda", persist_state=_PERSISTENCIA_MODULOS)
            es = st.number_input("Elasticidade da oferta", min_value=1.0,
                                 value=padroes_elasticidades["lce_elasticidade_oferta"], step=0.1, format="%.2f", key="lce_elasticidade_oferta", persist_state=_PERSISTENCIA_MODULOS)
            t = st.number_input("Imposto (R$/un.)", min_value=0.0, value=imposto_inicial, step=1.0, key="lce_imposto_livre", persist_state=_PERSISTENCIA_MODULOS)
            parametros = parametros_por_elasticidades(p0, q0, ed, es, t)
        else:
            st.caption("Curvas inversas Pᴰ=a−bQ e Pˢ=c+dQ. Use a > c ≥ 0. O intercepto da demanda "
                       "deve superar o da oferta para que as curvas se cruzem com quantidade inicial positiva.")
            a = st.number_input("a · intercepto da demanda", min_value=0.0, value=padroes_equacoes["lce_demanda_a"], step=5.0, key="lce_demanda_a", persist_state=_PERSISTENCIA_MODULOS)
            b = st.number_input("b · inclinação da demanda", min_value=0.01, value=padroes_equacoes["lce_demanda_b"], step=0.1, key="lce_demanda_b", persist_state=_PERSISTENCIA_MODULOS)
            c = st.number_input("c · intercepto da oferta", min_value=0.0, value=padroes_equacoes["lce_oferta_c"], step=5.0, key="lce_oferta_c", persist_state=_PERSISTENCIA_MODULOS)
            d = st.number_input("d · inclinação da oferta", min_value=0.01, value=padroes_equacoes["lce_oferta_d"], step=0.1, key="lce_oferta_d", persist_state=_PERSISTENCIA_MODULOS)
            t = st.number_input("Imposto (R$/un.)", min_value=0.0, value=imposto_inicial, step=1.0, key="lce_imposto_livre", persist_state=_PERSISTENCIA_MODULOS)
            parametros = dict(a=a, b=b, c=c, d=d, t=t)
        return parametros


    st.markdown('<div class="lce-eyebrow">LCE / LABORATÓRIO DE CENÁRIOS ECONÔMICOS</div>',
                unsafe_allow_html=True)
    st.title("Quem realmente paga um imposto?")
    st.markdown(
        '<div class="lce-subtitle">Incidência de um imposto por unidade em um modelo teórico de mercado competitivo. '
        '<strong>A simulação não constitui uma previsão econômica.</strong></div>',
        unsafe_allow_html=True,
    )

    acoes_aplicacao = st.container(key="lce_m01_acoes_aplicacao")

    experiencia = st.radio(
        "Ambiente de investigação",
        ["Exploração livre", "Experimento A", "Experimento B"],
        format_func=lambda s: {
            "Exploração livre": "Exploração livre",
            "Experimento A": "A · Quem suporta o imposto?",
            "Experimento B": "B · Quanto o imposto distorce?",
        }[s],
        horizontal=True, key="lce_ambiente", persist_state=_PERSISTENCIA_MODULOS,
    )

    st.write({
        "Exploração livre": "Como o imposto por unidade afeta preços, quantidade e excedentes?",
        "Experimento A": "Como as elasticidades iniciais afetam a repartição da carga tributária?",
        "Experimento B": "Como a sensibilidade ao preço afeta a perda de eficiência causada pelo imposto?",
    }[experiencia])

    if experiencia == "Exploração livre":
        modo_avancado = st.session_state.get("lce_forma_entrada", "").startswith("Avançado")
        padroes = dict(padroes_equacoes if modo_avancado else padroes_elasticidades,
                       lce_imposto_livre=imposto_inicial)
    else:
        padroes = {"lce_imposto_comum_a" if experiencia == "Experimento A"
                   else "lce_imposto_comum_b": imposto_inicial}

    with acoes_laterais("lce_m01_lateral"):
        st.button("Restaurar parâmetros econômicos", key="lce_m01_restaurar",
                  on_click=restaurar_parametros, args=(padroes,), width="stretch")
        st.caption("Recupera os valores iniciais das variáveis em uso neste ambiente.")
        referencia_livre = st.session_state.get("lce_m01_referencia")
        if experiencia == "Exploração livre":
            if referencia_livre is None:
                fixar = st.empty()
                st.caption("Guarda o mercado e o imposto atuais para consulta durante a exploração.")
            else:
                st.markdown("**Referência fixada**")
                if modo_avancado:
                    resumo = referencia_livre
                else:
                    ref = simular_mercado(**referencia_livre)
                    resumo = {"P₀": ref["p0"], "Q₀": ref["q0"], "|εD|": abs(ref["elasticidade_demanda_0"]),
                              "εS": ref["elasticidade_oferta_0"], "t": ref["t"]}
                st.caption(" · ".join(f"{k} = {numero(v)}" for k, v in resumo.items()))
                st.button("Remover referência", key="lce_m01_remover_referencia", width="stretch",
                          on_click=st.session_state.pop, args=("lce_m01_referencia",))

    try:
        with st.container(horizontal=True, gap="small", key="lce_m01_ferramentas"):
            with st.popover("Alterar variáveis", key="lce_m01_variaveis"):
                with st.container(width=380, height=390):
                    if experiencia == "Exploração livre":
                        parametros = entradas_livres()
                        cenarios = None
                    else:
                        if experiencia == "Experimento A":
                            st.info(
                                "Mesmo equilíbrio inicial e mesmo imposto; comparamos "
                                "como a carga tributária se distribui entre consumidores e produtores."
                            )
                            limite_imposto = 80.0
                            funcao_cenarios = cenarios_experimento_a
                        else:
                            st.info(
                                "Mesmo equilíbrio inicial e mesmo imposto; comparamos "
                                "como a sensibilidade ao preço altera as trocas."
                            )
                            limite_imposto = 40.0
                            funcao_cenarios = cenarios_experimento_b
                        imposto = st.slider(
                            "Imposto comum a todos os cenários (R$/un.)",
                            min_value=0.0, max_value=limite_imposto,
                            value=imposto_inicial, step=1.0, format="%.0f",
                            help="O mesmo imposto é aplicado a todos, para permitir comparação.",
                            key="lce_imposto_comum_a" if experiencia == "Experimento A" else "lce_imposto_comum_b",
                            persist_state=_PERSISTENCIA_MODULOS,
                        )
                        cenarios = resultados_cenarios(funcao_cenarios(imposto))
            destaque = None
            if cenarios is not None:
                with st.popover("Visualização", key="lce_m01_visualizacao"):
                    destaque = st.selectbox(
                        "Cenário em destaque", [nome for nome, _ in cenarios],
                        key="lce_cenario_destaque_a" if experiencia == "Experimento A" else "lce_cenario_destaque_b",
                        persist_state=_PERSISTENCIA_MODULOS,
                    )
                parametros = next(dict(a=r["a"], b=r["b"], c=r["c"], d=r["d"], t=r["t"])
                                  for nome, r in cenarios if nome == destaque)
        resultado = simular_mercado(**parametros)
    except (ValueError, OverflowError, ZeroDivisionError) as erro:
        if "a > c >= 0" in str(erro):
            st.error("Ajuste os interceptos para a > c ≥ 0. O modelo exige quantidade inicial positiva.")
        else:
            st.error(f"Não foi possível calcular essa configuração: {erro}")
        st.stop()

    if experiencia == "Exploração livre" and referencia_livre is None:
        fixar.button("Fixar cenário de referência", key="lce_m01_fixar", width="stretch",
                     on_click=fixar_referencia, args=(parametros,))

    # Uma construção por figura: tela e exportação recebem os mesmos dados.
    figuras = {"E1":grafico_mercado(resultado, cenarios),
               "E2":grafico_composicao_excedente(resultado)}
    if experiencia == "Experimento A":
        figuras["E3"] = grafico_reparticao(cenarios)
    elif experiencia == "Experimento B":
        figuras["E4"] = grafico_distorcao(cenarios)
    revisao_vista = repr((experiencia, destaque, tuple(parametros.items()),
                           st.session_state.get("lce_forma_entrada") if cenarios is None else None,
                           st.session_state.get("lce_m01_rev_vista", 0)))
    for chave, figura in figuras.items():
        figura.update_layout(meta={"lceVista": "m01_" + chave}, uirevision=revisao_vista)
    catalogo = catalogo_exportacao(resultado, experiencia, destaque, cenarios, figuras)
    with acoes_aplicacao:
        renderizar_acoes(resultado, experiencia, catalogo)

    aba_simulacao, aba_comparacao = st.tabs(["Simulação", "Comparar cenários"],
        key="lce_abas_investigacao" if _PERSISTENCIA_MODULOS else None,
        on_change="rerun" if _PERSISTENCIA_MODULOS else "ignore")

    with aba_simulacao:
        coluna_grafico, coluna_indicadores = st.columns([1.65, 1], gap="large")
        with coluna_grafico:
            st.header("Equilíbrio de mercado")
            with st.container(key="lce_m01_export_e1"):
                st.plotly_chart(figuras["E1"], use_container_width=True,
                                config={**LOCALE_PLOTLY, "displaylogo": False, "responsive": True})
            if resultado["t"] == 0:
                st.caption("Sem imposto: o gráfico mostra somente o equilíbrio inicial, sem áreas tributárias.")
            elif resultado["ha_transacoes"]:
                st.caption("A área violeta representa a arrecadação; a área hachurada, o peso morto. Q₀ e Qₜ indicam as quantidades antes e depois do imposto.")
            else:
                st.caption("Sem transações: não há arrecadação nem preços efetivamente negociados. A área hachurada representa toda a perda de excedente.")
        with coluna_indicadores:
            st.header("Preços e quantidades")
            st.caption("Quantidades em unidades por período. Preços e imposto em R$/unidade.")
            with st.container(key="lce_indicadores"):
                c1, c2 = st.columns(2)
                c1.metric("Quantidade antes", numero(resultado["q0"]))
                c2.metric("Quantidade depois", numero(resultado["qt"]),
                          delta=f"{numero(-resultado['reducao_quantidade'])} un.", delta_color="off")
                c3, c4 = st.columns(2)
                c3.metric("Preço inicial", moeda(resultado["p0"]))
                c4.metric("Preço consumidor", moeda(resultado["pc"]))
                c5, c6 = st.columns(2)
                c5.metric("Preço produtor", moeda(resultado["pp"]))
                c6.metric("Imposto/unidade", moeda(resultado["t"]))
            if resultado["t"] == 0:
                st.caption("Sem tributação efetiva: não existe carga de imposto a distribuir.")
            elif not resultado["ha_transacoes"]:
                st.warning("Sem transações. Os preços pós-imposto não são preços efetivamente negociados.")
            else:
                st.caption(
                    "Parcela por unidade do imposto: consumidor "
                    f"**{percentual(resultado['fracao_consumidor_efetiva'])}** · produtor "
                    f"**{percentual(resultado['fracao_produtor_efetiva'])}**."
                )

        st.header("Arrecadação e bem-estar")
        st.caption("Valores em R$/período. Peso morto é a perda de eficiência do imposto.")
        with st.container(key="lce_bem_estar"):
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Arrecadação", moeda(resultado["arrecadacao"]))
            m2.metric("Peso morto", moeda(resultado["peso_morto"]))
            m3.metric("Excedente do consumidor", moeda(resultado["ec"]))
            m4.metric("Excedente do produtor", moeda(resultado["ep"]))

        with st.container(key="lce_m01_export_e2"):
            st.plotly_chart(figuras["E2"], use_container_width=True,
                            config={**LOCALE_PLOTLY, "displaylogo": False})
        st.caption("O excedente total com imposto soma excedentes privados e arrecadação pública, uma única vez.")
        renderizar_analise(
            analisar_exploracao(resultado, nome=destaque or "Mercado vigente"),
            chave="lce_analise_individual",
        )

    with aba_comparacao:
        if cenarios is None and referencia_livre is not None:
            referencia = simular_mercado(**referencia_livre)
            st.header("Cenário atual e referência fixada")
            st.table([
                {"Indicador": rotulo, "Atual": formato(resultado[chave]),
                 "Referência": formato(referencia[chave])}
                for rotulo, chave, formato in (
                    ("Imposto por unidade", "t", moeda),
                    ("Quantidade após imposto", "qt", numero),
                    ("Arrecadação", "arrecadacao", moeda),
                    ("Peso morto", "peso_morto", moeda),
                )
            ])
        elif cenarios is None:
            st.info(
                "Abra **Ações → Fixar cenário de referência** para guardar o mercado e o imposto atuais. "
                "Depois, altere as variáveis e volte a esta aba para comparar."
            )
        else:
            if experiencia == "Experimento A":
                st.header("Experimento A · Quem suporta o imposto?")
                st.markdown(
                    "Três mercados partem do **mesmo equilíbrio inicial** e recebem "
                    "o **mesmo imposto**. A comparação mantém a soma das inclinações "
                    "das curvas inversas constante."
                )
                # Legenda ocupa a mesma posição em todos os regimes tributários.
                if resultado["t"] == 0:
                    aviso_tributo = (
                        "Imposto zero: as barras representam repasses potenciais; "
                        "não há carga tributária efetivamente paga."
                    )
                elif not resultado["ha_transacoes"]:
                    aviso_tributo = (
                        "Sem transações: as barras representam repasses potenciais, "
                        "não pagamentos realizados."
                    )
                else:
                    aviso_tributo = (
                        "Com imposto positivo e transações, as barras mostram "
                        "as parcelas do imposto suportadas por cada lado do mercado."
                    )
                st.caption(aviso_tributo)
                with st.container(key="lce_m01_export_e3"):
                    st.plotly_chart(figuras["E3"], use_container_width=True,
                                    config={**LOCALE_PLOTLY, "displaylogo": False})
            else:
                st.header("Experimento B · Quanto o imposto distorce o mercado?")
                st.markdown(
                    "Três mercados partem do **mesmo equilíbrio inicial** e recebem "
                    "o **mesmo imposto**. As inclinações são iguais entre oferta e demanda "
                    "dentro de cada mercado, mas sua magnitude varia entre os cenários."
                )
                if any(not r["ha_transacoes"] for _, r in cenarios):
                    st.warning("Pelo menos um cenário chegou ao imposto proibitivo: nele não existem preços de transação nem repartição efetiva do tributo.")
                with st.container(key="lce_m01_export_e4"):
                    st.plotly_chart(figuras["E4"], use_container_width=True,
                                    config={**LOCALE_PLOTLY, "displaylogo": False})
            tabela = []
            for nome, r in cenarios:
                tabela.append({
                    "Cenário": nome,
                    "Q₀": numero(r["q0"]),
                    "Q após imposto": numero(r["qt"]),
                    "|ε demanda| (inicial)": numero(abs(r["elasticidade_demanda_0"]), 2),
                    "ε oferta (inicial)": numero(r["elasticidade_oferta_0"], 2),
                    "P consumidor": moeda(r["pc"]),
                    "P produtor": moeda(r["pp"]),
                    "Consumidor (repasse)*": percentual(r["fracao_consumidor_efetiva"]),
                    "Arrecadação": moeda(r["arrecadacao"]),
                    "Peso morto": moeda(r["peso_morto"]),
                })
            st.html('<p class="lce-tabela-rolagem">Deslize a tabela para ver os demais indicadores.</p>')
            st.dataframe(tabela, width="stretch", hide_index=True,
                         column_config={"Cenário": st.column_config.TextColumn(pinned=True, width=152)})
            st.caption("As elasticidades são pontuais, avaliadas no equilíbrio inicial. * A parcela efetiva por unidade se aplica com imposto positivo e transações. O traço indica valor não aplicável.")
            st.caption("Alterações nas curvas são experimentos teóricos controlados; não equivalem a estimativas empíricas de efeitos causais.")
            analise_comparativa = (
                analisar_experimento_a(cenarios) if experiencia == "Experimento A"
                else analisar_experimento_b(cenarios)
            )
            renderizar_analise(
                analise_comparativa,
                chave="lce_analise_comparativa_a" if experiencia == "Experimento A" else "lce_analise_comparativa_b",
            )

    st.divider()
    st.caption("LCE · Laboratório de Cenários Econômicos — projeto acadêmico independente · Módulo 01, interface v1.2")
