const SELETOR = "[data-lce-gei-prosa] [data-lce-gei-termo]";
const ESPERA_DICA = 300;
const TRAVESSIA_DICA = 160;
const MARGEM = 10;
const DISTANCIA = 6;

function elemento(tag, texto, classe) {
  const no = document.createElement(tag);
  if (texto) no.textContent = texto;
  if (classe) no.className = classe;
  return no;
}

function viewportAtual() {
  const visual = window.visualViewport;
  const esquerda = visual?.offsetLeft ?? 0;
  const topo = visual?.offsetTop ?? 0;
  const largura = visual?.width ?? document.documentElement.clientWidth;
  const altura = visual?.height ?? document.documentElement.clientHeight;
  return { esquerda, topo, largura, altura, direita: esquerda + largura, base: topo + altura };
}

function visivel(termo, caixa, vista) {
  return termo.isConnected && caixa.width > 0 && caixa.height > 0 &&
    caixa.right > vista.esquerda && caixa.left < vista.direita &&
    caixa.bottom > vista.topo && caixa.top < vista.base;
}

function posicionar(popup, caixa, vista, expandido) {
  const larguraUtil = Math.max(1, vista.largura - 2 * MARGEM);
  const alturaUtil = Math.max(1, vista.altura - 2 * MARGEM);
  popup.style.maxWidth = (expandido ? larguraUtil : Math.min(288, larguraUtil)) + "px";
  popup.style.width = "";
  popup.style.maxHeight = alturaUtil + "px";
  const largura = popup.offsetWidth;
  const altura = popup.offsetHeight;
  const abaixo = vista.base - caixa.bottom - MARGEM - DISTANCIA;
  const acima = caixa.top - vista.topo - MARGEM - DISTANCIA;
  const inferior = expandido && (vista.largura <= 400 || Math.max(abaixo, acima) < altura);
  popup.dataset.lceGeiPosicao = inferior ? "inferior" : "ancorada";
  if (inferior) {
    // Manter o termo visível quando couber um painel rolável abaixo dele.
    if (abaixo >= Math.min(altura, 180)) popup.style.maxHeight = abaixo + "px";
    popup.style.width = Math.min(larguraUtil, 430) + "px";
    popup.style.left = (vista.esquerda + (vista.largura - popup.offsetWidth) / 2) + "px";
    popup.style.top = (vista.base - MARGEM - popup.offsetHeight) + "px";
    return;
  }
  const porBaixo = abaixo >= altura || (acima < altura && abaixo >= acima);
  if (!expandido) popup.style.maxHeight = Math.max(48, porBaixo ? abaixo : acima) + "px";
  const esquerda = Math.min(Math.max(caixa.left, vista.esquerda + MARGEM),
    vista.direita - MARGEM - largura);
  const topo = porBaixo ? caixa.bottom + DISTANCIA : caixa.top - DISTANCIA - popup.offsetHeight;
  popup.style.left = esquerda + "px";
  popup.style.top = Math.max(vista.topo + MARGEM, Math.min(topo,
    vista.base - MARGEM - popup.offsetHeight)) + "px";
}

function preencherPainel(painel, termo, definicao, id) {
  const simbolo = elemento("span", termo.textContent, "lce-gei-simbolo");
  simbolo.setAttribute("aria-hidden", "true");
  const titulo = elemento("h3", definicao.nome);
  titulo.prepend(simbolo);
  titulo.id = id;
  const fechar = elemento("button", "×");
  fechar.type = "button";
  fechar.setAttribute("aria-label", "Fechar definição");
  const cabecalho = elemento("div", "", "lce-gei-cabecalho");
  cabecalho.append(titulo, fechar);
  painel.replaceChildren(cabecalho, elemento("p", definicao.breve), elemento("p", definicao.contexto));
  if (definicao.unidade || definicao.relacao) {
    const detalhes = elemento("dl");
    if (definicao.unidade) detalhes.append(elemento("dt", "Unidade"), elemento("dd", definicao.unidade));
    if (definicao.relacao) detalhes.append(elemento("dt", "Relação"), elemento("dd", definicao.relacao));
    painel.append(detalhes);
  }
  return fechar;
}

export default function montar({parentElement, data}) {
  const suporte = typeof HTMLElement.prototype.showPopover === "function";
  const raiz = parentElement.closest("." + CSS.escape("st-key-" + data.raiz));
  const superficies = parentElement.querySelector(".lce-gei-superficies");
  if (!suporte || !raiz || !superficies) return;

  const permanente = new AbortController();
  const fixo = {signal: permanente.signal};
  const dica = elemento("div", "", "lce-gei-dica");
  const painel = elemento("div", "", "lce-gei-painel");
  dica.id = data.raiz + "_dica";
  painel.id = data.raiz + "_painel";
  dica.setAttribute("popover", "manual");
  dica.setAttribute("role", "tooltip");
  painel.setAttribute("popover", "auto");
  painel.setAttribute("role", "dialog");
  painel.setAttribute("aria-labelledby", painel.id + "_titulo");
  superficies.replaceChildren(dica, painel);

  let atual = null;
  let emTransicao = false;
  let alvoPendente = null;
  let temporizador = 0;
  let saidaDica = 0;

  function definicao(termo) {
    const id = termo?.dataset.lceGeiTermo;
    return id && Object.hasOwn(data.definicoes, id) ? data.definicoes[id] : null;
  }

  function termoDe(no) {
    const candidato = no instanceof Element ? no.closest(SELETOR) : null;
    return candidato && raiz.contains(candidato) && definicao(candidato) ? candidato : null;
  }

  function cancelarEspera() {
    clearTimeout(temporizador);
    temporizador = 0;
    alvoPendente = null;
  }

  function cancelarSaida() {
    clearTimeout(saidaDica);
    saidaDica = 0;
  }

  function encerrar(devolverFoco = false) {
    cancelarEspera();
    cancelarSaida();
    if (!atual) return;
    const anterior = emTransicao;
    emTransicao = true;
    try {
      const {termo, popup, eventos, quadro, intersecao} = atual;
      atual = null;
      eventos.abort();
      intersecao?.disconnect();
      cancelAnimationFrame(quadro);
      if (popup.isConnected && popup.matches(":popover-open")) popup.hidePopover();
      popup.replaceChildren();
      termo.removeAttribute("aria-describedby");
      termo.setAttribute("aria-expanded", "false");
      if (devolverFoco && visivel(termo, termo.getBoundingClientRect(), viewportAtual())) {
        termo.focus({preventScroll: true});
      }
    } finally {
      emTransicao = anterior;
    }
  }

  function atualizar(sessao) {
    if (atual !== sessao) return;
    const vista = viewportAtual();
    const caixa = sessao.termo.getBoundingClientRect();
    if (!visivel(sessao.termo, caixa, vista)) {
      encerrar();
      return;
    }
    posicionar(sessao.popup, caixa, vista, sessao.popup === painel);
  }

  function abrir(termo, expandido, teclado = false) {
    const popup = expandido ? painel : dica;
    if (emTransicao || !popup.isConnected) return;
    emTransicao = true;
    try {
      const conteudo = definicao(termo);
      if (!conteudo || !visivel(termo, termo.getBoundingClientRect(), viewportAtual())) return;
      if (!expandido && atual?.popup === painel) return;
      encerrar();
      let fechar;
      if (expandido) fechar = preencherPainel(painel, termo, conteudo, painel.id + "_titulo");
      else dica.replaceChildren(elemento("strong", conteudo.nome), elemento("span", conteudo.breve));

      const eventos = new AbortController();
      const temporario = {signal: eventos.signal};
      const sessao = {termo, popup, eventos, quadro: 0, intersecao: null};
      atual = sessao;
      popup.showPopover({source: termo});
      popup.scrollTop = 0;
      if (expandido) termo.setAttribute("aria-expanded", "true");
      else termo.setAttribute("aria-describedby", dica.id);
      atualizar(sessao);
      if (atual !== sessao) return;

      const agendar = () => {
        if (sessao.quadro) return;
        sessao.quadro = requestAnimationFrame(() => {
          sessao.quadro = 0;
          atualizar(sessao);
        });
      };
      window.addEventListener("scroll", agendar, {...temporario, capture: true, passive: true});
      window.addEventListener("resize", agendar, temporario);
      window.visualViewport?.addEventListener("resize", agendar, temporario);
      window.visualViewport?.addEventListener("scroll", agendar, temporario);
      document.addEventListener("keydown", evento => {
        if (evento.key !== "Escape") return;
        evento.preventDefault();
        evento.stopPropagation();
        encerrar(expandido);
      }, {...temporario, capture: true});
      if (typeof IntersectionObserver === "function") {
        sessao.intersecao = new IntersectionObserver(registros => {
          if (atual === sessao && !registros[0]?.isIntersecting) encerrar();
        });
        sessao.intersecao.observe(termo);
      }
      fechar?.addEventListener("click", () => encerrar(true), temporario);
      if (teclado) fechar?.focus({preventScroll: true});
    } finally {
      emTransicao = false;
    }
  }

  function programarSaida() {
    cancelarSaida();
    saidaDica = setTimeout(() => {
      const termo = atual?.termo;
      if (atual?.popup === dica && !dica.matches(":hover") &&
          !termo.matches(":hover") && document.activeElement !== termo) encerrar();
    }, TRAVESSIA_DICA);
  }

  function ativarTermos() {
    if (atual && !raiz.contains(atual.termo)) encerrar();
    for (const termo of raiz.querySelectorAll(SELETOR)) {
      const conteudo = definicao(termo);
      if (!conteudo || termo.hasAttribute("role")) continue;
      termo.setAttribute("role", "button");
      termo.tabIndex = 0;
      termo.setAttribute("aria-label", termo.textContent + " — " + conteudo.nome);
      termo.setAttribute("aria-haspopup", "dialog");
      termo.setAttribute("aria-controls", painel.id);
      termo.setAttribute("aria-expanded", "false");
    }
  }

  raiz.addEventListener("pointerover", evento => {
    if (evento.pointerType !== "mouse") return;
    const termo = termoDe(evento.target);
    if (!termo || termo === termoDe(evento.relatedTarget)) return;
    cancelarEspera();
    cancelarSaida();
    if (atual?.popup === painel || atual?.termo === termo) return;
    alvoPendente = termo;
    temporizador = setTimeout(() => abrir(termo, false), ESPERA_DICA);
  }, fixo);
  raiz.addEventListener("pointerout", evento => {
    const termo = termoDe(evento.target);
    if (!termo || termo === termoDe(evento.relatedTarget)) return;
    if (alvoPendente === termo) cancelarEspera();
    if (atual?.popup === dica && atual.termo === termo) programarSaida();
  }, fixo);
  dica.addEventListener("pointerenter", cancelarSaida, fixo);
  dica.addEventListener("pointerleave", programarSaida, fixo);
  raiz.addEventListener("focusin", evento => {
    const termo = termoDe(evento.target);
    if (termo) abrir(termo, false);
  }, fixo);
  raiz.addEventListener("focusout", evento => {
    const termo = termoDe(evento.target);
    if (atual?.popup === dica && atual.termo === termo) programarSaida();
  }, fixo);
  raiz.addEventListener("click", evento => {
    const termo = termoDe(evento.target);
    if (!termo) return;
    if (atual?.popup === painel && atual.termo === termo) encerrar(true);
    else abrir(termo, true);
  }, fixo);
  raiz.addEventListener("keydown", evento => {
    const termo = termoDe(evento.target);
    if (!termo || !["Enter", " "].includes(evento.key)) return;
    evento.preventDefault();
    if (evento.repeat) return;
    if (atual?.popup === painel && atual.termo === termo) encerrar(true);
    else abrir(termo, true, true);
  }, fixo);
  painel.addEventListener("toggle", () => {
    if (atual?.popup === painel && !painel.matches(":popover-open")) encerrar();
  }, fixo);

  ativarTermos();
  const atualizacao = new MutationObserver(registros => {
    // O controle só observa as raízes editoriais da própria análise.
    const alterouProsa = registros.some(registro => [...registro.addedNodes, ...registro.removedNodes]
      .some(no => no instanceof Element &&
        (no.matches("[data-lce-gei-prosa]") || no.querySelector("[data-lce-gei-prosa]"))));
    if (alterouProsa) ativarTermos();
  });
  atualizacao.observe(raiz, {childList: true, subtree: true});

  return () => {
    encerrar();
    permanente.abort();
    atualizacao.disconnect();
    for (const termo of raiz.querySelectorAll(SELETOR)) {
      for (const atributo of ["role", "tabindex", "aria-label", "aria-haspopup", "aria-controls", "aria-expanded"]) {
        termo.removeAttribute(atributo);
      }
    }
    superficies.replaceChildren();
  };
}
