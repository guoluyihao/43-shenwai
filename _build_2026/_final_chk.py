import re
from pathlib import Path
b4 = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中-总分口径\A4版\网页版")
b3 = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\A4版\网页版")
t = (b4 / "01-联考报告-四校.html").read_text(encoding="utf-8")
print("T4 联考版:")
for kw in ("总分增值（相对进步率）", "总分及各科增值", "3023", "3185", "D.1 学科", "学科全表"):
    print("   %-16s %s" % (kw, kw in t))
t3 = (b3 / "01-联考报告-四校.html").read_text(encoding="utf-8")
print("T3 联考版:")
for kw in ("3023", "3185", "总分及各科增值"):
    print("   %-16s %s" % (kw, kw in t3))
# 抽取 T4 联考版的四校数字
seg = re.sub(r"<[^>]+>", " ", t)
i = seg.find("校际")
print()
print("T4 概要:", " ".join(seg[i-260:i+120].split())[:300])
