// 验证合并后原型的 T1/T2 都能正确计算
import fs from 'node:fs';
import path from 'node:path';

const root = 'E:/1-xiangmmu/43-shenwai/value-added-evaluation-system-v3.1/prototype/assets/js';
globalThis.window = globalThis;

eval(fs.readFileSync(path.join(root, 'mock/dataset.js'), 'utf8'));
eval(fs.readFileSync(path.join(root, 'mock/data.js'), 'utf8'));
eval(fs.readFileSync(path.join(root, 'core/analysis-metrics.js'), 'utf8'));

const MOCK = window.MOCK;
const AM = window.AnalysisMetrics;

for (const task of MOCK.tasks) {
  const data = MOCK.helpers.buildTaskData(task);
  const r = MOCK.helpers.computeTask(task, data);
  console.log('\n=== ' + task.id + ' ' + task.name + ' ===');
  console.log('  scope:', task.scope, '| 入口', task.entryExamId, '→ 评价', task.exitExamId);
  console.log('  可计算样本(总分):', r.totals.length, '| excluded:', r.quality.excluded, '| partialAbsent:', r.quality.partialAbsentExcluded);
  for (const s of r.schoolEval['总分'] || []) {
    const rows = r.totals.filter(t => t.schoolId === s.schoolId);
    const mean = rows.length ? (rows.reduce((a, t) => a + t.zDiff, 0) / rows.length) : 0;
    console.log('    ' + s.schoolName + '  n=' + s.n + '  平均ΔZ=' + mean.toFixed(2) + '  rate=' + s.rate + '  退步面=' + (s.declineRatio * 100).toFixed(1) + '%');
  }
  // 班级重组（验证 recompositionMap 任务感知）
  const schoolId = r.schoolEval['总分'] && r.schoolEval['总分'][0] ? r.schoolEval['总分'][0].schoolId : null;
  if (schoolId) {
    const d = AM.build(r, schoolId);
    const rec = AM.classRecomposition(d.totals);
    console.log('  班级重组(首校 ' + schoolId + '): matched=' + rec.matched + ' changed=' + rec.changed + ' ratio=' + (rec.ratio == null ? 'null' : (rec.ratio * 100).toFixed(1) + '%'));
  }
}
