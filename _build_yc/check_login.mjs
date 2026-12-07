import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';

const ROOT = path.resolve('E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype');
const PORT = 8195, CDP_PORT = 9404;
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
const profile = path.join(process.env.TEMP || '.', 've-login-' + Date.now());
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
await sleep(1500);
console.log('accounts:', await ev(`Object.keys(window.VE_AUTH.accounts).join(',')`));
console.log('check yanchuan/Yc@2026:', await ev(`JSON.stringify(window.VE_AUTH.check('yanchuan','Yc@2026'))`));
console.log('check ycadmin/Yc@2026:', await ev(`JSON.stringify(window.VE_AUTH.check('ycadmin','Yc@2026'))`));
console.log('check YCADMIN/Yc@2026:', await ev(`JSON.stringify(window.VE_AUTH.check(' YCAdmin ','Yc@2026'))`));
console.log('check yanchuan/yc@2026:', await ev(`JSON.stringify(window.VE_AUTH.check('yanchuan','yc@2026'))`));
console.log('stored overrides:', await ev(`localStorage.getItem('ve_account_passwords')`));
console.log('stored account:', await ev(`localStorage.getItem('ve_account')`));

// 真实表单登录
await ev(`document.getElementById('homeUsername').value='ycadmin'; document.getElementById('homePassword').value='Yc@2026'; document.getElementById('homeLogin').dispatchEvent(new Event('submit',{cancelable:true,bubbles:true})); true`);
await sleep(2500);
console.log('after login hash:', await ev(`location.href`));
console.log('after login text:', (await ev(`(document.body.innerText||'').slice(0,160).replace(/\\n+/g,' | ')`)));
console.log('errors:', errs.length ? errs.slice(0, 3) : 'none');
ws.close(); chrome.kill(); server.close(); process.exit(0);
