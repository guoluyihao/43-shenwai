import fs from 'node:fs'; import vm from 'node:vm';
const P='E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype/assets/js/mock';
const ctx=vm.createContext({window:{},console});
vm.runInContext(fs.readFileSync(P+'/dataset.js','utf8'),ctx);
vm.runInContext(fs.readFileSync(P+'/data.js','utf8'),ctx);
const W=ctx.window.MOCK, T3=W.tasks.find(t=>t.id==='T3'), r=W.helpers.computeTask(T3);
const ce=r.classEval['总分'];
console.log('班级总数:', ce.length);
const biased=ce.filter(c=>c.sampleBiased);
console.log('标记样本非随机:', biased.length);
biased.forEach(c=>console.log('   %s %s n=%d rate=%s rank=%s', c.schoolName, c.name, c.n, c.rate, c.rateRank||'—'));
const ranked=ce.filter(c=>c.rateRank!=null);
console.log('参与排名班级:', ranked.length, ' 排名区间 1-'+Math.max(...ranked.map(c=>c.rateRank)));
console.log('最小样本班:', Math.min(...ce.map(c=>c.n)), ' 最大:', Math.max(...ce.map(c=>c.n)));
const small=ce.filter(c=>c.n<8);
console.log('n<8 班级:', small.length);
// 教师层
const te=r.teacherEval['语文']||[];
console.log('语文教师组:', te.length, ' 最小n=', Math.min(...te.map(t=>t.n)));
