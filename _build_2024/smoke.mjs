import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const ROOT = path.resolve('value-added-evaluation-system-v3.1/prototype');
const PORT = 8171, CDP_PORT = 9383;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]);
  if (p === '/') p = '/index.html';
  const file = path.join(ROOT, p);
  if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end('404'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(PORT, '127.0.0.1', r));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const profile = path.join(process.env.TEMP || '.', 've-smoke-' + Date.now());
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--disable-gpu', 'about:blank'], { stdio: 'ignore' });
for (let i = 0; i < 100; i++) { try { if ((await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`)).ok) break; } catch (e) {} await sleep(150); }
const tab = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/index.html`)}`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
const pending = new Map(); let id = 0; const logs = [];
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.method === 'Runtime.consoleAPICalled') logs.push(m.params.type + ': ' + m.params.args.map((a) => a.value || a.description).join(' '));
  if (m.method === 'Runtime.exceptionThrown') logs.push('EXCEPTION: ' + (m.params.exceptionDetails.exception || {}).description);
  if (m.id && pending.has(m.id)) { const { r, j } = pending.get(m.id); pending.delete(m.id); m.error ? j(new Error(JSON.stringify(m.error))) : r(m.result); }
});
await new Promise((r) => ws.addEventListener('open', r));
const send = (method, params = {}) => new Promise((r, j) => { const mid = ++id; pending.set(mid, { r, j }); ws.send(JSON.stringify({ id: mid, method, params })); });
await send('Runtime.enable'); await send('Page.enable');
const ev = async (expr) => { const x = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (x.exceptionDetails) throw new Error(x.exceptionDetails.text); return x.result.value; };
async function go(hash, wait = 2500) {
  await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/app.html${hash}` });
  await sleep(wait);
  return ev(`({h1:(document.querySelector('h1')||{}).innerText||'', text:document.body.innerText.slice(0,200), tables:document.querySelectorAll('table').length, rows:document.querySelectorAll('table tbody tr').length})`);
}
await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/index.html` }); await sleep(800);
await ev(`localStorage.setItem('ve_account','ops');localStorage.setItem('ve_role','admin');localStorage.setItem('ve_user','运营管理员');localStorage.setItem('ve_school','S04');true`);
const pages = ['#/evaluations', '#/evaluations/T7', '#/evaluations/T7/results', '#/evaluations/T7/analysis/region', '#/evaluations/T7/reports', '#/evaluations/T7/reports/region', '#/evaluations/T7/reports/principal', '#/evaluations/T7/reports/grade', '#/evaluations/T7/reports/homeroom', '#/evaluations/T7/reports/teacher', '#/evaluations/T7/process', '#/exams', '#/exams/E13', '#/basic'];
for (const p of pages) {
  logs.length = 0;
  const r = await go(p);
  const errs = logs.filter((l) => /EXCEPTION|error/i.test(l));
  console.log(p, '| h1', JSON.stringify(r.h1).slice(0, 40), '| tables', r.tables, 'rows', r.rows, '| errors', errs.length ? errs.slice(0, 2) : 'none');
}
ws.close(); chrome.kill(); server.close();
process.exit(0);
