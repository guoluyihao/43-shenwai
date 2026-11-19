import fs from 'node:fs'; import vm from 'node:vm'; import {spawn} from 'node:child_process';
const CHROME='C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const PORT=9401;
const file='file:///E:/1-xiangmmu/43-shenwai/_deliverables/20261118-2026级高一期中/A4版/网页版/02-%E5%8D%9A%E9%9B%85%E9%AB%98%E4%B8%AD%E5%A2%9E%E5%80%BC%E5%88%86%E6%9E%90%E6%8A%A5%E5%91%8A.html';
const profile=process.env.TEMP+'/ve-shot2-'+Date.now();
const ch=spawn(CHROME,['--headless=new',`--remote-debugging-port=${PORT}`,`--user-data-dir=${profile}`,'--no-first-run','--hide-scrollbars','--disable-gpu','--window-size=1240,1754','about:blank'],{stdio:'ignore'});
const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
for(let i=0;i<120;i++){try{const r=await fetch(`http://127.0.0.1:${PORT}/json/version`);if(r.ok)break;}catch(e){}await sleep(150);}
const tab=await (await fetch(`http://127.0.0.1:${PORT}/json/new?${encodeURIComponent(file)}`,{method:'PUT'})).json();
const ws=new WebSocket(tab.webSocketDebuggerUrl); const pend=new Map(); let id=0;
await new Promise(res=>{ws.addEventListener('open',res);});
ws.addEventListener('message',ev=>{const m=JSON.parse(ev.data); if(m.id&&pend.has(m.id)){const p=pend.get(m.id);pend.delete(m.id);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);}});
const send=(method,params={})=>new Promise((res,rej)=>{const mid=++id;pend.set(mid,{resolve:res,reject:rej});ws.send(JSON.stringify({id:mid,method,params}));});
await send('Page.enable'); await send('Runtime.enable');
await sleep(3000);
const ev=async(e)=>{const r=await send('Runtime.evaluate',{expression:e,returnByValue:true,awaitPromise:true});return r.result.value;};
console.log('pages:', await ev("document.querySelectorAll('.pg').length"));
// 滚动到第 3 页
await ev("window.scrollTo(0, document.querySelectorAll('.pg')[2].offsetTop)");
await sleep(600);
const shot=await send('Page.captureScreenshot',{format:'png'});
fs.writeFileSync('E:/1-xiangmmu/43-shenwai/_deliverables/20261118-2026级高一期中/预览/p02-page3.png',Buffer.from(shot.data,'base64'));
console.log('saved');
ws.close(); ch.kill(); process.exit(0);
