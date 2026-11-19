# -*- coding: utf-8 -*-
import re
from pathlib import Path
web = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\A4版\网页版")
t = (web / "02-博雅高中增值分析报告.html").read_text(encoding="utf-8")
checks = {
 "含 语种剔除占比≥30% 说明": "语种剔除占比≥30%" in t,
 "含 不参与排名": "不参与排名" in t,
 "含 902（博雅参评）": t.count(">902<") > 0,
 "含 3023": "3023" in t,
 "含 物理 / 历史方向（应为False）": "物理 / 历史方向" in t,
 "含 六科（应为False）": "六科" in t,
 "含 各科变化": "各科变化" in t,
}
for k, v in checks.items():
    print("  %-34s %s" % (k, v))

i = t.find("语种剔除占比")
if i >= 0:
    snippet = re.sub(r"<[^>]+>", "", t[max(0, i-120):i+180])
    print("\n  提示上下文:", snippet.replace("\n", " ").strip())

t1 = (web / "01-联考报告-四校.html").read_text(encoding="utf-8")
print("\n01 联考报告:")
for kw in ("3023", "博雅高中", "弘知高中", "理工高中", "致远高中", "相对进步率"):
    print("  %-8s 出现 %d 次" % (kw, t1.count(kw)))
m = re.search(r"退步面基线|31\.7%", t1)
print("  含 31.7% 基线:", "31.7%" in t1)
