# -*- coding: utf-8 -*-
import sys, re
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_roster_2026 as B
from collections import Counter

mids = B.parse_midterm()
zks = {sid: B.parse_zk_file(p, sh) for sid, (p, sh) in B.ZK_SPEC.items()}
print("中考记录总数(按姓名):", {B.SID2SHORT[k]: len(v) for k, v in zks.items()}, "合计", sum(len(v) for v in zks.values()))
for sid, lst in zks.items():
    none = [z for z in lst if z["total"] is None]
    if none:
        print("  总分为空:", B.SID2SHORT[sid], [(z["name"], z["total"], z["lang"]) for z in none])
    blanks = [z for z in lst if not z["name"]]
    print("  %s lang分布=%s" % (B.SID2SHORT[sid], dict(Counter(z["lang"] for z in lst))))

# 致远语种逐人比对
zh = [m for m in mids if m["sid"] == "S02"]  # placeholder
zy = [m for m in mids if m["sid"] == "S04"]
zmap = {}
for z in zks["S04"]:
    zmap.setdefault(z["name"], []).append(z)
print()
print("致远 期中语种分布:", dict(Counter(m["lang"] for m in zy)))
diff = []
for m in zy:
    cand = zmap.get(m["name"])
    if not cand:
        continue
    if len(cand) > 1:
        continue
    z = cand[0]
    if z["lang"] and m["lang"] and z["lang"] != m["lang"]:
        diff.append((m["name"], z["lang"], m["lang"], m["complete"]))
print("致远 语种不一致(逐人, 含不完整):", len(diff))
for d in diff:
    print("   ", d)
