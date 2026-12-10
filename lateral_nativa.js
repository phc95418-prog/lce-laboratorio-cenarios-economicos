// Controles nativos do Streamlit 1.66. O estado da seção e a semântica dos
// botões são mantidos pelo framework.
function observarLateralNativa(parentElement, aoLerEstado, aoDesmontar) {
    window.lceDesmontarLateralNativa?.();
    const lateral = () => document.querySelector('[data-testid="stSidebar"]');
    const abrir = 'button[data-testid="stExpandSidebarButton"], [data-testid="stExpandSidebarButton"] button';
    const fechar = '[data-testid="stSidebarCollapseButton"] button';
    const aberta = painel => painel?.dataset.collapsed === "false";

    // O acionador de fechar fica oculto sem hover em desktop no Streamlit.
    const estilo = document.createElement("style");
    estilo.textContent = `@media screen {
        [data-testid="stSidebar"][data-collapsed="false"] [data-testid="stSidebarCollapseButton"] {
            visibility: visible;
        }
    }`;
    document.head.append(estilo);

    let observado, inertAnterior, transferirFoco, comandoEnviado, estadoPendente;
    let focoNaLateral = lateral()?.contains(document.activeElement);

    function liberarPainel() {
        if (observado) observado.inert = inertAnterior;
    }

    function sobreposta() {
        const principal = document.querySelector('[data-testid="stMain"]');
        return principal && getComputedStyle(principal).position === "absolute";
    }

    function registrarComando(evento) {
        if (!evento.isTrusted) return;
        if (evento.target.closest(abrir)) transferirFoco = "painel";
        else if (evento.target.closest(fechar)) transferirFoco = "acionador";
    }

    function teclado(evento) {
        const painel = lateral();
        if (evento.defaultPrevented || !aberta(painel) || !painel.contains(evento.target)) return;
        const retroceder = evento.key === "Tab" && evento.shiftKey && sobreposta() &&
            evento.target.matches(fechar);
        if (evento.key !== "Escape" && !retroceder) return;
        const comando = painel.querySelector(fechar);
        if (!comando) return;
        evento.preventDefault();
        transferirFoco = "acionador";
        comando.click();
    }

    function aoFocar(evento) {
        const painel = lateral();
        const dentro = painel?.contains(evento.target);
        if (focoNaLateral && !dentro && aberta(painel) && sobreposta() &&
            evento.target.matches(":focus-visible")) {
            // Libera a área encoberta, preservando o próximo destino do Tab.
            painel.querySelector(fechar)?.click();
        }
        focoNaLateral = dentro;
    }

    function sincronizar() {
        const painel = lateral();
        if (painel !== observado) {
            liberarPainel();
            atributos.disconnect();
            observado = painel;
            if (painel) {
                inertAnterior = painel.inert;
                atributos.observe(painel, {attributes: true, attributeFilter: ["data-collapsed"]});
            }
        }
        if (!painel?.hasAttribute("data-collapsed")) return;

        const abertura = aberta(painel);
        if (painel.inert === abertura) {
            if (!abertura && focoNaLateral) transferirFoco ||= "acionador";
            painel.inert = !abertura;
        }
        estadoPendente = aoLerEstado?.(abertura);
        if (estadoPendente !== undefined && estadoPendente !== abertura) {
            const comando = document.querySelector(estadoPendente ? abrir : fechar);
            if (comando && comando !== comandoEnviado) {
                comandoEnviado = comando;
                if (!estadoPendente && focoNaLateral) transferirFoco = "acionador";
                comando.click();
            }
        } else {
            comandoEnviado = undefined;
        }
        if (transferirFoco && abertura === (transferirFoco === "painel")) {
            const alvo = document.querySelector(abertura ? fechar : abrir);
            if (alvo) {
                transferirFoco = undefined;
                alvo.focus({preventScroll: true});
            }
        }
    }

    const atributos = new MutationObserver(sincronizar);
    const elementos = new MutationObserver(() => {
        if (!parentElement.isConnected) desmontar();
        else if (!observado?.isConnected || transferirFoco || estadoPendente !== undefined) sincronizar();
    });
    elementos.observe(document.body, {subtree: true, childList: true});
    document.addEventListener("click", registrarComando, true);
    document.addEventListener("keydown", teclado);
    document.addEventListener("focusin", aoFocar);
    let desmontado = false;
    function desmontar() {
        if (desmontado) return;
        desmontado = true;
        if (window.lceDesmontarLateralNativa === desmontar) {
            delete window.lceDesmontarLateralNativa;
        }
        atributos.disconnect();
        elementos.disconnect();
        liberarPainel();
        estilo.remove();
        document.removeEventListener("click", registrarComando, true);
        document.removeEventListener("keydown", teclado);
        document.removeEventListener("focusin", aoFocar);
        aoDesmontar?.();
    }
    window.lceDesmontarLateralNativa = desmontar;
    if (parentElement.isConnected) sincronizar();
    else desmontar();
    return desmontar;
}
