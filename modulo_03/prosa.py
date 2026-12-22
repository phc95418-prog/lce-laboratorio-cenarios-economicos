"""Notação da leitura econômica dos quatro ambientes do M03."""

from glossario.conteudo import Prosa, Termo


X = Termo("m03.bem_x", "X", "X")
Y = Termo("m03.bem_y", "Y", "Y")
PX = Termo("m03.preco_x", "P_X", "P_X")
PY = Termo("m03.preco_y", "P_Y", "P_Y")
RENDA = Termo("m03.renda", "R", "R")
ALFA = Termo("m03.preferencia_cd", "α", r"\alpha")
UTILIDADE = {
    modelo: Termo("m03.utilidade_" + conceito, "U(X,Y)", "U(X,Y)")
    for modelo, conceito in (("cobb_douglas", "cd"), ("substitutes", "substitutos"),
                             ("complements", "complementares"))
}


def orcamento():
    return Prosa("A renda ", RENDA, " e os preços ", PX, " e ", PY,
                 " delimitam as cestas acessíveis.")
