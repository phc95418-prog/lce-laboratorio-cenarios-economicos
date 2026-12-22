"""Instrumentos opcionais de leitura; nenhuma transição econômica."""
import streamlit as st
from glossario.interface import Consulta
from .analise_experimento_a import DIMENSOES, analise_individual, analise_comparativa
from .explicacoes_individual import TEXTO_PRECISAO, FORMULA_IGUALDADE, FORMULA_PROXIMIDADE
from .formatacao_matematica import TERMOS_A, paragrafo, latex_operadores


def renderizar_analise(estado, chave):
    gei = chave("analise")
    with st.container(key=f"gei_raiz_{gei}"):
        _renderizar(estado, chave, gei)


def _renderizar(estado, chave, gei):
    with st.expander("Análise econômica e matemática",key=chave("analise")):
        if estado.em_interacao:
            st.info("Gráficos e indicadores acompanham a interação. A análise será consolidada ao concluir; o texto anterior fica suspenso.",icon="ℹ️")
            return
        dados = analise_comparativa(estado) if estado.comparacao is not None else analise_individual(estado)
        consulta = Consulta()
        st.caption("Os indicadores exibem valores formatados. A análise e as classificações usam os valores internos completos.")
        for aba, campo in zip(st.tabs(DIMENSOES),("leitura","formulas","propriedades")):
            with aba:
                for titulo,conteudo in dados:
                    vistos = set()
                    if len(dados)>1:
                        st.markdown("**"+titulo+"**")
                    for item in conteudo[campo]:
                        if campo=="formulas":
                            st.markdown("**"+item[0]+"**")
                            st.latex(latex_operadores(item[1]))
                        else:
                            paragrafo(item, consulta=consulta, termos=TERMOS_A, vistos=vistos)
                if campo=="propriedades":
                    with st.expander("Precisão numérica e proximidade"):
                        paragrafo(TEXTO_PRECISAO, consulta=consulta, termos=TERMOS_A, vistos=set())
                        st.latex(FORMULA_IGUALDADE)
                        st.latex(FORMULA_PROXIMIDADE)
    consulta.montar(gei)
