"""Validação dirigida da interface independente com Streamlit AppTest."""

from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from unittest import TestCase, main

from streamlit.testing.v1 import AppTest

from modulo_04.interface_a.apresentacao import ProjecaoLimitada, numero, projetar
from modulo_04.interface_a import ESTADO, G, INICIAL, _aceitar_passo


APP = Path(__file__).with_name("lce_modulo04.py")


class InterfaceA(TestCase):
    def setUp(self):
        self.paineis = set()
        self.app = AppTest.from_file(APP).run()
        self.sem_excecoes()

    @property
    def cenario(self):
        return self.app.session_state[ESTADO]

    def sem_excecoes(self):
        self.assertFalse(self.app.exception, [erro.message for erro in self.app.exception])

    def digitar(self, chave, valor):
        self.app.text_input(key=f"m04_a_{chave}_texto").set_value(valor)
        self.executar()

    def clicar(self, *, chave=None, rotulo=None):
        botao = self.app.button(key=chave) if chave else next(x for x in self.app.button if x.label == rotulo)
        botao.click()
        self.executar()

    def abrir(self, painel, epoca=0):
        # AppTest ainda não gera eventos de expander. O navegador cobre o gesto real.
        self.paineis.add(f"m04_a_{painel}_{epoca}")
        self.executar()

    def executar(self):
        for chave in self.paineis:
            self.app.session_state[chave] = True
        self.app.run()
        self.sem_excecoes()

    def conteudo(self):
        return "\n".join(e.value for e in [*self.app.markdown, *self.app.caption, *self.app.info])

    def celulas(self, cenario="atual"):
        return {perfil: self.app.button(key=f"m04_a_celula_{cenario}_{perfil}").label
                for perfil in ("II", "IN", "NI", "NN")}

    def test_t01_t03_t16_perfis_e_marcadores(self):
        self.assertEqual(self.cenario, INICIAL)
        self.assertIn("−6", self.celulas()["IN"])
        self.assertNotIn("⦿", str(self.celulas()))
        self.assertNotIn("↗", str(self.celulas()))
        for perfil in ("II", "IN", "NI", "NN"):
            self.clicar(chave=f"m04_a_celula_atual_{perfil}")
            self.assertEqual(self.cenario.acao_A + self.cenario.acao_B, perfil)
            self.assertEqual([k for k, v in self.celulas().items() if "Selecionado" in v], [perfil])
        self.app.toggle(key="m04_a_respostas").set_value(True).run()
        self.assertEqual([self.celulas()[v].count("↗") for v in ("II", "IN", "NI", "NN")], [2, 0, 0, 2])
        self.assertNotIn("⦿", str(self.celulas()))
        self.app.toggle(key="m04_a_nash").set_value(True).run()
        self.assertEqual(self.celulas()["NN"].count("↗"), 2)
        self.assertIn("Nash estrito", self.celulas()["NN"])
        for custo, esperado, marcadores in (
            ("0", ("estrito", "fraco"), (2, 1, 1, 2)),
            ("10", ("fraco", "estrito"), (2, 1, 1, 2)),
            ("12", (None, "estrito"), (0, 1, 1, 2)),
        ):
            with self.subTest(custo=custo):
                self.digitar("c_A", custo)
                self.assertEqual(self.cenario.acao_A + self.cenario.acao_B, "NN")
                for perfil, tipo in zip(("II", "NN"), esperado):
                    rotulo = self.celulas()[perfil]
                    if tipo:
                        self.assertIn(f"Nash {tipo}", rotulo)
                    else:
                        self.assertNotIn("Nash", rotulo)
                self.assertEqual(tuple(v.count("↗") for v in self.celulas().values()), marcadores)
        self.app.toggle(key="m04_a_respostas").set_value(False).run()
        self.assertIn("Nash estrito", self.celulas()["NN"])
        self.assertNotIn("↗", str(self.celulas()))
        self.assertIn("Selecionado", self.celulas()["NN"])

    def test_t02_t12_t18_t19_crenca_exata_e_misto(self):
        self.abrir("expectativas")
        for p, resposta, pagamento in (
            ("0,5", "não investir", "−1"),
            ("0,6", "investir ou não investir", "0"),
            ("0,600001", "investir", "0,00001"),
            ("0,599999", "não investir", "−0,00001"),
            ("0,60000000000000000001", "investir", "1E−19"),
            ("0,59999999999999999999", "não investir", "−1E−19"),
        ):
            with self.subTest(p=p):
                self.digitar("p", p)
                self.assertIn(f"Melhor resposta à crença · **{resposta}**", self.conteudo())
                self.assertIn(f"Investir · **{pagamento}**", self.conteudo())
        self.assertIn("Gráfico indisponível nesta escala", self.conteudo())
        self.digitar("G", "35")
        self.digitar("c_A", "0,35")
        self.digitar("p", "0,01")
        self.assertIn("investir ou não investir", self.conteudo())
        self.digitar("G", "3")
        self.digitar("c_A", "1")
        self.digitar("p", "0,33333333333333333333")
        antes = self.cenario
        self.assertNotIn("Equilíbrio misto interior ·", self.conteudo())
        self.app.checkbox(key="m04_a_misto").set_value(True)
        self.executar()
        self.assertEqual(antes, self.cenario)
        self.assertIn("100/3", self.conteudo())
        self.assertIn("Melhor resposta à crença · **não investir**", self.conteudo())
        for c, esperado in (("0", "**0%**"), ("3", "**100%**"), ("4", "Sem limiar admissível")):
            self.digitar("c_A", c)
            self.assertIn(esperado, self.conteudo())
            self.assertNotIn("Equilíbrio misto interior ·", self.conteudo())
        self.digitar("c_A", "1e-60")
        self.assertIn("Limite operacional", self.app.error[0].value)
        self.assertEqual(self.cenario.parametros.c_A, Decimal(4))

    def test_t04_t12_pareto_risco_e_perdas(self):
        self.abrir("eficiencia")
        self.assertIn("Perda por desvio unilateral · A 4 · B 4", self.conteudo())
        self.assertIn("Perda por desvio unilateral · A 6 · B 6", self.conteudo())
        self.assertEqual(len(self.app.get("plotly_chart")), 2)
        for c, risco in (("4", "(Investir, Investir) domina"), ("5", "Há empate"),
                         ("7", "(Não investir, Não investir) domina"),
                         ("4,9999999999999999999", "(Investir, Investir) domina"),
                         ("5,0000000000000000001", "(Não investir, Não investir) domina"),
                         ("0", "aplica-se apenas"), ("10", "aplica-se apenas"),
                         ("12", "aplica-se apenas")):
            self.digitar("c_A", c)
            self.assertIn(risco, self.conteudo())
        self.assertIn("Não investir em conjunto domina estritamente em Pareto", self.conteudo())

    def test_t05_t16_comparacao_e_reinicio(self):
        self.app.session_state["outro_modulo"] = "preservado"
        self.clicar(rotulo="Fixar referência")
        self.abrir("expectativas")
        self.abrir("eficiencia")
        self.abrir("analise")
        self.digitar("c_A", "2")
        self.digitar("p", "0,3")
        self.assertIn("Investir · **1**", self.conteudo())
        self.assertIn("Investir · **−3**", self.conteudo())
        self.assertEqual(self.cenario.referencia.c_A, Decimal(6))
        self.clicar(chave="m04_a_celula_referencia_NI")
        for cenario in ("atual", "referencia"):
            self.assertIn("Selecionado", self.celulas(cenario)["NI"])
        self.assertIn("B recebe −2", self.conteudo())
        self.assertIn("B recebe −6", self.conteudo())
        antes = self.cenario
        self.clicar(rotulo="Substituir referência")
        self.assertEqual(self.cenario, antes)
        self.clicar(rotulo="Cancelar")
        self.assertEqual(self.cenario, antes)
        self.clicar(rotulo="Substituir referência")
        self.clicar(rotulo="Confirmar")
        self.assertEqual(self.cenario.referencia.c_A, Decimal(2))
        self.clicar(rotulo="Encerrar comparação")
        self.assertIsNotNone(self.cenario.referencia)
        self.clicar(rotulo="Confirmar")
        self.assertIsNone(self.cenario.referencia)
        self.assertEqual(self.cenario.acao_A + self.cenario.acao_B, "NI")
        self.assertEqual(self.cenario.p, Decimal("0.3"))
        self.clicar(rotulo="Fixar referência")
        self.clicar(rotulo="Restaurar parâmetros econômicos")
        self.assertEqual(self.cenario.parametros, INICIAL.parametros)
        self.assertEqual(self.cenario.p, Decimal("0.3"))
        self.assertEqual(self.cenario.acao_A + self.cenario.acao_B, "NI")
        self.assertEqual(self.cenario.referencia.c_A, Decimal(2))
        self.app.radio(key="m04_a_tema").set_value("Escuro")
        self.executar()
        self.digitar("G", "-")
        self.app.toggle(key="m04_a_nash").set_value(True).run()
        self.app.toggle(key="m04_a_respostas").set_value(True).run()
        self.app.checkbox(key="m04_a_misto").set_value(True)
        self.executar()
        antes = self.cenario
        self.clicar(rotulo="Reiniciar investigação")
        self.assertEqual(self.cenario, antes)
        self.clicar(rotulo="Confirmar")
        self.assertEqual(self.cenario, INICIAL)
        self.assertFalse(self.app.error)
        self.assertFalse(any(toggle.value for toggle in self.app.toggle))
        self.assertFalse(self.app.checkbox[0].value)
        self.assertEqual(self.app.radio(key="m04_a_tema").value, "Escuro")
        self.assertEqual(self.app.text_input(key="m04_a_G_texto").value, "10")
        self.assertFalse(any(p.proto.expanded for p in self.app.expander))
        self.assertEqual(self.app.session_state["outro_modulo"], "preservado")

    def test_t11_t20_t22_texto_malha_e_rejeicao(self):
        self.clicar(rotulo="Fixar referência")
        self.digitar("G", "1000000000000,0000001")
        self.digitar("c_A", "5,000000000000000001")
        self.digitar("p", "0,12345678901234567890")
        self.abrir("expectativas")
        self.assertEqual(self.cenario.parametros.G, Decimal("1000000000000.0000001"))
        self.assertEqual(self.cenario.parametros.c_A, Decimal("5.000000000000000001"))
        self.assertEqual(self.cenario.p.as_tuple(), Decimal("0.12345678901234567890").as_tuple())
        self.assertIn("fora da faixa exploratória", self.conteudo())
        self.assertIn("entre passos da malha", self.conteudo())
        antes = self.cenario
        for texto, erro in (("0,123456789012345678901", "20 algarismos"),
                            ("1e-", "texto decimal completo"), ("NaN", "texto decimal completo"),
                            ("Infinity", "texto decimal completo"), ("-1", "Domínio econômico"),
                            ("1e9999", "Limite operacional"), ("1e25", "Limite operacional"),
                            ("9e-25", "Limite operacional"), ("1" * 129, "128 caracteres"),
                            ("0", "Domínio econômico")):
            self.digitar("G", texto)
            self.assertEqual(self.cenario, antes)
            self.assertIn(erro, self.app.error[0].value)
        self.digitar("G", "1e-24")
        self.assertEqual(self.cenario.parametros.G, Decimal("1e-24"))
        self.digitar("G", "9,9999999999999999999e24")
        self.clicar(rotulo="Usar passo exibido de G")
        self.assertEqual(self.cenario.parametros.G, Decimal(30))
        self.app.select_slider[0].set_value(98).run()
        self.assertEqual(self.cenario.parametros.G, Decimal("9.9"))
        self.assertEqual(self.app.text_input(key="m04_a_G_texto").value, "9,9")
        self.app.select_slider[2].set_value(67).run()
        self.assertEqual(self.cenario.p, Decimal("0.67"))
        self.assertEqual(self.cenario.referencia, antes.referencia)

    def test_t20_eventos_obsoletos(self):
        # Callback de um slider anterior a uma edição textual, após renovar sua chave.
        from unittest.mock import patch
        estado = {
            ESTADO: self.cenario, "m04_a_epoca": 1, "m04_a_G_revisao": 3,
            "m04_a_G_malha_1_2": 20, "m04_a_G_malha_0_3": 30,
            "m04_a_G_malha_1_3": 10,
        }
        with patch("modulo_04.interface_a.st.session_state", estado):
            _aceitar_passo(G, "m04_a_G_malha_1_2")
            _aceitar_passo(G, "m04_a_G_malha_0_3")
            self.assertEqual(estado[ESTADO], self.cenario)
            for _ in range(2):
                _aceitar_passo(G, "m04_a_G_malha_1_3")
                self.assertEqual(estado[ESTADO].parametros.G, Decimal("1.1"))


class ApresentacaoA(TestCase):
    def test_t21_projecao(self):
        for valores, mensagem in (
            ([Fraction("1.000000000000000001"), Fraction("1.000000000000000002")], "coincidem"),
            ([Fraction("1e-400")], "sem representação"),
            ([Fraction("1e400")], "fora da faixa"),
            ([Fraction(0), Fraction("1e-15"), Fraction(1)], "indistinguíveis"),
        ):
            with self.subTest(mensagem=mensagem), self.assertRaisesRegex(ProjecaoLimitada, mensagem):
                projetar(valores, resolucao=180)
        self.assertEqual(projetar([Fraction(0), Fraction(1, 2)], resolucao=180), {0: 0., Fraction(1, 2): .5})

    def test_t12_t21_resultados_fora_do_envelope_de_entrada(self):
        self.assertEqual(numero(Fraction("1e-48")), "1E−48")
        self.assertEqual(numero(Fraction(1, 3)), "1/3")
        self.assertEqual(numero(Fraction(10**65 - 1, 10**60)).replace(",", ""), "9" * 65)


if __name__ == "__main__":
    main()
