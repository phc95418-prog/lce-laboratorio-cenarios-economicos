"""Regressão da troca de páginas com estado do M04 e gestos do plano."""
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from modulo_04 import interface_b
from testar_integracao_modulo03 import iniciar


M04 = "lce_modulo04.py"


class IntegracaoModulo04(TestCase):
    def test_retorno_as_paginas_preserva_os_nucleos_e_isola_sessoes(self):
        app = iniciar()
        self.assertEqual(len(app.get("page_link")), 4)
        self.assertNotIn("m04_sessao_visual", app.session_state)
        app.number_input(key="lce_imposto_livre").set_value(13).run()
        app.switch_page(M04).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Em uso: Módulo 04" in c.value for c in app.caption))
        app.text_input(key="m04_a_G_texto").set_value("12").run()
        app.button(key="m04_a_fixar").click().run()
        app.text_input(key="m04_a_p_texto").set_value("0,38765432109876543219").run()
        app.toggle(key="m04_a_respostas").set_value(True).run()
        app.radio(key="m04_a_tema").set_value("Escuro").run()
        a = app.session_state["m04_a_cenario"]
        self.assertEqual(a.referencia.G, Decimal("12"))
        self.assertEqual(a.p, Decimal("0.38765432109876543219"))

        app.segmented_control(key="m04_ambiente").set_value("B").run()
        app.text_input(key="m04_b_q_A_texto").set_value("44,012345678901234567").run()
        app.text_input(key="m04_b_q_A_texto").set_value("-").run()
        b = app.session_state["m04_b_cenario"]
        self.assertEqual(b.quantidades.q_A, Decimal("44.012345678901234567"))
        revisao = app.session_state["m04_b_revisao"]
        for rota in ("lce_modulo03.py", "lce_modulo02.py", "app.py"):
            app.switch_page(rota).run()
            self.assertFalse(app.exception)
            self.assertNotIn("m04_b_q_A_texto", app.session_state)
        self.assertEqual(app.number_input(key="lce_imposto_livre").value, 13)

        app.switch_page(M04).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.segmented_control(key="m04_ambiente").value, "B")
        self.assertEqual(app.text_input(key="m04_b_q_A_texto").value, "-")
        self.assertEqual(app.session_state["m04_b_cenario"], b)
        self.assertGreater(app.session_state["m04_b_revisao"], revisao)
        estado = {
            "m04_b_cenario": b,
            "m04_b_revisao": app.session_state["m04_b_revisao"],
            "m04_b_interacao": SimpleNamespace(escolha={"revisao": revisao, "indices": [1, 2]}),
        }
        with patch.object(interface_b, "st", SimpleNamespace(session_state=estado)):
            interface_b._selecionar_plano()
        self.assertEqual(estado["m04_b_cenario"], b)

        app.segmented_control(key="m04_ambiente").set_value("A").run()
        app.switch_page("app.py").run().switch_page(M04).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["m04_a_cenario"], a)
        self.assertTrue(app.toggle(key="m04_a_respostas").value)
        self.assertEqual(app.radio(key="m04_a_tema").value, "Escuro")

        nova = iniciar().switch_page(M04).run()
        self.assertFalse(nova.exception)
        self.assertEqual(nova.segmented_control(key="m04_ambiente").value, "A")
        self.assertNotEqual(nova.session_state["m04_sessao_visual"], app.session_state["m04_sessao_visual"])
        self.assertIsNone(nova.session_state["m04_a_cenario"].referencia)
