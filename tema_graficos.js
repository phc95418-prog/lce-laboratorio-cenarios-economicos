// Os tons claros codificam papéis nas figuras Python. A troca de tema
// converte as mesmas cores em qualquer data, sem inspecionar nomes de séries.
function temaGraficoLCE(app) {
  const tokens = {
    fundo: 'superficie', texto: 'texto', neutro: 'secundario', azul: 'ativo',
    cobre: 'grafico-cobre', violeta: 'grafico-violeta', grade: 'divisoria', eixo: 'contorno',
  };
  const amostra = document.createElement('span');
  amostra.hidden = true;
  app.appendChild(amostra);
  const tema = {};
  for (const [papel, token] of Object.entries(tokens)) {
    amostra.style.color = 'var(--lce-' + token + ')';
    tema[papel] = getComputedStyle(amostra).color;
  }
  amostra.remove();
  const estilo = getComputedStyle(app);
  tema.fonte = estilo.getPropertyValue('--lce-fonte').trim();
  tema.escuro = estilo.colorScheme === 'dark';
  return tema;
}

const papeisCoresLCE = {
  '#355d80': 'azul', '#b77b4e': 'cobre', '#79658c': 'violeta', '#273746': 'texto',
  '#5b6a77': 'neutro', '#778697': 'eixo', '#fff': 'fundo', '#ffffff': 'fundo',
};

function coresGraficoLCE(valor, tema, anterior) {
  if (Array.isArray(valor)) return valor.map(c => coresGraficoLCE(c, tema, anterior));
  if (typeof valor !== 'string') return valor;
  const papelAnterior = cor => anterior && Object.values(papeisCoresLCE).find(p => anterior[p] === cor);
  const papel = papeisCoresLCE[valor.toLowerCase()] || papelAnterior(valor);
  if (papel) return tema[papel];
  const area = /^rgba\(\s*(\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\s*\)$/.exec(valor);
  if (!area) return valor;
  const rgb = area.slice(1, 4);
  const base = {'121,101,140': 'violeta', '39,55,70': 'texto', '53,93,128': 'azul'};
  const papelArea = base[rgb.join(',')] || papelAnterior('rgb(' + rgb.join(', ') + ')');
  return papelArea ? tema[papelArea].replace('rgb(', 'rgba(').replace(')', ', ' + area[4] + ')') : valor;
}

function seriesGraficoLCE(dados, tema, anterior) {
  return dados.map(s => {
    const serie = {...s};
    if (s.line?.color) serie.line = {...s.line, color: coresGraficoLCE(s.line.color, tema, anterior)};
    if (s.fillcolor) serie.fillcolor = coresGraficoLCE(s.fillcolor, tema, anterior);
    if (s.fillpattern?.fgcolor) serie.fillpattern = {...s.fillpattern,
      fgcolor: coresGraficoLCE(s.fillpattern.fgcolor, tema, anterior)};
    if (s.marker) {
      const marker = {...s.marker};
      if (s.marker.color) marker.color = coresGraficoLCE(s.marker.color, tema, anterior);
      if (s.marker.line?.color) marker.line = {...s.marker.line, color: coresGraficoLCE(s.marker.line.color, tema, anterior)};
      serie.marker = marker;
    }
    if (s.mode?.includes('text')) serie.textfont = {...s.textfont, color: tema.texto};
    if (s.type === 'bar' && s.textposition === 'inside' && s.textfont?.color) {
      const grafite = s.marker.color.toLowerCase() === '#273746';
      const cobre = s.marker.color.toLowerCase() === '#b77b4e';
      const claro = '#ffffff', escuro = '#191e26';
      serie.textfont = {...s.textfont, color: cobre || (tema.escuro && grafite) ? escuro : claro};
      if (tema.escuro && !grafite) serie.textfont.color = escuro;
    }
    return serie;
  });
}

function layoutGraficoLCE(original, tema, anterior) {
  const axis = eixo => ({
    ...eixo,
    color: tema.texto, gridcolor: tema.grade, zerolinecolor: tema.eixo,
    linecolor: tema.eixo, tickcolor: tema.eixo, tickfont: {...eixo.tickfont, color: tema.neutro},
    ...(anterior && eixo.title && {title: {...eixo.title, font: {...eixo.title.font, color: tema.texto}}}),
  });
  const layout = {
    ...original, paper_bgcolor: tema.fundo, plot_bgcolor: tema.fundo,
    font: {...original.font, family: tema.fonte, color: tema.texto},
    legend: {...original.legend, bgcolor: tema.fundo, font: {...original.legend?.font, color: tema.texto}},
    modebar: {...original.modebar, bgcolor: tema.fundo, color: tema.neutro, activecolor: tema.azul},
    xaxis: axis(original.xaxis || {}), yaxis: axis(original.yaxis || {}),
  };
  if (original.shapes) layout.shapes = original.shapes.map(s => (
    {...s, line: {...s.line, color: coresGraficoLCE(s.line?.color, tema, anterior)}}
  ));
  if (original.annotations) layout.annotations = original.annotations.map(a => (
    {...a, font: {...a.font, color: tema.texto},
      ...(a.bgcolor ? {bgcolor: tema.fundo} : {})}
  ));
  return layout;
}
