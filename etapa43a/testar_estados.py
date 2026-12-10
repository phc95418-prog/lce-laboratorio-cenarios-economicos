"""Contratos de restauração e isolamento que complementam os 41 testes existentes."""

from decimal import Decimal
from pathlib import Path
from unittest import TestCase

from streamlit.testing.v1 import AppTest

from modulo_04.interface_a import INICIAL as A_INICIAL
from modulo_04.interface_b import INICIAL as B_INICIAL


APP = Path(__file__).resolve().parents[1] / 'lce_modulo04.py'


class Estados(TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP)).run()

    def campo(self, nucleo, campo, valor):
        self.app.text_input(key=f'm04_{nucleo}_{campo}_texto').set_value(valor).run()
        self.assertFalse(self.app.exception)

    def botao(self, nucleo, nome):
        self.app.button(key=f'm04_{nucleo}_{nome}').click().run()
        self.assertFalse(self.app.exception)

    def navegar(self, nucleo):
        self.app.get('button_group')[0].set_value(nucleo).run()
        self.assertFalse(self.app.exception)

    def test_a_parametros_e_vista_preservam_referencia_crenca_e_escolha(self):
        self.campo('a', 'G', '12')
        self.botao('a', 'fixar')
        self.campo('a', 'G', '16')
        self.campo('a', 'p', '0,38765432109876543219')
        self.botao('a', 'celula_referencia_NI')
        self.app.toggle(key='m04_a_respostas').set_value(True).run()
        antes = self.app.session_state['m04_a_cenario']
        self.botao('a', 'restaurar_vista')
        self.assertEqual(self.app.session_state['m04_a_cenario'], antes)
        self.assertEqual(self.app.session_state['m04_a_vista'], 1)
        self.botao('a', 'restaurar')
        depois = self.app.session_state['m04_a_cenario']
        self.assertEqual(depois.parametros, A_INICIAL.parametros)
        self.assertEqual(depois.referencia.G, Decimal('12'))
        self.assertEqual(depois.p.as_tuple(), antes.p.as_tuple())
        self.assertEqual((depois.acao_A, depois.acao_B), ('N', 'I'))
        self.assertTrue(self.app.toggle(key='m04_a_respostas').value)
        self.assertEqual(self.app.session_state['m04_a_vista'], 1)

    def test_b_quantidades_exatas_fora_da_faixa_e_entrada_invalida(self):
        self.navegar('B')
        self.campo('b', 'a', '600')
        self.campo('b', 'q_A', '250,12345678901234567')
        self.campo('b', 'q_B', '21,123456789012345678')
        antes = self.app.session_state['m04_b_cenario']
        self.campo('b', 'q_A', '-')
        self.assertEqual(self.app.session_state['m04_b_cenario'], antes)
        self.botao('b', 'restaurar')
        depois = self.app.session_state['m04_b_cenario']
        self.assertEqual(depois.parametros, B_INICIAL.parametros)
        self.assertEqual(depois.quantidades.q_A.as_tuple(), antes.quantidades.q_A.as_tuple())
        self.assertEqual(depois.quantidades.q_B.as_tuple(), antes.quantidades.q_B.as_tuple())
        self.assertEqual(self.app.text_input(key='m04_b_q_A_texto').value, '-')
        self.assertTrue(any('fora da faixa exploratória' in c.value for c in self.app.caption))
        self.botao('b', 'reiniciar')
        self.botao('b', 'cancelar')
        self.assertEqual(self.app.session_state['m04_b_cenario'], depois)
        self.assertTrue(self.app.error)
        self.botao('b', 'reiniciar')
        self.botao('b', 'confirmar')
        self.assertEqual(self.app.session_state['m04_b_cenario'], B_INICIAL)
        self.assertFalse(self.app.error)

    def test_navegacao_retira_revisao_antiga_e_preserva_o_outro_nucleo(self):
        self.campo('a', 'G', '12')
        self.botao('a', 'fixar')
        self.app.radio(key='m04_a_tema').set_value('Escuro').run()
        a = self.app.session_state['m04_a_cenario']
        self.navegar('B')
        self.campo('b', 'q_A', '44,01')
        b = self.app.session_state['m04_b_cenario']
        revisao = self.app.session_state['m04_b_revisao']
        self.navegar('A')
        self.botao('a', 'reiniciar')
        self.botao('a', 'confirmar')
        self.assertEqual(self.app.session_state['m04_a_cenario'], A_INICIAL)
        self.navegar('B')
        self.assertEqual(self.app.session_state['m04_b_cenario'], b)
        self.assertGreater(self.app.session_state['m04_b_revisao'], revisao)
        self.assertEqual(self.app.radio(key='m04_a_tema').value, 'Escuro')
        outra = AppTest.from_file(str(APP)).run()
        self.assertEqual(outra.session_state['m04_a_cenario'], A_INICIAL)
        self.assertNotEqual(outra.session_state['m04_a_cenario'], a)
        self.assertNotEqual(self.app.session_state['m04_sessao_visual'], outra.session_state['m04_sessao_visual'])
