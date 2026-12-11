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

function coresGraficoLCE(valor, tema) {
  if (Array.isArray(valor)) return valor.map(c => coresGraficoLCE(c, tema));
  if (typeof valor !== 'string') return valor;
  const cores = {
    '#355d80': tema.azul, '#b77b4e': tema.cobre, '#79658c': tema.violeta, '#273746': tema.texto,
    '#5b6a77': tema.neutro, '#778697': tema.eixo, '#fff': tema.fundo, '#ffffff': tema.fundo,
  };
  const cor = valor.toLowerCase();
  if (cores[cor]) return cores[cor];
  const area = /^rgba\((121,101,140|39,55,70|53,93,128),([\d.]+)\)$/.exec(cor);
  if (!area) return valor;
  const base = {'121,101,140': tema.violeta, '39,55,70': tema.texto, '53,93,128': tema.azul};
  return base[area[1]].replace('rgb(', 'rgba(').replace(')', ', ' + area[2] + ')');
}

function seriesGraficoLCE(dados, tema) {
  return dados.map(s => {
    const serie = {...s};
    if (s.line?.color) serie.line = {...s.line, color: coresGraficoLCE(s.line.color, tema)};
    if (s.fillcolor) serie.fillcolor = coresGraficoLCE(s.fillcolor, tema);
    if (s.fillpattern?.fgcolor) serie.fillpattern = {...s.fillpattern,
      fgcolor: coresGraficoLCE(s.fillpattern.fgcolor, tema)};
    if (s.marker) {
      const marker = {...s.marker};
      if (s.marker.color) marker.color = coresGraficoLCE(s.marker.color, tema);
      if (s.marker.line?.color) marker.line = {...s.marker.line, color: coresGraficoLCE(s.marker.line.color, tema)};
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

function layoutGraficoLCE(original, tema) {
  const axis = eixo => ({
    ...eixo,
    color: tema.texto, gridcolor: tema.grade, zerolinecolor: tema.eixo,
    linecolor: tema.eixo, tickcolor: tema.eixo, tickfont: {...eixo.tickfont, color: tema.neutro},
  });
  const layout = {
    ...original, paper_bgcolor: tema.fundo, plot_bgcolor: tema.fundo,
    font: {...original.font, family: tema.fonte, color: tema.texto},
    legend: {...original.legend, bgcolor: tema.fundo, font: {...original.legend?.font, color: tema.texto}},
    modebar: {...original.modebar, bgcolor: tema.fundo, color: tema.neutro, activecolor: tema.azul},
    xaxis: axis(original.xaxis || {}), yaxis: axis(original.yaxis || {}),
  };
  if (original.shapes) layout.shapes = original.shapes.map(s => (
    {...s, line: {...s.line, color: coresGraficoLCE(s.line?.color, tema)}}
  ));
  if (original.annotations) layout.annotations = original.annotations.map(a => (
    {...a, font: {...a.font, color: tema.texto},
      ...(a.bgcolor ? {bgcolor: tema.fundo} : {})}
  ));
  return layout;
}
