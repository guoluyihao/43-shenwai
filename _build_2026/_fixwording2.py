from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\evaluations.js")
t = p.read_text(encoding="utf-8")
n = t.count("两场未满各科")
p.write_text(t.replace("两场未满各科", "两场未满科目"), encoding="utf-8")
print("两场未满各科 → 两场未满科目 : %d 处" % n)
