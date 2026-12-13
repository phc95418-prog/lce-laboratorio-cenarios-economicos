"""Validação ponta a ponta de Cournot em Chromium local, via DevTools Protocol."""

from statistics import median
from time import monotonic, sleep
from unittest.mock import patch
from xml.etree import ElementTree
import json
import sys

from PIL import Image

import testar_modulo04_navegador as roteiro
from testar_modulo04_navegador import arrastar, matriz, rotulo, seletor, verificar_graficos


PLANO = seletor(".st-key-m04_b_plano .js-plotly-plot")
RESULTADOS = seletor(".m04-b-resultados")
VISUALIZACAO = seletor(".st-key-m04_b_visualizacao button")
EDITOR = seletor(".st-key-m04_b_editor")
ABRIR_EDITOR = seletor(".st-key-m04_b_raiz .m04-alterar")
LATERAL = seletor('[data-testid="stSidebar"]')
ESCURO = "#222A35"


def campo(nome, nucleo="b"):
    return seletor(f".st-key-m04_{nucleo}_{nome}_texto input")


def digitar(n, chave, texto, *, sair=False, nucleo="b"):
    controle = campo(chave, nucleo)
    esperado = f"{controle}?.value === {json.dumps(texto)}"
    for _ in range(2):
        n.aguardar(f"!!{controle} && ![...document.querySelectorAll('[data-testid=stStatusWidget] button')]"
                   ".some(b => b.innerText === 'Stop')")
        n.js(f"{controle}.focus(); {controle}.select()")
        n.chamar("Input.insertText", text=texto)
        n.tecla("Tab", 9) if sair else n.tecla("Enter", 13)
        try:
            n.aguardar(esperado, tempo=3)
            return
        except AssertionError:
            # Um rerun anterior pode trocar o nó entre foco e digitação no CDP.
            continue
    n.aguardar(esperado)


def quantidades(n):
    return n.js(f"[{campo('q_A')}?.value, {campo('q_B')}?.value]")


def resultados(n, esperados):
    esperado = json.dumps(esperados, ensure_ascii=False, separators=(",", ":"))
    n.aguardar(f"JSON.stringify(Array.from({RESULTADOS}?.querySelectorAll('dd') || [], e => e.textContent))"
               f" === {json.dumps(esperado)}")


def tracos(n):
    return n.js(f"{PLANO}.data.map(t => t.name)")


def alternar(n, chave, ativar=True):
    controle = seletor(f".st-key-m04_b_{chave} input[role=switch]")
    n.aguardar("![...document.querySelectorAll('[data-testid=stStatusWidget] button')].some(b => b.innerText === 'Stop')")
    if n.js(f"{controle}.checked") != ativar:
        revisao = n.js(f"{PLANO}.layout.meta.revisao")
        n.js(f"{controle}.focus()")
        n.tecla(" ", 32, texto=" ")
        n.aguardar(f"{controle}?.checked === {json.dumps(ativar)} && {PLANO}?.layout?.meta?.revisao > {revisao}")


def modo(n, nome, gesto):
    rotulo_modo = rotulo(nome, '.st-key-m04_b_gesto [data-testid="stMarkdownContainer"] p')
    n.js(f"{rotulo_modo}.closest('label').querySelector('input').focus()")
    n.tecla(" ", 32, texto=" ")
    n.aguardar(f"{PLANO}?.layout?.dragmode === {json.dumps(gesto)}")


def painel(n, titulo):
    resumo = rotulo(titulo, "summary")
    n.aguardar(f"{resumo}?.closest('details')?.open === false")
    n.js(f"{resumo}.click()")
    n.aguardar(f"{resumo}?.closest('details')?.open === true")


def acao_lateral(n, titulo, concluir):
    caixa = seletor('[class*="st-key-m04_b_confirmar_"]')
    acao = rotulo(titulo)
    n.aguardar(f"!{caixa} && {LATERAL}?.getAttribute('data-collapsed') === 'false' && "
               f"{acao}?.getClientRects().length")
    n.js(f"{acao}.click()")
    n.aguardar(f"!!{caixa} && document.activeElement?.textContent === 'Cancelar'")
    botao = rotulo("Confirmar" if concluir else "Cancelar")
    n.js(f"{botao}.click()")
    n.aguardar(f"!{caixa}")


def topo(n):
    n.js("document.querySelector('[data-testid=stMain]').scrollTop=0")


def abrir_nucleo(n, letra):
    nome = {"A": "Coordenação Estratégica", "B": "Duopólio de Cournot"}[letra]
    botao = rotulo(nome, ".st-key-m04_navegacao button")
    raiz = seletor(f".st-key-m04_{letra.lower()}_raiz")
    n.aguardar(f"document.readyState === 'complete' && !!{botao} && !!document.querySelector('#m04-editor[role=dialog]')")
    n.js(f"{botao}.click()")
    n.aguardar(f"!!{raiz}")


def ponto(n, qa, qb):
    return n.js(f"""(() => {{
        const g = {PLANO};
        g.scrollIntoView({{block:'center', behavior:'instant'}});
        const l = g._fullLayout;
        const r = g.getBoundingClientRect();
        return [r.x + l.xaxis._offset + l.xaxis.d2p({qa}), r.y + l.yaxis._offset + l.yaxis.d2p({qb})];
    }})()""")


def clicar_ponto(n, qa, qb):
    x, y = ponto(n, qa, qb)
    assert n.js(f"{PLANO}.contains(document.elementFromPoint({x}, {y}))"), (x, y)
    for fase in ("mousePressed", "mouseReleased"):
        n.chamar("Input.dispatchMouseEvent", type=fase, x=x, y=y, button="left", clickCount=1)


def escala(n):
    return n.js(f"{PLANO}._fullLayout.xaxis.range")


def verificar_layout(n, desktop):
    n.aguardar(f"""(() => {{
        const p = document.querySelector('.st-key-m04_b_plano')?.getBoundingClientRect();
        const r = document.querySelector('.st-key-m04_b_indicadores')?.getBoundingClientRect();
        const main = document.querySelector('[data-testid=stMain]');
        if (!p || !r || main.scrollWidth > main.clientWidth + 1) return false;
        return { 'p.right <= r.left + 1 && Math.abs(p.top - r.top) < 2' if desktop else 'p.bottom <= r.top + 1' };
    }})()""")


def verificar_margens_svg(n, svg):
    fora = n.js(f"""(() => {{
        const teste = document.createElement('div');
        teste.style = 'position:fixed;left:-1200px;top:0;width:1050px;pointer-events:none';
        teste.innerHTML = {json.dumps(svg)};
        document.body.append(teste);
        const limites = teste.querySelector('svg').getBoundingClientRect();
        const textos = [...teste.querySelectorAll('.gtitle,.gtitle-subtitle,.xtitle,.ytitle,.legendtext')];
        const fora = textos.filter(e => {{
            const r = e.getBoundingClientRect();
            return r.left < limites.left || r.right > limites.right || r.top < limites.top || r.bottom > limites.bottom;
        }}).map(e => e.textContent);
        teste.remove();
        return fora;
    }})()""")
    assert not fora, fora


def exportar(n, saida):
    destino = saida / "exportacoes"
    destino.mkdir(exist_ok=True)
    n.chamar("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(destino.resolve()))
    n.clicar(seletor(".st-key-m04_b_exportar button"))
    n.aguardar("document.querySelectorAll('#m04-figura option').length === 3")
    nomes = {
        "Plano estratégico de Cournot": ("plano-estrategico-de-cournot", "Função de reação de A", "quantidade"),
        "Formação do preço e mercado": ("formacao-do-preco-e-mercado", "Demanda inversa", "produção total"),
        "Comparação dos lucros individuais": ("comparacao-dos-lucros-individuais", "Empresa A", "Lucro (unid. do modelo)"),
    }
    for titulo, (nome, legenda, eixo) in nomes.items():
        n.js(f"""document.querySelector('#m04-figura').value = [...document.querySelectorAll('#m04-figura option')]
               .find(o => o.textContent === {json.dumps(titulo)}).value""")
        for formato, tema in (("png", "claro"), ("svg", "escuro")):
            arquivo = destino / f"lce-m04-{nome}.{formato}"
            arquivo.unlink(missing_ok=True)
            n.js(f"document.querySelector('#m04-tema-exportacao').value = '{tema}'")
            n.clicar(seletor(f"#m04-exportacao [data-formato={formato}]"))
            n.texto(f"{formato.upper()} enviado aos downloads")
            limite = monotonic() + 8
            while not arquivo.exists() and monotonic() < limite:
                sleep(.08)
            assert arquivo.exists(), arquivo
            if formato == "png":
                with Image.open(arquivo) as imagem:
                    assert imagem.size == (1050, 640)
                    assert imagem.getpixel((0, 0))[:3] == (255, 255, 255)
                    assert len(imagem.getcolors(maxcolors=1_000_000)) > 25
                continue
            svg = ElementTree.parse(arquivo).getroot()
            ns = {"svg": "http://www.w3.org/2000/svg"}
            textos = " ".join("".join(e.itertext()) for e in svg.findall(".//svg:text", ns)).replace("\u200b", "")
            for esperado in (titulo, legenda, eixo, "a = 100", "b = 1", "Custo marginal comum (c) = 20", "Equilíbrio de Nash", "Escolha manual"):
                assert esperado in textos, (nome, esperado, textos)
            assert svg.attrib["width"] == "1050" and svg.attrib["height"] == "640"
            bruto = arquivo.read_text(encoding="utf-8")
            assert "rgb(34, 42, 53)" in bruto
            verificar_margens_svg(n, bruto)
            if nome.startswith("comparacao"):
                assert svg.findall(".//svg:pattern", ns)
                assert "−1.2k" in textos or "−1000" in textos or "−1.000" in textos
            else:
                assert len(svg.findall(".//svg:path[@class='point']", ns)) >= 2
    n.tecla("Escape", 27)
    print("Exportações (6): arquivos recebidos, SVG com parâmetros, eixos, legendas e símbolos; PNG com 1050×640.", flush=True)


def validar(n, url, saida):
    n.tamanho(1440, 1060)
    n.chamar("Page.navigate", url=url)
    n.texto("Coordenação estratégica")
    n.clicar(seletor('button[aria-label="Abrir ações da investigação"]'))
    n.aguardar(f"{LATERAL}?.getAttribute('data-collapsed') === 'false'")
    inicio = monotonic()
    abrir_nucleo(n, "B")
    resultados(n, ["50", "50", "900", "600"])
    n.aguardar(f"{PLANO}?._fullLayout && window.Plotly?.toImage && {EDITOR}?.getAttribute('role') === 'dialog'"
               " && document.documentElement.hasAttribute('data-m04-selecao')")
    print(f"Entrada B a partir de A até indicadores e plano: {1000*(monotonic()-inicio):.0f} ms.", flush=True)
    assert quantidades(n) == ["30", "20"]
    assert tracos(n) == ["Função de reação de A", "Função de reação de B", "Escolha manual"]
    assert n.js(f"{LATERAL}.getAttribute('data-collapsed') === 'true' && !document.querySelector('.st-key-m04_b_raiz details[open]')")
    verificar_layout(n, True)
    verificar_graficos(n, 1)
    arvore = n.chamar("Accessibility.getFullAXTree")["nodes"]
    acessiveis = [no.get("name", {}).get("value", "") for no in arvore if not no.get("ignored")]
    assert any("Plano estratégico de Cournot" in nome for nome in acessiveis)
    assert any("Produção de A" in nome for nome in acessiveis)
    topo(n)
    n.captura(saida / "01-inicial-1440.png")

    n.clicar(seletor('button[aria-label="Abrir ações da investigação"]'))
    n.texto("Hipóteses do modelo")
    verificar_layout(n, True)
    topo(n)
    n.captura(saida / "02-lateral-1440.png")
    n.clicar(seletor('button[aria-label="Fechar ações da investigação"]'))
    n.clicar(ABRIR_EDITOR)
    n.aguardar(f"{EDITOR}?.hasAttribute('data-aberto') && document.activeElement?.classList.contains('m04-mover')")
    posicao = n.js(f"{EDITOR}.getBoundingClientRect().left")
    n.tecla("ArrowLeft", 37)
    assert n.js(f"{EDITOR}.getBoundingClientRect().left") < posicao
    digitar(n, "a", "110")
    resultados(n, ["50", "60", "1.200", "800"])
    assert quantidades(n) == ["30", "20"]
    digitar(n, "a", "100", sair=True)
    resultados(n, ["50", "50", "900", "600"])
    topo(n)
    n.captura(saida / "03-editor-e-resultados.png")
    n.js(f"{campo('a')}.focus()")
    n.tecla("Escape", 27)
    n.aguardar(f"document.activeElement === {ABRIR_EDITOR} && {EDITOR}?.hasAttribute('data-aberto') === false")

    inicio = monotonic()
    clicar_ponto(n, 42, 24)
    n.aguardar(f"Number({campo('q_A')}?.value.replace(',', '.')) > 41 && "
               f"Number({campo('q_B')}?.value.replace(',', '.')) > 23")
    print(f"Seleção por ponteiro até sincronização do campo: {1000*(monotonic()-inicio):.0f} ms.", flush=True)
    escolhido = [float(v.replace(",", ".")) for v in quantidades(n)]
    assert all(abs(v - esperado) <= .21 for v, esperado in zip(escolhido, (42, 24))), escolhido
    n.aguardar(f"{PLANO}?.data?.at(-1).x[0] === {escolhido[0]} && {PLANO}?.data?.at(-1).y[0] === {escolhido[1]}")
    assert n.js(f"[...document.querySelectorAll('.st-key-m04_b_quantidades input[type=range]')].map(e => Number(e.value))") == [round(v*10) for v in escolhido]
    print(f"Seleção para alvo gráfico (42;24), marcador e campos {escolhido}, sliders na malha de 0,1.", flush=True)
    topo(n)
    n.captura(saida / "04-selecao-no-plano.png")

    preciso = "30,123456789012345678"
    digitar(n, "q_A", preciso)
    n.texto("entre passos da malha")
    digitar(n, "q_B", "20")
    assert quantidades(n) == [preciso, "20"]
    digitar(n, "q_B", "1e25")
    n.texto("Limite operacional")
    n.aguardar(f"{PLANO}?.data?.at(-1).y[0] === 20")
    slider = seletor('[class*="st-key-m04_b_q_A_malha_"] input[type="range"]')
    n.js(f"{slider}.focus()")
    n.tecla("ArrowRight", 39)
    n.aguardar(f"{campo('q_A')}?.value === '30,2'")
    digitar(n, "q_A", "30")
    digitar(n, "q_B", "20")
    resultados(n, ["50", "50", "900", "600"])

    n.clicar(VISUALIZACAO)
    alternar(n, "resposta_A")
    n.texto("Coincidência exata")
    assert "Melhor resposta de B" not in tracos(n)
    alternar(n, "resposta_B")
    n.aguardar(f"{PLANO}?.data?.some(t => t.name === 'Melhor resposta de B')")
    alternar(n, "reacoes", False)
    n.aguardar(f"{PLANO}?.data?.some(t => t.name.includes('reação')) === false")
    assert "Melhor resposta de A" in tracos(n)
    alternar(n, "reacoes")
    n.aguardar(f"{PLANO}?.data?.some(t => t.name === 'Função de reação de A')")
    alternar(n, "nash")
    n.texto("Equilíbrio de Nash e comparação")
    n.tecla("Escape", 27)
    assert quantidades(n) == ["30", "20"]
    painel(n, "Melhores respostas condicionais")
    n.texto("Ausente · já em melhor resposta")
    n.texto("Presente")
    painel(n, "Equilíbrio de Nash e comparação")
    n.texto("Equilíbrio menos escolha")
    painel(n, "Formação do preço e mercado")
    consulta = rotulo('Consultar valores exatos', 'summary')
    n.aguardar(f'!!{consulta}')
    n.js(f'{consulta}.click()')
    n.texto("80/3")
    verificar_graficos(n, 3)
    n.js(f"{PLANO}.scrollIntoView({{block:'center'}})")
    n.captura(saida / "05-camadas-e-nash.png")
    n.js("document.querySelector('[aria-label=\"Comparação com o equilíbrio\"]').scrollIntoView({block:'center'})")
    n.captura(saida / "06-comparacao-e-incentivos.png")

    n.clicar(VISUALIZACAO)
    modo(n, "Zoom por região", "zoom")
    n.tecla("Escape", 27)
    antes = escala(n)
    x, y = ponto(n, 10, 55)
    a, b = ponto(n, 58, 12)
    arrastar(n, x, y, a-x, b-y)
    n.aguardar(f"{PLANO}?._fullLayout?.xaxis.range[1] - {PLANO}?._fullLayout?.xaxis.range[0] < 65")
    depois = escala(n)
    assert antes != depois and quantidades(n) == ["30", "20"], (antes, depois, quantidades(n))
    n.clicar(VISUALIZACAO)
    modo(n, "Deslocar", "pan")
    n.tecla("Escape", 27)
    n.aguardar(f"Math.abs({PLANO}?._fullLayout?.xaxis.range[0] - {depois[0]}) < 0.1")
    x, y = ponto(n, 30, 30)
    arrastar(n, x, y, -24, 15)
    n.aguardar(f"Math.abs({PLANO}?._fullLayout?.xaxis.range[0] - {depois[0]}) > 1")
    deslocado = escala(n)
    assert abs((depois[1] - depois[0]) - (deslocado[1] - deslocado[0])) < .4
    assert quantidades(n) == ["30", "20"]
    n.clicar(VISUALIZACAO)
    n.clicar(rotulo("Enquadrar todos"))
    n.aguardar(f"Math.abs({PLANO}?._fullLayout?.xaxis.range[0] - ({antes[0]})) < 0.01")
    modo(n, "Selecionar combinação", False)
    n.tecla("Escape", 27)
    print("T06/T07/T17/T20: seleção pelo plano, texto, slider por teclado, camadas, zoom, deslocamento e enquadramento.", flush=True)

    digitar(n, "q_A", "60")
    digitar(n, "q_B", "50")
    resultados(n, ["110", "0", "−1.200", "−1.000"])
    n.texto("receita nula e custos incorridos")
    mercado = seletor('.st-key-m04_b_raiz [class*="st-key-m04_b_grafico_mercado_"] .js-plotly-plot')
    lucros = seletor('.st-key-m04_b_raiz [class*="st-key-m04_b_grafico_lucros_"] .js-plotly-plot')
    n.aguardar(f"{mercado}?.data?.at(-1).x[0] === 110 && {mercado}?.data?.at(-1).y[0] === 0")
    n.aguardar(f"{lucros}?.data?.[0].y[0] === -1200 && {lucros}?.data?.[1].marker.pattern.shape === '/'")
    n.js(f"{mercado}.scrollIntoView({{block:'center'}})")
    n.captura(saida / "07-mercado-demanda-truncada.png")
    n.js(f"{lucros}.scrollIntoView({{block:'center'}})")
    n.captura(saida / "08-lucros-e-prejuizos.png")
    exportar(n, saida)

    tempos = []
    for q, p in (("49", "0"), ("30", "10"), ("20", "20"), ("25", "15"), ("21", "19")):
        inicio = monotonic()
        digitar(n, "q_B", q)
        n.aguardar(f"{RESULTADOS}?.querySelectorAll('dd')[1]?.textContent === '{p}' && {mercado}?.data?.at(-1).x[0] === {60+int(q)}")
        tempos.append(1000 * (monotonic() - inicio))
    print("Cinco edições com três figuras abertas até atualização do mercado "
          f"(ms), amostras {[round(t) for t in tempos]}, mediana {median(tempos):.0f}, máximo {max(tempos):.0f}.", flush=True)
    heap = n.js("performance.memory?.usedJSHeapSize")
    if heap:
        print(f"Heap JavaScript informado pelo Chrome, com três figuras: {heap / 2**20:.1f} MiB.", flush=True)

    n.clicar(ABRIR_EDITOR)
    digitar(n, "a", "20")
    n.tecla("Escape", 27)
    digitar(n, "q_A", "0")
    digitar(n, "q_B", "0")
    resultados(n, ["0", "20", "0", "0"])
    n.texto("sem transações")
    n.aguardar(f"{PLANO}?.data?.filter(t=>t.mode==='markers').every(t=>t.x[0]===0&&t.y[0]===0)")
    n.aguardar(f"{PLANO}?.data?.[0].x.every(x=>x===0) && {PLANO}?.data?.[1].y.every(y=>y===0)")
    n.clicar(seletor(".st-key-m04_b_configuracoes button"))
    n.clicar(rotulo("Escuro", '[data-testid="stRadio"] p'))
    n.aguardar(f"document.documentElement.dataset.m04Tema === 'escuro' && {PLANO}?.layout?.plot_bgcolor === '{ESCURO}'")
    assert n.js("[...document.querySelectorAll('.st-key-m04_navegacao button')].every(b => "
                "getComputedStyle(b).backgroundColor !== 'rgb(255, 255, 255)')")
    assert n.js("getComputedStyle(document.querySelector('.st-key-m04_navegacao button[data-selected=true]')).borderTopColor"
                " === 'rgb(145, 184, 215)'")
    n.tecla("Escape", 27)
    topo(n)
    n.captura(saida / "09-escuro-e-equilibrio-na-origem.png")

    abrir_nucleo(n, "A")
    n.aguardar(f"{LATERAL}?.getAttribute('data-collapsed') === 'false'")
    n.clicar(matriz("atual", "II"))
    n.clicar(seletor(".st-key-m04_a_nash label"))
    n.aguardar(f"{matriz('atual','II')}?.innerText.includes('Nash')")
    n.captura(saida / "10-nucleo-a-estado-independente.png")
    abrir_nucleo(n, "B")
    resultados(n, ["0", "20", "0", "0"])
    assert quantidades(n) == ["0", "0"]
    n.aguardar(f"{PLANO}?.data?.some(t=>t.name==='Equilíbrio de Nash')")
    n.aguardar("!!document.querySelector('[aria-label=\"Comparação com o equilíbrio\"]')")
    n.tamanho(390, 900, toque=True)
    verificar_layout(n, False)
    verificar_graficos(n, 3)
    topo(n)
    n.captura(saida / "11-tela-estreita-390.png")
    n.js(f"{RESULTADOS}.scrollIntoView({{block:'center'}})")
    n.captura(saida / "12-resultados-empilhados-390.png")
    n.clicar(ABRIR_EDITOR, toque=True)
    n.aguardar(f"{EDITOR}?.hasAttribute('data-aberto') && {EDITOR}.getBoundingClientRect().bottom <= innerHeight")
    n.tecla("Escape", 27)
    n.aguardar(f"{EDITOR}?.hasAttribute('data-aberto') === false")
    n.clicar(seletor('button[aria-label="Abrir ações da investigação"]'), toque=True)
    acao_lateral(n, "Reiniciar investigação", False)
    resultados(n, ["0", "20", "0", "0"])
    n.js(f"{rotulo('Restaurar parâmetros econômicos')}.click()")
    resultados(n, ["0", "100", "0", "0"])
    assert "Equilíbrio de Nash" in tracos(n)
    acao_lateral(n, "Reiniciar investigação", True)
    n.aguardar(f"{LATERAL}?.getAttribute('data-collapsed') === 'true' && {PLANO}?.data?.some(t=>t.name==='Equilíbrio de Nash') === false")
    assert quantidades(n) == ["30", "20"]
    assert n.js("document.documentElement.dataset.m04Tema === 'escuro'")
    abrir_nucleo(n, "A")
    n.aguardar(f"{matriz('atual','II')}?.innerText.includes('Nash')")
    assert not n.js("document.querySelector('[data-testid=stException]')")
    print("T08/T10/T16/T17: produção nula, tema escuro, navegação A/B, restauração, reinício e largura 390 px.", flush=True)


def validar_zoom(n, url, saida):
    """Executa o zoom em um perfil novo, sem carregar a lateral da sessão anterior."""
    n.tamanho(1440, 1060)
    n.chamar("Page.navigate", url="chrome://settings/appearance")
    n.aguardar("typeof globalThis.chrome?.settingsPrivate?.setDefaultZoom === 'function'")
    n.js("chrome.settingsPrivate.setDefaultZoom(2)")
    assert n.js("new Promise(resolve => chrome.settingsPrivate.getDefaultZoom(resolve))") == 2
    n.chamar("Page.navigate", url=url)
    n.aguardar("devicePixelRatio === 2 && innerWidth === 720")
    abrir_nucleo(n, "B")
    verificar_layout(n, False)
    verificar_graficos(n, 1)
    digitar(n, "q_A", "33,25")
    n.texto("entre passos da malha")
    assert quantidades(n) == ["33,25", "20"]
    topo(n)
    n.captura(saida / "13-zoom-nativo-200.png")
    assert not n.js("document.querySelector('[data-testid=stException]')")
    print("Zoom nativo 200%: 720 CSS px, edição decimal e composição empilhada sem rolagem horizontal.", flush=True)


if __name__ == "__main__":
    # Compartilha o lançamento do Chrome e o transporte já exercitados no roteiro A.
    rotina = validar
    if "--zoom" in sys.argv:
        sys.argv.remove("--zoom")
        rotina = validar_zoom
    with patch.object(roteiro, "validar", rotina), patch.object(roteiro, "__doc__", __doc__):
        roteiro.main()
