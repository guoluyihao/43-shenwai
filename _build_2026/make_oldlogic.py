#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用"改动前逻辑"的副本做回归基线（仅去掉我加的 4 处改动）。"""
from pathlib import Path

SRC = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\data.js")
DST = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\out\data_oldlogic.js")

txt = SRC.read_text(encoding="utf-8")

REVERTS = [
    ("const ok = subjects.length > 0 && subjects.every(",
     "const ok = subjects.length === 6 && subjects.every("),
    ("if (!subjects.length || subjects.some((s) => valueOf(entry[s]) == null || valueOf(exit[s]) == null)) {",
     "if (subjects.length !== 6 || subjects.some((s) => valueOf(entry[s]) == null || valueOf(exit[s]) == null)) {"),
    ("          if (!stu.subjects.length) return;",
     "          if (stu.subjects.length !== 6) return;"),
]
for a, b in REVERTS:
    if a not in txt:
        raise SystemExit("找不到待回退片段: " + a[:50])
    txt = txt.replace(a, b, 1)

NEW_GROUP = """        /* 有选科时按物理类/历史类分组；无选科（高一未分科）时整体一组 */
        const hasSelection = list.some((r) => r.selection === '物理类' || r.selection === '历史类');
        const groups = hasSelection
          ? ['物理类', '历史类'].map((sel) => ({ key: sel, rows: list.filter((r) => r.selection === sel) }))
          : [{ key: (list[0] && list[0].selection) || '—', rows: list }];
        groups.forEach((g) => {
          const group = g.rows;
          if (!group.length) return;
          statsMap.total[g.key] = {
            n: group.length,
            entry: stats(group.map((r) => r.entryValue)),
            current: stats(group.map((r) => r.currentValue))
          };
          applyZ(group, 'entryValue', 'entryZ', 'entryGrade', 'entryRank');
          applyZ(group, 'currentValue', 'currentZ', 'currentGrade', 'currentRank');
        });"""
OLD_GROUP = """        ['物理类', '历史类'].forEach((sel) => {
          const group = list.filter((r) => r.selection === sel);
          if (!group.length) return;
          statsMap.total[sel] = {
            n: group.length,
            entry: stats(group.map((r) => r.entryValue)),
            current: stats(group.map((r) => r.currentValue))
          };
          applyZ(group, 'entryValue', 'entryZ', 'entryGrade', 'entryRank');
          applyZ(group, 'currentValue', 'currentZ', 'currentGrade', 'currentRank');
        });"""
if NEW_GROUP not in txt:
    raise SystemExit("找不到分组片段")
txt = txt.replace(NEW_GROUP, OLD_GROUP, 1)

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_text(txt, encoding="utf-8")
print("已生成旧逻辑基线:", DST.name, "%.1f KB" % (DST.stat().st_size / 1024))
