"""Sonda dirigida do envelope candidato, não repetição da campanha Gate 0.

Emite JSON com ambiente, entradas, oráculos, erros e métricas locais.
Executar diretamente; redirecionar stdout para modulo_04/evidencias_gate1.json.
Latência inclui overhead de tracemalloc; não é orçamento de interface.
"""

from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext
from itertools import product
import json
import platform
import statistics
import subprocess
import sys
import time
import tracemalloc

from modulo_04 import ParametrosA, ParametrosB, Quantidades, LimiteOperacional, decimal_entrada
from modulo_04 import coordenacao as A, cournot as B


def executar():
    positivos = ('1e-24', '1', '9.9999999999999999999e24')
    quantidades = ('0',) + positivos
    latencias = []
    registros = []
    max_abs = D(0)
    max_rel = D(0)
    tracemalloc.start()
    inicio = time.perf_counter()
    for textos in product(positivos, positivos, positivos, quantidades, quantidades):
        t0 = time.perf_counter()
        p = ParametrosB(*textos[:3])
        r = B.analisar(p, Quantidades(*textos[3:]))
        eq = B.equilibrio(p)
        latencias.append(time.perf_counter() - t0)
        with localcontext() as ctx:
            ctx.prec = 240
            ctx.rounding = ROUND_HALF_EVEN
            a, b, c, qa, qb = map(D, textos)
            total = qa + qb
            preco = max(D(0), a - b*total)
            lucros = ((preco-c)*qa, (preco-c)*qb)
            ra, rb = max(D(0), (a-c-b*qb)/(2*b)), max(D(0), (a-c-b*qa)/(2*b))
            qe = max(D(0), (a-c)/(3*b))
            melhores = (qa == 0 and a-c-b*qb <= 0 or qa > 0 and 2*b*qa+b*qb == a-c,
                        qb == 0 and a-c-b*qa <= 0 or qb > 0 and 2*b*qb+b*qa == a-c)
            assert r.eh_melhor_resposta == melhores, textos
            observados = (r.resultado.total, r.resultado.preco_modelo, *r.resultado.lucros,
                          *r.melhores_respostas, eq.quantidades[0])
            esperados = (total, preco, *lucros, ra, rb, qe)
            for observado, esperado in zip(observados, esperados):
                ctx.prec = 50
                esperado50 = +esperado
                ctx.prec = 240
                assert observado.decimal == esperado50, (textos, observado, esperado50)
                erro = abs(observado.decimal-esperado)
                max_abs = max(max_abs, erro)
                if esperado:
                    max_rel = max(max_rel, erro/abs(esperado))
                assert (observado.decimal > 0)-(observado.decimal < 0) == (esperado > 0)-(esperado < 0)
            registros.append({'entradas': dict(zip(('a', 'b', 'c_B', 'q_A', 'q_B'), textos)),
                              'esperado_decimal50': [str(v) for v in map(lambda x: arredondar(x), esperados)],
                              'observado_exato': [str(v.exato) for v in observados],
                              'observado_decimal50': [str(v.decimal) for v in observados],
                              'melhores_respostas': list(melhores), 'equilibrio_manual': r.eh_equilibrio})
    casos_a = 0
    for G, c, crenca in product(positivos, quantidades, ('0', '0.5', '1')):
        resultado = A.expectativa(ParametrosA(G, c), crenca)
        with localcontext() as ctx:
            ctx.prec = 240
            esperado = D(crenca)*D(G)-D(c)
            respostas = ('I',) if esperado > 0 else ('N',) if esperado < 0 else ('I', 'N')
            assert resultado.melhores_respostas == respostas
            assert resultado.investir.decimal == arredondar(esperado)
        casos_a += 1
    rejeicoes = []
    for texto in ('9.9999999999999999999e-25', '1e25', '1e-60', '1e-400', '1e999999999', '0'*129):
        t0 = time.perf_counter()
        try:
            decimal_entrada(texto)
        except LimiteOperacional as exc:
            rejeicoes.append({'entrada': texto, 'erro': str(exc), 'segundos': time.perf_counter()-t0})
        else:
            raise AssertionError(('rejeição esperada', texto))
    duracao = time.perf_counter()-inicio
    atual, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {'python': sys.version, 'executavel': sys.executable, 'plataforma': platform.platform(),
            'branch': subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip(),
            'commit_origem': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
            'envelope': 'zero ou 1e-24 <= abs(x) < 1e25; demais limites no README',
            'oraculo': 'Decimal(240) independente, arredondado uma vez com HALF_EVEN a 50; sinais e condições analíticas em 240',
            'casos_cournot': len(registros), 'casos_coordenacao': casos_a,
            'operacoes_derivadas_conferidas': 7*len(registros)+casos_a,
            'divergencias': 0, 'duracao_total_segundos': duracao,
            'latencia_motor_mediana_segundos': statistics.median(latencias),
            'latencia_motor_max_segundos': max(latencias),
            'pico_tracemalloc_bytes_inclui_oraculos_e_registros': pico,
            'erro_absoluto_max_vs_240': str(max_abs), 'erro_relativo_max_vs_240': str(max_rel),
            'erro_vs_oraculo_arredondado_50': '0', 'rejeicoes': rejeicoes, 'registros': registros}


def arredondar(valor):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_EVEN
        return +valor


if __name__ == '__main__':
    print(json.dumps(executar(), ensure_ascii=True, indent=2))
