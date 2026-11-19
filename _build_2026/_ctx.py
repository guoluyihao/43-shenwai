import re
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中-总分口径\A4版\网页版\02-博雅高中增值分析报告.html")
t = p.read_text(encoding="utf-8")
for kw in ("D.1", "学科等级流向", "总分 + 各科", "各科增值"):
    print("="*70)
    print("关键词:", kw)
    for m in list(re.finditer(re.escape(kw), t))[:4]:
        s = re.sub(r"<[^>]+>", "", t[max(0,m.start()-160):m.start()+160])
        print("   ...", " ".join(s.split())[:220])
