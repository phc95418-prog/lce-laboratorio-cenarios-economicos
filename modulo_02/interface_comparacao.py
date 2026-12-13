"""Comparação controlada do Experimento A. Não implementa estruturas de mercado."""

from pathlib import Path
import streamlit as st
from plotly.offline import get_plotlyjs
from tema_graficos import javascript_tema_graficos

from .estado_comparacao import (
    PERSPECTIVAS, encerrar_comparacao,
    restaurar_parametros, resultados_comparacao, substituir_referencia,
)
from .explicacoes_comparacao import resumo_comparacao
from .estado_individual import FOCOS
from .explicacoes_individual import numero
from .graficos_comparacao import graficos_comparacao
from .estrutura_visual import lateral, ferramenta, barra_ferramentas

PASTA = Path(__file__).parent
# Usa o bundle da dependência Plotly instalada: sem CDN, downloads ou biblioteca
# adicional. Registrado uma vez; apenas dados das figuras mudam a cada rerun.
GRAFICOS = st.components.v2.component(
    "lce_m02_par_comparativo", isolate_styles=False,
    js=get_plotlyjs()+"\n"+javascript_tema_graficos()+"\n"+PASTA.joinpath("graficos_comparacao.js").read_text(encoding="utf-8"),
    css=PASTA.joinpath("graficos_comparacao.css").read_text(encoding="utf-8"),
)


def renderizar_comparacao(estado, renderizar_variaveis):
    c = estado.comparacao
    ciclo = estado.ciclo_comparacao
    geracao = st.session_state.get("m02_a_geracao",0)
    def chave(nome):
        return f"m02_a_comparacao_{nome}_g{geracao}_c{ciclo}"

    def agir(funcao,*args):
        atual = st.session_state.m02_a_individual
        if (geracao == st.session_state.get("m02_a_geracao",0)
                and atual.comparacao is not None and atual.ciclo_comparacao == ciclo):
            funcao(atual,*args)

    def pedir_substituicao(e):
        e.comparacao.substituindo = True
    def confirmar():
        if c.substituindo:
            with st.container(key=chave("confirmacao_substituicao"), border=True):
                st.markdown("**Substituir referência?**")
                st.write("Usa os cinco parâmetros atuais na referência. As quantidades são preservadas "
                         "quando permitem comparação no domínio comum.")
                with st.container(horizontal=True, gap="small"):
                    st.button("Cancelar substituição", on_click=agir, args=(substituir_referencia, False))
                    st.button("Confirmar substituição", on_click=agir, args=(substituir_referencia, True),
                              type="primary")
    def resumo():
        for titulo,p in (("Referência congelada",c.referencia),("Atual",estado.escolha.parametros)):
            st.markdown("**"+titulo+"**")
            st.caption(" · ".join(f"{k.upper() if k=='cf' else k}={numero(getattr(p,k))}" for k in ("a","b","c","s","cf")))
        r,a,_ = resultados_comparacao(estado)
        st.caption(f"{c.perspectiva} · {c.foco}")
        st.write(f"Q Referência: {numero(r.curvas.q)} · Q Atual: {numero(a.curvas.q)}")
        st.caption(f"Q fixa armazenada: {numero(c.q_fixa)}. Q individual preservada: {numero(estado.escolha.q)}.")
    lateral(estado,[
        ("Substituir referência",lambda: agir(pedir_substituicao),"Solicita confirmação antes de substituir os parâmetros congelados."),
        ("Restaurar parâmetros do Atual",lambda: agir(restaurar_parametros),"Restaura somente os parâmetros do cenário Atual."),
        ("Encerrar comparação",lambda: agir(encerrar_comparacao),"Retorna à investigação individual, preservando sua quantidade."),
    ],complemento=confirmar,resumo=resumo)

    def perspectiva():
        agir(lambda e: setattr(e.comparacao,"perspectiva",st.session_state[chave("perspectiva")]))
    def foco():
        agir(lambda e: setattr(e.comparacao,"foco",st.session_state[chave("foco")]))
    def restaurar(e):
        e.comparacao.revisao += 1
    with barra_ferramentas():
        with ferramenta("Perspectivas",":material/view_carousel:",chave("ferramenta_perspectivas")):
            st.radio("Perspectiva comparativa",PERSPECTIVAS,key=chave("perspectiva"),
                     index=PERSPECTIVAS.index(c.perspectiva),on_change=perspectiva)
            st.caption("Quantidade fixa e Decisões ótimas preservam Q individual e Q fixa armazenada.")
        renderizar_variaveis(estado,chave("janela_variaveis"))
        with ferramenta("Visualização",":material/visibility:",chave("ferramenta_visualizacao")):
            st.radio("Foco dos dois gráficos",FOCOS,key=chave("foco"),
                     index=FOCOS.index(c.foco),on_change=foco)
            st.button("Restaurar visualização",on_click=agir,args=(restaurar,))
            modo_zoom = st.radio("Zoom comparativo",("Sincronizado","Independente"),key=chave("modo_zoom"),
                persist_state="session" if st.session_state.get("_lce_integrado", False) else None)
            st.caption("Independente permite enquadramentos diferentes. Voltar a Sincronizado restaura a escala comum original.")
            roda = st.checkbox("Zoom pela roda do mouse",key=chave("roda"),
                persist_state="session" if st.session_state.get("_lce_integrado", False) else None)
            st.caption("Arraste para ampliar. O modo de deslocamento move o enquadramento. Sincronizado mantém o mesmo enquadramento; Independente permite vistas distintas. A roda é opcional para preservar a rolagem da página.")
    st.caption("Zoom "+modo_zoom.lower()+" · "+("mesmas escalas" if modo_zoom=="Sincronizado" else "atenção: os enquadramentos podem diferir; comparação visual direta de escalas limitada")+" · curvas nos domínios próprios.")
    figuras, contexto = graficos_comparacao(estado)
    GRAFICOS(key=chave("graficos"),data={"figuras":[f.to_json() for f in figuras],
                                     "contexto":contexto,"roda":roda,"sincronizado":modo_zoom=="Sincronizado"})

    for mensagem in (estado.aviso_dominio,c.aviso):
        if mensagem:
            st.warning("Atenção: "+mensagem,icon="⚠️")
    if estado.aviso_dominio or c.aviso:
        def dispensar(e):
            e.aviso_dominio = ""
            e.comparacao.aviso = ""
        st.button("Dispensar avisos de ajuste",on_click=agir,args=(dispensar,))
    r,a,deltas = resultados_comparacao(estado)
    dados = [("Quantidade (unidades)",r.curvas.q,a.curvas.q,deltas["Quantidade"]),
             ("Receita total (u.m.)",r.curvas.receita_total,a.curvas.receita_total,deltas["Receita total"]),
             ("Custo total (u.m.)",r.custo_total,a.custo_total,deltas["Custo total"]),
             ("Lucro (u.m.)",r.lucro,a.lucro,deltas["Lucro"])]
    def sinal(v):
        return ("+" if v>0 else "−" if v<0 else "")+numero(abs(v))
    st.caption("Δ = Atual − Referência. Sinais indicam direção matemática, sem julgamento de ganho ou perda.")
    st.html('<p class="lce-tabela-rolagem">Deslize a tabela para ver todas as colunas.</p>')
    st.table({"Grandeza":[v[0] for v in dados],"Referência":[numero(v[1]) for v in dados],
              "Atual":[numero(v[2]) for v in dados],"Δ Atual − Referência":[sinal(v[3]) for v in dados]})
    st.caption(f"Q individual preservada: {numero(estado.escolha.q)} unidades. Q fixa armazenada: {numero(c.q_fixa)} unidades.")
    if not estado.em_interacao:
        st.header("Síntese econômica", anchor=False)
        st.write(resumo_comparacao(estado))
    else: st.caption("Atualizando gráficos e indicadores; análise consolidada ao concluir a interação.")
    from .interface_analise import renderizar_analise
    renderizar_analise(estado,chave)
