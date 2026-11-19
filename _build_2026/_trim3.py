from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")
old = """    ${section('A2', 'an-ap2', '学科全表', '全部学科的平均 ΔZ、进步面、退步面与相对进步率。', `<div class="an-card">${subjectTable(d)}</div>`)}"""
new = """    ${(d.subjects && d.subjects.length) ? section('A2', 'an-ap2', '学科全表', '全部学科的平均 ΔZ、进步面、退步面与相对进步率。', `<div class="an-card">${subjectTable(d)}</div>`) : ''}"""
assert old in t
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
print("A2 已加守卫")
