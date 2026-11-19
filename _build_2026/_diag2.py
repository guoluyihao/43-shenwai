# -*- coding: utf-8 -*-
import openpyxl
from pathlib import Path
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩.xlsx")
wb = openpyxl.load_workbook(str(OUT), data_only=True)
r5 = list(wb["05-增值中间量"].iter_rows(values_only=True))
groups = ["总分","语文","数学","历史","外语"]
bad=[]
for r in r5[2:]:
    for j,g in enumerate(groups):
        c0=4+j*9
        ez,xz,dz,stat,lv = r[c0+1],r[c0+4],r[c0+6],r[c0+7],r[c0+8]
        if dz is None or dz=="—": continue
        d=round(dz,4)
        if abs(d)<=0.25: exp=("保持",0)
        elif d>0.25: exp=("进步",1+int((d-0.25)//0.5))
        else: exp=("退步",-(1+int((abs(d)-0.25)//0.5)))
        if (stat,lv)!=exp: bad.append((r[0],r[1],g,ez,xz,dz,stat,lv,exp))
print("边界取整导致的判定不可复算:",len(bad))
for b in bad: print("  ",b)
wb.close()
