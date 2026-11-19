import re
from pathlib import Path
web = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中-总分口径\A4版\网页版")
t = (web / "02-博雅高中增值分析报告.html").read_text(encoding="utf-8")
txt = re.sub(r"<[^>]+>", " ", t)
for kw in ("D.1", "学科等级流向", "班级 × 学科", "学科全表", "总分 + 各科", "各科增值", "物理 / 历史方向"):
    print("  %-16s %s" % (kw, kw in t))
print()
print("  页数:", t.count('class="pg"'))
for kw in ("D.2", "D.3", "D.4", "A1", "A3", "A4"):
    print("  %-6s %s" % (kw, kw in t))
m = re.search(r"参评 / 剔除", txt)
print()
print("  关键数字 3185:", "3185" in t, " 960:", ">960<" in t)
