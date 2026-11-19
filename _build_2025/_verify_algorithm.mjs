// 验证 2025级 数据集的增值算法输出，与报告核对
import fs from 'node:fs';
import path from 'node:path';

const root = 'E:/1-xiangmmu/43-shenwai/_build_2025/prototype/assets/js';
globalThis.window = globalThis;

const datasetSrc = fs.readFileSync(path.join(root, 'mock/dataset.js'), 'utf8');
eval(datasetSrc);
const dataSrc = fs.readFileSync(path.join(root, 'mock/data.js'), 'utf8');
eval(dataSrc);

const MOCK = window.MOCK;
const task = MOCK.tasks[0];
console.log('任务:', task.name, '|', task.scope);
const data = MOCK.helpers.buildTaskData(task);
const r = MOCK.helpers.computeTask(task, data);

console.log('可计算样本(总分):', r.totals.length);
console.log('quality:', JSON.stringify(r.quality));

console.log('\n=== 各校 总分 增值结果 ===');
for (const s of r.schoolEval['总分'] || []) {
  const rows = r.totals.filter(t => t.schoolId === s.schoolId);
  const meanDz = rows.length ? (rows.reduce((a, t) => a + t.zDiff, 0) / rows.length) : 0;
  const meanDzStr = meanDz.toFixed(2);
  const progPct = (s.progressRatio * 100).toFixed(1);
  const declPct = (s.declineRatio * 100).toFixed(1);
  console.log(s.schoolName, ' 人数=' + s.n, ' 平均ΔZ=' + meanDzStr, ' 保持值=' + s.keep, ' 进步值=' + s.progress, ' 退步值=' + s.decline, ' 相对进步率=' + s.rate, ' 进步面=' + progPct + '%', ' 退步面=' + declPct + '%');
}

console.log('\n=== 物理类/历史类 分组（总分）===');
for (const sel of ['物理类', '历史类']) {
  const st = r.stats.total[sel];
  if (st) console.log(sel + ': n=' + st.n + ' 入口均分=' + st.entry.mean.toFixed(1) + ' 评价均分=' + st.current.mean.toFixed(1));
}

console.log('\n=== 抽样学生（总分）===');
for (const t of r.totals.slice(0, 5)) {
  console.log(t.studentNo, t.studentName, t.schoolName, t.className, '选科=' + t.selection, '入口Z=' + t.entryZ, '评价Z=' + t.currentZ, 'ΔZ=' + t.zDiff, '判定=' + t.status, '档=' + t.level, '入口档=G' + t.entryGrade, '评价档=G' + t.currentGrade);
}
