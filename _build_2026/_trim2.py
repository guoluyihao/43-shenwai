# -*- coding: utf-8 -*-
import re
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")

# E.2 两张班×科矩阵：无单科时整体不渲染
old = """    ${d.direction.length ? `<div class="an-card"><h4>物理 / 历史方向</h4>${directionTable(d)}</div>` : ''}
    <div class="an-card mt-16"><h4>班级 × 学科：单科掉2档以上人数（全部学生）</h4>${matrixTable(d)}${note('行是班级、列是学科；数字是人次，同一学生多科会计多次；空白为 0；最后一行为各科列合计（人次）。')}</div>
    <div class="an-card mt-16"><h4>班级 × 学科：单科升2档以上人数（全部学生）</h4>${matrixTable(d, d.progressMatrix)}${note('与上方掉档表同口径；数字为人次，同一学生多科会计多次；最后一行为各科列合计（人次）。')}</div>`)}"""
if old in t:
    new = """    ${(d.subjects && d.subjects.length) ? `${d.direction.length ? `<div class="an-card"><h4>物理 / 历史方向</h4>${directionTable(d)}</div>` : ''}
    <div class="an-card mt-16"><h4>班级 × 学科：单科掉2档以上人数（全部学生）</h4>${matrixTable(d)}${note('行是班级、列是学科；数字是人次，同一学生多科会计多次；空白为 0；最后一行为各科列合计（人次）。')}</div>
    <div class="an-card mt-16"><h4>班级 × 学科：单科升2档以上人数（全部学生）</h4>${matrixTable(d, d.progressMatrix)}${note('与上方掉档表同口径；数字为人次，同一学生多科会计多次；最后一行为各科列合计（人次）。')}</div>` : ''}`)}"""
    t = t.replace(old, new, 1)
    print("E.2 已加守卫")
else:
    print("!! E.2 片段未匹配")

# 附录 A2 学科全表
m = re.search(r"A2[^\n]{0,120}学科全表", t)
print("A2 定位:", bool(m))
p.write_text(t, encoding="utf-8")
