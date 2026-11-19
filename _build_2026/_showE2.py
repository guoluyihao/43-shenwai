from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")
i = t.find("section('E.2', 'an-e2'")
print(repr(t[i-10:i+700]))
