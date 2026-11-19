import openpyxl
from pathlib import Path
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩.xlsx")
wb = openpyxl.load_workbook(str(OUT))
for n in ("01-参与计算名单","02-异常学生","05-增值中间量"):
    ws = wb[n]
    print(n, "A1 fill=", ws["A1"].fill.fgColor.rgb, "font=", ws["A1"].font.color.rgb if ws["A1"].font.color else None)
wb.close()
