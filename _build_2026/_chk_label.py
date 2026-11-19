import re
from pathlib import Path
web = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中-总分口径\A4版\网页版")
ok = True
for name in ("01-联考报告-四校.html", "02-博雅高中增值分析报告.html"):
    t = (web / name).read_text(encoding="utf-8")
    print("==", name)
    for kw in ("总分 + 各科", "班级增值排名（总分 + 各科）", "班级相对进步率（总分 + 各科）", "总分及各科增值"):
        hit = kw in t
        print("   %-26s 残留=%s" % (kw, hit))
        ok = ok and not hit
    print("   页数:", t.count('class="pg"'))
print()
print("标签改写结果:", "全部干净" if ok else "仍有残留")
