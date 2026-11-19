import openpyxl
from pathlib import Path
from collections import Counter
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩.xlsx")
wb = openpyxl.load_workbook(str(OUT), data_only=True)
rows = list(wb["02-异常学生"].iter_rows(values_only=True))
print("02 行数:", len(rows)-1)
print("类别:", dict(Counter(r[2] for r in rows[1:])))
print("来源:", dict(Counter(r[3] for r in rows[1:])))
# 同名是否还重复出现
names = Counter((r[7], r[2]) for r in rows[1:])
dups = {k:v for k,v in names.items() if v>1}
print("同类同名重复:", dups)
allnames = Counter(r[7] for r in rows[1:])
multi = {k:v for k,v in allnames.items() if v>1}
print("跨类别同名人数:", len(multi), list(multi.items())[:8])
for nm in ("陈思齐","张晗"):
    print(nm, [ (r[2],r[3],r[9],r[10]) for r in rows[1:] if r[7]==nm])
print()
for r in rows[1:4]: print(r)
for r in rows[-4:]: print(r)
wb.close()
