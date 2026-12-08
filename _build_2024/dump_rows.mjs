import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';

const ROOT = path.resolve('.');
const JS = path.join(ROOT, 'value-added-evaluation-system-v3.1/prototype/assets/js');
global.window = global;
vm.runInThisContext(fs.readFileSync(path.join(JS, 'mock/dataset.js'), 'utf8'), { filename: 'dataset.js' });
vm.runInThisContext(fs.readFileSync(path.join(JS, 'mock/data.js'), 'utf8'), { filename: 'data.js' });

const M = window.MOCK;
const task = M.tasks.find((t) => t.id === 'T7');
const r = M.helpers.computeTask(task, M.helpers.buildTaskData(task));
const out = r.totals.map((x) => ({
  id: x.studentId, no: x.studentNo, name: x.studentName, school: x.schoolId, cls: x.classId,
  sel: x.selection, entry: x.entryValue, cur: x.currentValue,
  eZ: x.entryZ, cZ: x.currentZ, dz: x.zDiff, eG: x.entryGrade, cG: x.currentGrade,
  st: x.status, lv: x.level
}));
fs.mkdirSync(path.join(ROOT, '_build_2024/out'), { recursive: true });
fs.writeFileSync(path.join(ROOT, '_build_2024/out/t7_rows.json'), JSON.stringify(out));
console.log('rows', out.length);
