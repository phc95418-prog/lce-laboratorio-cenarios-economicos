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

const montagens = new WeakMap();

export default function(component) {
  const {parentElement, data, setTriggerValue} = component;
  const root = parentElement.querySelector('.m03-plot');
  const anterior = montagens.get(root);
  anterior?.desmontar();
  const montagem = {trabalho: anterior?.trabalho || Promise.resolve()};
  montagens.set(root, montagem);
  let disposed = false;
  let Plotly;
  let observer;
  let tamanho;
  let lerTema;
  let click;
  let relayout;
  let duploClique;
  const sistema = window.matchMedia('(prefers-color-scheme: dark)');
  const vigente = () => !disposed && root.isConnected && montagens.get(root) === montagem;
  const enfileirar = tarefa => {
    montagem.trabalho = montagem.trabalho.then(() => vigente() && tarefa()).catch(erro => {
      console.error('Não foi possível atualizar o gráfico do consumidor.', erro);
    });
  };
  montagem.trabalho = montagem.trabalho.then(async () => {
    if (!vigente()) return;
    Plotly = await loadPlotly();
    if (!vigente()) return;
    const layout = structuredClone(data.layout);
    const base = {x: layout.xaxis.range.slice(), y: layout.yaxis.range.slice()};
    const view = data.view || base;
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
    const restaurar = () => {
      if (!vigente()) return;
      setTriggerValue('view_event', {view: null, id: Date.now()});
      enfileirar(() => Plotly.relayout(root, {
        'xaxis.autorange': false, 'yaxis.autorange': false,
        'xaxis.range': [...base.x], 'yaxis.range': [...base.y],
      }));
    };
    let restaurando = false;
    const reset = () => {
      restaurando = true;
      restaurar();
    };
    await Plotly.newPlot(root, traces, layout, {
      ...localePlotlyLCE, responsive: false, scrollZoom: true, displayModeBar: true, displaylogo: false,
      doubleClick: false, modeBarButtonsToRemove: ['resetScale2d'],
      modeBarButtonsToAdd: [{
        name: 'Restaurar enquadramento de referência', icon: Plotly.Icons.home, click: reset,
      }],
    });
    if (!vigente()) return;
    root.dataset.plotlyVersion = Plotly.version;

    // A mudança de aparência é uma atualização do Plotly existente. Nenhum
    // intervalo, gesto, alvo de clique ou valor é enviado ao Streamlit.
    lerTema = () => {
      if (!vigente()) return;
      const novo = lerTemaGrafico(app);
      if (novo.fundo === tema.fundo) return;
      tema = novo;
      enfileirar(() => Plotly.update(root, estilo.tracos(novo), estilo.layout(novo)));
    };
    observer = new MutationObserver(lerTema);
    observer.observe(app, {attributes: true, attributeFilter: ['class', 'style']});
    observer.observe(document.documentElement, {attributes: true, attributeFilter: ['class', 'style']});
    sistema.addEventListener('change', lerTema);
    lerTema();
    tamanho = new ResizeObserver(() => {
      const largura = root.clientWidth;
      if (!vigente() || !largura || Math.abs(root._fullLayout.width - largura) < 1) return;
      enfileirar(() => {
        const atual = root.clientWidth;
        if (atual && Math.abs(root._fullLayout.width - atual) >= 1) {
          return Plotly.relayout(root, {width: atual});
        }
      });
    });
    tamanho.observe(root);
    let current = view;
    click = event => {
      if (!vigente()) return;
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
    };
    relayout = event => {
      if (!vigente() || restaurando) return;
      if (!Object.keys(event).some(k => /^(xaxis|yaxis)\.(range|autorange)/.test(k))) return;
      const next = {x: [...root._fullLayout.xaxis.range], y: [...root._fullLayout.yaxis.range]};
      if (JSON.stringify(next) !== JSON.stringify(current)) {
        current = next;
        root.dataset.lastView = JSON.stringify(next);
        setTriggerValue('view_event', {view: next, id: Date.now()});
      }
    };
    root.on('plotly_click', click);
    root.on('plotly_relayout', relayout);
    duploClique = reset;
    root.on('plotly_doubleclick', duploClique);
  }).catch(error => {
    if (vigente()) root.textContent = error.message;
    console.error('Não foi possível montar o gráfico do consumidor.', error);
  });
  montagem.desmontar = () => {
    if (disposed) return;
    disposed = true;
    observer?.disconnect();
    tamanho?.disconnect();
    if (lerTema) sistema.removeEventListener('change', lerTema);
    if (click) root.removeListener?.('plotly_click', click);
    if (relayout) root.removeListener?.('plotly_relayout', relayout);
    if (duploClique) root.removeListener?.('plotly_doubleclick', duploClique);
    montagem.trabalho = montagem.trabalho.then(() => {
      if (montagens.get(root) !== montagem) return;
      if (Plotly) Plotly.purge(root);
      montagens.delete(root);
    });
  };
  return montagem.desmontar;
}
