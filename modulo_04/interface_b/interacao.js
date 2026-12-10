function ajustarRotulo(grafico) {
    const rotulo = grafico?.layout?.annotations?.[0];
    const anotacao = grafico?.querySelector(".annotation");
    const caixa = anotacao?.querySelector(".bg")?.getBoundingClientRect();
    if (!rotulo || !caixa?.width) return;

    const {xaxis, yaxis} = grafico._fullLayout;
    const x = xaxis.d2p(rotulo.x), y = yaxis.d2p(rotulo.y);
    const marcadores = grafico.data.filter(s => s.mode === "markers").map(s => ({
        x: xaxis.d2p(s.x[0]), y: yaxis.d2p(s.y[0]), raio: s.marker.size / 2 + 2,
    }));
    const dx = x <= xaxis._length / 2 ? 1 : -1;
    const dy = y >= yaxis._length / 2 ? 1 : -1;
    const candidatos = [[dx, dy], [dx, -dy], [-dx, dy], [-dx, -dy],
                        [dx, 0], [-dx, 0], [0, dy], [0, -dy]];
    let melhor;
    for (const [h, v] of candidatos) {
        const xshift = h * 16, yshift = v * (h ? 8 : 16);
        const esquerda = x + xshift - caixa.width * (h < 0 ? 1 : h === 0 ? .5 : 0);
        const topo = y - yshift - caixa.height * (v > 0 ? 1 : v === 0 ? .5 : 0);
        const direita = esquerda + caixa.width, baixo = topo + caixa.height;
        const fora = Math.max(0, 2 - esquerda, direita - xaxis._length + 2,
                             2 - topo, baixo - yaxis._length + 2);
        const colisoes = marcadores.filter(p => p.x + p.raio > esquerda && p.x - p.raio < direita
                                              && p.y + p.raio > topo && p.y - p.raio < baixo).length;
        const custo = (fora > 0 ? 100 + fora : 0) + colisoes * 20;
        if (!melhor || custo < melhor.custo) melhor = {custo, esquerda, topo};
    }
    // Move somente o grupo SVG da anotação para evitar um novo layout durante a renderização do Streamlit.
    const origem = grafico.getBoundingClientRect();
    const moverX = origem.left + xaxis._offset + melhor.esquerda - caixa.left;
    const moverY = origem.top + yaxis._offset + melhor.topo - caixa.top;
    if (Math.abs(moverX) < 1 && Math.abs(moverY) < 1) return;
    const transformacoes = anotacao.transform.baseVal;
    const anterior = transformacoes.numberOfItems ? transformacoes.getItem(0).matrix : null;
    const tx = (anterior?.e ?? 0) + moverX;
    const ty = (anterior?.f ?? 0) + moverY;
    anotacao.setAttribute("transform", `translate(${tx},${ty})`);
}

// A projeção do ponteiro produz índices da malha. O servidor reconstrói e valida as quantidades.
export default function(componente) {
    const {data, setTriggerValue} = componente;
    const passo = Number(data.passo);
    let inicio;

    function selecionavel(grafico) {
        return grafico?.isConnected && grafico.layout?.meta?.selecao && grafico.layout.meta.revisao === data.revisao;
    }

    function posicao(grafico, evento) {
        const caixa = grafico.getBoundingClientRect();
        const {xaxis, yaxis} = grafico._fullLayout;
        const x = evento.clientX - caixa.left - xaxis._offset;
        const y = evento.clientY - caixa.top - yaxis._offset;
        if (x < 0 || y < 0 || x > xaxis._length || y > yaxis._length) return null;
        return [xaxis.p2d(x), yaxis.p2d(y)];
    }

    function pressionar(evento) {
        if (evento.button !== 0) return;
        const grafico = evento.target.closest(".st-key-m04_b_plano .js-plotly-plot");
        if (selecionavel(grafico) && grafico._fullLayout && posicao(grafico, evento)) {
            inicio = {id: evento.pointerId, x: evento.clientX, y: evento.clientY, grafico};
        }
    }

    function soltar(evento) {
        const origem = inicio;
        inicio = null;
        if (origem?.id !== evento.pointerId || !selecionavel(origem.grafico)) return;
        if (Math.hypot(evento.clientX - origem.x, evento.clientY - origem.y) > 5) return;
        const valores = posicao(origem.grafico, evento);
        if (!valores) return;
        const indices = valores.map(valor => Math.round(valor / passo));
        const valido = indices.every(indice => Number.isSafeInteger(indice) && indice >= 0 && indice <= data.fim);
        setTriggerValue("escolha", {revisao: data.revisao, indices: valido ? indices : null});
    }

    function cancelar() {
        inicio = null;
    }

    function desmontarPlano() {
        cancelar();
        document.removeEventListener("pointerdown", pressionar, true);
        document.removeEventListener("pointerup", soltar, true);
        document.removeEventListener("pointercancel", cancelar, true);
        document.documentElement.removeAttribute("data-m04-selecao");
    }

    const desmontarEditorial = editorial(componente, desmontarPlano);
    if (!componente.parentElement.isConnected) return desmontarEditorial;
    document.documentElement.toggleAttribute("data-m04-selecao", data.selecao);
    document.addEventListener("pointerdown", pressionar, true);
    document.addEventListener("pointerup", soltar, true);
    document.addEventListener("pointercancel", cancelar, true);
    return desmontarEditorial;
}
