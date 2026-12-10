# Motor econômico do Módulo 04

Etapa 1 implementada em 24/11/2026. As evidências abaixo sustentam a avaliação
dos aspectos de motor do Gate 1. A aprovação do Gate permanece a cargo do usuário.

## Base e arquivos

Worktree local de desenvolvimento, branch
`codex/modulo-04-nucleo`, commit de origem
`ec92a3da5124e6d96f5d1b03548be1a115072271`. Base e checkout limpo confirmados
antes da implementação. Python compartilhado: 3.13.16, AMD64, em
`..\LCE_Codex\.venv\Scripts\python.exe`. Apenas biblioteca padrão.

Arquivos novos:

- `modulo_04/__init__.py`: exportações públicas.
- `modulo_04/politica_numerica.py`: parser, domínios, erros e proteção numérica.
- `modulo_04/contratos.py`: parâmetros, quantidades e resultados imutáveis.
- `modulo_04/coordenacao.py`: Núcleo A e contrato puro de comparação.
- `modulo_04/cournot.py`: Núcleo B, equilíbrio analítico e geometria das reações.
- `testar_modulo04_nucleo.py`: suíte determinística de regressão.
- `testar_modulo04_envelope.py`: sonda dirigida, oráculos e métricas.
- `modulo_04/evidencias_unittest.txt`: log da execução final da suíte.
- `modulo_04/evidencias_gate1.json`: entradas, valores exatos, esperados/observados
  Decimal(50), classificações, erros e métricas da sonda.
- `modulo_04/README.md`: contratos e relatório desta entrega.

Nenhum arquivo rastreado preexistente foi alterado. Não houve instalação ou
atualização de dependências, alterações em outros worktrees, commits, push,
interface, gráficos ou integração ao roteador.

## Referências consultadas

Os três DOCX foram lidos integralmente por extração dos parágrafos OOXML,
incluindo as fórmulas textuais e os cenários do plano. Não foram encontradas
revisões rastreadas. Suas ressalvas de autorização não substituem a autorização
específica da Etapa 1 dada no pedido. Requisitos de widgets e gráficos ficam
para etapas posteriores. Arquivos originais em um diretório local de evidências:

| Referência | SHA256 |
| --- | --- |
| Especificação Funcional e Critérios de Aceitação v0.2 (21-11-2026) | `9E7CD25B5AFA021AA1F8D012E830D70C676520164EFC2858BF821C18B0A1F0B2` |
| Plano de Validação Técnica v0.2 (24-11-2026) | `B687A44B51CC25925F129114DD9A5D08B651D5058F166EBB236AF6CE91E39746` |
| Política Numérica v1.1 (24-11-2026) | `F5F310CF830A94E6FB75A7517EB1D5FA7899D74F3D73D461B01F7783C2D82984` |

## Contratos e decisões numéricas

Entradas públicas são `str` ou `Decimal`. Float, int, bool, Fraction e demais
tipos são rejeitados explicitamente; inteiros econômicos devem ser informados
como texto, por exemplo `"10"`. Vírgula decimal, notação científica e espaços
externos são aceitos. Separadores de milhares, sublinhados, edição incompleta,
NaN e infinitos são rejeitados. O texto não passa por representação binária.
O Decimal conserva o valor e sua tupla de representação; não se usa normalize.
Até 20 significativos, desconsiderando zeros iniciais e zeros finais redutíveis;
não há arredondamento da entrada. Assim, `1.000...000` é redutível a um
significativo, enquanto um 21º algarismo não redutível causa erro.

`ErroEntrada` identifica formato, precisão, finitude e tipo; `ErroDominio`
identifica domínio econômico; `LimiteOperacional` identifica recursos ou envelope.
O domínio econômico permanece o do pedido. Não há restrição conjunta de produção.

As entradas validadas são convertidas diretamente em Fraction. Todas as fórmulas
econômicas, inclusive pagamentos, lucros, fronteiras e condições de equilíbrio,
são formadas exatamente a partir dos operandos originais. Isso protege também
expressões com cancelamento. `Valor.exato` conserva o racional; `Valor.decimal`
converte uma única vez em contexto local com precisão 50 e ROUND_HALF_EVEN.
Não há tolerância de classificação nem categoria de quase equilíbrio.

Resultados derivados não passam novamente pelo parser de entrada: podem ter
mais de 20 dígitos, magnitudes fora do envelope de entrada e denominadores
periódicos. Não se deve reconstruir lucros a partir do preço já arredondado,
nem determinar equilíbrio manual comparando a uma divisão arredondada.
Contexto global, flags e traps do chamador são preservados.

Parâmetros e quantidades são dataclasses frozen, validadas na construção.
`CenarioA` guarda ações e crença compartilhadas, e referência composta apenas
de G e c_A. Fixar/substituir/encerrar referência retorna novo objeto; `replace`
valida alterações atomicamente. Falhas preservam a instância anterior. Não se
implementam armazenamento de sessão, visibilidade ou navegação nesta etapa.

Núcleo A retorna todos os pagamentos e melhores respostas, equilíbrios puros
estritos/fracos, limiar de crença (inclusive >1), misto interior ou None,
dominância em risco no domínio aplicável e comparação de Pareto. A crença não
é sobrescrita pelo equilíbrio misto. Risco não é previsão de seleção.

Núcleo B retorna quantidades, total, preço do modelo, lucros, fronteira exata
de preço, ausência de produção, melhores respostas, condições manuais e
marcadores condicionais independentes. Equilíbrio calculado é objeto analítico
separado. `reacoes` fornece intercepto, limiar do raio nulo e existência do
trecho positivo; a docstring define a geometria nos eixos (q_A,q_B).
Em Q=0, preço_modelo=a é identificado como intercepto sem transação. Produções
acima do intercepto são hipotéticas: preço zero e custos incorridos não
demonstram venda efetiva.

Exemplo de uso:

```python
from modulo_04 import ParametrosB, Quantidades, cournot

p = ParametrosB("100", "1", "20")
manual = cournot.analisar(p, Quantidades("26.67", "26.67"))
assert manual.eh_equilibrio is False
calculado = cournot.equilibrio(p)
assert str(calculado.quantidades[0].exato) == "80/3"
```

## Envelope operacional preliminar

Entrada não nula: `1e-24 <= abs(x) < 1e25`, adicionalmente sujeita ao domínio
de cada campo (inclusive p<=1). Zero é admitido onde economicamente permitido.
Os limites são operacionais e explícitos; não alteram o domínio matemático e
não homologam limites de campos, sliders ou gráficos futuros.

Proteções aplicadas antes de Fraction:

- Texto original de até 128 caracteres, incluindo espaços externos.
- Mantissa textual e coeficiente Decimal de até 64 dígitos.
- Expoente textual e expoente da tupla Decimal em [-80,80].
- Até 20 significativos e expoente ajustado entre -24 e 24 para não nulos.
- A primitiva racional interna limita coeficiente e expoente a 128 antes da
  conversão. Serve também ao ensaio isolado de 1e-60; não é porta de entrada
  de parâmetros econômicos nem opção para desabilitar seu envelope.
- Resultados racionais são limitados a 4096 bits por numerador/denominador
  antes da conversão Decimal. As fórmulas têm número fixo de operações sobre
  operandos previamente limitados; não há potências livres, laços dependentes
  de expoente ou conversão de entradas arbitrárias em Fraction.

Justificativa: a faixa permite testar os cinco fatores de escala do plano
sobre o cenário-base, ambos os extremos e combinações fortemente assimétricas.
As 432 combinações de borda/interior de Cournot são o produto cartesiano de
{1e-24,1,9.9999999999999999999e24} para a,b,c_B e desses valores mais zero
para q_A,q_B. Somam-se 36 casos de crença nas bordas. O oráculo Decimal(240),
independente das funções do motor, verifica condições analíticas e resultados
arredondados a 50 dígitos. Não houve não finitos, perda de sinal ou divergência.
A sonda confronta rejeições imediatamente abaixo/acima das magnitudes e
expoentes/representações excessivos. A suíte verifica, com mock, que rejeições
ocorrem antes de Fraction. O primeiro modo de falha externo é erro operacional
explícito, sem saturação ou substituição por zero.

Execução registrada: duração total da sonda 1,045 s, mediana do motor 0,943 ms,
máximo 6,036 ms; pico tracemalloc 943.661 bytes. Medidas locais, com overhead
de instrumentação; memória inclui oráculos e registros, e não inclui todo o
RSS do processo. Não constituem orçamento homologado de desempenho.

## Testes e resultados

Comandos PowerShell, a partir do worktree:

```powershell
& '../LCE_Codex/.venv/Scripts/python.exe' -m unittest -v testar_modulo04_nucleo
& '../LCE_Codex/.venv/Scripts/python.exe' testar_modulo04_envelope.py
git diff --check
git status --short
```

Para renovar os arquivos de evidências:

```powershell
& '../LCE_Codex/.venv/Scripts/python.exe' -m unittest -v testar_modulo04_nucleo 2>&1 |
    Tee-Object -FilePath modulo_04/evidencias_unittest.txt
& '../LCE_Codex/.venv/Scripts/python.exe' testar_modulo04_envelope.py |
    Set-Content -Encoding utf8 modulo_04/evidencias_gate1.json
```

Esperado: nenhuma falha, classificações analíticas corretas, erro zero frente
ao oráculo arredondado a 50 e rejeições explícitas. Observado: **22 testes OK
em 0,086 s**, incluindo 200 casos determinísticos com semente 20261124;
**468 cenários dirigidos e 3.060 verificações derivadas sem divergência**.
Erro absoluto máximo frente à referência de 240 dígitos aproximadamente
0,0333333 (em resultados de grande magnitude); relativo máximo aproximadamente
1,0000000001e-50. Erro frente à referência arredondada a 50: zero.
Esses erros medem resultados derivados; classificações não usam aproximações.

| Cenários do plano | Evidência e resultado observado |
| --- | --- |
| T01–T03 | Todos os quatro perfis em c=0,6,10,12; matriz explícita e desvios unilaterais como oráculo; todos os empates e tipos de equilíbrio corretos. |
| T02, T18 | Crenças vizinhas, 35×0,01−0,35=0 e misto exato 1/3; aproximações manuais de 1/3 não produzem indiferença falsa. |
| T04 | Risco invertido, empate e vizinhos de 5; Pareto estrito, pagamentos iguais e comparação inversa. |
| T06 | BR=(30,25), marcadores (30,20)/(30,25), P=50, lucros (900,600), somente A responde otimamente. |
| T07 | q*=80/3, P*=140/3, lucros*=6400/9; manual 26,67 não é equilíbrio, manual (20,20) com a=80 é. |
| T08–T09 | Origem para a<=c, equilíbrio positivo imediatamente acima; BR positiva abaixo de 80, nula em/acima de 80; dados dos raios corretos. |
| T10 | Preço zero e lucros (-1200,-1000) em (60,50); origem identificada como intercepto; fronteira e vizinhos de Q=100 corretos. |
| T11–T12 | Precisão textual, vírgula, 21º dígito não redutível rejeitado; resultados verificados com referência independente Decimal(200)/240; sem dependência do contexto global. |
| T14–T15 | Cinco fatores de escala; quantidades/preços escalam por λ, lucros por λ²; extremos, assimetrias e quantidades sem teto conjunto. |
| T19 | a=3,c=1e-60 rejeitado operacionalmente; primitiva isolada conserva resíduo -1e-60. Caso admitido a=1e19,b=1e-24,c=9999999999999999999,q=(1e24,1e-24) conserva lucros -1e-24 e -1e-72, embora preço arredondado coincida com c. |
| T22 | Tipos, formatos, recursos e domínios rejeitados; objetos anteriores e referência preservados após tentativa inválida. |
| Contratos de estado/referência | Congelamento só dos parâmetros, ações/crença compartilhadas, substituição/remoção explícitas; nenhuma mutação das escolhas. |

Os oráculos incluem números racionais explícitos para os casos críticos,
comparação de desvios na matriz de pagamentos e cálculo independente em
precisão maior. A sonda registra por caso entradas textuais, esperado,
observado exato e decimal, condições manuais e decisão. A campanha completa
do Gate 0 não foi repetida. Teste AST confirma ausência de imports de
Streamlit/Plotly e dos núcleos anteriores.

## Falhas, limites e avaliação do Gate 1

A primeira execução encontrou uma expectativa de teste que truncava 80/3;
foi corrigida para ROUND_HALF_EVEN. Não há falhas conhecidas na execução final.
As garantias de preservação de estado desta etapa são de contratos imutáveis;
transporte em widgets, armazenamento de sessão, recuperação visual e navegação
ainda dependem da Etapa 2. Normalização, projeção gráfica, acessibilidade,
responsividade e integração não foram implementadas ou avaliadas.

Há evidências favoráveis para todos os critérios de motor atribuídos ao Gate 1:
base confirmada, oráculos satisfeitos, sinais e igualdades exatos, derivados
consistentes, rejeições explícitas, envelope preliminar fundamentado e
independência de interface. O envelope está apoiado em ensaios dirigidos,
não em exploração exaustiva de todos os decimais possíveis. A expansão além
dele exige nova validação; 1e-60 permanece fora do contrato público.
A decisão de aprovação do Gate 1 está pendente de revisão do usuário.
Nenhuma atividade da Etapa 2 foi iniciada.
