/* Versão local mínima da API `dash` usada pelo painel (dashboard/pagina.html).
   Permite abrir o mesmo painel fora do Claude: lê os arquivos de dados/dashboard/ e redesenha
   os gráficos quando os dados carregam, um filtro muda ou a janela muda de tamanho. */
(function () {
  const BASE = '../dados/dashboard/';
  const FONTES = {
    mvi: ['csv', 'mvi_anual.csv'], crimes: ['csv', 'crimes_anual.csv'], sazonal: ['csv', 'sazonalidade_aisp22.csv'],
    correlacao: ['csv', 'correlacao_crimes.csv'], municipios: ['csv', 'municipios.csv'], geo: ['json', 'municipios_pr.geojson'],
    grupos: ['csv', 'comparacao_grupos.csv'], vitimas: ['csv', 'vitimas_sexo.csv']
  };
  const dados = {}, calcs = {}, desenhos = {}, ouvintes = [];
  let params = {};

  function estado(id) {
    if (calcs[id]) {
      const c = calcs[id], ent = c.inputs.map(estado);
      if (ent.some((e) => e.status !== 'ok')) return {status: ent.find((e) => e.status !== 'ok').status, data: null};
      try { return {status: 'ok', data: c.fn(...ent.map((e) => e.data))}; } catch (e) { console.error(e); return {status: 'error', data: null}; }
    }
    if (!(id in dados)) carregar(id);
    return dados[id];
  }
  function carregar(id) {
    const f = FONTES[id];
    if (!f) { dados[id] = {status: 'missing', data: []}; return; }
    dados[id] = {status: 'loading', data: []};
    (f[0] === 'csv' ? d3.csv(BASE + f[1]) : d3.json(BASE + f[1]))
      .then((d) => { dados[id] = {status: 'ok', data: d}; redesenhar(); })
      .catch(() => { dados[id] = {status: 'error', data: []}; redesenhar(); });
  }
  function redesenhar() {
    ouvintes.forEach((fn) => fn());
    for (const [nome, fn] of Object.entries(desenhos))
      document.querySelectorAll(`[data-draw="${nome}"]`).forEach((el) => { try { fn(el); } catch (e) { console.error(nome, e); } });
  }
  window.dash = {
    data: estado,
    draw(nome, fn) { desenhos[nome] = typeof fn === 'function' ? fn : (el) => fn.update(el, fn.mount && fn.mount(el)); },
    calc(id, cfg) { calcs[id] = cfg; },
    loader() {},
    onData(fn) { ouvintes.push(fn); },
    params: () => params,
    setParams(p) { params = {...params, ...p}; redesenhar(); },
    resetParams() { params = {...window.DASH_PARAMS}; redesenhar(); },
    setLink() {},
    refresh() {},
    colors: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
  };
  window.DASH_PARAMS = {};
  document.addEventListener('DOMContentLoaded', () => { params = {...window.DASH_PARAMS}; redesenhar(); });
  let t; window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(redesenhar, 150); });
})();
