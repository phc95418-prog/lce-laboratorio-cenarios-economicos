"""Regressão das ações novas da Exploração livre e do imposto comum no M01."""

import unittest

from streamlit.testing.v1 import AppTest


class AcoesModulo01(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file("lce_integrado.py").run()

    def test_referencia_fixa_o_mercado_e_sobrevive_ao_retorno(self):
        app = self.app
        app.number_input(key="lce_imposto_livre").set_value(31.0).run()
        app.sidebar.button(key="lce_m01_fixar").click().run()
        referencia = app.session_state["lce_m01_referencia"].copy()
        self.assertEqual(referencia["t"], 31.0)
        app.sidebar.button(key="lce_m01_restaurar").click().run()
        self.assertEqual(app.number_input(key="lce_imposto_livre").value, 20.0)
        app.switch_page("lce_modulo03.py").run()
        app.switch_page("app.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["lce_m01_referencia"], referencia)
        app.sidebar.button(key="lce_m01_remover_referencia").click().run()
        self.assertIsNotNone(app.sidebar.button(key="lce_m01_fixar"))

    def test_restauracao_usa_so_os_parametros_do_modo_ativo(self):
        app = self.app
        app.number_input(key="lce_preco_inicial").set_value(70.0).run()
        app.radio(key="lce_forma_entrada").set_value("Avançado · equações").run()
        app.number_input(key="lce_demanda_a").set_value(120.0).run()
        app.sidebar.button(key="lce_m01_restaurar").click().run()
        self.assertEqual(app.number_input(key="lce_demanda_a").value, 100.0)
        self.assertEqual(app.radio(key="lce_forma_entrada").value, "Avançado · equações")
        app.radio(key="lce_forma_entrada").set_value("Exploratório · elasticidades").run()
        self.assertEqual(app.number_input(key="lce_preco_inicial").value, 70.0)

    def test_imposto_comum_restaura_apenas_o_experimento_ativo(self):
        app = self.app
        app.radio(key="lce_ambiente").set_value("Experimento A").run()
        app.slider(key="lce_imposto_comum_a").set_value(32.0).run()
        app.radio(key="lce_ambiente").set_value("Experimento B").run()
        app.slider(key="lce_imposto_comum_b").set_value(27.0).run()
        app.sidebar.button(key="lce_m01_restaurar").click().run()
        self.assertEqual(app.slider(key="lce_imposto_comum_b").value, 20.0)
        app.radio(key="lce_ambiente").set_value("Experimento A").run()
        self.assertEqual(app.slider(key="lce_imposto_comum_a").value, 32.0)
