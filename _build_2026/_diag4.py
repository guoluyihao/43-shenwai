# -*- coding: utf-8 -*-
import openpyxl
from pathlib import Path
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩.xlsx")
wb = openpyxl.load_workbook(str(OUT), data_only=True)
ws = wb["02-异常学生"]
rows = list(ws.iter_rows(values_only=True))
hdr = rows[0]
for name in ("陈思齐","韦李东","庄博然","詹泽枫","曾佳琪","黄雨馨"):
    hit = [r for r in rows[1:] if r[7] == name]
    print(name, "->", [(r[1], r[2], r[3], r[4], r[5], r[9], r[10], r[11]) for r in hit] or "无记录（已入算）")
print()
# E2 中是否有中考总分为空
e2_none = [r for r in rows[1:] if r[2]=="E2" and r[9] is None]
print("E2 中中考总分为空的记录:", len(e2_none), [(r[7],r[4]) for r in e2_none])
print("E4 中提及语种变更的记录:", len([r for r in rows[1:] if r[2]=="E4" and "语种" in str(r[11])]))
wb.close()
