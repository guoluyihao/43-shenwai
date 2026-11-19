import fs from 'node:fs'; import vm from 'node:vm';
const P='E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype/assets/js/mock';
function load(ds, dat){const ctx=vm.createContext({window:{},console});vm.runInContext(fs.readFileSync(ds,'utf8'),ctx);vm.runInContext(fs.readFileSync(dat,'utf8'),ctx);return ctx.window.MOCK;}
const W=load(P+'/dataset.js',P+'/data.js');
console.log('任务:', W.tasks.map(t=>t.id+' '+t.name).join('\n      '));
console.log('考试:', W.exams.map(e=>e.id).join(','));
for (const tid of ['T1','T2','T3','T4']) {
  const t=W.tasks.find(x=>x.id===tid); const r=W.helpers.computeTask(t);
  const by={}; r.totals.forEach(x=>{by[x.schoolId]=(by[x.schoolId]||0)+1;});
  const st={保持:0,进步:0,退步:0}; r.totals.forEach(x=>st[x.status]=(st[x.status]||0)+1);
  const se=(r.schoolEval['总分']||[]).map(g=>`${g.schoolId}:${g.n}/${g.rate}`);
  const subs=Object.keys(r.schoolEval).filter(k=>(r.schoolEval[k]||[]).length);
  console.log(`${tid} n=${r.totals.length} ${JSON.stringify(by)} ${JSON.stringify(st)}`);
  console.log(`    科目=${subs.join(',')||'(无)'} | 总分rate ${se.join(' ')}`);
  if(tid==='T4'){
    const cls=r.classEval['总分']||[];
    const sizes=cls.map(c=>c.n);
    console.log(`    班级数=${cls.length} 最小=${Math.min(...sizes)} 最大=${Math.max(...sizes)} 未排名班=${cls.filter(c=>c.rateRank==null).length}`);
    const e=r.totals.slice(0,3).map(x=>`${x.studentName} 入口${x.entryValue} 出口${x.currentValue}`);
    console.log('    样例:', e.join(' | '));
    console.log('    quality:', JSON.stringify(r.quality));
  }
}
