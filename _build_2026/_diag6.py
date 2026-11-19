import openpyxl
from pathlib import Path
from collections import Counter, defaultdict
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩-v2.xlsx")
wb = openpyxl.load_workbook(str(OUT), data_only=True)
r3 = list(wb["03-分校汇总"].iter_rows(values_only=True))
rows = [r for r in r3[1:] if r[0] and "小计" not in str(r[0]) and "合计" not in str(r[0])]
bad = sorted(rows, key=lambda r: r[3])
print("## 入算人数最少的 12 个班")
for r in bad[:12]:
    print("   %-6s %-8s 名册=%-3d 入算=%-3d 剔除=%-3d 语种剔除=%-3d 剔除率=%.1f%%" % (r[0], r[1], r[2], r[3], r[4], r[6], 100*r[5]))
print()
print("## 语种剔除(E8) 按班分布 TOP10")
e8 = sorted(rows, key=lambda r: -(r[6] or 0))
for r in e8[:10]:
    print("   %-6s %-8s 名册=%-3d 语种剔除=%-3d" % (r[0], r[1], r[2], r[6]))
print()
print("全部班级名册/入算:", [(r[0][:2], r[1], r[2], r[3]) for r in rows if r[3] < 40])
wb.close()
