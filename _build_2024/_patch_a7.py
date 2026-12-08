# -*- coding: utf-8 -*-
"""给附录 A7 指标字典卡片加 data-keep，避免表格最后一行被挤到单独一页。"""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "value-added-evaluation-system-v3.1/prototype/assets/js/pages/analysis.js"
s = p.read_text(encoding="utf-8")
old = '<div class="an-card">${UI.table({ columns: [{ key: \'k\', label: \'指标\' }'
new = '<div class="an-card" data-keep="1">${UI.table({ columns: [{ key: \'k\', label: \'指标\' }'
n = s.count(old)
print("count", n)
if n == 1:
    p.write_text(s.replace(old, new), encoding="utf-8")
    print("patched")
