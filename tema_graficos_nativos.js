const seletores = ':is(.st-key-lce_m01_root, .st-key-m02_a_root) [data-testid="stPlotlyChart"] .js-plotly-plot';

function plotlyLocal() {
  if (window.Plotly?.version === '3.7.0') return Promise.resolve(window.Plotly);
  if (!window.__m03_plotly_load) {
    window.__m03_plotly_load = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'app/static/m03_plotly_3_7_0.min.js';
      script.onload = () => resolve(window.Plotly);
      script.onerror = () => {
        delete window.__m03_plotly_load;
        reject(new Error('Plotly.js local indisponível'));
      };
      document.head.appendChild(script);
    });
  }
  return window.__m03_plotly_load;
}

export default function({parentElement}) {
  const app = parentElement.closest('.stApp');
  const conteudo = app?.querySelector('[data-testid="stMain"]');
  if (!conteudo) return;
  const sistema = window.matchMedia('(prefers-color-scheme: dark)');
  const vistas = new WeakMap();
  let frame;
  let ativa = true;
  const preparar = async () => {
    // A cópia local precisa inicializar os medidores de texto antes de
    // receber um gráfico criado pelo Plotly interno do Streamlit.
    const plotly = await plotlyLocal();
    const teste = document.createElement('div');
    teste.hidden = true;
    app.append(teste);
    try {
      await plotly.newPlot(teste, [], {width: 160, height: 160}, {staticPlot: true});
      return plotly;
    } finally {
      plotly.purge(teste);
      teste.remove();
    }
  };
  let plotlyPronto;
  async function aplicar() {
    const plots = [...conteudo.querySelectorAll(seletores)].filter(g => g._fullLayout && g.clientWidth);
    if (!plots.length) return;
    const tema = temaGraficoLCE(app);
    for (const plot of plots) {
      const salvo = vistas.get(plot);
      if (salvo?.atualizando || (salvo?.dados === plot.data && salvo.fundo === tema.fundo &&
          plot.layout.paper_bgcolor === tema.fundo)) continue;
      const propria = salvo?.dados === plot.data;
      const dados = propria
        ? salvo.origem.map((traco, i) => ({...traco, visible: plot.data[i].visible}))
        : plot.data;
      const estado = {atualizando: true};
      vistas.set(plot, estado);
      try {
        plotlyPronto ||= preparar();
        const Plotly = await plotlyPronto;
        if (!ativa || !plot.isConnected) continue;
        const layout = layoutGraficoLCE(plot.layout, tema);
        // Ler o layout vigente antes do react mantém vista, arraste e zoom.
        await Plotly.react(plot, seriesGraficoLCE(dados, tema), layout, plot._context);
        Object.assign(estado, {dados: plot.data, origem: dados, fundo: tema.fundo});
      } catch (erro) {
        console.error(erro);
      } finally {
        estado.atualizando = false;
      }
    }
  }
  const agendar = () => {
    if (!frame) frame = requestAnimationFrame(() => {
      frame = null;
      if (ativa) aplicar();
    });
  };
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
    aparencia.disconnect();
    sistema.removeEventListener('change', agendar);
    if (frame) cancelAnimationFrame(frame);
  };
}
