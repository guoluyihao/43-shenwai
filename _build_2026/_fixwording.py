# -*- coding: utf-8 -*-
from pathlib import Path
base = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages")
for name in ("analysis.js", "evaluations.js"):
    p = base / name
    t = p.read_text(encoding="utf-8")
    n = t.count("六科")
    if n:
        p.write_text(t.replace("六科", "各科"), encoding="utf-8")
    print("%-16s 替换 六科→各科 : %d 处" % (name, n))
    # 复查
    t2 = p.read_text(encoding="utf-8")
    print("   剩余 六科: %d" % t2.count("六科"))
