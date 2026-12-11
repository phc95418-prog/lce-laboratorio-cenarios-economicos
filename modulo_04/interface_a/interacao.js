// Gestos da janela e acionador lateral adaptados do M02. Os campos continuam
// sendo widgets do Streamlit e os eventos econômicos permanecem no Python.
const RAIZ = ".st-key-m04_a_raiz";
const EDITOR = ".st-key-m04_a_editor";
const ABRIR = ".m04-alterar";
const abrirLateral = '[data-testid="stExpandSidebarButton"] button, button[data-testid="stExpandSidebarButton"]';
const fecharLateral = '[data-testid="stSidebarCollapseButton"] button';
const query = seletor => document.querySelector(seletor);

const paletas = {
    claro: ["#355D80", "#B77B4E", "#79658C", "#273746", "#FFFFFF", "#DFE3E6", "#5B6A77", "#778697"],
    escuro: ["#91B8D7", "#D9A477", "#B9A3D2", "#E2E8F0", "#222A35", "#364353", "#A6B2BF", "#7D8EA2"],
};

function coresFigura(plot, modo) {
    const [azul, cobre, violeta, texto, fundo, grade, secundario, contorno] = paletas[modo];
    function cor(valor) {
        if (Array.isArray(valor)) return valor.map(cor);
        const indice = paletas.claro.slice(0, 4).indexOf(valor?.toUpperCase());
        const escuro = paletas.escuro.slice(0, 4).indexOf(valor?.toUpperCase());
        return [azul, cobre, violeta, texto][indice < 0 ? escuro : indice] ?? valor;
    }
    const dados = plot.data.map(serie => {
        const nova = {...serie};
        if (serie.line) nova.line = {...serie.line, color: cor(serie.line.color)};
        if (serie.marker) nova.marker = {...serie.marker, color: cor(serie.marker.color)};
        if (serie.marker?.line) {
            nova.marker.line = {...serie.marker.line, color: cor(serie.marker.line.color)};
        }
        if (serie.marker?.pattern) {
            nova.marker.pattern = {...serie.marker.pattern,
                fgcolor: cor(serie.marker.pattern.fgcolor), bgcolor: fundo};
        }
        return nova;
    });
    const original = plot.layout;
    const eixo = item => ({...item, gridcolor: grade, tickcolor: contorno,
        zerolinecolor: contorno, tickfont: {...item.tickfont, color: secundario}});
    const layout = {
        ...original, paper_bgcolor: fundo, plot_bgcolor: fundo,
        font: {...original.font, color: texto},
        xaxis: eixo(original.xaxis), yaxis: eixo(original.yaxis),
        legend: {...original.legend, bgcolor: fundo, font: {...original.legend?.font, color: texto}},
        modebar: {...original.modebar, bgcolor: fundo, color: secundario, activecolor: azul},
        shapes: original.shapes?.map(s => ({...s, line: {...s.line, color: cor(s.line.color)}})),
        annotations: original.annotations?.map(a => ({
            ...a, ...(a.bgcolor ? {bgcolor: fundo} : {}),
            font: {...a.font, color: cor(a.font?.color) || texto},
        })),
    };
    return {dados, layout};
}

function botoesDePerfil() {
    const estrategias = {I: "investir", N: "não investir"};
    for (const botao of document.querySelectorAll("[class*='st-key-m04_a_celula_'] button")) {
        const pai = botao.closest("[class*='st-key-m04_a_celula_']");
        const chave = [...pai.classList].find(c => c.startsWith("st-key-m04_a_celula_"));
        const [, cenario, a, b] = chave.match(/_(atual|referencia)_([IN])([IN])$/);
        const [par, ...camadas] = botao.textContent.trim().split(/(?=Selecionado|⦿ Nash)/);
        const [pagA, pagB] = par.trim().slice(1, -1).split(" ; ");
        if (!pagA || !pagB) continue;
        const descricao = camadas.join(", ").replace(/[●⦿]/g, "").trim();
        const pagamento = texto => texto.replace(/\s*↗\s*MR/, ", melhor resposta").trim();
        const nome = [
            `A ${estrategias[a]} e B ${estrategias[b]}`,
            `A recebe ${pagamento(pagA)} e B recebe ${pagamento(pagB)}`,
            descricao, cenario === "atual" ? "Cenário atual" : "Referência",
        ].filter(Boolean).join(". ");
        botao.setAttribute("aria-label", nome);
        botao.setAttribute("aria-pressed", camadas.some(t => t.includes("Selecionado")));
    }
}

function identificarLateral(atribuir) {
    const abrir = query(abrirLateral);
    const fechar = query(fecharLateral);
    if (abrir) {
        atribuir(abrir, "aria-label", "Abrir ações da investigação");
        atribuir(abrir, "title", "Abrir ações da investigação");
        if (!abrir.querySelector(".m04-acoes-rotulo")) {
            const legenda = document.createElement("span");
            legenda.className = "m04-acoes-rotulo";
            legenda.textContent = "Ações";
            abrir.append(legenda);
        }
    }
    if (fechar) {
        atribuir(fechar, "aria-label", "Fechar ações da investigação");
        atribuir(fechar, "title", "Fechar ações da investigação");
    }
}

function nomeSlider(campo) {
    // O seletor de um valor recebe o mesmo rótulo da faixa e do marcador.
    if (campo.getAttribute("aria-label") && campo.hasAttribute("aria-labelledby")) {
        campo.removeAttribute("aria-labelledby");
    }
}

function painelExportacao(figuras, modo) {
    const painel = query("#m04-exportacao");
    if (!painel) return;
    const seletor = painel.querySelector("#m04-figura");
    const status = painel.querySelector("[role=status]");
    const titulos = figuras.map(g => g.layout.title.text);
    if (seletor.nomes !== JSON.stringify(titulos)) {
        const escolha = seletor.selectedOptions[0]?.textContent;
        seletor.replaceChildren(...titulos.map((titulo, i) => new Option(titulo, i)));
        if (titulos.includes(escolha)) seletor.value = titulos.indexOf(escolha);
        seletor.nomes = JSON.stringify(titulos);
    }
    const disponivel = figuras.length && Boolean(window.Plotly?.toImage);
    seletor.disabled = !disponivel;
    const semFiguras = "Abra um painel que contenha uma figura disponível.";
    if (!disponivel && status.textContent !== semFiguras) status.textContent = semFiguras;
    else if (disponivel && status.textContent === semFiguras) status.textContent = "";
    for (const botao of painel.querySelectorAll("[data-formato]")) {
        botao.disabled = !disponivel || Boolean(painel.exportando);
        botao.onclick = async () => {
            const grafico = figuras[Number(seletor.value)];
            const tema = painel.querySelector("#m04-tema-exportacao").value;
            const formato = botao.dataset.formato;
            painel.exportando = true;
            painel.querySelectorAll("[data-formato]").forEach(b => { b.disabled = true; });
            status.textContent = `Preparando ${formato.toUpperCase()}…`;
            try {
                const {dados, layout} = coresFigura(grafico, tema === "atual" ? modo : tema);
                const contexto = layout.meta.contexto.replaceAll(" | ", "<br>")
                    .replaceAll("c_A", "c<sub>A</sub>");
                layout.title = {...layout.title, x: 0, xref: "paper", y: .96, yanchor: "top",
                    font: {...layout.title.font, size: 22}, subtitle: {text: contexto, font: {size: 14}}};
                layout.font = {...layout.font, size: 15};
                layout.legend = {...layout.legend, font: {size: 14}};
                layout.yaxis.title = {...layout.yaxis.title, font: {size: 15}};
                if (layout.xaxis.tickfont) layout.xaxis.tickfont = {size: 14};
                if (grafico.layout.meta.chave.startsWith("grafico_p_")) {
                    layout.legend.entrywidth = 235;
                }
                layout.margin = {...layout.margin, t: 144, b: 92, l: 76, r: 42};
                const uri = await window.Plotly.toImage({data: dados, layout},
                    {format: formato, width: 1050, height: 640});
                const link = document.createElement("a");
                link.href = uri;
                const nome = layout.title.text.normalize("NFD").replace(/\p{Diacritic}/gu, "")
                    .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/-$/, "");
                link.download = `lce-m04-${nome}.${formato}`;
                link.click();
                status.textContent = `${formato.toUpperCase()} enviado aos downloads do navegador.`;
            } catch (erro) {
                status.textContent = `A exportação falhou. ${erro.message}`;
            } finally {
                painel.exportando = false;
                painel.querySelectorAll("[data-formato]").forEach(b => { b.disabled = false; });
            }
        };
    }
}

const eixos = ["xaxis", "yaxis"];

const medicaoPlotly = new WeakMap();

function prepararMedicao(plotly) {
    let pronto = medicaoPlotly.get(plotly);
    if (!pronto) {
        // O st.plotly_chart monta o gráfico com seu próprio Plotly. Antes de
        // aplicar relayout nele, inicialize a régua de texto da cópia local.
        const auxiliar = document.createElement("div");
        auxiliar.setAttribute("aria-hidden", "true");
        Object.assign(auxiliar.style, {
            position: "absolute", left: "-10000px", top: "0",
            width: "160px", height: "160px", pointerEvents: "none",
        });
        document.body.append(auxiliar);
        pronto = Promise.resolve().then(() => plotly.newPlot(auxiliar, [],
            {width: 160, height: 160}, {staticPlot: true, displayModeBar: false}))
            .finally(() => {
                try { plotly.purge(auxiliar); }
                finally { auxiliar.remove(); }
            });
        medicaoPlotly.set(plotly, pronto);
    }
    return pronto;
}

function faixaCompativel(faixa, eixo, mudouDominio) {
    const [inicio, fim] = faixa;
    const [min, max] = eixo.range;
    const tolerancia = Math.max(Math.abs(inicio), Math.abs(fim)) * 1e-10;
    return Number.isFinite(inicio) && Number.isFinite(fim) && inicio < fim &&
        !(inicio < eixo.minallowed - tolerancia || fim > eixo.maxallowed + tolerancia) &&
        (!mudouDominio || (fim > min && inicio < max));
}

function atualizarGrafico(grafico, modo, estado, avisar) {
    if (!window.Plotly || !grafico.on || !grafico._fullLayout?.yaxis?.range) return;
    const {chave, dominio} = grafico.layout.meta;
    if (grafico.layout.uirevision !== estado.vista) return;
    const assinatura = JSON.stringify(dominio);
    const local = grafico.lceVista ??= {};
    if (local.atualizando) return;
    const novo = local.layout !== grafico.layout || local.vista !== estado.vista || local.dominio !== assinatura;
    if (local.emissor !== grafico._ev) {
        local.emissor = grafico._ev;
        grafico.on("plotly_relayout", mudancas => {
            if (!grafico.isConnected || local.atualizando || local.vista !== estado.vista ||
                window.lceM04Editorial.ativo !== estado) return;
            const faixas = {...estado.vistas.get(chave)?.faixas};
            let manual = false;
            for (const eixo of eixos) {
                if (mudancas[eixo + ".autorange"]) delete faixas[eixo];
                else if (mudancas[eixo + ".range"] || mudancas[eixo + ".range[0]"] !== undefined ||
                         mudancas[eixo + ".range[1]"] !== undefined) {
                    const atual = grafico._fullLayout[eixo].range;
                    faixas[eixo] = [...(mudancas[eixo + ".range"] ?? [
                        mudancas[eixo + ".range[0]"] ?? atual[0],
                        mudancas[eixo + ".range[1]"] ?? atual[1],
                    ])];
                } else continue;
                manual = true;
            }
            if (manual) {
                local.layout = grafico.layout;
                estado.vistas.set(chave, {dominio: local.dominio, faixas});
                estado.avisos.delete(chave);
                avisar();
            }
        });
    }
    local.vista = estado.vista;
    local.dominio = assinatura;
    local.layout = grafico.layout;
    const recolorir = grafico.layout.paper_bgcolor !== paletas[modo][4] ||
        grafico.layout.legend?.bgcolor !== paletas[modo][4];
    let faixas = novo || recolorir ? estado.vistas.get(chave)?.faixas : null;
    if (faixas) {
        const mudou = estado.vistas.get(chave).dominio !== assinatura;
        if (!Object.entries(faixas).every(([eixo, faixa]) =>
            faixaCompativel(faixa, grafico._fullLayout[eixo], mudou))) {
            estado.vistas.delete(chave);
            estado.avisos.set(chave, mudou ? "A mudança nos parâmetros tornou a vista anterior incompatível."
                                         : "A vista anterior excede os limites atuais do gráfico.");
            faixas = null;
        } else {
            estado.vistas.set(chave, {dominio: assinatura, faixas});
        }
    }
    const intervalos = Object.entries(faixas ?? {});
    const ajustar = () => intervalos.filter(([eixo, faixa]) =>
        faixa.some((valor, i) => valor !== grafico._fullLayout[eixo].range[i]));
    if (!recolorir && !ajustar().length) return;
    local.atualizando = true;
    let atualizacao;
    if (recolorir) {
        const {dados, layout} = coresFigura(grafico, modo);
        atualizacao = window.Plotly.react(grafico, dados, layout, grafico._context);
    }
    const plotly = window.Plotly;
    const vigente = () => grafico.isConnected && estado.vista === local.vista &&
        window.lceM04Editorial.ativo === estado;
    Promise.resolve(atualizacao).then(async () => {
        if (!vigente() || !ajustar().length) return;
        await prepararMedicao(plotly);
        if (!vigente()) return;
        const ajustes = ajustar();
        if (ajustes.length) {
            await plotly.relayout(grafico,
                Object.fromEntries(ajustes.map(([eixo, faixa]) => [eixo + ".range", [...faixa]])));
        }
    }).catch(erro => {
        console.error("Não foi possível atualizar o enquadramento do Núcleo A.", erro);
    }).finally(() => {
        local.atualizando = false;
        local.layout = grafico.layout;
    });
}

export default function({data, parentElement}, aoDesmontar) {
    const html = document.documentElement;
    const sistema = matchMedia("(prefers-color-scheme: dark)");
    const estreito = matchMedia("(max-width: 760px)");
    // A remontagem preserva o mapa. Uma nova sessão do servidor o descarta.
    if (!window.lceM04Editorial || window.lceM04Editorial.sessao !== data.sessao) {
        window.lceM04Editorial = {sessao: data.sessao, locais: new Map()};
    }
    const editorial = window.lceM04Editorial;
    let estado = editorial.locais.get(RAIZ);
    if (estado?.epoca !== data.epoca) {
        estado = {epoca: data.epoca, aberto: false, canto: "livre", vistas: new Map(), avisos: new Map()};
        editorial.locais.set(RAIZ, estado);
    }
    let voltou = editorial.ativo !== estado;
    editorial.desmontar?.();
    const montagem = {};
    editorial.ativo = estado;
    editorial.montagem = montagem;
    const atributos = new Map();
    function atribuir(no, nome, valor) {
        if (!atributos.has(no)) atributos.set(no, new Map());
        const locais = atributos.get(no);
        const anterior = no.getAttribute(nome);
        const salvo = locais.get(nome);
        if (!salvo || anterior !== salvo.valor) locais.set(nome, {anterior, valor});
        else salvo.valor = valor;
        if (anterior !== valor) no.setAttribute(nome, valor);
    }
    if (estado.vista !== data.vista) {
        estado.vistas.clear();
        estado.avisos.clear();
        estado.vista = data.vista;
    }
    estado.revisao = data.revisao;
    estado.tema = data.tema;
    const margem = 12;
    const tema = () => estado.tema === "sistema" ? (sistema.matches ? "escuro" : "claro") : estado.tema;

    function posicionar(canto = estado.canto) {
        const painel = query(EDITOR);
        if (!painel || !estado.aberto || estreito.matches || editorial.ativo !== estado) return;
        const topo = Math.max(margem, (query('[data-testid="stHeader"]')?.getBoundingClientRect().bottom ?? 0) + 8);
        const topoCss = `${topo}px`;
        if (painel.style.getPropertyValue("--m04-editor-topo") !== topoCss) {
            painel.style.setProperty("--m04-editor-topo", topoCss);
        }
        const r = painel.getBoundingClientRect();
        const direita = Math.max(margem, innerWidth - r.width - margem);
        const baixo = Math.max(topo, innerHeight - r.height - margem);
        const cantos = {sd: [direita, topo], se: [margem, topo], id: [direita, baixo], ie: [margem, baixo]};
        const [x, y] = cantos[canto] ?? estado.posicao ?? [direita, 190];
        const limitar = (v, min, max) => Math.min(Math.max(min, v), max);
        painel.style.left = `${limitar(x, margem, direita)}px`;
        painel.style.top = `${limitar(y, topo, baixo)}px`;
    }

    function abrirEditor(aberto, focar = true) {
        estado.aberto = aberto;
        const painel = query(EDITOR);
        const comando = query(`${RAIZ} ${ABRIR}`);
        painel?.toggleAttribute("data-aberto", aberto);
        comando?.setAttribute("aria-expanded", String(aberto));
        if (aberto) {
            posicionar();
            if (focar) painel?.querySelector(estreito.matches ? ".m04-fechar" : ".m04-mover")
                ?.focus({preventScroll: true});
        } else if (focar) {
            comando?.focus();
        }
    }

    function mover(dx, dy) {
        const r = query(EDITOR)?.getBoundingClientRect();
        if (!r) return;
        estado.canto = "livre";
        query("#m04-posicao").value = estado.canto;
        estado.posicao = [r.left + dx, r.top + dy];
        posicionar();
    }

    function arrastar(evento) {
        const inicio = estado.arraste;
        if (inicio?.id !== evento.pointerId) return;
        mover(evento.clientX - inicio.x, evento.clientY - inicio.y);
        estado.arraste = {...inicio, x: evento.clientX, y: evento.clientY};
    }

    function soltar() {
        estado.arraste = null;
    }

    function teclado(evento) {
        if (!evento.target.closest(EDITOR)) return;
        if (evento.key === "Escape") {
            evento.preventDefault();
            evento.stopPropagation();
            abrirEditor(false);
            return;
        }
        if (!evento.target.matches(".m04-mover") || estreito.matches) return;
        const setas = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};
        if (!setas[evento.key]) return;
        evento.preventDefault();
        const passo = evento.shiftKey ? 48 : 16;
        const [x, y] = setas[evento.key];
        mover(x * passo, y * passo);
    }

    function vincularEditor() {
        const painel = query(EDITOR);
        const abrir = query(`${RAIZ} ${ABRIR}`);
        if (!painel || !abrir) return;
        painel.id = "m04-editor";
        painel.setAttribute("role", "dialog");
        painel.setAttribute("aria-label", "Editor de variáveis");
        painel.setAttribute("aria-modal", "false");
        abrir.onclick = () => abrirEditor(!estado.aberto);
        const fechar = painel.querySelector(".m04-fechar");
        const handle = painel.querySelector(".m04-mover");
        if (!fechar || !handle) return;
        fechar.onclick = () => abrirEditor(false);
        handle.tabIndex = estreito.matches ? -1 : 0;
        handle.setAttribute("aria-describedby", "m04-mover-ajuda");
        handle.onpointerdown = evento => {
            if (evento.button !== 0 || estreito.matches) return;
            evento.preventDefault();
            handle.focus();
            estado.arraste = {id: evento.pointerId, x: evento.clientX, y: evento.clientY};
        };
        const posicao = painel.querySelector("#m04-posicao");
        if (posicao) {
            posicao.value = estado.canto;
            posicao.onchange = () => {
                estado.canto = posicao.value;
                posicionar();
            };
        }
        const crenca = painel.querySelector(".m04-ir-crenca");
        if (crenca) crenca.onclick = () => {
            abrirEditor(false, false);
            const resumo = query(".st-key-m04_a_expectativas_area summary");
            resumo.focus();
            if (!resumo.closest("details").open) resumo.click();
            resumo.scrollIntoView({block: "start"});
        };
        abrirEditor(estado.aberto, false);
    }

    function gerirConfirmacao() {
        const caixa = query("[class*='st-key-m04_a_confirmar_']");
        const acao = caixa?.className.match(/st-key-m04_a_confirmar_(\w+)/)?.[1];
        if (voltou) estado.confirmacao = acao;
        if (acao && estado.confirmacao !== acao) {
            const cancelar = caixa.querySelector(".st-key-m04_a_cancelar button");
            if (!cancelar) return;
            cancelar.focus();
        }
        if (!acao && estado.confirmacao) {
            const anterior = query(`.st-key-m04_a_${estado.confirmacao} button`);
            if (anterior && !anterior.disabled) anterior.focus();
            else query(".st-key-m04_a_fixar button")?.focus();
        }
        estado.confirmacao = acao;
    }

    function focarFora(evento) {
        const painel = query(EDITOR);
        const alvo = evento.target;
        if (!estado.aberto || !painel || painel.contains(alvo) || !alvo.matches(":focus-visible")) return;
        const r = alvo.getBoundingClientRect();
        const p = painel.getBoundingClientRect();
        if (!(r.right > p.left && r.left < p.right && r.bottom > p.top && r.top < p.bottom)) return;
        if (estreito.matches) {
            alvo.scrollIntoView({block: "start"});
        } else {
            const direita = r.left < innerWidth / 2;
            const baixo = r.top < innerHeight / 2;
            posicionar((baixo ? "i" : "s") + (direita ? "d" : "e"));
        }
    }

    function avisar() {
        const destino = query(`${RAIZ} .m04-aviso-vista`);
        if (!destino) return;
        const motivos = [...new Set(estado.avisos.values())];
        const mensagem = motivos.length ? `Enquadramento padrão recuperado. ${motivos.join(" ")}` : "";
        if (destino.textContent !== mensagem) destino.textContent = mensagem;
    }

    function rolagemDaFormula() {
        const formula = query(".st-key-m04_a_expectativas_area .katex-display");
        if (!formula) return;
        // Em largura suficiente, a fórmula volta a sair da ordem de tabulação.
        if (formula.clientWidth && formula.scrollWidth > formula.clientWidth) {
            formula.tabIndex = 0;
        } else {
            formula.removeAttribute("tabindex");
        }
    }

    function atualizar() {
        if (!query(RAIZ) || editorial.montagem !== montagem) return;
        atribuir(html, "lang", "pt-BR");
        atribuir(html, "data-m04-tema", tema());
        identificarLateral(atribuir);
        vincularEditor();
        rolagemDaFormula();
        for (const campo of document.querySelectorAll(`${RAIZ} [data-testid="stSlider"] input[type="range"]`)) {
            if (sliders.has(campo)) continue;
            nomesSliders.observe(campo, {attributeFilter: ["aria-labelledby"]});
            sliders.add(campo);
            nomeSlider(campo);
        }
        botoesDePerfil();
        gerirConfirmacao();
        voltou = false;
        const figuras = [...document.querySelectorAll(`${RAIZ} .js-plotly-plot`)]
            .filter(g => g.layout?.meta?.contexto && g.layout.meta.revisao === estado.revisao && g.getClientRects().length);
        const modo = tema();
        for (const grafico of figuras) atualizarGrafico(grafico, modo, estado, avisar);
        avisar();
        painelExportacao(figuras, modo);
    }

    let quadro;
    const agendar = () => {
        if (!parentElement.isConnected) {
            desmontar();
            return;
        }
        cancelAnimationFrame(quadro);
        quadro = requestAnimationFrame(atualizar);
    };
    const observador = new MutationObserver(agendar);
    const sliders = new WeakSet();
    const nomesSliders = new MutationObserver(eventos => eventos.forEach(({target}) => nomeSlider(target)));
    observador.observe(document.body, {childList: true, subtree: true});
    const editor = query(EDITOR);
    function redimensionar() {
        const painel = query(EDITOR);
        const foco = document.activeElement;
        if (estado.aberto && estreito.matches && painel?.contains(foco) && foco.matches(".m04-mover")) {
            painel.querySelector(".m04-fechar")?.focus({preventScroll: true});
        }
        rolagemDaFormula();
        posicionar();
    }
    const tamanho = new ResizeObserver(redimensionar);
    if (editor) tamanho.observe(editor);
    document.addEventListener("keydown", teclado, true);
    document.addEventListener("focusin", focarFora);
    document.addEventListener("pointermove", arrastar);
    document.addEventListener("pointerup", soltar);
    document.addEventListener("pointercancel", soltar);
    window.addEventListener("blur", soltar);
    window.addEventListener("resize", redimensionar);
    window.addEventListener("m04-plotly", agendar);
    sistema.addEventListener("change", agendar);
    estreito.addEventListener("change", agendar);
    let desmontado = false;
    function desmontar() {
        if (desmontado) return;
        desmontado = true;
        observador.disconnect();
        aoDesmontar?.();
        if (editorial.montagem === montagem) {
            editorial.ativo = undefined;
            editorial.montagem = undefined;
            editorial.desmontar = undefined;
            for (const [no, locais] of atributos) {
                for (const [nome, {anterior, valor}] of locais) {
                    if (no.getAttribute(nome) !== valor) continue;
                    if (anterior === null) no.removeAttribute(nome);
                    else no.setAttribute(nome, anterior);
                }
                no.querySelector(":scope > .m04-acoes-rotulo")?.remove();
            }
        }
        nomesSliders.disconnect();
        tamanho.disconnect();
        soltar();
        cancelAnimationFrame(quadro);
        document.removeEventListener("keydown", teclado, true);
        document.removeEventListener("focusin", focarFora);
        document.removeEventListener("pointermove", arrastar);
        document.removeEventListener("pointerup", soltar);
        document.removeEventListener("pointercancel", soltar);
        window.removeEventListener("blur", soltar);
        window.removeEventListener("resize", redimensionar);
        window.removeEventListener("m04-plotly", agendar);
        sistema.removeEventListener("change", agendar);
        estreito.removeEventListener("change", agendar);
    }
    editorial.desmontar = desmontar;
    agendar();
    return desmontar;
}
