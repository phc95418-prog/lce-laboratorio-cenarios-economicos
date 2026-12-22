const SELETOR = "[data-lce-gei-prosa] [data-lce-gei-termo]";
const ESPERA_DICA = 300;
const TRAVESSIA_DICA = 160;
const MARGEM = 8;
const DISTANCIA = 6;
const ABERTURA = "lce-gei:abrir";

export default function montar({parentElement, data}) {
  if (typeof HTMLElement.prototype.showPopover !== "function") return;
  const raiz = parentElement.closest("." + CSS.escape("st-key-" + data.raiz));
  const superficies = parentElement.querySelector(".lce-gei-superficies");
  if (!raiz || !superficies) return;

  const permanente = new AbortController();
  const fixo = {signal: permanente.signal};
  const consulta = document.createElement("div");
  consulta.id = data.raiz + "_consulta";
  consulta.setAttribute("popover", "manual");
  consulta.setAttribute("role", "tooltip");
  superficies.replaceChildren(consulta);

  let atual = null;
  let pendente = null;
  let espera = 0;
  let saida = 0;

  function definicao(termo) {
    const id = termo?.dataset.lceGeiTermo;
    return id && Object.hasOwn(data.definicoes, id) ? data.definicoes[id] : null;
  }

  function termoDe(no) {
    const candidato = no instanceof Element ? no.closest(SELETOR) : null;
    return candidato && raiz.contains(candidato) && definicao(candidato) ? candidato : null;
  }

  function cancelarEspera() {
    clearTimeout(espera);
    pendente = null;
  }

  function encerrar() {
    clearTimeout(saida);
    if (!atual) return;
    const {termo, eventos, quadro, intersecao} = atual;
    atual = null;
    eventos.abort();
    intersecao?.disconnect();
    cancelAnimationFrame(quadro);
    if (consulta.isConnected) consulta.hidePopover();
    consulta.textContent = "";
    termo.removeAttribute("aria-describedby");
    termo.setAttribute("aria-expanded", "false");
  }

  function posicionar(termo) {
    const visual = window.visualViewport;
    const esquerda = visual?.offsetLeft ?? 0;
    const topo = visual?.offsetTop ?? 0;
    const largura = visual?.width ?? document.documentElement.clientWidth;
    const altura = visual?.height ?? document.documentElement.clientHeight;
    const direita = esquerda + largura;
    const base = topo + altura;
    const caixa = termo.getBoundingClientRect();
    if (!termo.isConnected || !caixa.width || !caixa.height || caixa.right <= esquerda ||
        caixa.left >= direita || caixa.bottom <= topo || caixa.top >= base) {
      encerrar();
      return;
    }

    consulta.style.maxWidth = Math.max(1, largura - 2 * MARGEM) + "px";
    const medida = consulta.getBoundingClientRect();
    const abaixo = base - MARGEM - caixa.bottom - DISTANCIA;
    const acima = caixa.top - DISTANCIA - topo - MARGEM;
    const porBaixo = abaixo >= medida.height || abaixo >= acima;
    const x = Math.min(Math.max(caixa.left, esquerda + MARGEM), direita - MARGEM - medida.width);
    const y = porBaixo ? caixa.bottom + DISTANCIA : caixa.top - DISTANCIA - medida.height;
    consulta.style.left = x + "px";
    consulta.style.top = Math.max(topo + MARGEM, Math.min(y, base - MARGEM - medida.height)) + "px";
  }

  function abrir(termo, acionada) {
    cancelarEspera();
    if (!termo.isConnected || !consulta.isConnected || (!acionada && atual?.acionada)) return;
    // Trocar de termo reutiliza a superfície e preserva o foco e a rolagem.
    if (atual?.termo === termo) {
      atual.acionada = acionada;
      clearTimeout(saida);
      return;
    }
    document.dispatchEvent(new CustomEvent(ABERTURA, {detail: consulta}));
    encerrar();

    const eventos = new AbortController();
    const opcoes = {signal: eventos.signal};
    const sessao = {termo, acionada, eventos, quadro: 0, intersecao: null};
    atual = sessao;
    consulta.textContent = definicao(termo);
    consulta.showPopover();
    termo.setAttribute("aria-expanded", "true");
    termo.setAttribute("aria-describedby", consulta.id);
    posicionar(termo);
    if (atual !== sessao) return;

    const agendar = () => {
      if (sessao.quadro) return;
      sessao.quadro = requestAnimationFrame(() => {
        sessao.quadro = 0;
        posicionar(termo);
      });
    };
    window.addEventListener("scroll", agendar, {...opcoes, capture: true, passive: true});
    window.addEventListener("resize", agendar, opcoes);
    window.visualViewport?.addEventListener("resize", agendar, opcoes);
    window.visualViewport?.addEventListener("scroll", agendar, opcoes);
    if (typeof IntersectionObserver === "function") {
      sessao.intersecao = new IntersectionObserver(registros => {
        if (atual === sessao && !registros[0]?.isIntersecting) encerrar();
      });
      sessao.intersecao.observe(termo);
    }
  }

  function acionar(termo) {
    if (atual?.termo === termo && atual.acionada) encerrar();
    else abrir(termo, true);
  }

  function programarSaida() {
    clearTimeout(saida);
    saida = setTimeout(() => {
      if (atual && !atual.acionada && !consulta.matches(":hover") &&
          !atual.termo.matches(":hover")) encerrar();
    }, TRAVESSIA_DICA);
  }

  function ativarTermos() {
    if (atual && !raiz.contains(atual.termo)) encerrar();
    for (const termo of raiz.querySelectorAll(SELETOR)) {
      if (!definicao(termo) || termo.hasAttribute("role")) continue;
      termo.setAttribute("role", "button");
      termo.tabIndex = 0;
      termo.setAttribute("aria-controls", consulta.id);
      termo.setAttribute("aria-expanded", "false");
    }
  }

  raiz.addEventListener("pointerover", evento => {
    if (evento.pointerType !== "mouse") return;
    const termo = termoDe(evento.target);
    if (!termo || termo === termoDe(evento.relatedTarget) || atual?.acionada) return;
    cancelarEspera();
    if (atual?.termo === termo) {
      clearTimeout(saida);
      return;
    }
    // A saída da dica anterior permanece programada enquanto a nova aguarda.
    pendente = termo;
    espera = setTimeout(() => abrir(termo, false), ESPERA_DICA);
  }, fixo);
  raiz.addEventListener("pointerout", evento => {
    if (evento.pointerType !== "mouse") return;
    const termo = termoDe(evento.target);
    if (!termo || termo === termoDe(evento.relatedTarget)) return;
    if (pendente === termo) cancelarEspera();
    if (atual?.termo === termo && !atual.acionada) programarSaida();
  }, fixo);
  consulta.addEventListener("pointerenter", () => clearTimeout(saida), fixo);
  consulta.addEventListener("pointerleave", programarSaida, fixo);
  document.addEventListener(ABERTURA, evento => {
    if (evento.detail === consulta) return;
    cancelarEspera();
    encerrar();
  }, fixo);
  document.addEventListener("pointerdown", evento => {
    if (termoDe(evento.target) || consulta.contains(evento.target)) return;
    cancelarEspera();
    encerrar();
  }, {...fixo, capture: true});
  raiz.addEventListener("click", evento => {
    const termo = termoDe(evento.target);
    if (termo) acionar(termo);
  }, fixo);
  raiz.addEventListener("keydown", evento => {
    const termo = termoDe(evento.target);
    if (!termo || !["Enter", " "].includes(evento.key)) return;
    evento.preventDefault();
    if (!evento.repeat) acionar(termo);
  }, fixo);
  document.addEventListener("keydown", evento => {
    if (evento.key !== "Escape" || (!atual && !pendente)) return;
    cancelarEspera();
    if (atual && document.activeElement === atual.termo) {
      evento.preventDefault();
      evento.stopPropagation();
    }
    encerrar();
  }, {...fixo, capture: true});

  ativarTermos();
  const atualizacao = new MutationObserver(registros => {
    const alterouProsa = registros.some(registro => [...registro.addedNodes, ...registro.removedNodes]
      .some(no => no instanceof Element &&
        (no.matches(SELETOR) || no.matches("[data-lce-gei-prosa]") ||
         no.querySelector("[data-lce-gei-prosa]"))));
    if (alterouProsa) ativarTermos();
  });
  atualizacao.observe(raiz, {childList: true, subtree: true});

  // A troca de módulo pode retirar toda a árvore V2 antes do descarte do controlador.
  const conexao = new MutationObserver(() => {
    if (!superficies.isConnected) desmontar();
  });
  for (let ancestral = superficies.parentNode; ancestral; ancestral = ancestral.parentNode) {
    conexao.observe(ancestral, {childList: true});
  }

  function desmontar() {
    if (permanente.signal.aborted) return;
    cancelarEspera();
    encerrar();
    permanente.abort();
    atualizacao.disconnect();
    conexao.disconnect();
    for (const termo of raiz.querySelectorAll(SELETOR)) {
      for (const atributo of ["role", "tabindex", "aria-controls", "aria-expanded"]) {
        termo.removeAttribute(atributo);
      }
    }
    superficies.replaceChildren();
  }

  return desmontar;
}
