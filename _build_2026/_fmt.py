# -*- coding: utf-8 -*-
import openpyxl
from pathlib import Path
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩.xlsx")
wb = openpyxl.load_workbook(str(OUT))
for name in wb.sheetnames:
    ws = wb[name]
    print("== %s ==" % name)
    print("   freeze:", ws.freeze_panes, "| autofilter:", ws.auto_filter.ref, "| merges:", len(ws.merged_cells.ranges))
    print("   列宽(前8):", [(k, round(v.width,1) if v.width else None) for k,v in list(ws.column_dimensions.items())[:8]])
ws = wb["05-增值中间量"]
print("\n05 A1 填色:", ws["A1"].fill.fgColor.rgb, "字体:", ws["A1"].font.color.rgb if ws["A1"].font.color else None, ws["A1"].font.bold)
print("05 E1(总分组标题):", ws["E1"].value, "| 合并:", [str(r) for r in ws.merged_cells.ranges][:6])
print("05 F3 数字格式:", ws["F3"].number_format, "值:", ws["F3"].value)
print("05 K3 数字格式:", ws["K3"].number_format, "值:", ws["K3"].value)
ws = wb["01-参与计算名单"]
print("\n01 A1 填充:", ws["A1"].fill.fgColor.rgb, "| G2 格式:", ws["G2"].number_format, "| A2 格式:", ws["A2"].number_format)
ws2 = wb["02-异常学生"]
print("02 A1 填充:", ws2["A1"].fill.fgColor.rgb, "| 行1:", [ws2.cell(row=1,column=c).value for c in range(1,14)])
print("02 行2:", [ws2.cell(row=2,column=c).value for c in range(1,14)])
wb.close()
