"""Validação de estado, projeção e contratos da interface de Cournot."""

from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from modulo_04 import cournot
from modulo_04.contratos import ParametrosB, Quantidades
from modulo_04.interface_a.apresentacao import ProjecaoLimitada
from modulo_04.interface_b import _contexto, _selecionar_plano
from modulo_04.interface_b import figuras as f
from modulo_04.interface_b.estado import DESLOCAR, INICIAL, PADRAO, SELECIONAR, malha


APP = Path(__file__).with_name("lce_modulo04.py")


class InterfaceB(TestCase):
    def setUp(self):
        self.app = AppTest.from_file(APP).run()
        self.ambiente("B")

    def verificar(self):
        self.assertFalse(self.app.exception, [exc.message for exc in self.app.exception])

    def ambiente(self, letra):
        self.app.get("segmented_control")[0].set_value(letra).run()
        self.verificar()

    def digitar(self, campo, texto):
        self.app.text_input(key=f"m04_b_{campo}_texto").set_value(texto).run()
        self.verificar()

    def botao(self, chave):
        self.app.button(key="m04_b_" + chave).click().run()
        self.verificar()

    def alternar(self, chave, valor=True):
        self.app.toggle(key="m04_b_" + chave).set_value(valor).run()
        self.verificar()

    def abrir(self, *paineis):
        for painel in paineis:
            self.app.session_state[f"m04_b_{painel}_0"] = True
        self.app.run()
        self.verificar()

    @property
    def cenario(self):
        return self.app.session_state["m04_b_cenario"]

    def conteudo(self):
        return "\n".join([*(e.value for e in [*self.app.markdown, *self.app.caption]),
                          *(e.proto.body for e in self.app.get("html"))])

    def test_b01_b03_t06_inicial_e_parametros(self):
        self.assertEqual(self.cenario, INICIAL)
        for chave, esperado in PADRAO.items():
            self.assertEqual(self.app.session_state[f"m04_b_{chave}"], esperado)
        inicial = self.conteudo()
        for valor in (50, 900, 600):
            self.assertIn(f"<dd>{valor}</dd>", inicial)
        self.assertNotIn("80/3", inicial)
        self.assertNotIn("Equilíbrio de Nash e comparação", [p.label for p in self.app.expander])
        self.abrir("respostas")
        self.assertIn("<td>30</td><td>30</td><td>Ausente", self.conteudo())
        self.assertIn("<td>20</td><td>25</td><td>Presente", self.conteudo())
        self.digitar("a", "120")
        self.digitar("b", "1,5")
        self.digitar("c_B", "25")
        self.assertEqual(self.cenario.quantidades, INICIAL.quantidades)
        self.assertEqual(self.cenario.parametros, ParametrosB("120", "1.5", "25"))
        self.assertIn("<dd>45</dd>", self.conteudo())
        self.assertIn("<dd>600</dd>", self.conteudo())
        self.abrir("analise")
        subtitulos = [h.value for h in self.app.subheader]
        for titulo in ("Leitura econômica", "Estrutura matemática", "Propriedades e limites"):
            self.assertIn(titulo, subtitulos)

    def test_b02_t11_t20_t22_precisao_e_rejeicoes(self):
        entrada = "30,123456789012345678"
        self.digitar("q_A", entrada)
        self.assertEqual(self.cenario.quantidades.q_A, Decimal(entrada.replace(",", ".")))
        self.assertIn("entre passos da malha", self.conteudo())
        anterior = self.cenario
        for texto in ("0.123456789012345678901", "1e25", "1e-25", "1e-60", "-1", "NaN", "1e", "7" * 129):
            with self.subTest(texto=texto):
                self.digitar("q_A", texto)
                self.assertEqual(self.cenario, anterior)
                self.assertIn("Valor em uso", self.app.error[0].value)
        self.digitar("q_B", "0")
        self.assertEqual(self.cenario.quantidades.q_B, Decimal("0"))
        self.app.select_slider[0].set_value(302).run()
        self.verificar()
        self.assertEqual(self.cenario.quantidades, Quantidades("30.2", "0"))
        self.assertEqual(self.app.text_input(key="m04_b_q_A_texto").value, "30,2")
        self.assertFalse(self.app.error)
        self.digitar("q_A", "1000000000000.0000001")
        self.assertEqual(self.cenario.quantidades.q_A, Decimal("1000000000000.0000001"))
        self.assertIn("fora da faixa exploratória", self.conteudo())

    def test_b07_t07_revelacao_e_diferenciais(self):
        for campo in ("q_A", "q_B"):
            self.digitar(campo, "26,67")
        anterior = self.cenario
        self.alternar("nash")
        self.abrir("comparacao", "mercado")
        mostrado = self.conteudo()
        self.assertIn("difere do equilíbrio", mostrado)
        self.assertIn("80/3", mostrado)
        self.assertIn("140/3", mostrado)
        self.assertIn("6400/9", mostrado)
        self.assertIn("−1/300", mostrado)
        self.assertIn("Equilíbrio menos escolha", mostrado)
        self.assertEqual(len(self.app.get("plotly_chart")), 3)
        self.assertEqual(self.cenario, anterior)
        self.alternar("nash", False)
        self.abrir("mercado")
        self.assertEqual(len(self.app.get("plotly_chart")), 2)
        self.assertNotIn("80/3", self.conteudo())
        self.assertNotIn("Equilíbrio menos escolha", self.conteudo())
        self.assertEqual(self.cenario, anterior)

    def test_t16_restauracoes_e_estado_por_nucleo(self):
        self.digitar("q_A", "42.125")
        self.digitar("a", "90")
        self.alternar("resposta_B")
        self.abrir("mercado")
        b = self.cenario
        self.botao("enquadrar")
        self.assertEqual(b, self.cenario)
        self.assertEqual(self.app.session_state["m04_b_vista"], 1)
        self.ambiente("A")
        self.app.text_input(key="m04_a_G_texto").set_value("12,34").run()
        self.app.toggle(key="m04_a_respostas").set_value(True).run()
        self.app.button(key="m04_a_fixar").click().run()
        a = self.app.session_state["m04_a_cenario"]
        self.ambiente("B")
        self.assertEqual(self.cenario, b)
        self.assertTrue(self.app.toggle(key="m04_b_resposta_B").value)
        self.botao("reiniciar")
        self.botao("cancelar")
        self.assertEqual(self.cenario, b)
        self.botao("restaurar")
        self.assertEqual(self.cenario.parametros, INICIAL.parametros)
        self.assertEqual(self.cenario.quantidades, b.quantidades)
        self.assertTrue(self.app.toggle(key="m04_b_resposta_B").value)
        self.assertEqual(self.app.session_state["m04_b_vista"], 1)
        self.digitar("q_B", "80")
        self.alternar("nash")
        self.botao("reiniciar")
        self.botao("confirmar")
        self.assertEqual(self.cenario, INICIAL)
        self.assertEqual(len(self.app.get("plotly_chart")), 1)
        self.assertFalse(self.app.toggle(key="m04_b_resposta_B_1").value)
        self.assertTrue(all(not p.open for p in self.app.expander if hasattr(p, "open")))
        self.ambiente("A")
        self.assertEqual(a, self.app.session_state["m04_a_cenario"])
        self.assertTrue(self.app.toggle(key="m04_a_respostas").value)
        self.assertEqual(self.app.text_input(key="m04_a_G_texto").value, "12,34")
        self.ambiente("B")
        self.assertFalse(self.app.toggle(key="m04_b_nash_1").value)
        self.assertEqual(self.cenario, INICIAL)


class ProjecoesCournot(TestCase):
    def plano(self, parametros, quantidades, *, a=True, b=True, nash=True):
        perfil = cournot.analisar(parametros, quantidades)
        equilibrio = cournot.equilibrio(parametros) if nash else None
        reacoes = cournot.reacoes(parametros)
        pontos = f.pontos_estrategicos(perfil, equilibrio, a, b)
        limites = f.limites_plano(pontos, reacoes, parametros)
        return f.plano(pontos, reacoes, limites)

    def test_t06_geometria_e_camadas(self):
        grafico, avisos = self.plano(INICIAL.parametros, INICIAL.quantidades, b=False, nash=False)
        nomes = [s.name for s in grafico.data]
        self.assertEqual(nomes, ["Função de reação de A", "Função de reação de B", f.RESPOSTA_A, f.ESCOLHA])
        self.assertEqual(list(zip(grafico.data[0].x, grafico.data[0].y)), [(40, 0), (0, 80), (0, 88)])
        self.assertEqual(list(zip(grafico.data[1].x, grafico.data[1].y)), [(0, 40), (80, 0), (88, 0)])
        self.assertEqual((grafico.data[-2].x[0], grafico.data[-2].y[0]), (30, 20))
        self.assertIn("Coincidência exata", avisos[0])
        grafico, _ = self.plano(INICIAL.parametros, INICIAL.quantidades)
        segmento_b = next(s for s in grafico.data if s.name == f.RESPOSTA_B and s.mode == "lines")
        self.assertEqual(list(zip(segmento_b.x, segmento_b.y)), [(30, 20), (30, 25)])

    def test_t07_t08_coincidencias_e_origem(self):
        for parametros, quantidades, esperado in (
            (ParametrosB("80", "1", "20"), Quantidades("20", "20"), 20),
            (ParametrosB("20", "1", "20"), Quantidades("0", "0"), 0),
            (ParametrosB("19.999999999999", "1", "20"), Quantidades("0", "0"), 0),
        ):
            grafico, avisos = self.plano(parametros, quantidades)
            marcadores = [(s.x[0], s.y[0], s.marker.symbol) for s in grafico.data if s.mode == "markers"]
            self.assertEqual({(x, y) for x, y, _ in marcadores}, {(esperado, esperado)})
            self.assertEqual(len({simbolo for _, _, simbolo in marcadores}), 4)
            self.assertEqual(len(avisos), 1)
            self.assertTrue(all(nome in avisos[0] for nome in (f.ESCOLHA, f.RESPOSTA_A, f.RESPOSTA_B, f.NASH)))
            if not esperado:
                self.assertEqual(tuple(grafico.data[0].x), (0, 0))
                self.assertEqual(tuple(grafico.data[1].y), (0, 0))

    def test_t09_t21_fronteiras_perda_visual_e_nao_nulos(self):
        par = INICIAL.parametros
        for entrada, esperado in (("79.999999999999999999", Fraction(1, 2 * 10**18)),
                                  ("80", 0), ("80.000000000000000001", 0)):
            quant = Quantidades("0", entrada)
            perfil = cournot.analisar(par, quant)
            self.assertEqual(perfil.melhores_respostas[0].exato, esperado)
            grafico, avisos = self.plano(par, quant, b=False, nash=False)
            if esperado:
                self.assertGreater(grafico.data[-2].x[0], 0)
                self.assertTrue(any("coordenadas positivas" in aviso for aviso in avisos))
        quant = Quantidades("26.67", "26.67")
        grafico, avisos = self.plano(par, quant)
        self.assertNotEqual(grafico.data[-1].x, next(s.x for s in grafico.data if s.name == f.NASH))
        self.assertTrue(any("Sobreposição visual" in aviso for aviso in avisos))
        quase = ParametrosB("20.000000000000000001", "1", "20")
        pequeno = cournot.equilibrio(quase).quantidades[0].exato
        self.assertGreater(pequeno, 0)
        self.assertNotEqual(f.compacto(pequeno), "0")
        for fora in (Fraction(1, 10**400), Fraction(10**400)):
            with self.assertRaises(ProjecaoLimitada):
                f.plano({f.ESCOLHA: (fora, 0)}, None, (0, 1))
        vizinhos = {f.ESCOLHA: (Fraction(10**18 + 1, 10**18), 1),
                    f.NASH: (Fraction(10**18 + 2, 10**18), 1)}
        grafico, avisos = f.plano(vizinhos, None, (0, 2))
        self.assertEqual(grafico.data[-1].x, grafico.data[0].x)
        self.assertNotEqual(grafico.data[-1].text, grafico.data[0].text)
        self.assertTrue(any("coordenadas distintas" in aviso for aviso in avisos))

    def test_t10_t19_mercado_e_prejuizos(self):
        par = INICIAL.parametros
        cenarios = (("0", "0", "sem transações"), ("60", "50", "ultrapassa"), ("50", "50", "alcança"),
                   ("50", "49.999999999999999999", "abaixo"), ("50", "50.000000000000000001", "ultrapassa"),
                   ("40", "40", "igual"), ("30", "20", "acima"))
        for qa, qb, etiqueta in cenarios:
            resultado = cournot.analisar(par, Quantidades(qa, qb)).resultado
            self.assertIn(etiqueta, f.leitura_mercado(resultado, par))
        hipotetico = cournot.analisar(par, Quantidades("60", "50")).resultado
        self.assertEqual(f.valores(hipotetico), (60, 50, 110, 0, -1200, -1000, -2200))
        equilibrio = cournot.equilibrio(par)
        mercado, _ = f.mercado(par, hipotetico, equilibrio)
        self.assertEqual(tuple(mercado.data[0].x), (0, 100, 121))
        self.assertEqual(tuple(mercado.data[0].y), (100, 0, 0))
        self.assertEqual((mercado.data[-1].x[0], mercado.data[-1].y[0]), (110, 0))
        ganhos, _ = f.lucros(hipotetico, equilibrio)
        self.assertLess(ganhos.layout.yaxis.range[0], -1200)
        self.assertGreater(ganhos.layout.yaxis.range[1], 0)
        self.assertEqual(tuple(ganhos.data[0].y), (-1200, -1000))
        self.assertEqual(ganhos.data[1].marker.pattern.shape, "/")
        extremo = ParametrosB("1e19", "1e-24", "9999999999999999999")
        resultado = cournot.analisar(extremo, Quantidades("1e24", "1e-24")).resultado
        self.assertIn("abaixo", f.leitura_mercado(resultado, extremo))
        self.assertEqual(resultado.lucros[1].exato, Fraction(-1, 10**72))
        self.assertIn("72", f.compacto(resultado.lucros[1].exato))

    def test_t14_t15_malhas_limites_e_escalas(self):
        for expoente in (-12, -6, 0, 6, 12):
            fator = Fraction(10) ** expoente
            faixa = malha(200 * fator)
            self.assertEqual(Fraction(faixa.passo), fator / 10)
            self.assertEqual(faixa.fim, 2000)
            self.assertEqual(Fraction(faixa.valor(123)), Fraction(123, 10) * fator)
            par = ParametrosB(f"100e{expoente}", "1", f"20e{expoente}")
            quant = Quantidades(f"30e{expoente}", f"20e{expoente}")
            grafico, _ = self.plano(par, quant)
            self.assertEqual(grafico.data[-1].x[0], float(30 * fator))
        for faixa in (malha(Fraction(10**50)), malha(Fraction(1, 10**60))):
            self.assertLessEqual(faixa.fim, 2000)
            self.assertGreaterEqual(faixa.valor(1), Decimal("1e-24"))
            self.assertLess(faixa.valor(faixa.fim), Decimal("1e25"))
        with self.assertRaises(ValueError):
            malha(200).combinacao([1.0, 2])

    def test_t21_subtitulo_exportado_com_derivados_extremos(self):
        par = ParametrosB("9.9999999999999999999e24", "1.0000000000000000001e-24", "1e-24")
        equilibrio = cournot.equilibrio(par)
        coordenada = f.exato(equilibrio.quantidades[0].exato)
        self.assertGreater(len(coordenada), 32)
        param, nash = _contexto(par, None, equilibrio).split(" | ")
        self.assertIn("9999999999999999999900000", param)
        self.assertIn("≈", nash)
        self.assertLess(len(nash), 100)

    def test_t16_t20_selecao_por_indice_e_eventos_obsoletos(self):
        sessao = {"m04_ambiente": "B", "m04_b_cenario": INICIAL, "m04_b_revisao": 3,
                  "m04_b_gesto": SELECIONAR, "m04_b_malha_plano": malha(88)}
        with patch("modulo_04.interface_b.st.session_state", sessao):
            def enviar(revisao, indices):
                sessao["m04_b_interacao"] = SimpleNamespace(escolha={"revisao": revisao, "indices": indices})
                _selecionar_plano()

            enviar(2, [330, 250])
            enviar(3, [-1, 50])
            self.assertEqual(sessao["m04_b_cenario"], INICIAL)
            self.assertIn("fora da malha", sessao["m04_b_erro_plano"])
            enviar(3, [330, 250])
            self.assertEqual(sessao["m04_b_cenario"].quantidades, Quantidades("33", "25"))
            self.assertEqual(sessao["m04_b_q_A_texto"], "33,0")
            self.assertNotIn("m04_b_erro_plano", sessao)
            sessao["m04_b_gesto"] = DESLOCAR
            enviar(4, [110, 100])
            self.assertEqual(sessao["m04_b_cenario"].quantidades, Quantidades("33", "25"))


if __name__ == "__main__":
    main()
