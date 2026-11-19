// 浏览器级验证：原版原型加载合并数据，T1/T2 报告都能渲染
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const ROOT = path.resolve('value-added-evaluation-system-v3.1/prototype');
const PORT = 8167, CDP_PORT = 9381;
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
const profile = path.join(process.env.TEMP || '.', 've-verify-' + Date.now());
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--hide-scrollbars', '--disable-gpu', '--window-size=1440,1000', 'about:blank'], { stdio: 'ignore' });
async function waitCdp() { for (let i = 0; i < 100; i++) { try { const r = await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`); if (r.ok) return; } catch (e) {} await sleep(150); } throw new Error('no cdp'); }
await waitCdp();

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl); const pending = new Map(); let id = 0;
    ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { const { resolve: r, reject: j } = pending.get(m.id); pending.delete(m.id); m.error ? j(new Error(JSON.stringify(m.error))) : r(m.result); } });
    ws.addEventListener('error', reject);
    ws.addEventListener('open', () => resolve({ send(method, params = {}) { return new Promise((res, rej) => { const mid = ++id; pending.set(mid, { resolve: res, reject: rej }); ws.send(JSON.stringify({ id: mid, method, params })); }); }, close() { ws.close(); } }));
  });
}

const tab = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?${encodeURIComponent(`http://127.0.0.1:${PORT}/index.html`)}`, { method: 'PUT' })).json();
const cdp = await connect(tab.webSocketDebuggerUrl);
await cdp.send('Page.enable'); await cdp.send('Runtime.enable');
const errors = [];
cdp.send('Runtime.consoleAPICalled', {}).catch(() => {});
async function ev(expression) { const r = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) { errors.push(r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text); return null; } return r.result.value; }
async function go(url, wait = 1600) { await cdp.send('Page.navigate', { url }); await sleep(wait); }
async function till(expr, timeout = 60000) { const t0 = Date.now(); while (Date.now() - t0 < timeout) { try { if (await ev(expr)) return true; } catch (e) {} await sleep(250); } throw new Error('timeout: ' + expr); }

// 登录
await go(`http://127.0.0.1:${PORT}/index.html`, 800);
await ev(`localStorage.setItem('ve_account','ops');localStorage.setItem('ve_role','admin');localStorage.setItem('ve_user','运营管理员');localStorage.setItem('ve_school','S01');localStorage.setItem('ve_nopaper','1');true`);

// 检查数据层
const taskCount = await ev(`window.MOCK.tasks.length`);
const gradeCount = await ev(`window.MOCK.grades.length`);
const examNames = await ev(`JSON.stringify(window.MOCK.exams.map(e => e.id + ':' + e.name))`);
console.log('MOCK.tasks =', taskCount, '| MOCK.grades =', gradeCount);
console.log('exams =', examNames);

// 任务列表页
await go(`http://127.0.0.1:${PORT}/app.html#/evaluations`, 2000);
const taskListText = await ev(`(document.querySelector('.page')||{}).innerText || ''`);
console.log('任务列表含 T1/T2:', taskListText.includes('高二期末 → 高三') || taskListText.includes('T1') || taskListText.includes('T2') ? '是' : '见下');
console.log('  列表片段:', String(taskListText).replace(/\n+/g,' | ').slice(0, 220));

// T2 区域报告
await go(`http://127.0.0.1:${PORT}/app.html#/evaluations/T2/analysis/region`, 2000);
await till(`!!document.querySelector('.an-cover h1')`);
const t2region = await ev(`document.querySelector('.an-cover h1').innerText + ' || ' + (document.querySelector('.ac-kicker')||{}).innerText`);
console.log('T2 region 封面:', t2region);

// T2 校长报告（博雅）
await go(`http://127.0.0.1:${PORT}/app.html#/evaluations/T2/analysis/principal`, 2000);
await till(`!!document.querySelector('.an-cover h1')`);
await ev(`App.setAnalysisSchool('S01'); true`);
await sleep(800);
const t2p = await ev(`document.querySelector('.an-cover h1').innerText`);
console.log('T2 principal 封面:', t2p);

// T1 区域报告（确认 2024级 仍正常）
await go(`http://127.0.0.1:${PORT}/app.html#/evaluations/T1/analysis/region`, 2000);
await till(`!!document.querySelector('.an-cover h1')`);
const t1region = await ev(`document.querySelector('.an-cover h1').innerText + ' || ' + (document.querySelector('.ac-kicker')||{}).innerText`);
console.log('T1 region 封面:', t1region);

console.log('JS 异常数:', errors.length);
if (errors.length) console.log(errors.slice(0, 5).join('\n'));

cdp.close(); chrome.kill(); server.close();
process.exit(0);
