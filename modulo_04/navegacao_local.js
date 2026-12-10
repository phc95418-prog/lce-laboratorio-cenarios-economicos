// A lateral nativa é compartilhada. Cada núcleo guarda a sua abertura nesta página.
export default function({data}) {
    const encerrarVisualizacao = prepararPosicaoVisualizacao(data);
    const lateral = () => document.querySelector('[data-testid="stSidebar"]');
    const aberta = () => lateral()?.getAttribute("aria-expanded") === "true";
    const abrir = '[data-testid="stExpandSidebarButton"] button, button[data-testid="stExpandSidebarButton"]';
    const fechar = '[data-testid="stSidebarCollapseButton"] button';
    if (!window.lceM04Lateral || window.lceM04Lateral.sessao !== data.sessao) {
        window.lceM04Lateral = {sessao: data.sessao, locais: new Map()};
    }
    const estado = window.lceM04Lateral;
    const anterior = estado.ativo;
    if (anterior && !anterior.restaurando && lateral()) anterior.aberta = aberta();

    let local = estado.locais.get(data.ambiente);
    if (local?.epoca !== data.epoca) {
        local = {epoca: data.epoca, aberta: false, restaurando: true};
        estado.locais.set(data.ambiente, local);
    }
    if (anterior !== local) local.restaurando = true;
    estado.ativo = local;
    let observado, comandoEnviado, transferirFoco;
    let focoNaLateral = lateral()?.contains(document.activeElement);

    function sobreposta() {
        const principal = document.querySelector('[data-testid="stMain"]');
        // No layout estreito nativo, a área principal sai da linha flex.
        return principal && getComputedStyle(principal).position === "absolute";
    }

    function registrarComando(evento) {
        if (!evento.isTrusted) return;
        if (evento.target.closest(abrir)) transferirFoco = "painel";
        else if (evento.target.closest(fechar)) transferirFoco = "acionador";
    }

    function teclado(evento) {
        const painel = lateral();
        if (!aberta() || !painel.contains(evento.target)) return;
        const retroceder = evento.key === "Tab" && evento.shiftKey && sobreposta() &&
            evento.target.matches(fechar);
        if (evento.key !== "Escape" && !retroceder) return;
        const comando = painel.querySelector(fechar);
        if (!comando) return;
        evento.preventDefault();
        evento.stopPropagation();
        transferirFoco = "acionador";
        comando.click();
    }

    function aoFocar(evento) {
        const painel = lateral();
        const dentro = painel?.contains(evento.target);
        if (focoNaLateral && !dentro && aberta() && sobreposta() &&
            evento.target.matches(":focus-visible")) {
            // Mantém o próximo destino da navegação, liberando a área encoberta.
            painel.querySelector(fechar)?.click();
        }
        focoNaLateral = dentro;
    }

    function sincronizar() {
        const painel = lateral();
        if (!painel || window.lceM04Lateral !== estado || estado.ativo !== local) return;
        if (painel !== observado) {
            atributos.disconnect();
            atributos.observe(painel, {attributes: true, attributeFilter: ["aria-expanded"]});
            observado = painel;
        }
        const recolhida = !aberta();
        if (painel.inert !== recolhida) {
            if (recolhida && focoNaLateral) transferirFoco ||= "acionador";
            painel.inert = recolhida;
        }
        if (!local.restaurando) {
            local.aberta = aberta();
            elementos.disconnect();
        } else if (aberta() === local.aberta) {
            local.restaurando = false;
            elementos.disconnect();
        } else {
            const seletor = local.aberta ? abrir : fechar;
            const comando = document.querySelector(seletor);
            if (comando && comando !== comandoEnviado) {
                comandoEnviado = comando;
                if (!local.aberta && focoNaLateral) transferirFoco = "acionador";
                comando.click();
            }
        }
        if (transferirFoco && aberta() === (transferirFoco === "painel")) {
            const alvo = document.querySelector(aberta() ? fechar : abrir);
            if (alvo) {
                transferirFoco = undefined;
                alvo.focus();
            }
        }
    }

    const atributos = new MutationObserver(sincronizar);
    const elementos = new MutationObserver(sincronizar);
    elementos.observe(document.body, {subtree: true, childList: true});
    document.addEventListener("click", registrarComando, true);
    document.addEventListener("keydown", teclado, true);
    document.addEventListener("focusin", aoFocar);
    sincronizar();
    return () => {
        encerrarVisualizacao();
        atributos.disconnect();
        elementos.disconnect();
        if (observado) observado.inert = false;
        document.removeEventListener("click", registrarComando, true);
        document.removeEventListener("keydown", teclado, true);
        document.removeEventListener("focusin", aoFocar);
    };
}
