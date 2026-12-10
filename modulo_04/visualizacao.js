function prepararPosicaoVisualizacao({sessao, ambiente}) {
    if (window.lceM04Visualizacao?.sessao !== sessao) {
        window.lceM04Visualizacao = {sessao, posicoes: new Map()};
    }
    const {posicoes} = window.lceM04Visualizacao;
    const seletorGatilho = `.st-key-m04_${ambiente.toLowerCase()}_visualizacao [data-testid="stPopoverButton"]`;
    const viewport = window.visualViewport;
    const margem = 8;
    const setas = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};
    const ciclo = new AbortController();
    let alca, painel, eventosDaAlca, arraste, quadro;

    function posicionar(posicao = posicoes.get(ambiente)) {
        if (!painel?.isConnected || !posicao) return;
        const esquerda = (viewport?.offsetLeft ?? 0) + margem;
        const topo = (viewport?.offsetTop ?? 0) + margem;
        const largura = (viewport?.width ?? innerWidth) - 2 * margem;
        const altura = (viewport?.height ?? innerHeight) - 2 * margem;
        painel.style.setProperty("--m04-visualizacao-largura", `${largura}px`);
        painel.style.setProperty("--m04-visualizacao-altura", `${altura}px`);
        painel.dataset.m04Reposicionado = "";
        const caixa = painel.getBoundingClientRect();
        const x = Math.max(esquerda, Math.min(posicao.x, esquerda + largura - caixa.width));
        const y = Math.max(topo, Math.min(posicao.y, topo + altura - caixa.height));
        painel.style.setProperty("--m04-visualizacao-x", `${x}px`);
        painel.style.setProperty("--m04-visualizacao-y", `${y}px`);
        return {x, y};
    }

    function mover(x, y) {
        const posicao = posicionar({x, y});
        if (posicao) posicoes.set(ambiente, posicao);
    }

    function pressionar(evento) {
        if (!evento.isPrimary || evento.button !== 0) return;
        evento.preventDefault();
        alca.focus({preventScroll: true});
        alca.setPointerCapture(evento.pointerId);
        const {left, top} = painel.getBoundingClientRect();
        arraste = {id: evento.pointerId, x: left - evento.clientX, y: top - evento.clientY};
    }

    function arrastar(evento) {
        if (arraste?.id !== evento.pointerId) return;
        if (evento.buttons & 1) mover(arraste.x + evento.clientX, arraste.y + evento.clientY);
        else soltar(evento);
    }

    function soltar(evento) {
        if (arraste?.id === evento.pointerId) arraste = undefined;
    }

    function teclado(evento) {
        if (!Object.hasOwn(setas, evento.key) || evento.altKey || evento.ctrlKey || evento.metaKey) return;
        evento.preventDefault();
        const [dx, dy] = setas[evento.key];
        const passo = evento.shiftKey ? 48 : 16;
        const {left, top} = painel.getBoundingClientRect();
        mover(left + dx * passo, top + dy * passo);
    }

    function navegarAlca(evento) {
        if (evento.key !== "Tab" || !alca?.isConnected) return;
        const gatilho = document.querySelector(seletorGatilho);
        if (gatilho?.getAttribute("aria-expanded") !== "true") return;
        const destino = evento.shiftKey
            ? evento.target === alca && gatilho
            : evento.target === gatilho && alca;
        if (!destino) return;
        evento.preventDefault();
        destino.focus();
    }

    const tamanho = new ResizeObserver(() => posicionar());
    function vincular() {
        const atual = document.querySelector('[data-testid="stPopoverBody"] .m04-mover-visualizacao');
        if (atual === alca) return;
        tamanho.disconnect();
        eventosDaAlca?.abort();
        arraste = undefined;
        alca = atual;
        painel = alca?.closest('[data-testid="stPopoverBody"]');
        if (!painel) return;
        eventosDaAlca = new AbortController();
        const opcoes = {signal: eventosDaAlca.signal};
        alca.addEventListener("pointerdown", pressionar, opcoes);
        alca.addEventListener("lostpointercapture", soltar, opcoes);
        alca.addEventListener("keydown", teclado, opcoes);
        tamanho.observe(painel);
        posicionar();
    }

    const estrutura = new MutationObserver(() => {
        cancelAnimationFrame(quadro);
        quadro = requestAnimationFrame(vincular);
    });
    estrutura.observe(document.body, {childList: true, subtree: true});
    const redimensionar = () => posicionar();
    const opcoes = {signal: ciclo.signal};
    const captura = {...opcoes, capture: true};
    document.addEventListener("keydown", navegarAlca, captura);
    document.addEventListener("pointermove", arrastar, captura);
    document.addEventListener("pointerup", soltar, captura);
    document.addEventListener("pointercancel", soltar, captura);
    window.addEventListener("resize", redimensionar, opcoes);
    viewport?.addEventListener("resize", redimensionar, opcoes);
    viewport?.addEventListener("scroll", redimensionar, opcoes);
    vincular();
    return () => {
        estrutura.disconnect();
        tamanho.disconnect();
        eventosDaAlca?.abort();
        ciclo.abort();
        cancelAnimationFrame(quadro);
    };
}
