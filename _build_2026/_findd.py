import re
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")
for m in re.finditer(r"chapter\('D', 'an-d', '分项[^']*'", t):
    print(repr(m.group(0)), "at", m.start())
