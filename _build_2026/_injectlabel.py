from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\build-pages-2026-total.mjs")
t = p.read_text(encoding="utf-8")
anchor = "  const srcFile = path.join(SRC, job.slug + '.html');"
inject = '''  /* 总分口径：本报告只评价总分，改写残留的"各科"字样 */
  const LABEL_MAP = [
    ['总分及各科增值（相对进步率）与四校排名', '总分增值（相对进步率）与四校排名'],
    ['班级增值排名（总分 + 各科）', '班级增值排名（总分）'],
    ['班级相对进步率（总分 + 各科）', '班级相对进步率（总分）'],
    ['全校班级总表：总分 + 各科平均 ΔZ', '全校班级总表：总分平均 ΔZ'],
    ['D.1/D.2 的跟进清单把每个学科、每个班', 'D.2 的跟进清单把每个班'],
    ['总分 + 各科', '总分']
  ];
  let fixedHtml = reportHtml;
  LABEL_MAP.forEach(([a, b]) => { fixedHtml = fixedHtml.split(a).join(b); });

''' + anchor.replace("const srcFile", "const srcFile")
t = t.replace(anchor, inject + anchor, 1)
t = t.replace("${reportHtml}\n<script>window.__EXPORT__ = true;", "${fixedHtml}\n<script>window.__EXPORT__ = true;", 1)
p.write_text(t, encoding="utf-8")
print("已注入标签改写")
