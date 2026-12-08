import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';

const ROOT = path.resolve(process.argv[2] || '.');
const JS = path.join(ROOT, 'value-added-evaluation-system-v3.1/prototype/assets/js');
global.window = global;
vm.runInThisContext(fs.readFileSync(path.join(JS, 'mock/dataset.js'), 'utf8'), { filename: 'dataset.js' });
vm.runInThisContext(fs.readFileSync(path.join(JS, 'mock/data.js'), 'utf8'), { filename: 'data.js' });

const M = window.MOCK;
console.log('schools order:', M.schools.map((s) => s.id + ':' + s.name).join(' | '));
console.log('tasks:', M.tasks.map((t) => t.id).join(','));
console.log('exams:', M.exams.map((e) => e.id).join(','));

const task = M.tasks.find((t) => t.id === (process.argv[3] || 'T7'));
const data = M.helpers.buildTaskData(task);
const r = M.helpers.computeTask(task, data);
console.log(`\n== ${task.id} ${task.name}`);
console.log('参评', r.quality.sample, '剔除', r.quality.excluded, '部分缺考', r.quality.partialAbsentExcluded, '小样本班', r.quality.smallClasses.length);
const fmt = (v, d = 2) => (v == null ? '—' : Number(v).toFixed(d));
console.log('学校 | 参评 | 实力 | 平均ΔZ | 进步面 | 保持面 | 退步面 | 相对进步率');
for (const s of r.schoolEval['总分']) {
  console.log([s.schoolName, s.n, fmt(s.strength, 1), fmt(s.mean), fmt(s.progressRatio * 100, 1) + '%', fmt(s.keepRatio * 100, 1) + '%', fmt(s.declineRatio * 100, 1) + '%', fmt(s.rate)].join(' | '));
}
const all = r.totals;
const d = (list) => {
  const n = list.length;
  const m = list.reduce((a, x) => a + x.zDiff, 0) / (n || 1);
  const sd = Math.sqrt(list.reduce((a, x) => a + (x.zDiff - m) ** 2, 0) / ((n - 1) || 1));
  return { n, mean: m, sd };
};
const dd = d(all);
console.log('全体：n', dd.n, 'mean', fmt(dd.mean), 'sd', fmt(dd.sd));
const cnt = all.reduce((m, x) => ((m[x.status] = (m[x.status] || 0) + 1), m), {});
console.log('判定分布', cnt);
const sel = {};
all.forEach((x) => { sel[x.selection] = (sel[x.selection] || 0) + 1; });
console.log('物理类/历史类', sel);

// 抽样 10 人打印，供与 Excel/独立实现核对
const sample = all.slice(0, 6).concat(all.slice(-4));
console.log('\n学生抽样（总分）: 学号 姓名 校 班 入口Z 评价Z ΔZ 入口档 评价档 判定 级数');
for (const x of sample) {
  console.log([x.studentNo, x.studentName, x.schoolName, x.className, fmt(x.entryZ), fmt(x.currentZ), fmt(x.zDiff), x.entryGrade, x.currentGrade, x.status, x.level].join(' '));
}
