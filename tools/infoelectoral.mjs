// Download election files from the Ministerio del Interior (infoelectoral), which answers 403 to scripts: its site sits
// behind a bot check that only a real browser passes. This opens Chrome (a normal window, off screen), lets the check
// run on the downloads page, then fetches every file from inside that page and saves it.
//
//     node tools/infoelectoral.mjs .cache/infoelectoral 02202307 04202305 …
//
// Needs Node 22+ and Google Chrome. tools/elecciones.py says which codes are missing.

import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [dir, ...codigos] = process.argv.slice(2);
if (!dir || !codigos.length) { console.error('node tools/infoelectoral.mjs <carpeta> <código>…'); process.exit(2); }
mkdirSync(dir, { recursive: true });
const PAGINA = 'https://infoelectoral.interior.gob.es/es/elecciones-celebradas/area-de-descargas/';
const BASE = 'https://infoelectoral.interior.gob.es/estaticos/docxl/apliextr/';
const PUERTO = 9300 + Math.floor(Math.random() * 600);
const perfil = mkdtempSync(join(tmpdir(), 'infoelectoral-'));
const chrome = spawn(process.env.CHROME || 'google-chrome', [`--remote-debugging-port=${PUERTO}`, `--user-data-dir=${perfil}`,
  '--window-position=-2400,-2400', '--window-size=800,600', '--no-first-run', '--no-default-browser-check', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const fin = code => { chrome.kill(); rmSync(perfil, { recursive: true, force: true }); process.exit(code); };

let ws;
for (let i = 0; i < 60 && !ws; i++) {
  try {
    const p = (await (await fetch(`http://127.0.0.1:${PUERTO}/json`)).json()).find(x => x.type === 'page');
    if (p) ws = new WebSocket(p.webSocketDebuggerUrl);
  } catch { /* Chrome is still starting */ }
  await sleep(250);
}
if (!ws) { console.error('Chrome no arranca'); fin(1); }
if (ws.readyState !== WebSocket.OPEN) await new Promise(r => ws.onopen = r);  // it may have opened while waiting above
let id = 0;
const pend = {};
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend[m.id]) { pend[m.id](m); delete pend[m.id]; } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const evalua = async expression => (await send('Runtime.evaluate', { expression, awaitPromise: true })).result.result.value;

await send('Page.enable');
await send('Page.navigate', { url: PAGINA });
let paso = false;
for (let i = 0; i < 60 && !paso; i++) { await sleep(1000); paso = !/moment|momento/i.test(await evalua('document.title') || 'momento'); }
if (!paso) { console.error('La comprobación del sitio no termina'); fin(1); }

let fallos = 0;
for (const c of codigos) {
  const url = `${BASE}${c}_MESA.zip`;
  const r = await evalua(`fetch(${JSON.stringify(url)}).then(async r => { window._b = new Uint8Array(await r.arrayBuffer()); return r.status + ' ' + window._b.length; })`);
  const [estado, n] = String(r).split(' ').map(Number);
  if (estado === 404) {  // not published yet: elecciones.py leaves it out until a later run finds it
    writeFileSync(join(dir, `${c}_MESA.404`), new Date().toISOString() + '\n');
    console.log(`${c}: aún no publicado`);
    continue;
  }
  if (estado !== 200) { console.error(`${c}: ${estado}`); fallos++; continue; }
  const partes = [];
  for (let o = 0; o < n; o += 8 << 20) {  // in 8 MB pieces: one message cannot carry a big file
    partes.push(Buffer.from(await evalua(`(() => { const b = window._b.subarray(${o}, ${o + (8 << 20)}); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); })()`), 'base64'));
  }
  writeFileSync(join(dir, `${c}_MESA.zip`), Buffer.concat(partes));
  rmSync(join(dir, `${c}_MESA.404`), { force: true });
  console.log(`${c}_MESA.zip ${n} bytes`);
}
fin(fallos ? 1 : 0);
