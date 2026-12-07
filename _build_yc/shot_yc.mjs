import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const ROOT = path.resolve('E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype');
const OUT = path.resolve('E:/1-xiangmmu/43-shenwai/_build_yc/shots');
const PORT = 8190, CDP_PORT = 9399;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
fs.mkdirSync(OUT, { recursive: true });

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
const profile = path.join(process.env.TEMP || '.', 've-yc-' + Date.now());
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--hide-scrollbars', '--disable-gpu', '--window-size=1600,1200', 'about:blank'], { stdio: 'ignore' });
async function waitCdp() { for (let i = 0; i < 200; i++) { try { const r = await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`); if (r.ok) return; } catch (e) {} await sleep(150); } throw new Error('no cdp'); }
await waitCdp();

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl); const pending = new Map(); let id = 0; const errs = [];
    ws.addEventListener('message', (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) { const { resolve: r, reject: j } = pending.get(m.id); pending.delete(m.id); m.error ? j(new Error(JSON.stringify(m.error))) : r(m.result); }
      else if (m.method === 'Runtime.exceptionThrown') errs.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
      else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errs.push((m.params.args || []).map((a) => a.value || a.description || '').join(' '));
    });
    ws.addEventListener('error', reject);
    ws.addEventListener('open', () => resolve({ send(method, params = {}) { return new Promise((res, rej) => { const mid = ++id; pending.set(mid, { resolve: res, reject: rej }); ws.send(JSON.stringify({ id: mid, method, params })); }); }, close() { ws.close(); }, errs }));
  });
}

const tab = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/index.html`)}`, { method: 'PUT' })).json();
const cdp = await connect(tab.webSocketDebuggerUrl);
await cdp.send('Page.enable'); await cdp.send('Runtime.enable');
await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 1200, deviceScaleFactor: 1, mobile: false });
async function ev(expression) { const r = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + ((r.exceptionDetails.exception || {}).description || '')); return r.result.value; }
async function go(url, wait = 2500) { await cdp.send('Page.navigate', { url }); await sleep(wait); }

await go(`http://127.0.0.1:${PORT}/index.html`, 1200);
await ev(`localStorage.setItem('ve_account','ops');localStorage.setItem('ve_role','admin');localStorage.setItem('ve_user','运营管理员');localStorage.setItem('ve_school','S01');localStorage.setItem('ve_nopaper','1');true`);

const routes = [
  ['basic', '#/basic'],
  ['exams', '#/exams'],
  ['evaluations', '#/evaluations'],
  ['t5-hub', '#/evaluations/T5/analysis'],
  ['t5-principal', '#/evaluations/T5/analysis/principal'],
  ['t6-principal', '#/evaluations/T6/analysis/principal'],
  ['t5-grade', '#/evaluations/T5/analysis/grade'],
  ['t5-results', '#/evaluations/T5/results']
];

for (const [name, hash] of routes) {
  await go(`http://127.0.0.1:${PORT}/app.html${hash}`, 3000);
  await sleep(800);
  const info = await ev(`(() => {
    const t = document.body.innerText || '';
    const bad = ['undefined','NaN','[object Object]'].filter((x) => t.includes(x));
    return { len: t.length, bad, title: (document.querySelector('h1,.an-chapter-head h2,.report-bar-title') || {}).innerText || '', head: t.slice(0, 260).replace(/\\n+/g, ' | ') };
  })()`);
  console.log(`${name.padEnd(12)} len=${String(info.len).padEnd(6)} bad=${JSON.stringify(info.bad)} title=${String(info.title).slice(0, 60)}`);
  console.log('   ', info.head.slice(0, 200));
  const shot = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  fs.writeFileSync(path.join(OUT, name + '.png'), Buffer.from(shot.data, 'base64'));
}
console.log('console errors:', cdp.errs.length ? cdp.errs.slice(0, 5) : 'none');
cdp.close(); chrome.kill(); server.close();
process.exit(0);
