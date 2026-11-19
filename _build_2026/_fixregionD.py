from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")
old = "chapter('D', 'an-d', '分项 · 学科'"
new = "chapter('D', 'an-d', (subjects.length ? '分项 · 学科' : '分项 · 学校')"
assert t.count(old) == 1
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
print("区域版 D 章标题改为动态")
