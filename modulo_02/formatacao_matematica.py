"""Apresentação de notação existente, sem cálculo ou interpretação nova."""
import re

from glossario.conteudo import Termo, anotar

_TOKENS={
    "RMg−CMg":r"\mathrm{RMg}-\mathrm{CMg}",
    "RMg=CMg":r"\mathrm{RMg}=\mathrm{CMg}",
    "Qmax":r"Q_{\max}","QF":r"Q_F",
    "π":r"\pi","Π":r"\Pi",
}
for _s in ("RMg","CMg","RT","CT","CV","CF","EC","EP","ET","DWL"):
    _TOKENS[_s]=rf"\mathrm{{{_s}}}"
for _s in ("Q_R","Q_M","Q_C","P_D","P_M","P_C","L_C","L_P","Q","T"):
    _TOKENS[_s]=_s
for _s in ("Π_M","Π_C","EP_M","EP_C"):
    _TOKENS[_s]=(r"\Pi" if _s.startswith("Π") else r"\mathrm{EP}")+"_"+_s[-1]
for _s in ("RT","CT","CF","EC","EP","ET","Q","P","π"):
    _TOKENS["Δ"+_s]=r"\Delta "+_TOKENS.get(_s,_s)
for _s in ("a","b","c","s"):
    _TOKENS["∂Q_M/∂"+_s]=rf"\frac{{\partial Q_M}}{{\partial {_s}}}"
_TOKENS.update({
    "RMg(0)=CMg(0)":r"\mathrm{RMg}(0)=\mathrm{CMg}(0)",
    "RMg(0)<CMg(0)":r"\mathrm{RMg}(0)<\mathrm{CMg}(0)",
    "Π_M−Π_C=EP_M−EP_C":r"\Pi_M-\Pi_C=\mathrm{EP}_M-\mathrm{EP}_C",
})
_PADRAO=re.compile(r"(?<![\w\\])("+"|".join(re.escape(k) for k in sorted(_TOKENS,key=len,reverse=True))+r")(?!\w)")


def texto_matematico(texto):
    partes=re.split(r"(\$[^$]+\$)",texto)
    return "".join(p if p.startswith("$") else _PADRAO.sub(lambda m:"$"+_TOKENS[m[0]]+"$",p) for p in partes)


def latex_operadores(formula):
    formula=re.sub(r"(?<=\d)\.(?=\d)", "{,}", formula)
    return re.sub(r"(?<!\\mathrm\{)(?<![a-zA-Z])(?:RMg|CMg|RT|CT|CV|CF|EC|EP|ET|DWL)(?![a-zA-Z])",
                  lambda m:rf"\mathrm{{{m[0]}}}",formula)


def _termos(**conceitos):
    return {
        grafia: Termo("m02." + conceito, "PC" if grafia == "P_C" else grafia,
                      r"\mathrm{PC}" if grafia == "P_C" else _TOKENS.get(grafia, ""))
        for conceito, grafias in conceitos.items()
        for grafia in grafias.split()
    }


TERMOS_A = _termos(
    quantidade="Q", demanda="P_D", quantidade_maxima="Qmax", receita_total="RT",
    receita_marginal="RMg", custo_marginal="CMg", custo_fixo="CF", custo_variavel="CV",
    custo_total="CT", lucro_firma="π", quantidade_receita="Q_R", quantidade_monopolio="Q_M",
    quantidade_fixa="QF", delta_cenario="ΔRT ΔCT ΔCF Δπ ΔQ",
)
TERMOS_A["RMg − CMg"] = Termo("m02.diferenca_marginal", "RMg − CMg", _TOKENS["RMg−CMg"])
TERMOS_B = _termos(
    quantidade="Q", demanda="P_D", receita_marginal="RMg", custo_marginal="CMg",
    quantidade_monopolio="Q_M", quantidade_concorrencia="Q_C", preco_concorrencia="P_C",
    preco_monopolio="P_M", delta_regime="ΔQ ΔP ΔEC ΔEP ΔET", excedente_consumidor="EC",
    excedente_produtor="EP", excedente_total="ET", transferencia="T", perda_consumidor="L_C",
    perda_produtor="L_P", peso_morto="DWL", encargos_lucro_regime="Π_M Π_C", custo_fixo="CF",
    regimes="C M",
)
for _regime in ("C", "M"):
    TERMOS_B[_regime] = Termo("m02.regimes", _regime, _regime)


def _espacar(texto):
    texto = re.sub(r"\s*([=<>≤≥≠])\s*", r" \1 ", texto)
    # O menos unário continua unido ao número ou ao símbolo que recebe o sinal.
    return re.sub(r"(?<=[\w)])\s*([−+])\s*(?=[\w(])", r" \1 ", texto)


def paragrafo(texto, *, consulta, termos, vistos):
    import streamlit as st

    def ler(trecho):
        prosa = anotar(_espacar(trecho), termos)
        consulta.paragrafo(prosa, vistos=vistos, formatar=texto_matematico)
    for base in ("Base: última edição confirmada. ",
                 "Base: Referência congelada → Atual; Δ=Atual−Referência, calculado antes da formatação. "):
        if texto.startswith(base):
            st.caption(texto_matematico(_espacar(base)))
            ler(texto[len(base):])
            return
    if texto.startswith(("Perspectiva:","Última confirmação:")):
        st.caption(texto_matematico(_espacar(texto)))
    else:
        ler(texto)
