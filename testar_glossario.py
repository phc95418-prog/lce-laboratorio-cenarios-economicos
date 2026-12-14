"""Regressões do contrato editorial e da contingência do GEI."""

from copy import deepcopy
from html.parser import HTMLParser
from unittest import TestCase
from unittest.mock import patch

from analise_modulo01 import analisar_exploracao
from glossario.conteudo import Prosa, Termo, catalogo, validar_catalogo
from glossario.interface import Consulta
from modelo_mercado import simular_mercado


class LeitorProsa(HTMLParser):
    def __init__(self):
        super().__init__()
        self.partes = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)

    def handle_data(self, data):
        self.partes.append(data)


class ContratoGlossario(TestCase):
    def test_catalogo_rejeita_formas_duplicadas_e_campos_desconhecidos(self):
        definicoes = deepcopy(catalogo())
        definicao = definicoes["m01.excedente_consumidor"]
        definicao["formas"] = ["EC", "EC"]
        with self.assertRaisesRegex(ValueError, "Grafias"):
            validar_catalogo({"versao": 1, "definicoes": definicoes})
        definicao["formas"].pop()
        definicao["html"] = "<b>EC</b>"
        with self.assertRaisesRegex(ValueError, "Campos"):
            validar_catalogo({"versao": 1, "definicoes": definicoes})

    def test_grafia_igual_preserva_ids_contextuais(self):
        definicoes = deepcopy(catalogo())
        definicoes["outro.conceito"] = dict(definicoes["m01.excedente_consumidor"])
        definicoes["outro.conceito"]["nome"] = "Outro conceito"
        validar_catalogo({"versao": 1, "definicoes": definicoes})
        render = Consulta()
        render.catalogo = definicoes
        html = render._marcar(Prosa(Termo("m01.excedente_consumidor", "EC"),
                                    " / ", Termo("outro.conceito", "EC")))
        self.assertIn('data-lce-gei-termo="m01.excedente_consumidor"', html)
        self.assertIn('data-lce-gei-termo="outro.conceito"', html)
        self.assertNotEqual(render.definicoes["m01.excedente_consumidor"], render.definicoes["outro.conceito"])

    def test_prosa_escapa_conteudo_e_preserva_texto_e_unidade(self):
        render = Consulta()
        prosa = Prosa('<b> 1 & 2 " ', Termo("m01.excedente_produtor", "EP"), " R$ 450,00")
        html = render._marcar(prosa)
        leitor = LeitorProsa()
        leitor.feed(html)
        self.assertEqual(leitor.tags, ["p", "span"])
        self.assertEqual("".join(leitor.partes), prosa)
        self.assertEqual(set(render.definicoes), {"m01.excedente_produtor"})
        self.assertEqual(render.definicoes["m01.excedente_produtor"]["unidade"], "R$/período")

    def test_contingencia_preserva_prosa_sem_renderizar_html(self):
        for termo in (Termo("m01.ausente", "EC"), Termo("m01.excedente_consumidor", "P_C")):
            with self.subTest(termo=termo), patch("glossario.interface.st.markdown") as markdown:
                render = Consulta()
                render.paragrafo(Prosa("Valor de ", termo, " R$ 450,00"))
                markdown.assert_called_once_with(f"Valor de {termo.rotulo} R\\$ 450,00")
                self.assertEqual(render.fragmentos, [])
        with patch.dict("os.environ", {"LCE_GEI": "0"}), patch("glossario.interface.st.markdown") as markdown:
            consulta = Consulta()
            consulta.paragrafo(Prosa(Termo("m01.excedente_consumidor", "EC")))
            markdown.assert_called_once_with("EC")
            self.assertEqual(consulta.definicoes, {})

    def test_resultados_internos_intactos_nos_quatro_regimes(self):
        esperados = {
            0: (40, 60, 60, 800, 800, 0, 0, 1600),
            20: (30, 70, 50, 450, 450, 600, 100, 1500),
            80: (0, None, None, 0, 0, 0, 1600, 0),
            100: (0, None, None, 0, 0, 0, 1600, 0),
        }
        for imposto, esperado in esperados.items():
            with self.subTest(imposto=imposto):
                analise = analisar_exploracao(simular_mercado(100, 1, 20, 1, imposto))
                valores = dict(analise.cenarios[0].valores)
                self.assertEqual(valores["q0"], 40)
                self.assertEqual(tuple(valores[k] for k in
                    ("qt", "pc", "pp", "ec", "ep", "arrecadacao", "peso_morto", "et")), esperado)
                self.assertTrue(analise.estrutura)
