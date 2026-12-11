"""Verificação do Núcleo A em Chromium instalado, via Chrome DevTools Protocol."""

import argparse
from base64 import b64decode
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.request import urlopen

from websockets.sync.client import connect


class Navegador:
    def __init__(self, socket):
        self.socket = socket
        self.pedido = 0

    def chamar(self, metodo, **params):
        self.pedido += 1
        self.socket.send(json.dumps(dict(id=self.pedido, method=metodo, params=params)))
        while True:
            resposta = json.loads(self.socket.recv(timeout=10))
            if resposta.get("id") == self.pedido:
                if "error" in resposta:
                    raise AssertionError(resposta["error"])
                return resposta["result"]

    def js(self, expressao):
        resultado = self.chamar("Runtime.evaluate", expression=expressao,
                                returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in resultado:
            raise AssertionError(resultado["exceptionDetails"])
        return resultado["result"].get("value")

    def aguardar(self, expressao, tempo=12):
        limite = monotonic() + tempo
        while monotonic() < limite:
            valor = self.js(expressao)
            if valor:
                return valor
            sleep(.06)
        raise AssertionError(f"Condição ausente: {expressao}\n{self.js('document.body.innerText')}")

    def texto(self, texto):
        return self.aguardar(f"document.body?.innerText.includes({json.dumps(texto)})")

    def tamanho(self, largura, altura, *, toque=False):
        self.chamar("Emulation.setDeviceMetricsOverride", width=largura, height=altura,
                    deviceScaleFactor=1, mobile=False)
        self.chamar("Emulation.setTouchEmulationEnabled", enabled=toque)

    def clicar(self, elemento, *, toque=False):
        x, y = self.aguardar(
            f"""(() => {{
                const alvo = {elemento};
                if (!alvo || alvo.disabled) return null;
                alvo.scrollIntoView({{block:'center', behavior:'instant'}});
                const r = alvo.getBoundingClientRect();
                if (!r.width || !r.height) return null;
                const x = r.x + r.width / 2, y = r.y + r.height / 2;
                if (!alvo.contains(document.elementFromPoint(x, y))) return null;
                return [x, y];
            }})()"""
        )
        if toque:
            self.chamar("Input.dispatchTouchEvent", type="touchStart", touchPoints=[dict(x=x, y=y)])
            self.chamar("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        else:
            for tipo in ("mousePressed", "mouseReleased"):
                self.chamar("Input.dispatchMouseEvent", type=tipo, x=x, y=y, button="left", clickCount=1)

    def tecla(self, nome, codigo, *, modificadores=0, texto=None):
        dados = dict(key=nome, windowsVirtualKeyCode=codigo, modifiers=modificadores)
        self.chamar("Input.dispatchKeyEvent", type="keyDown", **dados,
                    **({"text": texto} if texto else {}))
        self.chamar("Input.dispatchKeyEvent", type="keyUp", **dados)

    def campo(self, chave, entrada, *, colar=False, sair=False):
        self.clicar(seletor(f".st-key-m04_a_{chave}_texto input"))
        self.tecla("a", 65, modificadores=2)
        if colar:
            self.js(f"navigator.clipboard.writeText({json.dumps(entrada)})")
            self.tecla("v", 86, modificadores=2)
        else:
            self.chamar("Input.insertText", text=entrada)
        self.tecla("Tab", 9) if sair else self.tecla("Enter", 13)

    def captura(self, caminho):
        self.chamar("Input.dispatchMouseEvent", type="mouseMoved", x=3, y=85)
        self.aguardar("""![...document.querySelectorAll('[data-testid=stStatusWidget] button')]
                           .some(botao=>botao.innerText === 'Stop')""")
        self.js("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        dados = self.chamar("Page.captureScreenshot", format="png")["data"]
        caminho.write_bytes(b64decode(dados))


def seletor(css):
    return f"document.querySelector({json.dumps(css)})"


def rotulo(texto, css="button"):
    comparacao = f".includes({json.dumps(texto)})" if css == "summary" else f" === {json.dumps(texto)}"
    return (f"[...document.querySelectorAll({json.dumps(css)})]"
            f".find(e => e.textContent.trim(){comparacao})")


def matriz(cenario, perfil):
    classe = f".st-key-m04_a_celula_{cenario}_{perfil} button"
    return seletor(classe)


def arrastar(n, x, y, dx, dy):
    n.chamar("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", buttons=1)
    n.chamar("Input.dispatchMouseEvent", type="mouseMoved", x=x+dx/2, y=y+dy/2, buttons=1)
    n.chamar("Input.dispatchMouseEvent", type="mouseMoved", x=x+dx, y=y+dy, buttons=1)
    n.chamar("Input.dispatchMouseEvent", type="mouseReleased", x=x+dx, y=y+dy, button="left")


def medir_contraste(n):
    pares = n.js("""(() => {
        const amostra = document.createElement('span');
        amostra.hidden = true;
        document.querySelector('.stApp').append(amostra);
        const cor = nome => {
            amostra.style.color = 'var(--m04-' + nome + ')';
            return getComputedStyle(amostra).color;
        };
        const medidas = Object.fromEntries([['texto','fundo'],['texto','superficie'],
            ['texto','selecao'],['secundario','fundo'],['secundario','superficie'],
            ['controle','superficie'],['ativo','fundo'],['violeta','selecao'],
            ['alerta-texto','alerta-fundo'],['em-ativo','ativo']]
            .map(([a,b]) => [a+'/'+b, [cor(a),cor(b)]]));
        amostra.remove();
        return medidas;
    })()""")
    def luminancia(rgb):
        canais = [float(canal) / 255 for canal in rgb.removeprefix('rgb(').removesuffix(')').split(',')]
        linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in canais]
        return sum(a*b for a, b in zip(linear, (.2126, .7152, .0722)))

    for nome, cores in pares.items():
        escuro, claro = sorted(map(luminancia, cores))
        contraste = (claro+.05)/(escuro+.05)
        minimo = 3 if nome.split("/")[0] in {"ativo", "controle", "violeta"} else 4.5
        assert contraste >= minimo, (nome, contraste, cores)
        print(f"Contraste {nome} {contraste:.2f}:1", flush=True)


def verificar_downloads(n, saida, exportar):
    import xml.etree.ElementTree as ET
    from PIL import Image

    downloads = saida / "exportacoes"
    downloads.mkdir(exist_ok=True)
    n.chamar("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads.resolve()))
    n.clicar(exportar)
    n.aguardar("document.querySelectorAll('#m04-figura option').length === 3")
    for indice, nome in enumerate(("expectativas-escala-comum", "pagamentos-dos-perfis-simetricos",
                                  "perdas-por-desvio-de-equilibrios-estritos")):
        n.js(f"document.querySelector('#m04-figura').value={indice}")
        for formato in ("png", "svg"):
            tema = "escuro" if formato == "svg" else "claro"
            n.js(f"document.querySelector('#m04-tema-exportacao').value='{tema}'")
            arquivo = downloads / f"lce-m04-{nome}.{formato}"
            if arquivo.exists():
                arquivo.unlink()
            n.clicar(seletor(f"#m04-exportacao [data-formato={formato}]"))
            n.texto(f"{formato.upper()} enviado aos downloads")
            limite = monotonic()+8
            while not arquivo.is_file() and monotonic() < limite:
                sleep(.1)
            assert arquivo.is_file(), arquivo
            if formato == "png":
                with Image.open(arquivo) as imagem:
                    assert imagem.size == (1050, 640)
                    assert imagem.getpixel((0, 0))[:3] == (255, 255, 255)
            else:
                fig = ET.parse(arquivo).getroot()
                palavras = " ".join("".join(t.itertext()) for t in fig.iter("{http://www.w3.org/2000/svg}text"))
                palavras = palavras.replace("\u200b", "")
                assert "G = 10" in palavras and "p = 60%" in palavras and "Referência" in palavras
                assert "unid. do modelo" in palavras and "cA = 4" in palavras and "cA = 6" in palavras
                assert any(t.text == "A" and t.attrib.get("dy") == "0.3em"
                           for t in fig.iter("{http://www.w3.org/2000/svg}tspan"))
                estilos = arquivo.read_text(encoding="utf-8")
                assert "rgb(34, 42, 53)" in estilos and "font-family:" in estilos and "Arial" in estilos
    n.tecla("Escape", 27)
    print("Seis arquivos recebidos e inspecionados: PNG claro e SVG escuro de cada tipo de figura.", flush=True)


def verificar_graficos(n, quantidade):
    n.aguardar(f"""(() => {{
        const graficos = [...document.querySelectorAll('.js-plotly-plot')].filter(g => g.getClientRects().length);
        return graficos.length === {quantidade} && graficos.every(g =>
            Math.abs(g.getBoundingClientRect().width - g._fullLayout?.width) < 2 && g.querySelector('.legendtext'));
    }})()""")
    falhas = n.js("""[...document.querySelectorAll('.js-plotly-plot')].filter(g => g.getClientRects().length)
        .flatMap(g => {
            const caixa = e => e.getBoundingClientRect();
            const quadro = caixa(g);
            const elementos = s => [...g.querySelectorAll(s)].map(caixa);
            const eixo = caixa(g.querySelector('.xtitle'));
            const ocultos = elementos('.legendtext,.xtick text,.ytick text,.gtitle,.xtitle,.ytitle')
                .some(r => r.left < quadro.left-1 || r.right > quadro.right+1 ||
                           r.top < quadro.top-1 || r.bottom > quadro.bottom+1);
            const legenda = elementos('.legendtext');
            const invademEixo = legenda.some(r => r.top < eixo.bottom);
            const ticks = elementos('.xtick text').sort((a,b) => a.left-b.left);
            const colidem = ticks.some((r,i) => i && ticks[i-1].right > r.left+1);
            return ocultos || invademEixo || colidem ? [{titulo:g.layout.title.text,
                largura:g._fullLayout.width, ocultos, invademEixo, colidem}] : [];
        })""")
    assert not falhas, falhas


def verificar_composicao(n, *, lado_a_lado):
    n.aguardar(f"""(() => {{
        const matriz = document.querySelector('.st-key-m04_a_matrizes')?.getBoundingClientRect();
        const resultados = document.querySelector('.st-key-m04_a_resultados')?.getBoundingClientRect();
        if (!matriz || !resultados) return false;
        const lado = matriz.right <= resultados.left && Math.abs(matriz.top-resultados.top) < 2 &&
                     matriz.width > resultados.width;
        const pilha = matriz.bottom <= resultados.top && Math.abs(matriz.left-resultados.left) < 2;
        return {'lado' if lado_a_lado else 'pilha'};
    }})()""")


def validar(navegador, url, saida):
    n = navegador
    n.chamar("Browser.grantPermissions", origin=url, permissions=["clipboardReadWrite", "clipboardSanitizedWrite"])
    n.tamanho(1440, 1060)
    n.chamar("Page.navigate", url=url)
    inicio = monotonic()
    n.texto("Combinação selecionada")
    print(f"Carregamento: {monotonic()-inicio:.2f} s", flush=True)
    lateral = seletor('[data-testid="stSidebar"]')
    abre_lateral = seletor('button[aria-label="Abrir ações da investigação"]')
    fecha_lateral = seletor('button[aria-label="Fechar ações da investigação"]')
    abrir = seletor(".m04-alterar")
    editor = seletor("#m04-editor")
    handle = seletor(".m04-mover")
    exportar = seletor(".st-key-m04_a_exportar button")
    visualizacao = seletor(".st-key-m04_a_visualizacao button")
    expectativas = rotulo("Expectativas e incerteza estratégica", "summary")
    eficiencia = rotulo("Eficiência e risco estratégico", "summary")
    posicao = f"{editor}.getBoundingClientRect()"
    grafico = "[...document.querySelectorAll('.js-plotly-plot')].find(g=>g.layout?.meta?.chave==='grafico_p_comum')"
    rolar_topo = "document.querySelector('[data-testid=stMain]').scrollTop=0"
    selecionado = lambda c, p: f"{matriz(c, p)}?.getAttribute('aria-pressed') === 'true'"
    n.aguardar(f"{abre_lateral}?.innerText.includes('Ações')")
    n.aguardar(f"{lateral}.getAttribute('data-collapsed') === 'true'")
    n.aguardar(selecionado("atual", "IN"))
    verificar_composicao(n, lado_a_lado=True)
    n.aguardar("document.querySelectorAll('details[open]').length === 0")
    n.captura(saida / "01-inicial.png")
    medir_contraste(n)

    n.clicar(abre_lateral)
    n.aguardar(f"{lateral}.getAttribute('data-collapsed') === 'false' && "
               f"{lateral}.getBoundingClientRect().left === 0")
    verificar_composicao(n, lado_a_lado=True)
    n.tamanho(1000, 1060)
    verificar_composicao(n, lado_a_lado=False)
    n.tamanho(1440, 1060)
    n.clicar(rotulo("Hipóteses e limites do modelo", "summary"))
    n.texto("Duas empresas simétricas")
    n.captura(saida / "02-lateral.png")
    n.clicar(rotulo("Hipóteses e limites do modelo", "summary"))
    n.clicar(fecha_lateral)
    n.aguardar(f"{lateral}.getAttribute('data-collapsed') === 'true'")
    n.clicar(seletor(".st-key-m04_a_ajuda button"))
    n.texto("Confirme o campo com Enter")
    n.tecla("Escape", 27)

    n.js(f"{abrir}.focus()")
    n.tecla("Enter", 13, texto="\r")
    n.aguardar(f"document.activeElement === {handle} && {editor}.getAttribute('aria-modal') === 'false'")
    x = n.js(f"{posicao}.left")
    n.tecla("ArrowLeft", 37)
    n.aguardar(f"{posicao}.left === {x-16}")
    ponto = n.js(f"[(left => left+45)({posicao}.left), {posicao}.top+20]")
    arrastar(n, *ponto, -108, 58)
    n.aguardar(f"{posicao}.left === {x-124}")
    n.clicar(seletor("#m04-posicao"))
    n.tecla("End", 35)
    n.tecla("Enter", 13, texto="\r")
    n.aguardar(f"{posicao}.left <= 13 && {posicao}.bottom >= innerHeight-13")
    # Retorna ao lado direito para deixar a matriz visível.
    n.js("""const pos=document.querySelector('#m04-posicao'); pos.value='sd';
            pos.dispatchEvent(new Event('change', {bubbles:true}));""")
    n.js(f"{handle}.focus()")
    n.tecla("ArrowDown", 40, modificadores=8)
    n.tecla("ArrowDown", 40, modificadores=8)
    n.js(rolar_topo)
    n.captura(saida / "03-variaveis.png")
    n.js(f"{handle}.focus()")
    n.tecla("Escape", 27)
    n.aguardar(f"document.activeElement === {abrir} && {abrir}.getAttribute('aria-expanded') === 'false'")
    n.clicar(abrir)
    n.campo("c_A", "6")
    n.clicar(seletor(".m04-fechar"))
    n.aguardar(f"document.activeElement === {abrir}")
    print("Janela modeless: teclado, arraste, posições sem arraste, Escape e retorno de foco.", flush=True)

    alvo = matriz("atual", "NN")
    n.js(f"{matriz('atual', 'II')}.focus()")
    for _ in range(12):
        if n.js(f"document.activeElement === {alvo}"):
            break
        n.tecla("Tab", 9)
    assert n.js(f"document.activeElement === {alvo} && getComputedStyle({alvo}).outlineWidth !== '0px'")
    n.tecla("Enter", 13, texto="\r")
    n.aguardar(selecionado("atual", "NN"))
    tempos = []
    for perfil in ("IN", "NI", "II"):
        inicio = monotonic()
        n.clicar(matriz("atual", perfil))
        n.aguardar(selecionado("atual", perfil))
        estrategias = ["Investir" if acao == "I" else "Não investir" for acao in perfil]
        esperado = [f"Empresa {empresa} · {acao}" for empresa, acao in zip("AB", estrategias)]
        n.aguardar("JSON.stringify([...document.querySelectorAll('.m04-pagamentos dt')].map(e=>e.textContent))"
                   f" === JSON.stringify({json.dumps(esperado)})")
        tempos.append(monotonic()-inicio)
    n.clicar(seletor(".st-key-m04_a_respostas label"))
    n.aguardar(f"{matriz('atual', 'II')}?.innerText.includes('↗')")
    assert not n.js(f"{matriz('atual', 'II')}.innerText.includes('Nash')")
    n.clicar(seletor(".st-key-m04_a_nash label"))
    n.aguardar(f"{matriz('atual', 'II')}?.innerText.includes('Nash estrito')")
    n.aguardar(selecionado("atual", "II"))
    acessibilidade = n.chamar("Accessibility.getFullAXTree")["nodes"]
    assert any(no.get("role", {}).get("value") == "button"
               and "A investir e B investir" in no.get("name", {}).get("value", "")
               and "A recebe 4" in no.get("name", {}).get("value", "")
               and "B recebe 4" in no.get("name", {}).get("value", "")
               and "Nash estrito" in no.get("name", {}).get("value", "")
               for no in acessibilidade)
    n.js(rolar_topo)
    n.captura(saida / "04-matriz-camadas.png")
    print(f"T01/T16/T17: quatro perfis. Clique: {', '.join(f'{t:.2f} s' for t in tempos)}.", flush=True)

    n.clicar(abre_lateral)
    n.clicar(rotulo("Fixar referência"))
    n.texto("Comparação ativa")
    n.clicar(fecha_lateral)
    n.clicar(abrir)
    n.campo("c_A", "5,000000000000000001", colar=True, sair=True)
    n.texto("G = 10 · cA = 5,000000000000000001")
    n.texto("G = 10 · cA = 6")
    n.texto("entre passos da malha")
    n.campo("G", "1000000000000,0000001")
    n.texto("fora da faixa exploratória")
    n.campo("G", "1e-")
    n.texto("Entrada inválida")
    n.texto("1000000000000,0000001")
    slider = seletor('[class*="st-key-m04_a_G_malha_"] input[type="range"]')
    n.js(f"{slider}.focus()")
    n.tecla("ArrowLeft", 37)
    n.aguardar(f"{seletor('.st-key-m04_a_G_texto input')}.value === '29,9'")
    n.campo("G", "10")
    n.campo("c_A", "4")
    n.texto("G = 10 · cA = 4")
    n.clicar(seletor(".m04-fechar"))
    n.clicar(abrir)
    n.aguardar(f"{seletor('.st-key-m04_a_c_A_texto input')}.value === '4'")
    n.clicar(seletor(".m04-ir-crenca"))
    n.texto("Crença escolhida · 50%")
    n.clicar(matriz("referencia", "IN"))
    n.aguardar(selecionado("atual", "IN"))
    assert n.js("""(() => {
        const a=document.querySelector('.st-key-m04_a_matriz_atual').getBoundingClientRect();
        const b=document.querySelector('.st-key-m04_a_matriz_referencia').getBoundingClientRect();
        return Math.abs(a.top-b.top)<2 && a.right<=b.left;
    })()""")
    n.js("document.querySelector('.st-key-m04_a_perfil_comparado').scrollIntoView({block:'center'})")
    n.captura(saida / "05-comparacao.png")
    print("T05/T11/T20/T22: congelamento, texto exato, rejeição e malha deliberada.", flush=True)

    n.campo("p", "0,6")
    n.texto("Crença escolhida · 60%")
    n.texto("investir ou não investir")
    n.clicar(seletor(".st-key-m04_a_misto label"))
    n.texto("Equilíbrio misto interior · 60% para cada empresa")
    n.aguardar(f"{grafico}?.layout?.title?.text.includes('escala comum')")
    assert n.js(f"{grafico}._context.scrollZoom === false")
    assert n.js(f"{grafico}.data.filter(x=>x.mode==='lines').map(x=>x.line.dash || 'solid').join() === 'solid,solid,dash'")
    misto = seletor(".st-key-m04_a_misto label")
    n.aguardar(f"getComputedStyle({misto}.querySelector(':scope > div')).backgroundColor === 'rgb(53, 93, 128)'")
    verificar_graficos(n, 1)
    n.js(f"{grafico}.scrollIntoView({{block:'end'}})")
    n.captura(saida / "06-expectativas.png")
    n.clicar(visualizacao)
    n.clicar(seletor(".st-key-m04_a_independentes label"))
    n.texto("Escalas e zoom independentes")
    n.aguardar("document.querySelectorAll('.st-key-m04_a_graficos_expectativas .js-plotly-plot').length === 2")
    verificar_graficos(n, 2)
    n.clicar(seletor(".st-key-m04_a_independentes label"))
    n.clicar(seletor(".st-key-m04_a_zoom_roda label"))
    n.aguardar(f"{grafico}?._context.scrollZoom === true")
    n.clicar(seletor(".st-key-m04_a_zoom_roda label"))
    n.tecla("Escape", 27)
    n.aguardar(f"{grafico}?._context.scrollZoom === false")
    n.js(f"{grafico}.scrollIntoView({{block:'center'}})")
    x, y, dx, dy = n.aguardar(f"""(() => {{
        const r={grafico}.querySelector('.nsewdrag')?.getBoundingClientRect();
        return r?.width && [r.x+70, r.y+24, r.width*.35, r.height*.60];
    }})()""")
    faixa = n.js(f"{grafico}._fullLayout.xaxis.range")
    arrastar(n, x, y, dx, dy)
    n.aguardar(f"JSON.stringify({grafico}._fullLayout.xaxis.range) !== '{json.dumps(faixa, separators=(',',':'))}'")
    faixa_manual = n.js(f"JSON.stringify({grafico}._fullLayout.xaxis.range)")
    n.clicar(matriz("atual", "NI"))
    n.aguardar(f"{grafico}?.layout?.meta?.contexto.includes('A não investir · B investir') && "
               f"JSON.stringify({grafico}._fullLayout.xaxis.range) === '{faixa_manual}'")
    n.clicar(visualizacao)
    n.clicar(rotulo("Restaurar visualização"))
    n.aguardar(f"{grafico}?._fullLayout.xaxis.range[0] === {faixa[0]}")
    n.clicar(rotulo("Deslocar", "label"))
    n.aguardar(f"{grafico}?._fullLayout.dragmode === 'pan'")
    n.clicar(rotulo("Zoom por região", "label"))
    n.tecla("Escape", 27)
    n.campo("p", "0,60000000000000000001")
    n.texto("Gráfico indisponível nesta escala")
    n.texto("1E−19")
    n.campo("p", "0,6")
    n.clicar(eficiencia)
    n.texto("(Investir, Investir) domina em risco")
    n.texto("(Não investir, Não investir) domina em risco")
    n.aguardar("document.querySelectorAll('.st-key-m04_a_graficos_eficiencia .js-plotly-plot').length === 2")
    verificar_graficos(n, 3)
    n.js(f"{eficiencia}.scrollIntoView({{block:'start'}})")
    n.captura(saida / "07-eficiencia-risco.png")
    print(f"Heap com três figuras: {n.chamar('Runtime.getHeapUsage')['usedSize']/1024**2:.1f} MiB.", flush=True)
    verificar_downloads(n, saida, exportar)

    n.clicar(seletor(".st-key-m04_a_configuracoes button"))
    n.clicar(rotulo("Escuro", "label"))
    n.aguardar("getComputedStyle(document.documentElement).getPropertyValue('--m04-fundo').trim() === '#191e26' && "
               f"{grafico}?.layout?.paper_bgcolor === '#222A35' && "
               f"{grafico}.data.find(s=>s.name.includes('Investir ·')).line.color === '#91B8D7'")
    medir_contraste(n)
    n.aguardar(f"getComputedStyle({misto}.querySelector(':scope > div')).backgroundColor === 'rgb(145, 184, 215)'")
    verificar_graficos(n, 3)
    n.tecla("Escape", 27)
    n.js(f"{grafico}.scrollIntoView({{block:'center'}})")
    n.captura(saida / "08-tema-escuro.png")
    n.clicar(rotulo("Análise econômica e matemática", "summary"))
    n.texto("Propriedades e limites")
    aba = rotulo("Estrutura matemática", '[role="tab"]')
    n.aguardar("![...document.querySelectorAll('[data-testid=stStatusWidget] button')].some(e=>e.innerText==='Stop')")
    n.clicar(aba)
    n.aguardar(f"""{aba}?.getAttribute('aria-selected') === 'true' &&
                  [...document.querySelectorAll('[role=tabpanel] .katex')].some(e => e.getClientRects().length)""")
    print("T02/T04/T18/T21: painel de crença, proteção na colisão, escalas, enquadramento, tema e análise.", flush=True)

    inicio_carga = monotonic()
    for perfil in ("II", "NN", "NI", "IN") * 6:
        n.clicar(matriz("atual", perfil))
        n.aguardar(selecionado("referencia", perfil))
    n.aguardar(f"{grafico}?.layout?.paper_bgcolor === '#222A35'")
    assert not n.js("document.querySelector('[data-testid=stException]')")
    print(f"24 seleções consecutivas com três gráficos abertos: {monotonic()-inicio_carga:.2f} s.", flush=True)

    n.tamanho(390, 1080, toque=True)
    n.aguardar("""(() => {
        const a=document.querySelector('.st-key-m04_a_matriz_atual').getBoundingClientRect();
        const b=document.querySelector('.st-key-m04_a_matriz_referencia').getBoundingClientRect();
        return a.bottom <= b.top && Math.abs(a.left-b.left)<2 && b.right <= innerWidth;
    })()""")
    n.clicar(matriz("referencia", "NN"), toque=True)
    n.aguardar(selecionado("atual", "NN"))
    for perfil in ("II", "IN"):
        n.aguardar(f"{matriz('atual', perfil)}.getBoundingClientRect().right <= innerWidth")
    assert n.js(f"{matriz('atual', 'II')}.getBoundingClientRect().right <= "
                f"{matriz('atual', 'IN')}.getBoundingClientRect().left")
    assert n.js("document.querySelector('[data-testid=stMain]').scrollWidth <= innerWidth")
    verificar_graficos(n, 3)
    n.js("document.querySelector('.st-key-m04_a_matrizes').scrollIntoView({block:'start'})")
    n.captura(saida / "09-tela-estreita.png")
    n.clicar(abrir, toque=True)
    n.aguardar(f"{posicao}.right <= innerWidth && {posicao}.bottom <= innerHeight")
    n.clicar(seletor(".m04-fechar"), toque=True)
    n.clicar(abre_lateral, toque=True)
    n.clicar(rotulo("Substituir referência"), toque=True)
    n.aguardar("document.activeElement?.textContent === 'Cancelar'")
    n.clicar(rotulo("Cancelar"), toque=True)
    n.aguardar(selecionado("referencia", "NN"))
    n.clicar(rotulo("Substituir referência"), toque=True)
    n.clicar(rotulo("Confirmar"), toque=True)
    n.aguardar("""document.querySelector('.st-key-m04_a_matriz_referencia').innerText.includes('cA = 4')""")
    n.clicar(rotulo("Encerrar comparação"), toque=True)
    n.aguardar(selecionado("referencia", "NN"))
    n.clicar(rotulo("Confirmar"), toque=True)
    n.aguardar(f"!{matriz('referencia', 'NN')}")
    n.aguardar(selecionado("atual", "NN"))
    verificar_composicao(n, lado_a_lado=False)
    n.clicar(fecha_lateral, toque=True)
    n.js("document.querySelector('.st-key-m04_a_perfil_individual').scrollIntoView({block:'center'})")
    n.captura(saida / "10-individual-tela-estreita.png")
    n.clicar(abre_lateral, toque=True)
    n.aguardar(f"{lateral}.getAttribute('data-collapsed') === 'false' && "
               f"{lateral}.getBoundingClientRect().left === 0")
    n.clicar(rotulo("Fixar referência"), toque=True)
    n.texto("Comparação ativa")
    n.clicar(rotulo("Restaurar parâmetros econômicos"), toque=True)
    n.aguardar(selecionado("atual", "NN"))
    n.aguardar("document.querySelector('.st-key-m04_a_c_A_texto input')?.value === '6'")
    n.aguardar("""document.querySelector('.st-key-m04_a_matriz_referencia').innerText.includes('cA = 4')""")
    n.clicar(rotulo("Reiniciar investigação"), toque=True)
    n.clicar(rotulo("Confirmar"), toque=True)
    n.aguardar("document.querySelectorAll('details[open]').length === 0")
    n.aguardar(selecionado("atual", "IN"))
    n.aguardar(f"!{matriz('referencia', 'NN')}")
    assert not n.js(f"{matriz('atual', 'II')}.innerText.includes('Nash')")
    assert n.js("document.documentElement.dataset.m04Tema === 'escuro'")
    assert not n.js("document.querySelector('[data-testid=stException]')")
    print("T05/T16/T17: 390 px, toque emulado, confirmações, restauração e reinício.", flush=True)

    n.tamanho(1440, 1060)
    n.chamar("Page.navigate", url="chrome://settings/appearance")
    n.aguardar("typeof globalThis.chrome?.settingsPrivate?.setDefaultZoom === 'function'")
    n.js("chrome.settingsPrivate.setDefaultZoom(2)")
    assert n.js("new Promise(resolve=>chrome.settingsPrivate.getDefaultZoom(resolve))") == 2
    n.chamar("Page.navigate", url=url)
    n.aguardar(f"devicePixelRatio === 2 && innerWidth === 720 && {editor}?.getAttribute('aria-modal') === 'false'")
    verificar_composicao(n, lado_a_lado=False)
    assert n.js("document.querySelector('[data-testid=stMain]').scrollWidth <= innerWidth")
    n.clicar(abrir)
    n.aguardar(f"{editor}?.hasAttribute('data-aberto') && {posicao}.right <= innerWidth && {posicao}.bottom <= innerHeight")
    n.campo("G", "11,1")
    n.texto("G = 11,1")
    n.tecla("Escape", 27)
    n.clicar(matriz("atual", "II"))
    n.aguardar(selecionado("atual", "II"))
    print("Zoom nativo de 200%: 720 CSS px, edição, seleção e reflow sem rolagem horizontal.", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chrome", type=Path, required=True)
    cli.add_argument("--url", default="http://127.0.0.1:8504")
    cli.add_argument("--saida", type=Path, required=True)
    args = cli.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="lce-m04-chrome-") as perfil:
        processo = subprocess.Popen(
            [str(args.chrome), "--headless", f"--user-data-dir={perfil}",
             "--remote-debugging-port=0", "--no-first-run", "--disable-gpu", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            porta = Path(perfil, "DevToolsActivePort")
            limite = monotonic() + 10
            while monotonic() < limite:
                try:
                    linhas = porta.read_text().splitlines()
                except (FileNotFoundError, PermissionError):
                    linhas = []
                if linhas:
                    numero_porta = linhas[0]
                    break
                sleep(.08)
            else:
                raise TimeoutError("O Chrome não disponibilizou a porta de automação.")
            with urlopen(f"http://127.0.0.1:{numero_porta}/json/list", timeout=5) as resposta:
                alvo = json.load(resposta)[0]
            with connect(alvo["webSocketDebuggerUrl"], max_size=12_000_000) as socket:
                navegador = Navegador(socket)
                print(navegador.chamar("Browser.getVersion")["product"], flush=True)
                validar(navegador, args.url, args.saida)
                socket.send(json.dumps(dict(id=9000, method="Browser.close")))
            processo.wait(timeout=8)
        finally:
            if processo.poll() is None:
                # Chrome libera o perfil temporário após fechamento normal.
                subprocess.run(["taskkill", "/PID", str(processo.pid), "/T", "/F"],
                               capture_output=True, check=False)
                processo.wait(timeout=5)


if __name__ == "__main__":
    main()
