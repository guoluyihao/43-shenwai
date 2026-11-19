from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")
pairs = [
 ("{ key: 'ranks', label: '排名 实力/增值', render: (x) => `${x.strengthRank} / ${x.rateRank}` }",
  "{ key: 'ranks', label: '排名 实力/增值', render: (x) => `${x.strengthRank || '—'} / ${x.rateRank || '—'}` }"),
 ("${note('格内=校内同科排名（n≥8）；未选该科或 n<8 显示“—”；前三绿、后三红；排名只表示位次，不表示因果。')}",
  "${note('格内=校内同科排名（n≥8）；未选该科、n<8、或语种剔除占比≥30% 的班（如日语特色班）显示“—”，只出指标不参与排名；前三绿、后三红；排名只表示位次，不表示因果。')}"),
 ("${note('格内=相对进步率（1.0 为平衡，无上界，极小分母会放大）；n<8 或未选该科显示“—”；颜色只表示方向。')}",
  "${note('格内=相对进步率（1.0 为平衡，无上界，极小分母会放大）；n<8、未选该科、或语种剔除占比≥30% 的班显示“—”；颜色只表示方向。')}"),
]
for a, b in pairs:
    n = t.count(a)
    print("替换 %d 处: %s..." % (n, a[:44]))
    t = t.replace(a, b)
p.write_text(t, encoding="utf-8")
