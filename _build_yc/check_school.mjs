import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

// 以燕川中学学校管理员（只读）身份检查任务列表与分析入口
const ROOT = path.resolve('E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype');
const PORT = 8194, CDP_PORT = 9403;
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
const profile = path.join(process.env.TEMP || '.', 've-school-' + Date.now());
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--disable-gpu', '--window-size=1440,1000', 'about:blank'], { stdio: 'ignore' });
for (let i = 0; i < 200; i++) { try { const r = await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`); if (r.ok) break; } catch (e) {} await sleep(150); }
const tab = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/index.html`)}`, { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));
let id = 0; const pending = new Map(); const errs = [];
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { const { res } = pending.get(m.id); pending.delete(m.id); res(m.result); } else if (m.method === 'Runtime.exceptionThrown') errs.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text); });
const send = (method, params = {}) => new Promise((res) => { const mid = ++id; pending.set(mid, { res }); ws.send(JSON.stringify({ id: mid, method, params })); });
await send('Page.enable'); await send('Runtime.enable');
const ev = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true })).result.value;

await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/index.html` });
await sleep(1000);
await ev(`localStorage.setItem('ve_account','${process.env.VE_ACCOUNT || 'ycadmin'}');localStorage.setItem('ve_role','school');localStorage.setItem('ve_user','燕川中学管理员');localStorage.setItem('ve_school','S05');true`);

for (const [name, hash] of [['tasks', '#/evaluations'], ['t5', '#/evaluations/T5/analysis'], ['t5p', '#/evaluations/T5/analysis/principal'], ['exams', '#/exams']]) {
  await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/app.html${hash}` });
  await sleep(3200);
  const info = await ev(`(() => {
    const t = document.body.innerText || '';
    return { len: t.length, h1: (document.querySelector('h1,.an-cover h1')||{}).innerText || '',
      schools: [...new Set((window.MOCK.schools||[]).map(s=>s.name))].join(','),
      taskNames: (window.MOCK.tasks||[]).map(x=>x.id+':'+x.name).join(' | '),
      hasFour: t.includes('四校'), hasYc: t.includes('燕川') };
  })()`);
  console.log(name.padEnd(7), 'len=' + info.len, 'h1=' + info.h1, '四校=' + info.hasFour, '燕川=' + info.hasYc);
  if (name === 'tasks') console.log('   tasks:', info.taskNames);
}
console.log('errors:', errs.length ? errs.slice(0, 3) : 'none');
ws.close(); chrome.kill(); server.close(); process.exit(0);
