import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const ROOT = path.resolve('E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype');
const PORT = 8177, CDP_PORT = 9391;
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
const profile = path.join(process.env.TEMP || '.', 've-chk-' + Date.now());
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--hide-scrollbars', '--disable-gpu', '--window-size=1440,1000', 'about:blank'], { stdio: 'ignore' });
for (let i = 0; i < 120; i++) { try { const r = await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`); if (r.ok) break; } catch (e) {} await sleep(150); }

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl); const pending = new Map(); let id = 0; const errs = [];
    ws.addEventListener('message', (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) { const { resolve: r, reject: j } = pending.get(m.id); pending.delete(m.id); m.error ? j(new Error(JSON.stringify(m.error))) : r(m.result); }
      else if (m.method === 'Runtime.exceptionThrown') errs.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
      else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errs.push(m.params.args.map((a) => a.value || a.description || '').join(' '));
    });
    ws.addEventListener('error', reject);
    ws.addEventListener('open', () => resolve({ send(method, params = {}) { return new Promise((res, rej) => { const mid = ++id; pending.set(mid, { resolve: res, reject: rej }); ws.send(JSON.stringify({ id: mid, method, params })); }); }, close() { ws.close(); }, errs }));
  });
}

const tab = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/index.html`)}`, { method: 'PUT' })).json();
const cdp = await connect(tab.webSocketDebuggerUrl);
await cdp.send('Page.enable'); await cdp.send('Runtime.enable');
await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
const ev = async (expression) => {
  const r = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + ((r.exceptionDetails.exception || {}).description || ''));
  return r.result.value;
};
const go = async (url, wait = 2000) => { await cdp.send('Page.navigate', { url }); await sleep(wait); };
const till = async (expr, timeout = 120000) => { const t0 = Date.now(); while (Date.now() - t0 < timeout) { try { if (await ev(expr)) return true; } catch (e) {} await sleep(300); } throw new Error('timeout: ' + expr); };

const TID = process.argv[2] || 'T3';
const T0 = Date.now();
await go(`http://127.0.0.1:${PORT}/index.html`, 1200);
await ev(`localStorage.setItem('ve_account','ops');localStorage.setItem('ve_role','admin');localStorage.setItem('ve_user','运营管理员');localStorage.setItem('ve_school','S01');localStorage.setItem('ve_nopaper','1');true`);
await go(`http://127.0.0.1:${PORT}/app.html#/evaluations/${TID}/analysis/region`, 3000);
await till(`!!window.DATASET`, 120000);
console.log('dataset 加载耗时约', ((Date.now() - T0) / 1000).toFixed(1), 's');
console.log('数据集规模:', await ev(`JSON.stringify({grades:window.DATASET.grades.length,students:window.DATASET.students.length,scores:window.DATASET.scores.length})`));

for (const [role, label] of [['region', '联考版'], ['principal', '校长版']]) {
  await go(`http://127.0.0.1:${PORT}/app.html#/evaluations/${TID}/analysis/${role}`, 2500);
  await till(`!!document.querySelector('.an-cover h1') && document.fonts.status === 'loaded'`);
  await sleep(600);
  const info = await ev(`(() => {
    const h = document.querySelector('.an-cover h1');
    const kpis = [...document.querySelectorAll('.an-cover [class*=kpi], .an-cover .an-cover-num')].slice(0,8).map(n=>n.innerText.replace(/\\n/g,'|'));
    const pages = document.querySelectorAll('.an-page').length;
    const h2 = [...document.querySelectorAll('h2')].slice(0,12).map(n=>n.innerText.trim());
    return JSON.stringify({title:h?h.innerText.trim():null, pages, h2, len:document.body.innerText.length});
  })()`);
  console.log(`--- ${label} (${role})`);
  console.log('   ', info);
  if (role === 'region') {
    const txt = await ev(`document.querySelector('.an-page').innerText.replace(/\\n{2,}/g,'\\n').slice(0,1500)`);
    console.log('    region text head:\\n' + String(txt).split('\n').map((x) => '      ' + x).join('\n'));
    const secCounts = await ev(`JSON.stringify([...document.querySelectorAll('.an-page .an-card, .an-page .an-kpi, .an-page table')].reduce((a,n)=>{a[n.tagName]=(a[n.tagName]||0)+1;return a;},{}))`);
    console.log('    元素统计:', secCounts);
  }
  if (role === 'principal') {
    const t3 = await ev(`(() => {
      const r = App.result(${JSON.stringify(TID)});
      const g = (r.schoolEval['总分']||[]).map(x=>({s:x.schoolId,n:x.n,rate:x.rate,keep:x.keepCount,prog:x.progressCount,decl:x.declineCount}));
      return JSON.stringify({n:r.totals.length, schools:g, subjects:Object.keys(r.schoolEval).filter(k=>(r.schoolEval[k]||[]).length)});
    })()`);
    console.log('    result:', t3);
  }
}
console.log('');
console.log('控制台错误:', cdp.errs.length ? JSON.stringify(cdp.errs.slice(0, 5), null, 1) : '无');
cdp.close(); chrome.kill(); server.close();
process.exit(0);
