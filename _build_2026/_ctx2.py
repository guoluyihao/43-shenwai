import re
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中-总分口径\A4版\网页版\02-博雅高中增值分析报告.html")
t = p.read_text(encoding="utf-8")
ms = list(re.finditer(re.escape("总分 + 各科"), t))
print("出现 %d 次" % len(ms))
for m in ms[:6]:
    ctx = t[max(0,m.start()-90):m.start()+40]
    tag = "CSS注释" if "/*" in ctx or "*/" in ctx else "可见文本"
    print("  [%s] ...%s..." % (tag, " ".join(ctx.split())[:110]))
