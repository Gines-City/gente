// Gente de Gines: draws every chart of a page from /datos.json, finds streets, remembers your section.
// The pages (written by tools/paginas.py) carry empty <div class="lienzo" data-grafico="…">: this fills them.

const V = document.documentElement.dataset.v || '';
const D = await fetch('/datos.json?v=' + V).then(r => r.json());
const G = 'gines';
const S = D.secciones;
const NS = S.map(s => s.n);
const LS = 'gente.seccion';
// Section names (chosen in instancia.json from the neighbourhoods inside each); the INE only numbers them.
const NOMBRE = Object.fromEntries(S.map(s => [s.n, s.nombre || `Sección ${s.n}`]));
const BREVE = Object.fromEntries(S.map(s => [s.n, s.nombre ? s.nombre.split(' y ')[0] : `Sección ${s.n}`]));
const titulo = n => S.find(s => s.n === n).nombre ? `${NOMBRE[n]} (sección ${n})` : `Sección ${n}`;
const etiquetas = w => w >= 560 ? NOMBRE : BREVE;
const anchoEtq = (w, px = 13) => Math.ceil(Math.max(...NS.map(n => anchoTexto(etiquetas(w)[n], px)), anchoTexto(D.municipio, px))) + 12;

// ---------- numbers ----------
const num = (v, d = 0) => v.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
const fmt = (v, u) => v == null ? '—' : u === 'eur' ? num(Math.round(v)) + ' €' : u === 'pct' ? num(v, 1) + ' %'
  : u === 'anos' ? num(v, 1) + ' años' : u === 'num' ? num(Math.round(v)) : u === 'm2' ? num(Math.round(v)) + ' m²' : u === 'c' ? num(v, 1) + ' °C' : num(v, 1);
const corto = (v, u) => v == null ? '—' : u === 'eur' ? num(Math.round(v)) + ' €' : u === 'pct' ? num(v, 1) + ' %' : u === 'num' ? num(Math.round(v))
  : u === 'm2' ? num(Math.round(v)) + ' m²' : u === 'c' ? num(v, 1) + ' °C' : num(v, 1);
// Where a figure comes from: an INE table, or the Callejero (which says its own source).
const notaFuente = d => d.fuente ? `${esc(d.fuente.t.charAt(0).toUpperCase() + d.fuente.t.slice(1))} · <a href="${esc(d.fuente.url)}">${esc(d.fuente.nombre)}</a>`
  : `${String(d.tabla).startsWith('31') || String(d.tabla).startsWith('37') ? 'Atlas de renta' : 'Censo anual'} ${d.ano} · <a href="https://www.ine.es/jaxiT3/Tabla.htm?t=${d.tabla}">INE, tabla ${d.tabla}</a>`;
const oculto = d => d.fuente ? 'sin datos' : 'oculto por el INE';
const esc = t => String(t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const minus = t => t.charAt(0).toLocaleLowerCase('es') + t.slice(1);

// ---------- your section ----------
const fija = +document.body.dataset.seccion || null;  // a section's own page
const guardada = () => { const n = +localStorage.getItem(LS); return NS.includes(n) ? n : null; };
let sel = fija || guardada();

function recordar(n) {
  if (n) localStorage.setItem(LS, n); else localStorage.removeItem(LS);
  actualizarMiSeccion();
}
function actualizarMiSeccion() {
  const n = guardada();
  const tab = document.getElementById('mi-seccion');
  if (tab) tab.href = n ? '/seccion/' + n : '/#secciones';
  const mia = document.getElementById('es-mia');
  if (mia) {
    const es = n === fija;
    mia.setAttribute('aria-pressed', es);
    mia.textContent = es ? 'Es mi sección ✓' : 'Es mi sección';
  }
}
function elegir(n) {
  sel = sel === n && !fija ? null : n;
  if (!fija) recordar(sel);
  dibujarTodo();
}

// ---------- the street search ----------
const CALLES = [];
for (const s of S) for (const c of s.calles) CALLES.push([c, s.n]);
CALLES.sort((a, b) => a[0].localeCompare(b[0], 'es'));
const norm = t => t.toLocaleLowerCase('es').normalize('NFD').replace(/\p{M}/gu, '').replace(/\s+/g, ' ').trim();
const lista = document.getElementById('calles');
if (lista) lista.innerHTML = CALLES.map(([c]) => `<option value="${esc(c)}">`).join('');
const q = document.getElementById('q');
const form = document.getElementById('buscar');

function buscar() {
  const t = norm(q.value);
  if (!t) return;
  const hit = CALLES.find(([c]) => norm(c) === t) || CALLES.find(([c]) => norm(c).includes(t))
    || CALLES.find(([c]) => t.split(' ').every(p => norm(c).includes(p)));
  if (!hit) {
    q.setCustomValidity(`No encuentro «${q.value.trim()}». Prueba con otra parte del nombre.`);
    q.reportValidity();
    return;
  }
  location.href = `/seccion/${hit[1]}?calle=${encodeURIComponent(hit[0])}`;
}
form?.addEventListener('submit', e => { e.preventDefault(); buscar(); });
q?.addEventListener('input', () => q.setCustomValidity(''));
q?.addEventListener('change', () => { if (CALLES.some(([c]) => c === q.value)) buscar(); });
document.querySelectorAll('[data-buscar]').forEach(a => a.addEventListener('click', e => {
  e.preventDefault();
  document.querySelector('.v2-side [data-v2-close]')?.click();
  q?.focus();
}));

// A section page reached from the search: say where the street is, and remember it.
if (fija) {
  const calle = new URLSearchParams(location.search).get('calle');
  const aviso = document.getElementById('encontrada');
  if (calle && aviso && S.find(s => s.n === fija).calles.includes(calle)) {
    aviso.textContent = `${calle} está en ${titulo(fija)}. La recordaremos como tu sección.`;
    aviso.hidden = false;
    recordar(fija);
  }
  document.getElementById('es-mia')?.addEventListener('click', () => recordar(guardada() === fija ? null : fija));
}
actualizarMiSeccion();

// "Mark your section" buttons
document.querySelectorAll('.tu-botones').forEach(g => g.addEventListener('click', e => {
  const b = e.target.closest('button[data-n]');
  if (b) elegir(+b.dataset.n);
}));

// ---------- charts ----------
const svgTag = (w, h, label, body) =>
  `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(label)}" xmlns="http://www.w3.org/2000/svg">${body}</svg>`;
const ancho = el => Math.max(280, Math.round(el.clientWidth || el.parentElement.clientWidth || 600));
function anchoTexto(t, px = 13) { return t.length * px * 0.56; }
const bonito = (lo, hi, n = 4) => {  // round ticks covering lo..hi
  const paso0 = (hi - lo) / n, mag = 10 ** Math.floor(Math.log10(paso0 || 1));
  const paso = [1, 2, 2.5, 5, 10].map(m => m * mag).find(p => p >= paso0) || mag * 10;
  const a = Math.floor(lo / paso) * paso, b = Math.ceil(hi / paso) * paso;
  const t = [];
  for (let v = a; v <= b + paso / 2; v += paso) t.push(+v.toFixed(6));
  return t;
};
const PALETA = ['var(--cobalt)', 'var(--teal)', 'var(--albero)', '#8a5cc2', '#8b95a8'];
const TEXTO_SOBRE = ['#fff', '#fff', '#1d1d1f', '#fff', '#fff'];

// Map: sections in a flat projection (fine at the scale of a town).
const pts = S.flatMap(s => s.geom);
const lat0 = pts.reduce((a, p) => a + p[1], 0) / pts.length, kx = Math.cos(lat0 * Math.PI / 180);
const X0 = Math.min(...pts.map(p => p[0] * kx)), X1 = Math.max(...pts.map(p => p[0] * kx));
const Y0 = Math.min(...pts.map(p => p[1])), Y1 = Math.max(...pts.map(p => p[1]));
function centro(q) {  // area centroid of a ring
  let a = 0, cx = 0, cy = 0;
  for (let i = 0; i < q.length; i++) {
    const [x1, y1] = q[i], [x2, y2] = q[(i + 1) % q.length], f = x1 * y2 - x2 * y1;
    a += f; cx += (x1 + x2) * f; cy += (y1 + y2) * f;
  }
  return a ? [cx / (3 * a), cy / (3 * a)] : q[0];
}

function mapa(el) {
  const claves = el.dataset.claves ? el.dataset.claves.split(',') : [];
  const k = el.dataset.actual || claves[0];
  const solo = +el.dataset.solo || null;
  const w = ancho(el), m = 14;
  const esca = Math.min((w - 2 * m) / (X1 - X0), (Math.min(w, 560) * 0.95 - 2 * m) / (Y1 - Y0));
  const W = (X1 - X0) * esca + 2 * m, H = (Y1 - Y0) * esca + 2 * m;
  const P = p => [(p[0] * kx - X0) * esca + m + (w - W) / 2, (Y1 - p[1]) * esca + m];
  const d = k ? D.ind[k] : null;
  const vals = d ? NS.map(n => d.v[n]).filter(v => v != null) : [];
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const clase = v => v == null ? null : Math.min(4, Math.floor((v - lo) / ((hi - lo) || 1) * 5));
  const marcada = solo || sel;
  let cuerpo = '';
  for (const s of S) {
    const q = s.geom.map(P);
    const [cx, cy] = centro(q);
    const v = d ? d.v[s.n] : null;
    const fill = d ? (v == null ? 'var(--surface-soft)' : `var(--r${clase(v)})`) : solo ? (s.n === solo ? 'var(--tu)' : 'var(--r0)') : 'var(--r1)';
    const on = s.n === marcada ? ' on' : '';
    const nota = d ? `${titulo(s.n)}: ${fmt(v, d.u)}` : titulo(s.n);
    cuerpo += `<path class="seccion${on}" data-n="${s.n}" fill="${fill}" d="M${q.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L')}Z"><title>${esc(nota)}</title></path>`;
    const conValor = d ? w >= 520 : (s.nombre && w >= 420);  // on a phone the small sections have no room for more than the number
    const tono = (d && v != null && clase(v) >= 3) || (solo && s.n === solo) ? 'num claro' : 'num';
    cuerpo += `<text class="${tono}" x="${cx.toFixed(0)}" y="${(cy - (conValor ? 7 : 0)).toFixed(0)}" text-anchor="middle" dominant-baseline="middle">${s.n}</text>`;
    if (conValor) cuerpo += `<text class="${tono}" style="font-size:12px;font-weight:600" x="${cx.toFixed(0)}" y="${(cy + 10).toFixed(0)}" text-anchor="middle" dominant-baseline="middle">${esc(d ? corto(v, d.u) : BREVE[s.n])}</text>`;
  }
  // the selected section on top, so its outline is not hidden by its neighbours
  el.innerHTML = svgTag(w, Math.round(H), d ? `Mapa de las secciones de ${D.municipio}: ${d.t}` : `Mapa de las ${S.length} secciones de ${D.municipio}`, cuerpo);
  const on = el.querySelector('path.on');
  if (on) on.parentNode.insertBefore(on, on.parentNode.querySelector('text'));
  const leyenda = el.parentElement.querySelector('ul.leyenda');
  if (leyenda) {
    if (d) {
      const paso = (hi - lo) / 5;
      leyenda.innerHTML = [0, 1, 2, 3, 4].map(i => `<li><span class="llave" style="background:var(--r${i})"></span>${esc(corto(lo + paso * i, d.u))} – ${esc(corto(i === 4 ? hi : lo + paso * (i + 1), d.u))}</li>`).join('')
        + (vals.length < NS.length ? `<li><span class="llave" style="background:var(--surface-soft)"></span>${oculto(d)}</li>` : '');
    } else leyenda.innerHTML = '';
    leyenda.hidden = !d;
  }
}

function barras(el) {
  const d = D.ind[el.dataset.clave];
  const conN = d.n && ancho(el) >= 480;  // how many people, when the table counts them
  const w = ancho(el), fila = 30, arriba = 22, izq = anchoEtq(w), der = conN ? 178 : 86, E = etiquetas(w);
  // A count (homes, people): the town is the sum of its sections, so it gets no line, only its total in words.
  const suma = d.u === 'num';
  const vals = NS.map(n => d.v[n]), g = suma ? null : d.v[G];
  const base = d.base ?? 0;  // an axis that starts above zero (temperatures), said in the note
  const tope = Math.max(...vals.filter(v => v != null), g ?? 0) * 1.04 || 1;
  const Xv = v => izq + (v - base) / (tope - base) * (w - izq - der);
  let c = '';
  NS.forEach((n, i) => {
    const y = arriba + i * fila, v = d.v[n], on = n === sel ? ' on' : '';
    c += `<g data-n="${n}"><rect class="fondo" x="${izq}" y="${y + 5}" width="${w - izq - der}" height="${fila - 10}" rx="5"/>`;
    c += `<text class="etq${on}" x="0" y="${y + fila / 2 + 4}">${esc(E[n])}</text>`;
    if (v == null) c += `<text class="oculto-ine" x="${izq + 8}" y="${y + fila / 2 + 4}">${oculto(d)}</text>`;
    else c += `<rect class="barra${on}" x="${izq}" y="${y + 5}" width="${Math.max(2, Xv(v) - izq).toFixed(1)}" height="${fila - 10}" rx="5"/>`
      + `<text class="valor${on}" x="${w - der + 8}" y="${y + fila / 2 + 4}">${esc(fmt(v, d.u))}`
      + (conN && d.n[n] != null ? `<tspan class="cuenta" dx="8">${num(d.n[n])} ${esc(d.quien)}</tspan>` : '') + `</text>`;
    c += `<title>${esc(titulo(n))}: ${esc(fmt(v, d.u))}${d.n && d.n[n] != null ? ` · ${num(d.n[n])} ${esc(d.quien)} de ${num(d.de[n])}` : ''}</title></g>`;
  });
  const h = arriba + NS.length * fila + 4;
  if (g != null) {
    const xg = Xv(g), etq = `${D.municipio}: ${fmt(g, d.u)}` + (conN && d.n[G] != null ? ` · ${num(d.n[G])} ${d.quien}` : '');
    const ancla = xg + anchoTexto(etq) / 2 > w ? 'end' : xg - anchoTexto(etq) / 2 < 0 ? 'start' : 'middle';
    c += `<line class="gines" x1="${xg.toFixed(1)}" x2="${xg.toFixed(1)}" y1="${arriba - 2}" y2="${h - 2}"/>`
      + `<text x="${xg.toFixed(1)}" y="13" text-anchor="${ancla}" style="font-weight:600">${esc(etq)}</text>`;
  }
  if (suma && d.v[G] != null) c += `<text x="${w}" y="13" text-anchor="end" style="font-weight:600">${esc(D.municipio)} entero: ${esc(fmt(d.v[G], d.u))}</text>`;
  el.innerHTML = svgTag(w, h, `${d.t} en cada sección`, c);
}

function evolucion(el) {
  const d = D.ind[el.dataset.clave];
  const anos = Object.keys(d.serie[G]).sort();
  const w = ancho(el), h = Math.round(Math.min(320, Math.max(230, w * 0.42)));
  // Wide enough: each line ends in its section's name, so no legend to decode; narrow: its number.
  const conNombre = w >= 400;
  const nombreFin = n => conNombre ? BREVE[n] : String(n);
  const m = { l: 64, r: conNombre ? Math.max(...NS.map(n => anchoTexto(BREVE[n], 12))) + 16 : 34, t: 12, b: 26 };
  const todos = [...NS, G].flatMap(u => anos.map(a => d.serie[u][a])).filter(v => v != null);
  const ticks = bonito(Math.min(...todos), Math.max(...todos));
  const lo = ticks[0], hi = ticks[ticks.length - 1];
  const X = i => m.l + i * (w - m.l - m.r) / Math.max(1, anos.length - 1);
  const Y = v => m.t + (hi - v) / ((hi - lo) || 1) * (h - m.t - m.b);
  let c = '';
  for (const t of ticks) c += `<line class="rejilla" x1="${m.l}" x2="${w - m.r}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}"/><text x="${m.l - 8}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${esc(corto(t, d.u))}</text>`;
  const cada = Math.ceil(anos.length / Math.max(2, Math.floor((w - m.l - m.r) / 46)));
  anos.forEach((a, i) => { if (i % cada === 0 || i === anos.length - 1) c += `<text x="${X(i).toFixed(1)}" y="${h - 6}" text-anchor="middle">${a}</text>`; });
  const linea = u => {
    let p = '', abierto = false;
    anos.forEach((a, i) => {
      const v = d.serie[u][a];
      if (v == null) { abierto = false; return; }
      p += (abierto ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(v).toFixed(1);
      abierto = true;
    });
    return p;
  };
  const orden = [...NS].sort((a, b) => (a === sel) - (b === sel));
  c += `<path class="linea gines-l" d="${linea(G)}"><title>${esc(D.municipio)}</title></path>`;
  for (const n of orden) c += `<path class="linea${n === sel ? ' on' : ''}" data-n="${n}" d="${linea(n)}"><title>${esc(titulo(n))}</title></path>`;
  // end labels, pushed apart so they do not overlap
  const ult = anos[anos.length - 1];
  const etqs = NS.filter(n => d.serie[n][ult] != null).map(n => ({ n, y: Y(d.serie[n][ult]) })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < etqs.length; i++) if (etqs[i].y - etqs[i - 1].y < 13) etqs[i].y = etqs[i - 1].y + 13;
  const exceso = etqs.length ? etqs[etqs.length - 1].y - (h - m.b) : 0;
  if (exceso > 0) etqs.forEach(e => { e.y -= exceso; });
  for (const e of etqs) {
    const yv = Y(d.serie[e.n][ult]);
    c += `<circle class="punto-fin${e.n === sel ? ' on' : ''}" data-n="${e.n}" cx="${X(anos.length - 1).toFixed(1)}" cy="${yv.toFixed(1)}" r="3"/>`
      + `<text class="etq${e.n === sel ? ' on' : ''}" data-n="${e.n}" x="${w - m.r + 8}" y="${(e.y + 4).toFixed(1)}">${esc(nombreFin(e.n))}<title>${esc(titulo(e.n))}: ${esc(corto(d.serie[e.n][ult], d.u))} en ${ult}</title></text>`;
  }
  el.innerHTML = svgTag(w, h, `${d.t}, ${anos[0]}–${ult}, en cada sección`, c);
  const leyenda = el.parentElement.querySelector('ul.leyenda') || el.insertAdjacentElement('afterend', document.createElement('ul'));
  leyenda.className = 'leyenda';
  leyenda.innerHTML = `<li><span class="llave larga" style="background:var(--r3)"></span>${conNombre ? 'Cada sección (pasa por encima de una para verla sola)' : `Cada sección (su número al final: ${NS.map(n => `${n} ${BREVE[n]}`).join(', ')})`}</li>`
    + `<li><span class="llave larga" style="background:none;border-top:2px dashed var(--ink);border-radius:0;height:0;vertical-align:3px"></span>${esc(D.municipio)}</li>`
    + (sel ? `<li><span class="llave larga" style="background:var(--tu)"></span>${esc(titulo(sel))}</li>` : '');
}

function pilas(el) {
  const c0 = D.comp[el.dataset.clave];
  const solo = +el.dataset.solo || null;
  const filas = solo ? [solo, G] : [...NS, G];
  const conN = !!c0.n;
  const w = ancho(el), fila = conN ? 46 : 34, izq = Math.max(conN ? 100 : 0, anchoEtq(w)), E = etiquetas(w);
  let c = '';
  filas.forEach((u, i) => {
    const y = i * fila + (u === G ? 8 : 0), v = c0.v[u], on = u === sel ? ' on' : '';
    let x = izq;
    const etq = u === G ? D.municipio : E[u];
    c += `<g${u === G ? '' : ` data-n="${u}"`}><text class="etq${on}" x="0" y="${y + fila / 2 + (conN ? -2 : 4)}" ${u === G ? 'style="fill:var(--ink)"' : ''}>${esc(etq)}</text>`;
    if (conN && c0.total[u] != null) c += `<text x="0" y="${y + fila / 2 + 13}" style="font-size:12px">${num(c0.total[u])} ${c0.quien || 'personas'}</text>`;
    const total = c0.partes.reduce((a, p) => a + (v[p.k] || 0), 0);
    if (!total) c += `<text class="oculto-ine" x="${izq + 8}" y="${y + fila / 2 + 4}">${oculto(c0)}</text>`;
    c0.partes.forEach((p, j) => {
      const val = v[p.k];
      if (!val) return;
      const ww = val / Math.max(100, total) * (w - izq);
      const gente = conN && c0.n[u][p.k] != null ? c0.n[u][p.k] : null;
      c += `<rect x="${x.toFixed(1)}" y="${y + 4}" width="${Math.max(0, ww - 1).toFixed(1)}" height="${fila - 8}" fill="${PALETA[j]}"><title>${esc(etq)} · ${esc(p.t)}: ${gente != null ? num(gente) + ' ' + (c0.quien || 'personas') + ', ' : ''}${num(val, 1)} %</title></rect>`;
      const texto = num(val, 0) + ' %', estilo = `fill:${TEXTO_SOBRE[j]};font-size:12px`;
      const cx = (x + ww / 2).toFixed(1);
      if (gente != null && ww > anchoTexto(num(gente), 14) + 10) {
        c += `<text x="${cx}" y="${y + fila / 2 - 1}" text-anchor="middle" style="${estilo};font-size:14px;font-weight:700">${num(gente)}</text>`
          + `<text x="${cx}" y="${y + fila / 2 + 13}" text-anchor="middle" style="${estilo};opacity:.85">${texto}</text>`;
      } else if (ww > anchoTexto(texto, 12) + 8) c += `<text x="${cx}" y="${y + fila / 2 + 4}" text-anchor="middle" style="${estilo};font-weight:600">${texto}</text>`;
      x += ww;
    });
    if (on) c += `<rect x="${izq - 1}" y="${y + 3}" width="${w - izq + 1}" height="${fila - 6}" fill="none" stroke="var(--tu)" stroke-width="2.5" rx="2"/>`;
    c += '</g>';
  });
  const h = filas.length * fila + 8;
  el.innerHTML = svgTag(w, h, `${c0.t}: reparto en cada sección`, c);
  el.parentElement.querySelector('ul.leyenda').innerHTML = c0.partes.map((p, j) => `<li><span class="llave" style="background:${PALETA[j]}"></span>${esc(p.t)}</li>`).join('')
    + (conN ? `<li>En cada tramo, cuántas ${c0.quien || 'personas'} y qué parte son.</li>` : '');
}

function piramide(el) {
  const P = D.pir;
  const u = +el.dataset.solo || sel || G;
  const w = ancho(el), fila = 17, arriba = 22, medio = 52;
  const v = P.v[u], g = P.v[G];
  const tope = Math.max(...[...v.h, ...v.m, ...g.h, ...g.m].filter(x => x != null)) * 1.08;
  const lado = (w - medio) / 2;
  const n = P.grupos.length;
  const Y = i => arriba + (n - 1 - i) * fila;  // the youngest at the bottom
  const Xh = x => lado - x / tope * (lado - 10), Xm = x => lado + medio + x / tope * (lado - 10);
  let c = `<text x="${lado - 4}" y="13" text-anchor="end" style="font-weight:600;fill:var(--cobalt)">Hombres</text>`
    + `<text x="${lado + medio + 4}" y="13" style="font-weight:600;fill:var(--albero)">Mujeres</text>`;
  P.grupos.forEach((t, i) => {
    const y = Y(i);
    c += `<text x="${lado + medio / 2}" y="${y + fila / 2 + 4}" text-anchor="middle" style="font-size:12px">${t}</text>`;
    if (v.h[i] != null) c += `<rect class="hombres" x="${Xh(v.h[i]).toFixed(1)}" y="${y + 1.5}" width="${(lado - Xh(v.h[i])).toFixed(1)}" height="${fila - 3}"><title>Hombres de ${t} años: ${v.nh ? num(v.nh[i]) + ', ' : ''}${num(v.h[i], 1)} %</title></rect>`;
    if (v.m[i] != null) c += `<rect class="mujeres" x="${lado + medio}" y="${y + 1.5}" width="${(Xm(v.m[i]) - lado - medio).toFixed(1)}" height="${fila - 3}"><title>Mujeres de ${t} años: ${v.nm ? num(v.nm[i]) + ', ' : ''}${num(v.m[i], 1)} %</title></rect>`;
  });
  if (u !== G) {  // the whole town, as an outline
    const paso = (X, lista) => lista.map((x, i) => `${i ? 'L' : 'M'}${X(x).toFixed(1)},${(Y(i) + fila).toFixed(1)}L${X(x).toFixed(1)},${Y(i).toFixed(1)}`).join('');
    c += `<path class="contorno" d="${paso(Xh, g.h)}"/><path class="contorno" d="${paso(Xm, g.m)}"/>`;
  }
  const h = arriba + n * fila + 4;
  el.innerHTML = svgTag(w, h, `Pirámide de edad de ${u === G ? D.municipio : NOMBRE[u]}`, c);
  const fig = el.closest('figure');
  if (!el.dataset.solo) fig.querySelector('h3').textContent = `Pirámide de edad: ${u === G ? D.municipio + ' entero' : titulo(u)}`;
  fig.querySelector('ul.leyenda').innerHTML = `<li><span class="llave" style="background:var(--cobalt)"></span>Hombres</li><li><span class="llave" style="background:var(--albero)"></span>Mujeres</li>`
    + (u !== G ? `<li><span class="llave larga" style="background:none;border:1.5px solid var(--ink);height:8px"></span>${esc(D.municipio)} entero</li>` : '<li>Marca una sección arriba para verla junto a la de todo el pueblo.</li>')
    + `<li>Cada barra: parte de la población (%) con esa edad y sexo.</li>`;
}

// ---------- Gines as 100 neighbours ----------
const CIEN = {
  edad: {
    base: 'vecinos',
    partes: [['menos de 15 años', [0, 3]], ['de 15 a 29 años', [3, 6]], ['de 30 a 64 años', [6, 13]], ['65 años o más', [13, 18]]],
    frase: (q, x) => `${q[3]} de cada 100 vecinos de ${x} tienen 65 años o más, y ${q[0]} menos de 15`,
  },
  nacimiento: {
    base: 'vecinos', comp: 'nacimiento',
    textos: ['nacieron en ' + D.municipio, 'en otro pueblo de la provincia', 'en otra provincia de la comunidad', 'en otra comunidad', 'en el extranjero'],
    frase: (q, x) => `De cada 100 vecinos de ${x}, ${q[0]} nacieron en ${D.municipio} y ${q[1]} en otro pueblo de la provincia`,
  },
  actividad: {
    base: 'vecinos de 16 años o más', comp: 'actividad',
    textos: ['trabajan', 'están en paro', 'cobran una pensión de jubilación o incapacidad', 'estudian', 'en otra situación (en casa, sin pensión…)'],
    frase: (q, x) => `De cada 100 vecinos de ${x} con 16 años o más, ${q[0]} trabajan y ${q[1]} están en paro`,
  },
  estudios: {
    base: 'vecinos de 15 años o más', comp: 'estudios',
    textos: ['con estudios superiores', 'con bachillerato o FP de grado medio', 'con la ESO o similar', 'con primaria o menos'],
    frase: (q, x) => `De cada 100 vecinos de ${x} con 15 años o más, ${q[0]} tienen estudios superiores`,
  },
};
function aCien(valores) {  // whole figures adding up to 100 (largest remainder)
  const total = valores.reduce((a, v) => a + v, 0);
  const exactos = valores.map(v => v / total * 100);
  const q = exactos.map(Math.floor);
  let falta = 100 - q.reduce((a, v) => a + v, 0);
  exactos.map((v, i) => [v - Math.floor(v), i]).sort((a, b) => b[0] - a[0]).forEach(([, i]) => { if (falta > 0) { q[i]++; falta--; } });
  return q;
}
function cien(el) {
  const T = CIEN[el.dataset.tema], u = el.dataset.donde;
  const donde = u === G ? D.municipio : NOMBRE[u];
  let partes, cuentas, fuente;
  if (el.dataset.tema === 'edad') {
    const v = D.pir.v[u];
    cuentas = T.partes.map(([, [a, b]]) => { let t = 0; for (let i = a; i < b; i++) t += (v.nh[i] || 0) + (v.nm[i] || 0); return t; });
    partes = T.partes.map(([t]) => t);
    fuente = { ano: D.pir.ano, tabla: D.pir.tabla };
  } else {
    const c0 = D.comp[T.comp];
    cuentas = c0.partes.map(p => c0.n[u][p.k] || 0);
    // the sentences follow the parts' order; if a part was dropped (empty everywhere), fall back to the labels
    partes = c0.partes.length === T.textos.length ? T.textos : c0.partes.map(p => p.t);
    fuente = c0;
  }
  const q = aCien(cuentas);
  const total = cuentas.reduce((a, v) => a + v, 0);
  const w = ancho(el), cols = 10, lado = Math.min(44, Math.floor(Math.min(w, 460) / cols));
  const fig = el.closest('figure');
  // one figure per person: head and shoulders
  const persona = (x, y, s, color, i) => `<g style="transition-delay:${i * 6}ms"><circle cx="${x + s / 2}" cy="${y + s * 0.27}" r="${s * 0.17}" fill="${color}"/>`
    + `<path d="M${x + s * 0.2},${y + s * 0.94}v-${s * 0.18}a${s * 0.3},${s * 0.3} 0 0 1 ${s * 0.6},0v${s * 0.18}z" fill="${color}"/></g>`;
  let c = '', i = 0;
  q.forEach((k, j) => { for (let m = 0; m < k; m++, i++) c += persona((i % cols) * lado, Math.floor(i / cols) * lado, lado, PALETA[j], i); });
  el.innerHTML = svgTag(cols * lado, cols * lado, `${donde} como 100 vecinos: ${q.map((k, j) => `${k} ${partes[j]}`).join(', ')}`, c);
  fig.querySelector('.cien-frase').textContent = T.frase(q, donde) + '.';
  fig.querySelector('p.nota').innerHTML = `Cada figura: ${num(total / 100, 0)} ${T.base}. Censo anual ${fuente.ano} · <a href="https://www.ine.es/jaxiT3/Tabla.htm?t=${fuente.tabla}">INE, tabla ${fuente.tabla}</a>`;
  fig.querySelector('.cien-leyenda').innerHTML = q.map((k, j) => `<li><b style="color:${PALETA[j]}">${k}</b><span>${esc(partes[j])}<small>${num(cuentas[j])} personas</small></span></li>`).join('');
}
document.querySelectorAll('figure.cien').forEach(fig => {
  const el = fig.querySelector('.lienzo');
  fig.querySelector('.cambiar').addEventListener('click', e => {
    const b = e.target.closest('button[data-cien]');
    if (!b) return;
    fig.querySelectorAll('button[data-cien]').forEach(x => x.setAttribute('aria-pressed', x === b));
    el.dataset.tema = b.dataset.cien;
    cien(el);
  });
  const sel0 = fig.querySelector('select');
  if (sel) { sel0.value = String(sel); el.dataset.donde = String(sel); }
  sel0.addEventListener('change', () => { el.dataset.donde = sel0.value; cien(el); });
});

// Trips per hour (Idas y venidas): leaving and arriving, for the chosen day.
function horas(el) {
  const V = D.movilidad, g = el.dataset.grupo, H = V.horas[g];
  const w = ancho(el), h = 260, izq = 46, der = 10, arriba = 12, abajo = 28;
  const tope = Math.max(...H.salen, ...H.entran), ticks = bonito(0, tope);
  const X = i => izq + (i + 0.5) * (w - izq - der) / 24, Y = v => arriba + (1 - v / ticks.at(-1)) * (h - arriba - abajo);
  let c = '';
  for (const t of ticks) c += `<line class="rejilla" x1="${izq}" x2="${w - der}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}"/><text x="${izq - 6}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${num(t)}</text>`;
  for (let i = 0; i < 24; i += 3) c += `<text x="${X(i).toFixed(1)}" y="${h - 8}" text-anchor="middle">${i} h</text>`;
  const linea = (vs, clase) => `<path class="${clase}" fill="none" stroke-width="3" d="M${vs.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join('L')}"/>`;
  c += linea(H.salen, 'l-salen') + linea(H.entran, 'l-entran');
  H.salen.forEach((v, i) => { c += `<rect x="${(X(i) - (w - izq - der) / 48).toFixed(1)}" y="${arriba}" width="${((w - izq - der) / 24).toFixed(1)}" height="${h - arriba - abajo}" fill="transparent"><title>De ${i} a ${i + 1} h: salen unos ${num(v)}, llegan unos ${num(H.entran[i])}</title></rect>`; });
  el.innerHTML = svgTag(w, h, `Viajes por hora, ${g}: salen y llegan a ${D.municipio}`, c);
  el.parentElement.querySelector('ul.leyenda').innerHTML = `<li><span class="llave larga" style="background:var(--cobalt)"></span>Salen de ${esc(D.municipio)}</li><li><span class="llave larga" style="background:var(--albero)"></span>Llegan a ${esc(D.municipio)}</li>`;
}
document.querySelectorAll('.lienzo[data-grafico="horas"]').forEach(el => {
  el.closest('figure').querySelector('.cambiar').addEventListener('click', e => {
    const b = e.target.closest('button[data-grupo]');
    if (!b) return;
    b.parentElement.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
    el.dataset.grupo = b.dataset.grupo;
    horas(el);
  });
});

// A year day by day (Idas y venidas): one square per day, coloured by how far it is from the usual day of its weekday.
const MESES_C = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const MESES_L = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const DIAS_L = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'];
const TRAMOS = [[-40, 'c-3', 'Más del 40 % menos'], [-20, 'c-2', '20–40 % menos'], [-8, 'c-1', '8–20 % menos'], [8, 'c0', 'Normal (±8 %)'],
  [20, 'c1', '8–20 % más'], [Infinity, 'c2', 'Más del 20 % más']];
function calendario(el) {
  const A = D.movilidad_anual, dias = A.dias;
  const fecha = s => new Date(s + 'T12:00:00Z'), wd = f => (f.getUTCDay() + 6) % 7;
  const f0 = fecha(dias[0][0]), lunes0 = new Date(f0.getTime() - wd(f0) * 864e5);
  const semanas = Math.ceil((fecha(dias.at(-1)[0]) - lunes0) / 864e5 / 7) + 1;
  const izq = 22, arriba = 18, w = Math.max(ancho(el), izq + semanas * 11 + 4), lado = Math.floor((w - izq - 4) / semanas), h = arriba + 7 * lado + 4;
  let c = '';
  'LMXJVSD'.split('').forEach((l, i) => { if (i % 2 === 0) c += `<text x="${izq - 6}" y="${arriba + i * lado + lado * 0.75}" text-anchor="end">${l}</text>`; });
  let mesAnt = -1;
  for (const [d, salen, , , , rel] of dias) {
    const f = fecha(d), k = Math.floor((f - lunes0) / 864e5 / 7), x = izq + k * lado, y = arriba + wd(f) * lado;
    if (f.getUTCMonth() !== mesAnt && f.getUTCDate() <= 7) { mesAnt = f.getUTCMonth(); c += `<text x="${x}" y="${arriba - 5}">${MESES_C[mesAnt]}</text>`; }
    const clase = TRAMOS.find(t => rel < t[0])[1], fest = A.festivos[d];
    const normal = A.normal[wd(f)];
    const txt = `${DIAS_L[wd(f)]} ${f.getUTCDate()} de ${MESES_L[f.getUTCMonth()]} de ${f.getUTCFullYear()}${fest ? ' (' + fest + ')' : ''}: salen unos ${num(salen)} viajes, `
      + (Math.abs(rel) < 1 ? `como un ${DIAS_L[wd(f)]} normal` : `un ${num(Math.abs(rel))} % ${rel < 0 ? 'menos' : 'más'} que un ${DIAS_L[wd(f)]} normal (${num(normal)})`);
    c += `<rect class="dia ${clase}${fest ? ' fest' : ''}" x="${x + 0.5}" y="${y + 0.5}" width="${lado - 1}" height="${lado - 1}" rx="2"><title>${esc(txt)}</title></rect>`;
  }
  el.innerHTML = svgTag(w, h, `Viajes que salen de ${D.municipio} cada día, del ${dias[0][0]} al ${dias.at(-1)[0]}`, c);
  el.parentElement.querySelector('ul.leyenda').innerHTML = TRAMOS.map(t => `<li><span class="llave dia ${t[1]}"></span>${t[2]}</li>`).join('')
    + '<li><span class="llave dia c0 fest"></span>Festivo</li>';
}

// ---------- Elections: one election chosen in .votos, drawn as a summary, a map and a bar per section ----------
const EL = D.elecciones ? Object.fromEntries(D.elecciones.lista.map(e => [e.id, e])) : {};
const pct = v => num(v, 1) + ' %';
const MESES_E = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const fechaE = f => `${+f.slice(8)} de ${MESES_E[+f.slice(5, 7) - 1]} de ${f.slice(0, 4)}`;
function claroSobre(hex) {  // white or dark text on a party colour
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(c => c <= 0.04 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.36 ? '#1d1d1f' : '#fff';
}
const reales = e => e.partidos.filter(p => p.k !== 'otras' && p.k !== 'blanco');
const ganador = (e, n) => reales(e).reduce((a, p) => e.secc[n].v[p.k] > e.secc[n].v[a.k] ? p : a);
const nombreEl = e => e.t.replace(/^\w+/, m => m.toLowerCase());
// One horizontal bar split by party: x, y, width, height; labels inside the pieces that have room.
function tira(e, n, x, y, w, h, conTexto = true) {
  const x0 = x;
  let c = '';
  for (const p of e.partidos) {
    const v = e.secc[n].p[p.k];
    if (!v) continue;
    const ancho = w * v / 100;
    const t = `${n === G ? D.municipio : titulo(+n)} · ${e.t}: ${p.s} ${pct(v)} (${num(e.secc[n].v[p.k])} votos)` + (p.k === 'otras' ? ` — ${p.n}` : '');
    c += `<rect x="${x.toFixed(1)}" y="${y}" width="${Math.max(0, ancho - 1).toFixed(1)}" height="${h}" fill="${p.c}"><title>${esc(t)}</title></rect>`;
    const etq = ancho > 74 ? `${p.s} ${num(v, 0)} %` : ancho > 34 ? `${num(v, 0)}` : '';
    if (conTexto && etq) c += `<text x="${(x + ancho / 2).toFixed(1)}" y="${y + h / 2 + 4.5}" text-anchor="middle" style="fill:${claroSobre(p.c)};font-size:12.5px;font-weight:650;pointer-events:none">${esc(anchoTexto(etq, 12.5) < ancho - 6 ? etq : num(v, 0))}</text>`;
    x += ancho;
  }
  return `<rect x="${x0}" y="${y}" width="${w}" height="${h}" rx="4" fill="none" class="tira-borde"/>` + c;
}
function cabezaVotos(caja, e) {
  const g = e.secc[G];
  const ganan = {};
  NS.forEach(n => { const p = ganador(e, n); ganan[p.s] = (ganan[p.s] || 0) + 1; });
  const frase = Object.entries(ganan).sort((a, b) => b[1] - a[1]).map(([s, k], i) => i ? `${s}, en ${k}` : `${s} fue el más votado en ${k === NS.length ? `las ${k}` : `${k} de las ${NS.length}`} secciones`).join('; ');
  const ley = e.partidos.filter(p => g.p[p.k]).map(p => `<li><span class="llave" style="background:${p.c}"></span><b>${esc(p.s)}</b> ${pct(g.p[p.k])}<small>${num(g.v[p.k])}</small></li>`).join('');
  let conc = '';
  if (e.concejales) {
    const lista = e.partidos.filter(p => e.concejales[p.k]).sort((a, b) => e.concejales[b.k] - e.concejales[a.k]);
    const bolas = lista.flatMap(p => Array(e.concejales[p.k]).fill(p)).map(p => `<span class="bola" style="background:${p.c}" title="${esc(p.s)}"></span>`).join('');
    conc = `<div class="concejales"><p><b>${e.escanos} concejales</b> · ${lista.map(p => `${esc(p.s)} ${e.concejales[p.k]}`).join(' · ')}</p><div class="bolas">${bolas}</div></div>`;
  }
  const w = Math.min(ancho(caja.querySelector('.v-cabeza')), 1100);
  caja.querySelector('.v-cabeza').innerHTML = `
    <h3>${esc(e.t)} <span class="fecha-el">${fechaE(e.fecha)}</span></h3>
    <p class="v-resumen">Votó el <b>${pct(g.part)}</b> de ${esc(D.municipio)}: ${num(g.votantes)} de ${num(g.censo)} personas en el censo. ${esc(frase)}.</p>
    ${svgTag(w, 40, `${e.t} en ${D.municipio}`, tira(e, G, 0, 2, w, 36))}
    <ul class="leyenda v-ley">${ley}</ul>${conc}${e.unidas ? `<p class="nota">${Object.entries(e.unidas).map(([n, v]) =>
      `La sección ${n}, que el INE creó partiendo la ${v}, cuenta aquí dentro de la ${v}: juntas son la ${v} de antes`).join('. ')}.</p>` : ''}`;
}
function capasVotos(caja, e) {
  const capas = [['gana', 'Más votado'], ['part', 'Participación'], ...reales(e).filter(p => e.secc[G].p[p.k] >= 5).map(p => [p.k, p.s])];
  if (!capas.some(c => c[0] === caja.dataset.capa)) caja.dataset.capa = 'gana';
  caja.querySelector('.v-capas').innerHTML = capas.map(([k, t]) => `<button type="button" data-capa="${k}" aria-pressed="${k === caja.dataset.capa}">${esc(t)}</button>`).join('');
}
function votosmapa(el) {
  const caja = el.closest('.votos'), e = EL[caja.dataset.eleccion], capa = caja.dataset.capa || 'gana';
  const w = ancho(el), m = 14;
  const esca = Math.min((w - 2 * m) / (X1 - X0), (Math.min(w, 520) * 0.95 - 2 * m) / (Y1 - Y0));
  const W = (X1 - X0) * esca + 2 * m, H = (Y1 - Y0) * esca + 2 * m;
  const P = p => [(p[0] * kx - X0) * esca + m + (w - W) / 2, (Y1 - p[1]) * esca + m];
  const partido = e.partidos.find(p => p.k === capa);
  const vals = NS.map(n => capa === 'part' ? e.secc[n].part : partido ? e.secc[n].p[capa] : 0);
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const clase = v => Math.min(4, Math.floor((v - lo) / ((hi - lo) || 1) * 5));
  const tono = [18, 38, 58, 78, 100];
  let c = '', textos = '';
  NS.forEach((n, i) => {
    const s = S.find(x => x.n === n), q = s.geom.map(P), [cx, cy] = centro(q), sec = e.secc[n];
    let fill, texto, sub, nota, oscuro;
    if (capa === 'gana') {
      const p = ganador(e, n);
      fill = p.c; oscuro = claroSobre(p.c) === '#fff'; sub = `${p.s} ${num(sec.p[p.k], 0)} %`;
      nota = `${titulo(n)}: ${reales(e).filter(x => sec.v[x.k]).sort((a, b) => sec.v[b.k] - sec.v[a.k]).slice(0, 4).map(x => `${x.s} ${pct(sec.p[x.k])}`).join(', ')}`;
    } else {
      const k = clase(vals[i]);
      fill = capa === 'part' ? `var(--r${k})` : `color-mix(in srgb, ${partido.c} ${tono[k]}%, var(--surface))`;
      oscuro = k >= 3; sub = pct(vals[i]);
      nota = `${titulo(n)}: ${capa === 'part' ? `votó el ${pct(sec.part)} (${num(sec.votantes)} de ${num(sec.censo)})` : `${partido.s} ${pct(sec.p[capa])} (${num(sec.v[capa])} votos)`}`;
    }
    const on = n === sel ? ' on' : '';
    c += `<path class="seccion${on}" data-n="${n}" fill="${fill}" d="M${q.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L')}Z"><title>${esc(nota)}</title></path>`;
    // Labels after every shape, so no neighbour covers them; their colour fixed, as the fill is a party's.
    const tinta = capa === 'gana' ? claroSobre(ganador(e, n).c) : capa === 'part' ? (oscuro ? 'var(--sobre-r)' : 'var(--ink)')
      : oscuro ? claroSobre(partido.c) : 'var(--ink)';
    const estilo = `fill:${tinta}${tinta === 'var(--ink)' ? '' : ';stroke:none'}`;
    textos += `<text class="num" style="${estilo}" x="${cx.toFixed(0)}" y="${(cy - 7).toFixed(0)}" text-anchor="middle" dominant-baseline="middle">${n}</text>`;
    if (w >= 360) textos += `<text class="num" style="${estilo};font-size:12px;font-weight:600" x="${cx.toFixed(0)}" y="${(cy + 10).toFixed(0)}" text-anchor="middle" dominant-baseline="middle">${esc(sub)}</text>`;
  });
  el.innerHTML = svgTag(w, Math.round(H), `Mapa de ${e.t} en ${D.municipio}`, c + textos);
  const fig = el.closest('figure');
  fig.querySelector('.v-mapa-t').textContent = capa === 'gana' ? 'El más votado en cada sección' : capa === 'part' ? 'Participación en cada sección' : `${partido.s} en cada sección`;
  const ley = fig.querySelector('.v-leyenda');
  if (capa === 'gana') {
    const vistos = [...new Set(NS.map(n => ganador(e, n)))];
    ley.innerHTML = vistos.map(p => `<li><span class="llave" style="background:${p.c}"></span>${esc(p.s)}</li>`).join('');
  } else {
    const paso = (hi - lo) / 5;
    ley.innerHTML = [0, 1, 2, 3, 4].map(i => `<li><span class="llave" style="background:${capa === 'part' ? `var(--r${i})` : `color-mix(in srgb, ${partido.c} ${tono[i]}%, var(--surface))`}"></span>${pct(lo + paso * i)} – ${pct(i === 4 ? hi : lo + paso * (i + 1))}</li>`).join('');
  }
}
function votosbarras(el) {
  const e = EL[el.closest('.votos').dataset.eleccion];
  const w = ancho(el), E = etiquetas(w), izq = anchoEtq(w), der = 62, fila = 34, arriba = 4;
  const filas = [...NS, G];
  let c = '';
  filas.forEach((n, i) => {
    const y = arriba + i * fila + (n === G ? 10 : 0), on = n === sel ? ' on' : '';
    c += `<g data-n="${n === G ? '' : n}"><text class="etq${on}" x="0" y="${y + fila / 2 + 1}" style="${n === G ? 'font-weight:700' : ''}">${esc(n === G ? D.municipio : E[n])}</text>`;
    c += tira(e, n, izq, y + 4, w - izq - der, fila - 10, w >= 520);
    c += `<text class="valor" x="${w}" y="${y + fila / 2 + 1}" text-anchor="end">${pct(e.secc[n].part)}</text></g>`;
  });
  if (filas.length) c += `<line class="rejilla" x1="0" x2="${w}" y1="${arriba + NS.length * fila + 5}" y2="${arriba + NS.length * fila + 5}"/>`;
  el.innerHTML = svgTag(w, arriba + filas.length * fila + 14, `${e.t}: reparto del voto en cada sección`, c);
}
function votoshistoria(el) {
  const L = D.elecciones.lista;
  const w = ancho(el), izq = Math.min(170, Math.max(118, w * 0.2)), der = 62, fila = 38;
  let c = `<text x="${w}" y="12" text-anchor="end" class="eje-t">Participación</text>`;
  L.forEach((e, i) => {
    const y = 20 + i * fila;
    c += `<text class="etq" x="0" y="${y + fila / 2}">${esc(e.t)}</text>`;
    c += tira(e, G, izq, y + 5, w - izq - der, fila - 12, w >= 520);
    c += `<text class="valor" x="${w}" y="${y + fila / 2}" text-anchor="end">${pct(e.secc[G].part)}</text>`;
  });
  el.innerHTML = svgTag(w, 24 + L.length * fila, `${D.municipio} en ${L.length} elecciones`, c);
}
function votosElegir(caja) {
  const e = EL[caja.dataset.eleccion];
  cabezaVotos(caja, e);
  capasVotos(caja, e);
  caja.querySelectorAll('.lienzo').forEach(el => DIBUJA[el.dataset.grafico](el));
}
document.querySelectorAll('.votos').forEach(caja => {
  caja.addEventListener('click', ev => {
    const b = ev.target.closest('button[data-eleccion], button[data-capa]');
    if (!b) return;
    if (b.dataset.eleccion) {
      caja.dataset.eleccion = b.dataset.eleccion;
      caja.querySelectorAll('[data-eleccion] button, button[data-eleccion]').forEach(x => x.setAttribute('aria-pressed', x === b));
      votosElegir(caja);
    } else {
      caja.dataset.capa = b.dataset.capa;
      caja.querySelectorAll('button[data-capa]').forEach(x => x.setAttribute('aria-pressed', x === b));
      votosmapa(caja.querySelector('[data-grafico="votosmapa"]'));
    }
  });
  cabezaVotos(caja, EL[caja.dataset.eleccion]);
  capasVotos(caja, EL[caja.dataset.eleccion]);
});

// Hovering a line or its name brings that section forward in the time charts.
document.addEventListener('mouseover', e => {
  const t = e.target.closest?.('[data-grafico="evolucion"] [data-n]');
  document.querySelectorAll('[data-grafico="evolucion"] .resalta').forEach(x => x.classList.remove('resalta'));
  if (!t) return;
  const svg = t.closest('svg');
  svg.querySelectorAll(`[data-n="${t.dataset.n}"]`).forEach(x => x.classList.add('resalta'));
  svg.classList.add('con-resalte');
  t.addEventListener('mouseleave', () => svg.classList.remove('con-resalte'), { once: true });
});

const DIBUJA = { mapa, barras, evolucion, pilas, piramide, cien, horas, calendario, votosmapa, votosbarras, votoshistoria };
const lienzos = [...document.querySelectorAll('.lienzo[data-grafico]')];
function dibujarTodo() {
  for (const el of lienzos) {
    try { DIBUJA[el.dataset.grafico](el); } catch (e) { console.error(el.dataset.grafico, el.dataset.clave, e); }
  }
  document.querySelectorAll('.tu-botones button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.n === sel));
}
dibujarTodo();

let anchoPrevio = new Map();
const ro = new ResizeObserver(entradas => {
  for (const e of entradas) {
    const w = Math.round(e.contentRect.width);
    if (anchoPrevio.get(e.target) !== w) {
      const antes = anchoPrevio.has(e.target);
      anchoPrevio.set(e.target, w);
      if (antes) DIBUJA[e.target.dataset.grafico](e.target);
    }
  }
});
lienzos.forEach(el => ro.observe(el));

// Clicking a section on a chart marks it; on a map that leads somewhere, it opens its page.
for (const el of lienzos) el.addEventListener('click', e => {
  const t = e.target.closest('[data-n]');
  if (!t) return;
  if (el.dataset.ir) location.href = '/seccion/' + t.dataset.n;
  else if (!fija) elegir(+t.dataset.n);
});

// Map switches: which figure colours it
document.querySelectorAll('.cambiar').forEach(grupo => grupo.addEventListener('click', e => {
  const b = e.target.closest('button[data-ind]');
  if (!b) return;
  const fig = grupo.closest('figure'), el = fig.querySelector('.lienzo'), d = D.ind[b.dataset.ind];
  el.dataset.actual = b.dataset.ind;
  grupo.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
  fig.querySelector('h3').textContent = 'Mapa: ' + minus(d.corto);
  fig.querySelector('p.nota').innerHTML = notaFuente(d);
  mapa(el);
}));

// ---------- "Copiar imagen": the chart as a PNG, with its title and source ----------
const PROPS = ['fill', 'stroke', 'stroke-width', 'stroke-opacity', 'stroke-dasharray', 'fill-opacity', 'opacity', 'font-family', 'font-size', 'font-weight', 'font-style', 'paint-order'];
function svgSuelto(svg) {
  const copia = svg.cloneNode(true);
  const orig = svg.querySelectorAll('*'), dest = copia.querySelectorAll('*');
  orig.forEach((o, i) => {
    const cs = getComputedStyle(o);
    dest[i].setAttribute('style', PROPS.map(p => `${p}:${cs.getPropertyValue(p)}`).join(';'));
  });
  copia.querySelectorAll('title').forEach(t => t.remove());
  return new XMLSerializer().serializeToString(copia);
}
function lineas(ctx, texto, max) {
  const out = []; let l = '';
  for (const p of texto.split(' ')) {
    const prueba = l ? l + ' ' + p : p;
    if (ctx.measureText(prueba).width > max && l) { out.push(l); l = p; } else l = prueba;
  }
  if (l) out.push(l);
  return out;
}
async function imagen(fig) {
  const svg = fig.querySelector('.lienzo svg');
  const escala = 2, pad = 24;
  const w = svg.viewBox.baseVal.width, hs = svg.viewBox.baseVal.height;
  const cs = getComputedStyle(fig);
  const fondo = cs.backgroundColor, tinta = getComputedStyle(fig.querySelector('h3')).color, gris = getComputedStyle(fig.querySelector('p.nota') || fig).color;
  const leyenda = [...fig.querySelectorAll('ul.leyenda li')].map(li => [li.querySelector('.llave') ? getComputedStyle(li.querySelector('.llave')).backgroundColor : null, li.textContent]);
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgSuelto(svg));
  await img.decode();
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const titulo = fig.querySelector('h3').textContent;
  const nota = (fig.querySelector('p.nota')?.textContent || '').trim();
  ctx.font = '700 20px Inter, sans-serif';
  const lt = lineas(ctx, titulo, w);
  ctx.font = '14px "Instrument Sans", sans-serif';
  const ln = lineas(ctx, nota, w);
  const ll = leyenda.length ? lineas(ctx, leyenda.map(x => '■ ' + x[1]).join('   '), w).length : 0;
  const H = pad + lt.length * 26 + 6 + ln.length * 19 + 12 + hs + (ll ? 10 + ll * 19 : 0) + 34;
  canvas.width = (w + 2 * pad) * escala; canvas.height = H * escala;
  ctx.scale(escala, escala);
  ctx.fillStyle = fondo; ctx.fillRect(0, 0, w + 2 * pad, H);
  let y = pad + 18;
  ctx.fillStyle = tinta; ctx.font = '700 20px Inter, sans-serif';
  for (const l of lt) { ctx.fillText(l, pad, y); y += 26; }
  ctx.fillStyle = gris; ctx.font = '14px "Instrument Sans", sans-serif';
  y += 2;
  for (const l of ln) { ctx.fillText(l, pad, y); y += 19; }
  y += 2;
  ctx.drawImage(img, pad, y, w, hs);
  y += hs + 10;
  if (leyenda.length) {
    let x = pad; y += 14;
    for (const [color, t] of leyenda) {
      const tw = ctx.measureText(t).width + (color ? 18 : 0);
      if (x + tw > pad + w && x > pad) { x = pad; y += 19; }
      if (color) { ctx.fillStyle = color; ctx.fillRect(x, y - 10, 11, 11); x += 17; }
      ctx.fillStyle = gris; ctx.fillText(t, x, y); x += ctx.measureText(t).width + 16;
    }
  }
  ctx.fillStyle = gris; ctx.font = '600 13px "Instrument Sans", sans-serif';
  ctx.fillText(location.host + location.pathname.replace(/\/$/, ''), pad, H - 16);
  return new Promise(ok => canvas.toBlob(ok, 'image/png'));
}
for (const fig of document.querySelectorAll('figure.tarjeta')) {
  if (!fig.querySelector('.lienzo')) continue;
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'copiar-png'; b.textContent = 'Copiar imagen';
  b.addEventListener('click', async () => {
    const blob = imagen(fig);
    try {
      await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
      b.textContent = 'Copiada ✓';
    } catch {
      const a = document.createElement('a');  // no clipboard for images: download it
      a.href = URL.createObjectURL(await blob);
      a.download = (fig.querySelector('h3').textContent.replace(/[^\p{L}\p{N}]+/gu, '-').toLowerCase() || 'grafico') + '.png';
      a.click();
      b.textContent = 'Descargada ✓';
    }
    setTimeout(() => { b.textContent = 'Copiar imagen'; }, 2200);
  });
  fig.append(b);
}
