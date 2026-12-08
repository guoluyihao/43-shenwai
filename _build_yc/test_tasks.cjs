/* 校验 T5/T6 是否可算：node _build_yc/test_tasks.cjs */
const path = require('path');
const PROTO = path.resolve(__dirname, '../value-added-evaluation-system-v3.1/prototype');

global.window = global;
require(path.join(PROTO, 'assets/js/mock/dataset.js'));
require(path.join(PROTO, 'assets/js/mock/data.js'));

const MOCK = window.MOCK;
const H = MOCK.helpers;
const tasks = ['T5', 'T6', 'T7', 'T8'];

for (const id of tasks) {
  const task = MOCK.tasks.find((t) => t.id === id);
  if (!task) { console.log(id, 'MISSING'); continue; }
  const data = H.buildTaskData(task);
  const r = H.computeTask(task, data);
  const bySchool = {};
  (r.totals || []).forEach((row) => { bySchool[row.schoolId] = (bySchool[row.schoolId] || 0) + 1; });
  const subjects = Object.keys(r.schoolEval).filter((s) => (r.schoolEval[s] || []).length);
  const st = H.matchStats(task.entryExamId, task.exitExamId, task.totalSubjects, task.totalFromScore);
  console.log('='.repeat(70));
  console.log(id, task.name);
  console.log('  学校数', task.schools.length, '| 年级', task.scope);
  console.log('  参评总数', r.totals.length, '| 分学校', bySchool);
  console.log('  有结果科目', subjects.join('、'));
  console.log('  学校总分结果', (r.schoolEval['总分'] || []).map((x) => `${x.schoolName} n=${x.n} 实力=${x.strength} 保持=${x.keep} 进步=${x.progress} 退步=${x.decline} 率=${x.rate}`));
  console.log('  班级数', (r.classEval['总分'] || []).length, '| 教师数', (r.teacherEval['总分'] || []).length);
  console.log('  匹配: 入口', st.entryCount, '出口', st.exitCount, '两端', st.both, '完整', st.complete,
    '| 仅入口', st.entryOnly.length, '仅出口', st.exitOnly.length,
    '| 班级变化', st.classChanged.length, '| 缺教师分', st.missingTeacher);
  console.log('  质量', JSON.stringify(r.quality));
  const totalRow = (r.classEval['总分'] || []).filter((c) => c.n >= 8).slice(0, 3).map((c) => `${c.name}:${c.n}/${c.rate}`);
  console.log('  班级示例', totalRow.join(' '));
  const subj = (r.schoolEval['语文'] || [])[0];
  if (subj) console.log('  语文', `n=${subj.n} 率=${subj.rate} 平均ΔZ=${(r.totals.filter(x=>x.subject==='语文').reduce((a,b)=>a+b.zDiff,0)/subj.n).toFixed(2)}`);
}
