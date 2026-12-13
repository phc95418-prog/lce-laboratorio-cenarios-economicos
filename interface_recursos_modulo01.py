"""Ações transversais do M01, independentes do M02 e dos cálculos econômicos."""
import streamlit as st

from instrumentos_lce import aparencia, comando, comandos_auxiliares
from interface_analise_modulo01 import _equacao, _texto
from recursos_modulo01 import perguntas_frequentes, SOBRE_MODELO
from interface_exportacao_modulo01 import renderizar_exportacao


def renderizar_acoes(resultado, ambiente, catalogo):
    with comandos_auxiliares("m01"):
        with comando("Configurações", "lce_m01_configuracoes"):
            with st.container(width=640, height=560, border=False):
                st.subheader("Aparência", anchor=False)
                aparencia("lce_m01_aparencia_controle")
                with st.expander("Sobre o modelo", key="lce_m01_sobre_modelo"):
                    st.caption("Modelo: equilíbrio parcial competitivo; curvas lineares; ausência de externalidades; imposto por unidade.")
                    st.caption("Projeto independente de Economia · interface v1.2 · arquitetura matemática v1.1")
                    for titulo,textos,formulas in SOBRE_MODELO:
                        with st.expander(titulo):
                            for texto in textos:
                                st.markdown(_texto(texto))
                            for formula in formulas:
                                st.latex(_equacao(formula))
                    with st.expander("Parâmetros do mercado selecionado (consulta somente leitura)"):
                        st.caption("Valores internos do cenário vigente; esta consulta não modifica controles ou cálculos. As substituições estão na Análise econômica e matemática.")
                        st.json({k:resultado[k] for k in ("a","b","c","d","t")})
                        st.json({"Elasticidade da demanda inicial (módulo)":abs(resultado["elasticidade_demanda_0"]),
                                 "Elasticidade da oferta inicial":resultado["elasticidade_oferta_0"]})
        with comando("Ajuda", "lce_m01_ajuda"):
            with st.container(width=480, height=480, border=False):
                st.subheader("Ajuda · " + ambiente, anchor=False)
                st.caption("O botão de imagem do Plotly baixa um PNG do gráfico em uso. Em Exportar, "
                           "você pode escolher o gráfico e o formato. Consulte as hipóteses em Configurações.")
                for pergunta,resposta in perguntas_frequentes(ambiente):
                    with st.expander(pergunta):
                        st.markdown(_texto(resposta))
        with comando("Exportar", "lce_m01_exportar"):
            with st.container(width=640, height=560, border=False):
                renderizar_exportacao(catalogo)
