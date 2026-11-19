#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验《中考成绩匹配异常_博雅高中》给出的 考生号 映射是否与源数据一致。"""
import sys
from collections import Counter
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_roster_2026_v2 as B
import openpyxl
from pathlib import Path

MAPF = Path(r"E:\1-xiangmmu\43-shenwai\高中园2026级\中考成绩匹配异常_博雅高中 - 副本(1).xlsx")

# ---- 读映射表（按学号去重，只取有考生号的行）
wb = openpyxl.load_workbook(str(MAPF), data_only=True)
rows = list(wb.worksheets[0].iter_rows(values_only=True))
wb.close()
hdr = [str(x).strip() if x else "" for x in rows[0]]
ix = {h: i for i, h in enumerate(hdr)}
mapping = {}
for r in rows[1:]:
    no = str(r[ix["学号"]]).strip() if r[ix["学号"]] else ""
    kh = str(r[ix["中考考生号"]]).strip() if r[ix["中考考生号"]] else ""
    tot = r[ix["中考总分"]]
    mid = r[ix["期中合计"]]
    if not no or not kh:
        continue
    if no in mapping:
        continue
    mapping[no] = {"kh": kh, "total": float(tot) if isinstance(tot, (int, float)) else None,
                   "mid5": float(mid) if isinstance(mid, (int, float)) else None,
                   "name": str(r[ix["姓名"]]).strip(), "cls": str(r[ix["班级"]]).strip()}
print("映射表有效行（按学号去重、有考生号）: %d" % len(mapping))

# ---- 源数据
mids = B.parse_midterm()
zks = {sid: B.parse_zk_file(p, sh) for sid, (p, sh) in B.ZK_SPEC.items()}
mid_by_no = {m["studentNo"]: m for m in mids}
zk_by_kh = {}
for sid, lst in zks.items():
    for z in lst:
        if z["kh"]:
            zk_by_kh[z["kh"]] = (sid, z)
print("中考源表可按考生号索引: %d 条" % len(zk_by_kh))

print()
print("%-13s %-9s %-6s %-17s %-8s %-8s %-9s %s" % ("学号", "姓名", "班级", "考生号", "表内中考", "源中考", "表内期中", "校验"))
ok = 0
bad = []
for no, v in mapping.items():
    m = mid_by_no.get(no)
    hit = zk_by_kh.get(v["kh"])
    msgs = []
    if not m:
        msgs.append("期中无此学号")
    if not hit:
        msgs.append("中考无此考生号")
    if m and hit:
        sid, z = hit
        if sid != m["sid"]:
            msgs.append("学校不符")
        if v["total"] is not None and z["total"] is not None and abs(v["total"] - z["total"]) > 0.011:
            msgs.append("中考总分不符(%s/%s)" % (v["total"], z["total"]))
        if v["mid5"] is not None and m["total5"] is not None and abs(v["mid5"] - m["total5"]) > 0.011:
            msgs.append("期中合计不符(%s/%s)" % (v["mid5"], m["total5"]))
        if m["lang"] != "英语":
            msgs.append("语种=%s" % m["lang"])
        if not m["ok5"]:
            msgs.append("五科不齐")
        if z["lang"] and z["lang"] != "英语":
            msgs.append("中考语种=%s" % z["lang"])
    print("%-13s %-9s %-6s %-17s %-8s %-8s %-9s %s" % (
        no, (m["name"] if m else v["name"]), (m["cls"] if m else v["cls"]), v["kh"],
        v["total"], (hit[1]["total"] if hit else "-"), (m["total5"] if m else "-"),
        "OK" if not msgs else "；".join(msgs)))
    if msgs:
        bad.append((no, msgs))
    else:
        ok += 1

print()
print("校验通过 %d / %d" % (ok, len(mapping)))
if bad:
    for b in bad:
        print("  ✗", b)

# ---- 更新后样本测算
resolved = set(mapping.keys())
print()
print("## 若按映射表解重名，样本变化测算")
base_in = 0
for sid, _s, _f in B.SCHOOLS:
    zmap = {}
    for z in zks[sid]:
        zmap.setdefault(z["name"], []).append(z)
    for m in mids:
        if m["sid"] != sid or m["lang"] != "英语" or not m["ok5"]:
            continue
        c = zmap.get(m["name"], [])
        if len(c) == 1:
            base_in += 1
print("  当前口径（v2）入算: 3007")
add = sum(1 for no in resolved if no in mid_by_no and mid_by_no[no]["lang"] == "英语" and mid_by_no[no]["ok5"] and mid_by_no[no]["sid"] in ("S01", "S03"))
print("  可由映射表补回: %d" % add)
print("  更新后预计入算: %d" % (3007 + add))
