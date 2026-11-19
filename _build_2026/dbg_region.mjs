import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const ROOT = path.resolve('E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype');
const PORT = 8178, CDP_PORT = 9392;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]); if (p === '/') p = '/index.html';
  const file = path.join(ROOT, p);
  if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end('404'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(PORT, '127.0.0.1', r));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const profile = path.join(process.env.TEMP || '.', 've-dbg-' + Date.now());
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--hide-scrollbars', '--disable-gpu', '--window-size=1440,1000', 'about:blank'], { stdio: 'ignore' });
for (let i = 0; i < 120; i++) { try { const r = await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`); if (r.ok) break; } catch (e) {} await sleep(150); }
const tab = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/index.html`)}`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
const pending = new Map(); let id = 0; const errs = [];
await new Promise((resolve, reject) => {
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result); }
    else if (m.method === 'Runtime.exceptionThrown') errs.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
  });
  ws.addEventListener('error', reject);
  ws.addEventListener('open', resolve);
});
const send = (method, params = {}) => new Promise((res, rej) => { const mid = ++id; pending.set(mid, { resolve: res, reject: rej }); ws.send(JSON.stringify({ id: mid, method, params })); });
await send('Page.enable'); await send('Runtime.enable');
const ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception || {}).description || r.exceptionDetails.text); return r.result.value; };
const go = async (u, w = 2500) => { await send('Page.navigate', { url: u }); await sleep(w); };
const till = async (e, t = 120000) => { const t0 = Date.now(); while (Date.now() - t0 < t) { try { if (await ev(e)) return true; } catch (x) {} await sleep(300); } throw new Error('timeout ' + e); };

await go(`http://127.0.0.1:${PORT}/index.html`, 1000);
await ev(`localStorage.setItem('ve_account','ops');localStorage.setItem('ve_role','admin');localStorage.setItem('ve_user','运营管理员');localStorage.setItem('ve_school','S01');localStorage.setItem('ve_nopaper','1');true`);
await go(`http://127.0.0.1:${PORT}/app.html#/evaluations/T3/analysis/region`, 3000);
await till(`!!document.querySelector('.an-cover h1')`);
await sleep(1200);
console.log(await ev(`(() => {
  const page = document.querySelector('.an-page');
  const main = document.querySelector('.an-main');
  const secs = document.querySelectorAll('.an-main section, .an-main .an-chapter');
  const h2 = [...document.querySelectorAll('h2')].map(n=>n.innerText.trim());
  const cs = main ? getComputedStyle(main) : null;
  return JSON.stringify({
    pageText: page ? page.innerText.length : -1,
    pageTextContent: page ? page.textContent.length : -1,
    mainExists: !!main,
    mainHTML: main ? main.innerHTML.length : -1,
    mainText: main ? main.innerText.length : -1,
    mainTextContent: main ? main.textContent.length : -1,
    mainDisplay: cs ? cs.display : null, mainVisibility: cs ? cs.visibility : null, mainHeight: cs ? cs.height : null,
    sections: secs.length, h2,
    cards: document.querySelectorAll('.an-card').length,
    tables: document.querySelectorAll('.an-main table').length,
    tocLinks: document.querySelectorAll('.an-toc-link').length,
    directChildren: main ? [...main.children].map(c=>c.tagName+'.'+c.className).slice(0,10) : []
  }, null, 1);
})()`));
console.log('errors:', errs.length ? errs.slice(0, 3) : 'none');
ws.close(); chrome.kill(); server.close(); process.exit(0);
