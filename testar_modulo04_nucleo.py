"""Gate 1: oráculos explícitos, aritmética de referência e regressões.

Executar: <python compartilhado> -m unittest -v testar_modulo04_nucleo
Somente biblioteca padrão; não importa os módulos 01/02/03 ou a interface.
"""

import ast
from dataclasses import FrozenInstanceError, replace
from decimal import Decimal as D, Inexact, ROUND_DOWN, ROUND_HALF_EVEN, localcontext
from fractions import Fraction as F
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from modulo_04 import (ParametrosA as PA, ParametrosB as PB, Quantidades as Q,
                       ErroDominio, ErroEntrada, LimiteOperacional, decimal_entrada)
from modulo_04 import coordenacao as A, cournot as B
from modulo_04.politica_numerica import _fracao_limitada, _decimal_resultado


def exatos(valores):
    return tuple(v.exato for v in valores)


def referencia_decimal(numerador, denominador=1):
    # Oráculo Decimal de precisão maior, arredondado uma única vez a 50.
    with localcontext() as ctx:
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_EVEN
        valor = D(numerador) / D(denominador)
        ctx.prec = 50
        return +valor


class CoordenacaoTests(unittest.TestCase):
    def test_T01_T03_todos_perfis_e_fronteiras(self):
        esperados = {
            '0': ({('I', 'I'): (10, 10), ('I', 'N'): (0, 0), ('N', 'I'): (0, 0), ('N', 'N'): (0, 0)},
                  {'I': ('I',), 'N': ('I', 'N')}, ((('I', 'I'), 'estrito'), (('N', 'N'), 'fraco'))),
            '6': ({('I', 'I'): (4, 4), ('I', 'N'): (-6, 0), ('N', 'I'): (0, -6), ('N', 'N'): (0, 0)},
                  {'I': ('I',), 'N': ('N',)}, ((('I', 'I'), 'estrito'), (('N', 'N'), 'estrito'))),
            '10': ({('I', 'I'): (0, 0), ('I', 'N'): (-10, 0), ('N', 'I'): (0, -10), ('N', 'N'): (0, 0)},
                   {'I': ('I', 'N'), 'N': ('N',)}, ((('I', 'I'), 'fraco'), (('N', 'N'), 'estrito'))),
            '12': ({('I', 'I'): (-2, -2), ('I', 'N'): (-12, 0), ('N', 'I'): (0, -12), ('N', 'N'): (0, 0)},
                   {'I': ('N',), 'N': ('N',)}, ((('N', 'N'), 'estrito'),)),
        }
        for custo, (pagamentos, respostas, equilibrios) in esperados.items():
            p = PA('10', custo)
            for perfil, esperado in pagamentos.items():
                with self.subTest(custo=custo, perfil=perfil):
                    self.assertEqual(exatos(A.pagamentos(p, *perfil)), esperado)
                    # Oráculo independente por comparação de desvios na matriz explícita.
                    for i in (0, 1):
                        alternativas = [(k[i], v[i]) for k, v in pagamentos.items() if k[1-i] == perfil[1-i]]
                        maximo = max(v for _, v in alternativas)
                        melhores = tuple(k for k, v in alternativas if v == maximo)
                        self.assertEqual(A.melhores_respostas_puras(p, perfil[1-i]), melhores)
            self.assertEqual(tuple((e.perfil, e.tipo) for e in A.equilibrios_puros(p)), equilibrios)
            if custo in ('0', '10', '12'):
                self.assertIsNone(A.equilibrio_misto(p))
                self.assertIsNone(A.dominancia_risco(p))

    def test_T02_crencas_exatas_e_vizinhas(self):
        for p, lucro, respostas in [
            ('0.5', F(-1), ('N',)), ('0.6', F(0), ('I', 'N')),
            ('0.600001', F(1, 100000), ('I',)), ('0.599999', F(-1, 100000), ('N',)),
            ('0.60000000000000000001', F(1, 10**19), ('I',)),
            ('0.59999999999999999999', F(-1, 10**19), ('N',)),
        ]:
            with self.subTest(p=p):
                resultado = A.expectativa(PA('10', '6'), p)
                self.assertEqual(resultado.investir.exato, lucro)
                self.assertEqual(resultado.melhores_respostas, respostas)
                self.assertEqual(resultado.nao_investir.exato, 0)
        self.assertEqual(A.expectativa(PA('35', '0.35'), '0.01').melhores_respostas, ('I', 'N'))
        self.assertEqual(A.limiar_crenca(PA('10', '12')).exato, F(6, 5))
        self.assertEqual(A.expectativa(PA('10', '12'), '1').melhores_respostas, ('N',))

    def test_T04_risco_pareto(self):
        for custo, risco in [('4', 'I'), ('5', 'empate'), ('7', 'N'),
                             ('4.9999999999999999999', 'I'), ('5.0000000000000000001', 'N')]:
            self.assertEqual(A.dominancia_risco(PA('10', custo)), risco)
            self.assertEqual(A.comparacao_pareto(PA('10', custo)), 'II_domina_NN')
        self.assertEqual(A.comparacao_pareto(PA('10', '0')), 'II_domina_NN')
        self.assertEqual(A.comparacao_pareto(PA('10', '10')), 'pagamentos_iguais')
        self.assertEqual(A.comparacao_pareto(PA('10', '12')), 'NN_domina_II')

    def test_T18_misto_periodico_nao_e_crenca(self):
        self.assertEqual(A.equilibrio_misto(PA('10', '6')).exato, F(3, 5))
        misto = A.equilibrio_misto(PA('3', '1'))
        self.assertEqual(misto.exato, F(1, 3))
        self.assertEqual(misto.decimal, referencia_decimal(1, 3))
        self.assertEqual(A.expectativa(PA('3', '1'), '0.33333333333333333333').melhores_respostas, ('N',))
        self.assertEqual(A.expectativa(PA('3', '1'), '0.33333333333333333334').melhores_respostas, ('I',))

    def test_contrato_referencia_estado_puro(self):
        original = A.CenarioA(PA('10', '6')).fixar_referencia()
        modificado = replace(original, parametros=PA('20', '4'), acao_A='N', acao_B='I', p='0.6')
        atual, referencia = modificado.comparar()
        self.assertEqual(exatos(atual.pagamentos), (0, -4))
        self.assertEqual(exatos(referencia.pagamentos), (0, -6))
        self.assertEqual(referencia.expectativa.melhores_respostas, ('I', 'N'))
        self.assertEqual(atual.expectativa.melhores_respostas, ('I',))
        self.assertEqual(modificado.referencia, original.parametros)
        for novo in (modificado.fixar_referencia(), modificado.encerrar_referencia()):
            self.assertEqual((novo.parametros, novo.acao_A, novo.acao_B, novo.p),
                             (modificado.parametros, modificado.acao_A, modificado.acao_B, modificado.p))
        self.assertIsNone(modificado.encerrar_referencia().referencia)
        self.assertEqual(modificado.fixar_referencia().referencia, modificado.parametros)
        with self.assertRaises(ErroEntrada):
            replace(modificado, p='NaN')
        self.assertEqual(modificado.p, D('0.6'))
        self.assertEqual(modificado.referencia, original.parametros)
        with self.assertRaises(FrozenInstanceError):
            original.p = D(0)

    def test_acoes_invalidas(self):
        with self.assertRaises(ErroEntrada):
            A.pagamentos(PA('10', '6'), 'X', 'N')


class CournotTests(unittest.TestCase):
    def test_T06_marcadores_e_resultados(self):
        q = Q('30', '20')
        r = B.analisar(PB('100', '1', '20'), q)
        self.assertEqual(r.resultado.total.exato, 50)
        self.assertEqual(r.resultado.preco_modelo.exato, 50)
        self.assertEqual(exatos(r.resultado.lucros), (900, 600))
        self.assertEqual(exatos(r.melhores_respostas), (30, 25))
        self.assertEqual(exatos(r.marcador_A), (30, 20))
        self.assertEqual(exatos(r.marcador_B), (30, 25))
        self.assertEqual(r.eh_melhor_resposta, (True, False))
        self.assertFalse(r.eh_equilibrio)
        self.assertEqual(q, Q('30', '20'))

    def test_T07_equilibrio_analitico_e_manual(self):
        p = PB('100', '1', '20')
        e = B.equilibrio(p)
        self.assertEqual(exatos(e.quantidades), (F(80, 3), F(80, 3)))
        self.assertEqual(e.preco_modelo.exato, F(140, 3))
        self.assertEqual(exatos(e.lucros), (F(6400, 9), F(6400, 9)))
        for valor, n, d in [(e.quantidades[0], 80, 3), (e.preco_modelo, 140, 3), (e.lucros[0], 6400, 9)]:
            self.assertEqual(valor.decimal, referencia_decimal(n, d))
        self.assertFalse(B.analisar(p, Q('26.67', '26.67')).eh_equilibrio)
        self.assertTrue(B.analisar(PB('80', '1', '20'), Q('20', '20')).eh_equilibrio)
        # Mesmo a expansão calculada de 50 dígitos não é entrada canônica de 20.
        with self.assertRaises(ErroEntrada):
            Q(e.quantidades[0].decimal, e.quantidades[1].decimal)

    def test_T08_origem_e_frente_positiva(self):
        for a in ('20', '19.999999999999', '19'):
            p = PB(a, '1', '20')
            self.assertEqual(exatos(B.equilibrio(p).quantidades), (0, 0))
            self.assertEqual(B.melhor_resposta(p, '0').exato, 0)
            self.assertTrue(B.analisar(p, Q('0', '0')).eh_equilibrio)
            self.assertFalse(B.analisar(p, Q('1e-24', '0')).eh_equilibrio)
        self.assertEqual(B.equilibrio(PB('20.000000000000000001', '1', '20')).quantidades[0].exato, F(1, 3*10**18))

    def test_T09_melhores_respostas_vizinhas(self):
        p = PB('100', '1', '20')
        for q, esperado in [('79.999999999999999999', F(1, 2*10**18)), ('80', 0), ('80.000000000000000001', 0)]:
            with self.subTest(q=q):
                self.assertEqual(B.melhor_resposta(p, q).exato, esperado)
                self.assertEqual(B.analisar(p, Q('0', q)).eh_melhor_resposta[0], esperado == 0)
        geometria = B.reacoes(p)
        self.assertEqual((geometria.intercepto.exato, geometria.limiar.exato), (40, 80))
        self.assertTrue(geometria.tem_trecho_positivo)
        for a in ('20', '19'):
            g = B.reacoes(PB(a, '1', '20'))
            self.assertFalse(g.tem_trecho_positivo)
            self.assertEqual((g.intercepto.exato, g.limiar.exato), (0, 0))

    def test_T10_demanda_truncada_e_intercepto(self):
        p = PB('100', '1', '20')
        r = B.analisar(p, Q('60', '50')).resultado
        self.assertEqual(r.preco_modelo.exato, 0)
        self.assertEqual(exatos(r.lucros), (-1200, -1000))
        self.assertEqual(r.fronteira_preco, 'truncado')
        z = B.analisar(p, Q('0', '0')).resultado
        self.assertTrue(z.sem_producao)
        self.assertEqual(z.natureza_preco, 'intercepto_sem_transacao')
        self.assertEqual(z.preco_modelo.exato, 100)
        self.assertEqual(exatos(z.lucros), (0, 0))
        for qb, fronteira, preco in [('49.999999999999999999', 'positivo', F(1, 10**18)),
                                      ('50', 'fronteira_zero', 0), ('50.000000000000000001', 'truncado', 0)]:
            r = B.analisar(p, Q('50', qb)).resultado
            self.assertEqual(r.fronteira_preco, fronteira)
            self.assertEqual(r.preco_modelo.exato, preco)

    def test_lucros_vizinhos_do_zero(self):
        for a, lucro in [('2.9999999999999999999', F(-1, 10**19)), ('3', 0),
                          ('3.0000000000000000001', F(1, 10**19))]:
            r = B.analisar(PB(a, '1', '1'), Q('1', '1')).resultado
            self.assertEqual(r.lucros[0].exato, lucro)
            self.assertEqual(r.lucros[0].decimal, D(lucro.numerator) / D(lucro.denominator))

    def test_T19_cancelamento_admitido_lucro_nao_nulo(self):
        # P-c é -1e-48, embora P arredondado a 50 dígitos coincida com c.
        p = PB('1e19', '1e-24', '9999999999999999999')
        r = B.analisar(p, Q('1e24', '1e-24')).resultado
        self.assertEqual(r.lucros[0].exato, F(-1, 10**24))
        self.assertEqual(r.lucros[1].exato, F(-1, 10**72))
        self.assertEqual(r.lucros[0].decimal, D('-1e-24'))
        self.assertEqual(r.lucros[1].decimal, D('-1e-72'))
        self.assertEqual(r.preco_modelo.decimal, p.c_B)

    def test_T14_invariancia_de_escala(self):
        base = B.analisar(PB('100', '1', '20'), Q('30', '20'))
        eq = B.equilibrio(PB('100', '1', '20'))
        for expoente in (-12, -6, 0, 6, 12):
            with self.subTest(expoente=expoente):
                fator = F(10)**expoente
                p = PB(f'100e{expoente}', '1', f'20e{expoente}')
                r = B.analisar(p, Q(f'30e{expoente}', f'20e{expoente}'))
                self.assertEqual(r.eh_melhor_resposta, base.eh_melhor_resposta)
                for novo, antigo in zip(r.melhores_respostas, base.melhores_respostas):
                    self.assertEqual(novo.exato, antigo.exato*fator)
                self.assertEqual(r.resultado.preco_modelo.exato, base.resultado.preco_modelo.exato*fator)
                self.assertEqual(r.resultado.lucros[0].exato, base.resultado.lucros[0].exato*fator**2)
                self.assertEqual(B.equilibrio(p).quantidades[0].exato, eq.quantidades[0].exato*fator)
                self.assertEqual(F(p.c_B)/F(p.a), F(1, 5))
                self.assertEqual(F(p.b)*r.resultado.quantidades[0].exato/F(p.a), F(3, 10))

    def test_T12_oraculo_decimal_200_semente_fixa(self):
        rng = random.Random(20261124)
        for i in range(200):
            valores = [str(rng.randint(1, 9999)) for _ in range(3)]
            qa, qb = (str(rng.randint(0, 9999)) for _ in range(2))
            p = PB(*valores)
            r = B.analisar(p, Q(qa, qb))
            with localcontext() as ctx:
                ctx.prec = 200
                a, b, c = map(D, valores)
                x, y = D(qa), D(qb)
                preco = max(D(0), a-b*(x+y))
                esperado = [x+y, preco, (preco-c)*x, (preco-c)*y,
                            max(D(0), (a-c-b*y)/(2*b)), max(D(0), (a-c-b*x)/(2*b)),
                            max(D(0), (a-c)/(3*b))]
                observados = [r.resultado.total, r.resultado.preco_modelo, *r.resultado.lucros,
                              *r.melhores_respostas, B.equilibrio(p).quantidades[0]]
                ctx.prec = 50
                ctx.rounding = ROUND_HALF_EVEN
                for observado, esperado_independente in zip(observados, esperado):
                    self.assertEqual(observado.decimal, +esperado_independente, (i, valores, qa, qb))
                # Condições independentes por ótimo da quadrática no trecho positivo.
                self.assertEqual(r.eh_melhor_resposta,
                                 (x == 0 and a-c-b*y <= 0 or x > 0 and 2*b*x+b*y == a-c,
                                  y == 0 and a-c-b*x <= 0 or y > 0 and 2*b*y+b*x == a-c))


class PoliticaTests(unittest.TestCase):
    def test_T11_preservacao_e_normalizacao(self):
        for texto in ('1000000000000.0000001', '5.000000000000000001', '0.12345678901234567890'):
            self.assertEqual(decimal_entrada(texto).as_tuple(), D(texto).as_tuple())
        self.assertEqual(decimal_entrada(' 0,12345678901234567890 '), D('0.12345678901234567890'))
        self.assertEqual(decimal_entrada('1.000000000000000000000'), 1)
        for texto in ('1.000000000000000001', '1.000000000000000002'):
            self.assertEqual(decimal_entrada(texto), D(texto))
        self.assertNotEqual(decimal_entrada('1.000000000000000001'), decimal_entrada('1.000000000000000002'))

    def test_T11_T22_tipos_formatos_precisao(self):
        for entrada in (0.1, float('nan'), 1, True, None, F(1, 3), '', '.', '-', '1e',
                        'NaN', 'sNaN', 'Infinity', '-Infinity', '1_000', '1,000.00', '1 000',
                        D('NaN'), D('Infinity'), '0.123456789012345678901'):
            with self.subTest(entrada=entrada), self.assertRaises(ErroEntrada):
                decimal_entrada(entrada)

    def test_dominios(self):
        for construtor, args in [(PA, ('0', '1')), (PA, ('1', '-1')),
                                 (PB, ('0', '1', '1')), (PB, ('1', '0', '1')),
                                 (PB, ('1', '1', '0')), (PB, ('1', '-1', '1')),
                                 (Q, ('-1', '0'))]:
            with self.subTest(args=args), self.assertRaises(ErroDominio):
                construtor(*args)
        for p in ('-0.1', '1.0000000000000000001'):
            with self.assertRaises(ErroDominio):
                A.expectativa(PA('10', '6'), p)

    def test_T15_T22_bordas_recursos_antes_de_fraction(self):
        for texto in ('1e-24', '9.9999999999999999999e24', '0', '-0', '1e+24'):
            self.assertEqual(decimal_entrada(texto), D(texto))
        externos = ('9.9999999999999999999e-25', '1e25', '1e-60', '1e-400', '1e999999999',
                    '0'*129, '1'*65, '0e81', D('0e-81'), D('1e1000000'), D('1'+'0'*65))
        with patch('modulo_04.politica_numerica.Fraction', side_effect=AssertionError('conversão prematura')):
            for texto in externos:
                with self.subTest(texto=str(texto)[:60]), self.assertRaises(LimiteOperacional):
                    decimal_entrada(texto)
            with self.assertRaises(LimiteOperacional):
                _fracao_limitada(D('1e1000000'))
        # Representações nas bordas de custo lexical, expoente e coeficiente.
        self.assertEqual(decimal_entrada(' '*127+'1'), 1)
        self.assertEqual(decimal_entrada('0e80'), 0)
        self.assertEqual(decimal_entrada('1'+'0'*63+'e-63'), 1)

    def test_T19_cancelamento_extremo_rejeitado_e_primitiva_exata(self):
        with self.assertRaises(LimiteOperacional):
            PB('3', '1', '1e-60')
        with self.assertRaises(LimiteOperacional):
            PA('1', '1e-60')
        a, c, b, q = map(_fracao_limitada, (D(3), D('1e-60'), D(1), D(1)))
        residuo = a-c-2*b*q-b*q
        self.assertEqual(residuo, F(-1, 10**60))
        self.assertEqual(_decimal_resultado(residuo), D('-1e-60'))
        self.assertEqual(_decimal_resultado(-c), D('-1e-60'))
        with localcontext() as ctx:
            ctx.prec = 50
            self.assertEqual(D(3)-D('1e-60')-2*D(1)-D(1), 0)

    def test_contexto_global_nao_interfere(self):
        with localcontext() as ctx:
            ctx.prec = 2
            ctx.rounding = ROUND_DOWN
            ctx.traps[Inexact] = True
            anterior = ctx.copy()
            r = B.equilibrio(PB('100', '1', '20'))
            self.assertEqual(r.quantidades[0].decimal, D('26.'+'6'*47+'7'))
            self.assertEqual(A.expectativa(PA('10', '6'), '0.60000000000000000001').investir.decimal, D('1e-19'))
            self.assertEqual(ctx.prec, anterior.prec)
            self.assertEqual(ctx.rounding, anterior.rounding)
            self.assertEqual(ctx.flags, anterior.flags)

    def test_independencia_de_interface(self):
        for arquivo in Path('modulo_04').glob('*.py'):
            raiz = ast.parse(arquivo.read_text(encoding='utf-8'))
            for no in ast.walk(raiz):
                nomes = [n.name for n in no.names] if isinstance(no, ast.Import) else [no.module or ''] if isinstance(no, ast.ImportFrom) else []
                self.assertFalse(any(n.startswith(('streamlit', 'plotly', 'modulo_02', 'modulo_03')) for n in nomes))


if __name__ == '__main__':
    unittest.main(verbosity=2)
