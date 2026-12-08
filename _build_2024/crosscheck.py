# -*- coding: utf-8 -*-
"""独立复算 T7（不读 data.js 的算法，只用 dataset 原始成绩 + 公开算法规则），与 node 结果逐人比对。"""
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DS = ROOT / "value-added-evaluation-system-v3.1/prototype/assets/js/mock/dataset.js"
NODE = ROOT / "_build_2024/out/t7_rows.json"
ASSIGNED = {"化学", "生物", "政治", "地理"}
Z_BANDS = [1.75, 1.25, 0.75, 0.25, -0.25, -0.75, -1.25, -1.75]


def grade_of(z):
    for i, b in enumerate(Z_BANDS):
        if z > b:
            return i + 1
    return 9


def std(vals):
    n = len(vals)
    m = sum(vals) / n
    if n < 2:
        return m, 0.0
    var = sum((v - m) ** 2 for v in vals) / (n - 1)
    return m, var ** 0.5


def apply_z(rows, key):
    vals = [r[key] for r in rows]
    m, s = std(vals)
    mx = max(vals)
    for r in rows:
        z = (r[key] - m) / s if s else 0
        if r[key] == mx:
            z = 3.1
        r[key + "Z"] = max(-3.1, min(3.1, z))
        r[key + "G"] = grade_of(r[key + "Z"])


def main():
    text = DS.read_text(encoding="utf-8")
    d = json.loads(text[text.index("=") + 1:].rstrip().rstrip(";"))
    by_no = {s["studentNo"]: s for s in d["students"] if s["gradeId"] in {"G1", "G2", "G3", "G4"}}
    e1, e13 = defaultdict(dict), defaultdict(dict)
    for r in d["scores"]:
        if r[0] == "E1":
            e1[r[1]][r[7]] = r
        elif r[0] == "E13":
            e13[r[1]][r[7]] = r

    rows = []
    for no, stu in by_no.items():
        subs = stu.get("subjects") or []
        if len(subs) != 6:
            continue
        ok, ev, cv = True, 0.0, 0.0
        for s in subs:
            a, b = e1.get(no, {}).get(s), e13.get(no, {}).get(s)
            if not a or not b or a[10] != "正常" or b[10] != "正常":
                ok = False
                break
            va = a[9] if (s in ASSIGNED and a[9] is not None) else a[8]
            vb = b[9] if (s in ASSIGNED and b[9] is not None) else b[8]
            if va is None or vb is None:
                ok = False
                break
            ev += va
            cv += vb
        if ok:
            rows.append({"id": no, "name": stu["name"], "sel": stu["selection"],
                         "entry": round(ev, 1), "cur": round(cv, 1)})

    groups = defaultdict(list)
    for r in rows:
        groups[r["sel"]].append(r)
    for g in groups.values():
        apply_z(g, "entry")
        apply_z(g, "cur")
        for r in g:
            dz = r["curZ"] - r["entryZ"]
            r["dz"] = round(dz, 2)
            if abs(dz) <= 0.25:
                r["st"], r["lv"] = "保持", 0
            elif dz > 0.25:
                r["st"], r["lv"] = "进步", 1 + int((dz - 0.25) // 0.5)
            else:
                r["st"], r["lv"] = "退步", -(1 + int((abs(dz) - 0.25) // 0.5))
            r["eZ"] = round(r["entryZ"], 2)
            r["cZ"] = round(r["curZ"], 2)

    node = {x["id"]: x for x in json.loads(NODE.read_text(encoding="utf-8"))}
    print("py rows", len(rows), "node rows", len(node))
    bad = []
    val_diff = 0
    cnt = defaultdict(int)
    for r in rows:
        n = node.get(r["id"])
        if not n:
            bad.append((r["id"], "missing"))
            continue
        if abs(n["entry"] - r["entry"]) > 0.11 or abs(n["cur"] - r["cur"]) > 0.11:
            val_diff += 1
        if n["eZ"] != r["eZ"]:
            cnt["entryZ ±0.01"] += 1
        if n["cZ"] != r["cZ"]:
            cnt["currentZ ±0.01"] += 1
        if n["dz"] != r["dz"]:
            cnt["dz ±0.01"] += 1
        if n["eG"] != r["entryG"] or n["cG"] != r["curG"]:
            cnt["档位变化"] += 1
            bad.append((r["id"], "grade", n["eG"], r["entryG"], n["cG"], r["curG"]))
        if n["st"] != r["st"] or n["lv"] != r["lv"]:
            cnt["判定/级数变化"] += 1
            bad.append((r["id"], "status", n["st"], r["st"], n["lv"], r["lv"]))
    print("总分尾数四舍五入差异(>0.1)：", val_diff, " 人")
    print("比对差异计数：", dict(cnt))
    print("档位/判定不一致：", len(bad))
    for b in bad[:10]:
        print("  ", b)

    # 学校汇总（独立口径），用于和报告数字对照
    agg = defaultdict(lambda: {"n": 0, "dz": 0.0})
    for r in rows:
        a = agg[r["id"][:0] or ""]  # noop
    school_of = {s["studentNo"]: s["schoolId"] for s in by_no.values()}
    for r in rows:
        a = agg[school_of[r["id"]]]
        a["n"] += 1
        a["dz"] += r["dz"]
    print("校 | 参评 | 平均ΔZ")
    for sid in ["S04", "S01", "S02", "S03"]:
        a = agg[sid]
        print(sid, a["n"], round(a["dz"] / a["n"], 3))


if __name__ == "__main__":
    main()
