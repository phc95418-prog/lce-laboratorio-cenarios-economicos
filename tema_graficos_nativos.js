const seletores = ':is(.st-key-lce_m01_root, .st-key-m02_a_root) [data-testid="stPlotlyChart"] .js-plotly-plot';

// O Streamlit 1.66 usa Plotly.js 4 no componente nativo.
// A cópia 3.7 usada para exportação e gráficos próprios pode substituir
// window.Plotly durante a navegação. Conserve a instância que montou o gráfico.
function plotlyNativo() {
  if (window.Plotly?.version?.startsWith('4.')) {
    window.__lcePlotlyNativo = window.Plotly;
  }
  return window.__lcePlotlyNativo;
}

export default function({parentElement}) {
  const app = parentElement.closest('.stApp');
  const conteudo = app?.querySelector('[data-testid="stMain"]');
  if (!conteudo) return;
  const sistema = window.matchMedia('(prefers-color-scheme: dark)');
  const vistas = new WeakMap();
  const inscricoes = new Map();
  const faixas = window.__lceEnquadramentosNativos ??= new Map();
  const eixos = ['xaxis', 'yaxis'];
  const identidade = plot => {
    const chave = plot.layout?.meta?.lceVista;
    return chave && [chave, plot.layout.meta.revisaoVista ?? plot.layout.uirevision];
  };
  const gestos = ['pointerdown', 'pointerup', 'click', 'wheel', 'keydown'];
  const liberar = plot => {
    const inscricao = inscricoes.get(plot);
    if (!inscricao) return;
    inscricao.remover('plotly_relayout', inscricao.escutar);
    for (const gesto of gestos) plot.removeEventListener(gesto, inscricao.interagir, true);
    inscricoes.delete(plot);
  };
  const vincular = plot => {
    if (!identidade(plot) || !plot.on || inscricoes.get(plot)?.on === plot.on) return;
    liberar(plot);
    let ultimaInteracao = -Infinity;
    const interagir = () => { ultimaInteracao = performance.now(); };
    const escutar = evento => {
      if (!ativa || !plot.isConnected || performance.now() - ultimaInteracao > 1200 ||
          !eixos.some(eixo => Object.keys(evento).some(k => k.startsWith(eixo + '.range') ||
                                                             k === eixo + '.autorange'))) return;
      const [chave, revisao] = identidade(plot);
      if (eixos.some(eixo => evento[eixo + '.autorange'] === true)) {
        faixas.delete(chave);
        return;
      }
      const ranges = eixos.map(eixo => plot._fullLayout?.[eixo]?.range?.slice());
      if (ranges.every(range => range?.length === 2 && range.every(Number.isFinite))) {
        faixas.set(chave, {revisao, ranges});
      }
    };
    for (const gesto of gestos) plot.addEventListener(gesto, interagir, true);
    plot.on('plotly_relayout', escutar);
    inscricoes.set(plot, {on: plot.on, remover: plot.removeListener, escutar, interagir});
  };
  const observados = new Set();
  let frame;
  let ativa = true;
  async function aplicar() {
    const Plotly = plotlyNativo();
    const plots = [...conteudo.querySelectorAll(seletores)].filter(g => g._fullLayout && g.clientWidth);
    for (const plot of observados) {
      if (plot.isConnected) continue;
      liberar(plot);
      tamanho.unobserve(plot);
      observados.delete(plot);
    }
    if (!Plotly || !plots.length) return;
    const tema = temaGraficoLCE(app);
    for (const plot of plots) {
      if (!observados.has(plot)) {
        tamanho.observe(plot);
        observados.add(plot);
      }
      vincular(plot);
      const id = identidade(plot);
      const guardada = id && faixas.get(id[0]);
      if (guardada && guardada.revisao !== id[1]) faixas.delete(id[0]);
      const largura = plot.clientWidth;
      const ajustado = Math.abs(plot._fullLayout.width - largura) < 1;
      const salvo = vistas.get(plot);
      if (salvo?.atualizando || (ajustado && salvo?.dados === plot.data && salvo.fundo === tema.fundo &&
          plot.layout.paper_bgcolor === tema.fundo)) continue;
      const propria = salvo?.dados === plot.data;
      const dados = propria
        ? salvo.origem.map((traco, i) => ({...traco, visible: plot.data[i].visible}))
        : plot.data;
      const estado = {atualizando: true};
      vistas.set(plot, estado);
      try {
        if (!ativa || !plot.isConnected) continue;
        const recuperar = !propria && guardada && guardada.revisao === id?.[1];
        if (recuperar && eixos.some((eixo, i) => guardada.ranges[i].some(
          (limite, j) => limite !== plot._fullLayout?.[eixo]?.range?.[j]
        ))) {
          const intervalos = Object.fromEntries(eixos.flatMap((eixo, i) => [
            [eixo + '.range', [...guardada.ranges[i]]], [eixo + '.autorange', false],
          ]));
          await Plotly.relayout(plot, intervalos);
        }
        if (!ativa || !plot.isConnected) continue;
        const layout = layoutGraficoLCE(plot.layout, tema, salvo?.tema);
        // Depois de um relayout nativo, a largura gravada pode anteceder o reflow.
        if (!ajustado) layout.width = largura;
        // Ler o layout vigente antes do react mantém vista, arraste e zoom.
        await Plotly.react(plot, seriesGraficoLCE(dados, tema, salvo?.tema), layout, plot._context);
        Object.assign(estado, {dados: plot.data, origem: dados, fundo: tema.fundo, tema});
      } catch (erro) {
        console.error(erro);
      } finally {
        estado.atualizando = false;
      }
    }
  }
  const agendar = () => {
    plotlyNativo();
    if (!frame) frame = requestAnimationFrame(() => {
      frame = null;
      if (ativa) aplicar();
    });
  };
  const tamanho = new ResizeObserver(agendar);
  const montar = new MutationObserver(agendar);
  montar.observe(conteudo, {childList: true, subtree: true});
  const aparencia = new MutationObserver(agendar);
  const atributos = {attributes: true, attributeFilter: ['class','style']};
  aparencia.observe(app, atributos);
  aparencia.observe(document.documentElement, atributos);
  sistema.addEventListener('change', agendar);
  agendar();
  return () => {
    ativa = false;
    montar.disconnect();
    tamanho.disconnect();
    observados.clear();
    for (const plot of inscricoes.keys()) liberar(plot);
    aparencia.disconnect();
    sistema.removeEventListener('change', agendar);
    if (frame) cancelAnimationFrame(frame);
  };
}
