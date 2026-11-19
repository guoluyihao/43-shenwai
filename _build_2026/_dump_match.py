import openpyxl
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\高中园2026级\中考成绩匹配异常_博雅高中 - 副本(1).xlsx")
wb = openpyxl.load_workbook(str(p), data_only=True)
print("sheets:", wb.sheetnames)
for ws in wb.worksheets:
    print("="*90)
    print("SHEET %r  rows=%d cols=%d" % (ws.title, ws.max_row, ws.max_column))
    for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if i > 60: 
            print("   ... (truncated)")
            break
        cells = []
        for v in row:
            if v is None: cells.append("")
            else:
                t = str(v)
                cells.append(t if len(t) <= 26 else t[:26]+"…")
        while cells and cells[-1] == "": cells.pop()
        if not cells: continue
        print("  r%-3d| %s" % (i, " | ".join(cells)))
wb.close()
