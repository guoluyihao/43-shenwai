from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")

old_head = """    ${section('E.2', 'an-e2', d.direction.length ? '方向与班×科' : '班×科集中度', d.direction.length ? '选科方向与班级×学科的集中度。' : '班级×学科的集中度（本任务无选科方向）。', `
    ${(d.subjects && d.subjects.length) ? `${d.direction.length ? `<div class="an-card"><h4>物理 / 历史方向</h4>${directionTable(d)}</div>` : ''}"""
new_head = """    ${section('E.2', 'an-e2',
      (d.subjects && d.subjects.length) ? (d.direction.length ? '方向与班×科' : '班×科集中度') : '班级集中度',
      (d.subjects && d.subjects.length) ? (d.direction.length ? '选科方向与班级×学科的集中度。' : '班级×学科的集中度（本任务无选科方向）。') : '本口径只评价总分，看各班总分平均 ΔZ 的分布。', `
    ${(d.subjects && d.subjects.length) ? `${d.direction.length ? `<div class="an-card"><h4>物理 / 历史方向</h4>${directionTable(d)}</div>` : ''}"""
assert old_head in t
t = t.replace(old_head, new_head, 1)

old_tail = """${note('与上方掉档表同口径；数字为人次，同一学生多科会计多次；最后一行为各科列合计（人次）。')}</div>` : ''}`)}"""
new_tail = """${note('与上方掉档表同口径；数字为人次，同一学生多科会计多次；最后一行为各科列合计（人次）。')}</div>` : `<div class="an-card"><h4>各班总分平均 ΔZ（n≥8）</h4>${bars(d.classes.filter((c) => c.n >= 8).map((c) => ({ label: c.name, value: c.mean })), { max: 1 })}${note('条形=该班总分平均 ΔZ；向右高于基准、向左低于基准；n<8 不进图。')}</div>`}`)}"""
assert old_tail in t
t = t.replace(old_tail, new_tail, 1)
p.write_text(t, encoding="utf-8")
print("E.2 已支持无单科场景")
