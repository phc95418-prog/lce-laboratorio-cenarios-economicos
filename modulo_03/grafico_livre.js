// Componente experimental P-04: somente eventos públicos do Plotly.js.
const EXPECTED = '3.7.0';
const loadPlotly = () => {
  if (window.Plotly?.version === EXPECTED) return Promise.resolve(window.Plotly);
  if (!window.__m03_plotly_load) {
    window.__m03_plotly_load = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'app/static/m03_plotly_3_7_0.min.js';
      script.onload = () => window.Plotly?.version === EXPECTED
        ? resolve(window.Plotly) : reject(new Error('Versão inesperada de Plotly.js: ' + window.Plotly?.version));
      script.onerror = () => reject(new Error('Plotly.js local indisponível; inicie com --server.enableStaticServing true'));
      document.head.appendChild(script);
    });
  }
  return window.__m03_plotly_load;
};

const papeis = {
  '#2878b5': 'azul',     // Restrição atual ou compartilhada.
  '#ae4561': 'violeta',  // Escolha manual e sua curva.
  '#21805c': 'texto',    // Ótimo e sua curva.
  '#867a9b': 'secundario',
  '#ad4561': 'violeta',  // Perfil A ou cesta/curva inicial.
  '#177e70': 'azul',     // Perfil B ou cesta/curva final.
  '#a36a1b': 'cobre',    // Compensação de Hicks.
  '#7353a6': 'texto',    // Coincidência identificada no rótulo.
  '#c15525': 'cobre',    // Efeito de Hicks.
};

function lerTemaGrafico(app) {
  const tokens = {
    fundo: 'superficie', texto: 'texto', secundario: 'secundario', azul: 'ativo',
    cobre: 'grafico-cobre', violeta: 'grafico-violeta', grade: 'divisoria', eixo: 'contorno',
  };
  // A propriedade color resolve light-dark() segundo o esquema nativo.
  const amostra = document.createElement('span');
  amostra.hidden = true;
  app.appendChild(amostra);
  const tema = {};
  for (const [papel, token] of Object.entries(tokens)) {
    amostra.style.color = 'var(--lce-' + token + ')';
    tema[papel] = getComputedStyle(amostra).color;
  }
  amostra.remove();
  tema.fonte = getComputedStyle(app).getPropertyValue('--lce-fonte').trim();
  return tema;
}

function estilizarGrafico(layout, traces, tema, comparativo) {
  const cor = (original, t) => t[papeis[original?.toLowerCase()]] || original;
  const layoutTematico = t => {
    const attrs = {
      paper_bgcolor: t.fundo, plot_bgcolor: t.fundo,
      'font.family': t.fonte, 'font.color': t.texto, 'font.size': 13,
      'legend.bgcolor': t.fundo, 'legend.font.color': t.texto,
      'modebar.bgcolor': t.fundo, 'modebar.color': t.secundario, 'modebar.activecolor': t.azul,
      'hoverlabel.bgcolor': t.fundo, 'hoverlabel.font.color': t.texto,
    };
    for (const eixo of ['xaxis', 'yaxis']) {
      attrs[eixo + '.color'] = t.texto;
      attrs[eixo + '.gridcolor'] = t.grade;
      attrs[eixo + '.zerolinecolor'] = t.eixo;
      attrs[eixo + '.linecolor'] = t.eixo;
      attrs[eixo + '.tickfont.color'] = t.secundario;
    }
    return attrs;
  };
  const coresSetas = (layout.annotations || []).map(a => a.arrowcolor);
  const estiloLayout = t => {
    const attrs = layoutTematico(t);
    coresSetas.forEach((original, i) => {
      if (original) attrs['annotations[' + i + '].arrowcolor'] = cor(original, t);
    });
    return attrs;
  };
  const partes = {font: {}, legend: {font: {}}, modebar: {}, hoverlabel: {font: {}}};
  Object.assign(layout, {...partes, legend: {...layout.legend, ...partes.legend}});
  for (const [key, value] of Object.entries(layoutTematico(tema))) {
    const caminho = key.split('.');
    const prop = caminho.pop();
    let objeto = layout;
    for (const segmento of caminho) objeto = (objeto[segmento] ??= {});
    objeto[prop] = value;
  }
  const coresLinhas = traces.map(trace => trace.line?.color);
  const coresMarcadores = traces.map(trace => trace.marker?.color);
  const estiloTracos = t => ({
    'line.color': coresLinhas.map(original => cor(original, t) ?? null),
    'marker.color': coresMarcadores.map(original => cor(original, t) ?? null),
  });
  traces.forEach((trace, i) => {
    if (coresLinhas[i]) trace.line.color = cor(coresLinhas[i], tema);
    if (!coresMarcadores[i]) return;
    trace.marker.color = cor(coresMarcadores[i], tema);
    if (coresMarcadores[i] === '#21805C') trace.marker.symbol = 'circle-open-dot';
    if (comparativo && trace.marker.symbol === 'square') trace.marker.symbol = 'square-open-dot';
    if (comparativo && trace.marker.symbol === 'circle') {
      const referencia = trace.name === 'Cesta A';
      trace.marker.symbol = referencia ? 'circle-open' : 'circle-open-dot';
      if (referencia) {
        coresMarcadores[i] = '#867A9B';
        trace.marker.color = cor(coresMarcadores[i], tema);
      }
    }
  });
  (layout.annotations || []).forEach((a, i) => {
    if (coresSetas[i]) a.arrowcolor = cor(coresSetas[i], tema);
  });
  return {layout: estiloLayout, tracos: estiloTracos};
}

export default function(component) {
  const {parentElement, data, setTriggerValue} = component;
  const root = parentElement.querySelector('.m03-plot');
  let disposed = false;
  let observer;
  const sistema = window.matchMedia('(prefers-color-scheme: dark)');
  let atualizarTema;
  loadPlotly().then(async Plotly => {
    if (disposed) return;
    const layout = structuredClone(data.layout);
    const view = data.view || {x: layout.xaxis.range.slice(), y: layout.yaxis.range.slice()};
    layout.xaxis.range = view.x.slice();
    layout.yaxis.range = view.y.slice();
    // A API JS do Plotly recebe títulos em objetos, inclusive neste adaptador direto.
    for (const eixo of ['xaxis', 'yaxis']) {
      layout[eixo].title = {text: layout[eixo].title, standoff: 8};
    }
    const app = root.closest('.stApp') || document.body;
    const traces = structuredClone(data.traces);
    let tema = lerTemaGrafico(app);
    const estilo = estilizarGrafico(layout, traces, tema, !!data.clickTargets);
    Plotly.purge(root);
    root.replaceChildren();
    await Plotly.newPlot(root, traces, layout,
      {responsive: true, scrollZoom: true, displayModeBar: true, displaylogo: false});
    if (disposed) return;
    root.dataset.plotlyVersion = Plotly.version;

    // A mudança de aparência é uma atualização do Plotly existente. Nenhum
    // intervalo, gesto, alvo de clique ou valor é enviado ao Streamlit.
    let trabalho = Promise.resolve();
    atualizarTema = () => {
      const novo = lerTemaGrafico(app);
      if (disposed || novo.fundo === tema.fundo) return;
      tema = novo;
      trabalho = trabalho.then(() => {
        if (disposed) return;
        const attrs = estilo.layout(novo);
        for (const eixo of ['xaxis', 'yaxis']) {
          attrs[eixo + '.range'] = [...root._fullLayout[eixo].range];
        }
        return Plotly.update(root, estilo.tracos(novo), attrs);
      }).catch(console.error);
    };
    observer = new MutationObserver(atualizarTema);
    observer.observe(app, {attributes: true, attributeFilter: ['class', 'style']});
    observer.observe(document.documentElement, {attributes: true, attributeFilter: ['class', 'style']});
    sistema.addEventListener('change', atualizarTema);
    atualizarTema();
    let current = view;
    root.on('plotly_click', event => {
      if (data.clickTargets) {
        const point = event.points?.find(p => data.clickTargets[String(p.curveNumber)]);
        const target = point && data.clickTargets[String(point.curveNumber)];
        if (target) setTriggerValue('clicked', {target, id: Date.now()});
        return;
      }
      const x = Number(event.xvals?.[0]);
      const y = Number(event.yvals?.[0]);
      if (Number.isFinite(x) && Number.isFinite(y)) {
        const payload = {x: String(x), y: String(y), id: Date.now()};
        root.dataset.lastClick = JSON.stringify(payload);
        setTriggerValue('clicked', payload);
      }
    });
    root.on('plotly_relayout', event => {
      if (event['xaxis.autorange'] || event['yaxis.autorange']) {
        setTriggerValue('view_event', {view: null, id: Date.now()});
        return;
      }
      const next = {x: current.x.slice(), y: current.y.slice()};
      for (const axis of ['xaxis', 'yaxis']) {
        const target = axis === 'xaxis' ? next.x : next.y;
        if (Array.isArray(event[axis + '.range'])) {
          target[0] = event[axis + '.range'][0];
          target[1] = event[axis + '.range'][1];
        }
        for (const i of [0, 1]) {
          const value = event[axis + '.range[' + i + ']'];
          if (value !== undefined) target[i] = value;
        }
      }
      if (JSON.stringify(next) !== JSON.stringify(current)) {
        current = next;
        root.dataset.lastView = JSON.stringify(next);
        setTriggerValue('view_event', {view: next, id: Date.now()});
      }
    });
  }).catch(error => { root.textContent = error.message; });
  return () => {
    disposed = true;
    observer?.disconnect();
    if (atualizarTema) sistema.removeEventListener('change', atualizarTema);
    if (window.Plotly?.version === EXPECTED) window.Plotly.purge(root);
  };
}
