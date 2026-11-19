import fs from 'node:fs';
import vm from 'node:vm';

const ROOT = 'E:/1-xiangmmu/43-shenwai';
const PROTO = ROOT + '/value-added-evaluation-system-v3.1/prototype/assets/js/mock';
const BUILD = ROOT + '/_build_2026/out';

function loadWorld(datasetPath, dataPath) {
  const ctx = vm.createContext({ window: {}, console });
  vm.runInContext(fs.readFileSync(datasetPath, 'utf8'), ctx, { filename: 'dataset.js' });
  vm.runInContext(fs.readFileSync(dataPath, 'utf8'), ctx, { filename: 'data.js' });
  return ctx.window.MOCK;
}

function summarize(r) {
  const by = {};
  let entrySum = 0, currentSum = 0;
  r.totals.forEach((x) => {
    const k = x.schoolId;
    by[k] = by[k] || { n: 0, keep: 0, prog: 0, decl: 0, lvl: 0, e: 0, c: 0 };
    by[k].n++; by[k].e += x.entryValue; by[k].c += x.currentValue;
    if (x.status === '保持') by[k].keep++;
    else if (x.status === '进步') by[k].prog++;
    else by[k].decl++;
    by[k].lvl += x.level;
    entrySum += x.entryValue; currentSum += x.currentValue;
  });
  const se = {};
  Object.keys(r.schoolEval).forEach((sub) => {
    se[sub] = (r.schoolEval[sub] || []).map((g) => [g.schoolId, g.n, g.rate, g.strength, g.declineRatio]
      .map((v) => (typeof v === 'number' ? Math.round(v * 10000) / 10000 : v)));
  });
  return {
    n: r.totals.length,
    by,
    entrySum: Math.round(entrySum * 100) / 100,
    currentSum: Math.round(currentSum * 100) / 100,
    subjects: Object.keys(r.schoolEval).sort(),
    schoolEval: se,
    quality: r.quality,
    statsTotalKeys: Object.keys(r.stats.total),
  };
}

const ok = (a, b) => JSON.stringify(a) === JSON.stringify(b);

console.log('=== 加载旧数据集（2024+2025，合并前） ===');
const OLD_DS = BUILD + '/dataset.before2026.js';
const oldLogic = loadWorld(OLD_DS, BUILD + '/data_oldlogic.js');
const newLogicOnOld = loadWorld(OLD_DS, PROTO + '/data.js');
console.log('  年级数:', oldLogic.grades.length, '考试:', oldLogic.exams.map((e) => e.id).join(','));

['T1', 'T2'].forEach((tid) => {
  const task = oldLogic.tasks.find((t) => t.id === tid);
  if (!task) { console.log('  任务', tid, '不存在'); return; }
  const a = summarize(oldLogic.helpers.computeTask(task));
  const b = summarize(newLogicOnOld.helpers.computeTask(task));
  console.log(`--- ${tid} ${task.name}`);
  console.log('   旧逻辑 n=%d  新逻辑 n=%d   一致=%s', a.n, b.n, a.n === b.n);
  console.log('   总分样本: 旧分学校=%s', JSON.stringify(Object.fromEntries(Object.entries(a.by).map(([k, v]) => [k, v.n]))));
  console.log('   总分样本: 新分学校=%s', JSON.stringify(Object.fromEntries(Object.entries(b.by).map(([k, v]) => [k, v.n]))));
  console.log('   整体一致=%s  学校汇总一致=%s  stats键一致=%s', ok(a.by, b.by), ok(a.schoolEval, b.schoolEval), ok(a.statsTotalKeys, b.statsTotalKeys));
  if (!ok(a.schoolEval, b.schoolEval)) {
    Object.keys(a.schoolEval).forEach((s) => {
      if (!ok(a.schoolEval[s], b.schoolEval[s])) console.log('     ✗ 科目差异:', s, JSON.stringify(a.schoolEval[s]), JSON.stringify(b.schoolEval[s]));
    });
  }
});

console.log('');
console.log('=== 加载新数据集（含 2026级） ===');
const W = loadWorld(PROTO + '/dataset.js', PROTO + '/data.js');
console.log('  年级数:', W.grades.length, '考试:', W.exams.map((e) => e.id).join(','));
const T3 = W.tasks.find((t) => t.id === 'T3');
const r3 = W.helpers.computeTask(T3);
const s3 = summarize(r3);
console.log('--- T3 入算 n=%d', s3.n);
console.log('   分学校:', JSON.stringify(Object.fromEntries(Object.entries(s3.by).map(([k, v]) => [k, v.n]))));
console.log('   保持/进步/退步 总计: 保持=%d 进步=%d 退步=%d',
  r3.totals.filter((x) => x.status === '保持').length,
  r3.totals.filter((x) => x.status === '进步').length,
  r3.totals.filter((x) => x.status === '退步').length);
console.log('   科目行:', s3.subjects.join(','));
console.log('   stats.total 键:', s3.statsTotalKeys.join(','));
console.log('   quality:', JSON.stringify(s3.quality));

// 抽查：前 3 名学生的总分是否等于五科之和
const byStu = {};
r3.rows.forEach((x) => { if (x.subject !== '总分') (byStu[x.studentId] = byStu[x.studentId] || []).push(x); });
let bad = 0, checked = 0;
r3.totals.slice(0, 500).forEach((t) => {
  const subs = byStu[t.studentId] || [];
  if (subs.length !== 5) return;
  const e = subs.reduce((a, x) => a + x.entryValue, 0);
  const c = subs.reduce((a, x) => a + x.currentValue, 0);
  checked++;
  if (Math.abs(e - t.entryValue) > 0.11 || Math.abs(c - t.currentValue) > 0.11) {
    bad++;
    if (bad <= 3) console.log('   ✗', t.studentName, '总分', t.entryValue, t.currentValue, '五科和', e.toFixed(2), c.toFixed(2));
  }
});
console.log('   总分=五科之和 抽查 %d 人，不符 %d', checked, bad);

// 单科科目应只有 5 科
console.log('   单科科目出现次数:', JSON.stringify(
  Object.fromEntries(['语文', '数学', '英语', '历史', '政治', '物理', '化学', '生物', '地理'].map((s) => [s, r3.rows.filter((x) => x.subject === s).length]))));

// 4 校 schoolEval 总分
const se = (r3.schoolEval['总分'] || []).map((g) => ({ id: g.schoolId, n: g.n, rate: g.rate, keep: g.keepCount, prog: g.progressCount, decl: g.declineCount }));
console.log('   总分 schoolEval:', JSON.stringify(se));
