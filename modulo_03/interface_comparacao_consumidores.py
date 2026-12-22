"""Interface isolada do Experimento A — Comparação entre consumidores."""

from __future__ import annotations

from decimal import Decimal

import streamlit as st

from instrumentos_lce import acoes_laterais

from .comparacao_consumidores import (INITIAL, automatic_view, calculate,
                                      interpretation, plot_data, shares,
                                      share_differences)
from .interface_livre import _component, _number, _registrar_vista
from .livre import focus_view, objects_outside, slider_spec
from .nucleo import DomainError, make_budget


PREFIX = "m03_ac_"
LABELS = {"R": "Renda comum (R$)", "PX": "Preço comum de X (R$ por unidade)",
          "PY": "Preço comum de Y (R$ por unidade)",
          "AA": "Preferência do consumidor A (α_A)",
          "AB": "Preferência do consumidor B (α_B)"}


def _key(name: str) -> str:
    return PREFIX + name


def _initial_state() -> None:
    for name, value in INITIAL.items():
        st.session_state.setdefault(_key("value_" + name), value)
        st.session_state.setdefault(_key("field_" + name), value)
    for name in ("curve_A", "curve_B"):
        st.session_state.setdefault(_key(name), False)
    st.session_state.setdefault(_key("drag"), "Mover (Pan)")
    st.session_state.setdefault(_key("view"), None)
    st.session_state.setdefault(_key("query"), None)
    st.session_state.setdefault(_key("notice"), None)


def _reset() -> None:
    for name, value in INITIAL.items():
        st.session_state[_key("value_" + name)] = value
        st.session_state[_key("field_" + name)] = value
    for name in ("curve_A", "curve_B"):
        st.session_state[_key(name)] = False
    st.session_state[_key("drag")] = "Mover (Pan)"
    st.session_state[_key("view")] = None
    st.session_state[_key("query")] = None
    st.session_state[_key("notice")] = None


def _values() -> dict[str, str]:
    return {name: st.session_state[_key("value_" + name)] for name in INITIAL}


def _validate(values: dict[str, str]) -> None:
    budget = make_budget(values["R"], values["PX"], values["PY"])
    # Usa a validação de domínio e precisão do núcleo para os dois perfis.
    from .nucleo import compare_consumers
    compare_consumers(budget, values["AA"], values["AB"])


def _commit_field(name: str) -> None:
    proposed = _values()
    proposed[name] = st.session_state[_key("field_" + name)]
    try:
        _validate(proposed)
    except (DomainError, ValueError, ArithmeticError) as exc:
        st.session_state[_key("field_" + name)] = st.session_state[_key("value_" + name)]
        st.session_state[_key("notice")] = f"{LABELS[name]}: {exc}. Último valor válido preservado."
        return
    exact = str(Decimal(proposed[name]))
    st.session_state[_key("value_" + name)] = exact
    st.session_state[_key("field_" + name)] = exact
    st.session_state[_key("notice")] = None


def _commit_slider(name: str, slider_key: str) -> None:
    proposed = _values()
    proposed[name] = str(st.session_state[slider_key])
    try:
        _validate(proposed)
    except (DomainError, ValueError, ArithmeticError) as exc:
        st.session_state[_key("notice")] = f"{LABELS[name]}: {exc}. Último valor válido preservado."
        return
    st.session_state[_key("value_" + name)] = proposed[name]
    st.session_state[_key("field_" + name)] = proposed[name]
    st.session_state[_key("notice")] = None


def _control(name: str) -> None:
    st.text_input(LABELS[name], key=_key("field_" + name),
                  on_change=_commit_field, args=(name,))
    exact = Decimal(st.session_state[_key("value_" + name)])
    spec = slider_spec("A" if name in ("AA", "AB") else name, exact)
    slider_key = _key(f"slider_{name}_{spec.minimum}_{spec.maximum}")
    if slider_key not in st.session_state or st.session_state[slider_key] != spec.position:
        st.session_state[slider_key] = spec.position
    st.slider(f"Ajuste visual de {LABELS[name]}", min_value=spec.minimum,
              max_value=spec.maximum, step=spec.step, format="%.9g",
              key=slider_key, on_change=_commit_slider, args=(name, slider_key))
    if spec.expanded or spec.approximate:
        st.caption(f"Valor econômico confirmado: {exact}. O slider é uma aproximação visual.")


def _controls() -> None:
    st.header("Condições econômicas comuns")
    for name in ("R", "PX", "PY"):
        _control(name)
    st.header("Preferências individuais")
    _control("AA")
    _control("AB")


def _acoes() -> None:
    with acoes_laterais(_key("lateral")):
        with st.popover("Restaurar comparação"):
            st.write("Restaurar somente este modo aos valores e à visualização iniciais?")
            st.caption("Pressione Esc para cancelar.")
            if st.button("Confirmar restauração da comparação", type="primary"):
                st.session_state[_key("reset_pending")] = True
                st.rerun()


def _table(comparison) -> None:
    a, b = comparison.consumer_a.basket, comparison.consumer_b.basket
    sa, sb = comparison.spending_a, comparison.spending_b
    pa, pb = shares(comparison)
    dx_share, dy_share = share_differences(comparison)
    def row(label, va, vb, difference=None, unit=""):
        if unit == "R$":
            sinal = "+" if difference > 0 else "−" if difference < 0 else ""
            delta = f"{sinal}R$ {_number(abs(difference))}"
            return {"Indicador": label, "Consumidor A": f"R$ {_number(va)}",
                    "Consumidor B": f"R$ {_number(vb)}", "Diferença B−A": delta}
        return {"Indicador": label,
                "Consumidor A": f"{_number(va)}{unit}",
                "Consumidor B": f"{_number(vb)}{unit}",
                "Diferença B−A": f"{_number(difference)}{' p.p.' if unit == '%' else unit}" if difference is not None else "—"}
    st.html('<p class="lce-tabela-rolagem">Deslize a tabela para ver todas as colunas.</p>')
    st.table([
        row("Quantidade ótima de X (unidades)", a.x, b.x, comparison.difference_x),
        row("Quantidade ótima de Y (unidades)", a.y, b.y, comparison.difference_y),
        row("Despesa em X (R$)", sa[0], sb[0], sb[0] - sa[0], "R$"),
        row("Despesa em Y (R$)", sa[1], sb[1], sb[1] - sa[1], "R$"),
        row("Parcela da renda gasta em X", pa[0], pb[0], dx_share, "%"),
        row("Parcela da renda gasta em Y", pa[1], pb[1], dy_share, "%"),
        row("Despesa total (R$)", comparison.consumer_a.budget.income,
            comparison.consumer_b.budget.income),
    ])


def _query(comparison, target: str | None) -> None:
    if not target:
        st.caption("Clique nos marcadores A ou B para consultar suas cestas calculadas.")
        return
    profiles = ("A", "B") if target == "A=B" else (target,)
    for profile in profiles:
        solution = comparison.consumer_a if profile == "A" else comparison.consumer_b
        basket = solution.basket
        st.info(f"Consulta · Consumidor {profile}: X ≈ {_number(basket.x)}, "
                f"Y ≈ {_number(basket.y)}. A escolha permanece calculada pelo núcleo.")


def _analysis(comparison) -> None:
    from glossario.conteudo import Prosa, Termo, anotar
    from glossario.interface import Consulta
    from .prosa import ALFA, X, Y, orcamento

    gei = "m03_a_comparacao_analise"
    consulta = Consulta()
    consumidores = {letra: Termo("m03.consumidores", letra, letra) for letra in ("A", "B")}
    st.header("Síntese econômica")
    st.write(interpretation(comparison))
    with st.container(key=f"gei_raiz_{gei}"), st.expander("Análise econômica e matemática", expanded=False):
        tabs = st.tabs(("Leitura econômica", "Estrutura matemática",
                        "Desenvolvimento matemático", "Propriedades e limites"))
        b = comparison.consumer_a.budget
        a, z = comparison.consumer_a.alpha, comparison.consumer_b.alpha
        with tabs[0]:
            vistos = set()
            consulta.paragrafo(orcamento(), vistos=vistos)
            consulta.paragrafo(Prosa("Com o mesmo orçamento, ", consumidores["A"], " e ", consumidores["B"],
                " distribuem a renda entre ", X, " e ", Y, " segundo o peso de preferência ", ALFA,
                ". Despesas e parcelas podem ser comparadas; números de utilidade de pessoas distintas "
                "não medem diferenças de bem-estar."), vistos=vistos)
            consulta.paragrafo(Prosa(Termo("m03.diferenca_cestas", "ΔX", r"\Delta X"), " e ",
                Termo("m03.diferenca_cestas", "ΔY", r"\Delta Y"), " são diferenças de quantidade. "
                "O gasto por bem é comparado na direção ", Termo("m03.diferenca_gastos", "B − A", "B-A"),
                " aos preços comuns."), vistos=vistos)
        with tabs[1]:
            st.latex(r"P_X X+P_Y Y\leq R")
            st.latex(rf"{b.price_x}X+{b.price_y}Y\leq {b.income}")
            st.latex(r"X_i^*=\frac{\alpha_iR}{P_X},\qquad Y_i^*=\frac{(1-\alpha_i)R}{P_Y},\quad i\in\{A,B\}")
            st.write(f"Preferências confirmadas · $\\alpha_A$ = {_number(a, exact=True)} · $\\alpha_B$ = {_number(z, exact=True)}.")
        with tabs[2]:
            vistos = set()
            consulta.paragrafo(Prosa("As duas soluções são calculadas separadamente sob a mesma restrição. "
                "Para cada perfil, a despesa em ", X, " corresponde à sua parcela ", ALFA,
                " da renda e a despesa em ", Y, " à parcela restante."), vistos=vistos)
            trecho = (f"No cenário atual, A gasta R$ {_number(comparison.spending_a[0])} em X e "
                      f"R$ {_number(comparison.spending_a[1])} em Y; B gasta R$ {_number(comparison.spending_b[0])} "
                      f"em X e R$ {_number(comparison.spending_b[1])} em Y.")
            consulta.paragrafo(anotar(trecho, {**consumidores, "X": X, "Y": Y}), vistos=vistos)
        with tabs[3]:
            consulta.paragrafo(Prosa("Cobb–Douglas pressupõe renda e preços positivos e 0 < ", ALFA,
                " < 1. Os dois ótimos são interiores e esgotam o orçamento. Igualdade de ", ALFA,
                " implica coincidência das escolhas sob estas condições comuns."))
            st.write("O gráfico usa coordenadas float aproximadas; entradas e decisões econômicas permanecem em Decimal. Não há comparação cardinal de utilidade nem referência histórica neste modo.")
        consulta.montar(gei)
    with st.expander("Sobre o modelo", expanded=False):
        st.write("Comparação teórica entre dois perfis Cobb–Douglas sob renda e preços idênticos. Ela não mede diferenças interpessoais de bem-estar nem prevê escolhas empíricas.")


def render(navegar=None) -> None:
    _initial_state()
    if st.session_state.pop(_key("reset_pending"), False):
        _reset()
    st.title("Módulo 03 · Decisões do Consumidor")
    st.subheader("Experimento A · Comparação entre consumidores", anchor=False)
    st.write("Como preferências diferentes afetam as escolhas sob o mesmo orçamento?")
    if navegar is not None:
        navegar()
    left, right = st.columns([1, 2.1], gap="large")
    with left:
        _controls()
    _acoes()
    comparison = calculate(_values())
    with right:
        notice = st.session_state[_key("notice")]
        if notice:
            st.error(notice)
        budget = comparison.consumer_a.budget
        st.caption(rf"Orçamento comum: R\$ {_number(budget.income, exact=True)} · "
                   rf"X a R\$ {_number(budget.price_x, exact=True)} · "
                   rf"Y a R\$ {_number(budget.price_y, exact=True)}")
        with st.popover("Visualização", key=_key("ferramenta_visualizacao")):
            st.selectbox("Gestos no gráfico", ("Mover (Pan)", "Ampliar região"),
                         key=_key("drag"),
                         format_func={"Mover (Pan)": "Deslocar", "Ampliar região": "Zoom por região"}.get)
            st.checkbox("Curva ótima de A", key=_key("curve_A"))
            st.checkbox("Curva ótima de B", key=_key("curve_B"))
        auto = automatic_view(comparison)
        view = st.session_state[_key("view")] or auto
        traces, warnings, targets = plot_data(comparison,
                                              curve_a=st.session_state[_key("curve_A")],
                                              curve_b=st.session_state[_key("curve_B")],
                                              view=view)
        layout = {"height": 575, "margin": {"l": 65, "r": 25, "t": 25,
                                            "b": 130, "autoexpand": False},
                  "dragmode": "pan" if st.session_state[_key("drag")] == "Mover (Pan)" else "zoom",
                  "clickmode": "event", "clickanywhere": True, "hovermode": "closest",
                  "xaxis": {"title": "Quantidade de X", "range": auto["x"]},
                  "yaxis": {"title": "Quantidade de Y", "range": auto["y"]},
                  "legend": {"orientation": "h", "y": -0.13, "yanchor": "top", "maxheight": 70}}
        graph = _component()(key=_key("graph"),
                             data={"traces": traces, "layout": layout,
                                   "view": st.session_state[_key("view")],
                                   "clickTargets": targets},
                             height=595, on_clicked_change=lambda: None,
                             on_view_event_change=lambda: _registrar_vista(_key))
        if graph.clicked and graph.clicked.get("id") != st.session_state.get(_key("last_click_id")):
            st.session_state[_key("last_click_id")] = graph.clicked["id"]
            st.session_state[_key("query")] = graph.clicked["target"]
            st.rerun()
        c1, c2, c3 = st.columns(3)
        if c1.button("Enquadrar todos"):
            st.session_state[_key("view")] = None
            st.rerun()
        if c2.button("Focar A"):
            st.session_state[_key("view")] = focus_view(comparison.consumer_a.basket)
            st.rerun()
        if c3.button("Focar B"):
            st.session_state[_key("view")] = focus_view(comparison.consumer_b.basket)
            st.rerun()
        if objects_outside(view, comparison.consumer_a.basket, comparison.consumer_b.basket):
            st.caption("Há ótimos fora do enquadramento. Use ‘Enquadrar todos’ para localizá-los.")
        for warning in warnings:
            st.warning(warning)
        _query(comparison, st.session_state[_key("query")])
        st.header("Indicadores comparativos")
        _table(comparison)
        _analysis(comparison)
