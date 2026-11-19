#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2（5 科口径）底表自检 + 抽样回查源表。"""
import random
from collections import Counter
from pathlib import Path
import openpyxl

OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩-v2.xlsx")
BASE = Path(r"E:\1-xiangmmu\43-shenwai\高中园2026级")
CONV = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\xlsx")
EXAM = BASE / "原始（英语150）-（高一）深外高中园2026-2027学年第一学期期中考试"

print("=" * 72)
wb = openpyxl.load_workbook(str(OUT), data_only=True)
print("Sheets:", wb.sheetnames)

ws = wb["01-参与计算名单"]
rows = list(ws.iter_rows(values_only=True))
hdr = rows[0]
i = {str(h).replace("\n", "-"): k for k, h in enumerate(hdr)}
print("01 列(%d):" % len(hdr), [str(h).replace("\n", "-") for h in hdr])
print("01 行数:", len(rows) - 1)
print("01 分学校:", dict(Counter(r[2] for r in rows[1:])))

bad5 = bad9 = 0
for r in rows[1:]:
    s5 = sum(r[i["期中-" + x]] for x in ["语文", "数学", "英语", "历史", "政治"])
    if abs(s5 - r[i["期中-五科合计"]]) > 0.011:
        bad5 += 1
print("期中五科合计≠五科之和:", bad5)

# 中考总分仍是官方原值（不等于5科之和）
diff = 0
for r in rows[1:]:
    s5z = sum(r[i["中考-" + x]] for x in ["语文", "数学", "英语", "历史", "道德与法治"])
    if abs(s5z - r[i["中考-总分"]]) > 0.011:
        diff += 1
print("中考总分≠中考5科之和（应为全部，证明用的是官方总分）: %d / %d" % (diff, len(rows) - 1))

# 05
ws5 = wb["05-增值中间量"]
r5 = list(ws5.iter_rows(values_only=True))
n_items = (len(r5[1]) - 4) // 9
print()
print("05 条目:", [r5[0][4 + j * 9] for j in range(n_items)], "| 列数", len(r5[1]), "| 行数", len(r5) - 2)
bad_dz = bad_stat = checked = 0
for r in r5[2:]:
    for j in range(n_items):
        c0 = 4 + j * 9
        ez, xz, dz, stat, lv = r[c0 + 1], r[c0 + 4], r[c0 + 6], r[c0 + 7], r[c0 + 8]
        if dz is None:
            continue
        checked += 1
        if abs(round(xz - ez, 4) - round(dz, 4)) > 0.0002:
            bad_dz += 1
        d = round(dz, 4)
        exp = ("保持", 0) if abs(d) <= 0.25 else (
            ("进步", 1 + int((d - 0.25) // 0.5)) if d > 0.25 else ("退步", -(1 + int((abs(d) - 0.25) // 0.5))))
        if (stat, lv) != exp:
            bad_stat += 1
print("05 校验 %d 条 | ΔZ≠出口Z-入口Z: %d | 判定边界不可复算: %d" % (checked, bad_dz, bad_stat))

# 02
ws2 = wb["02-异常学生"]
r2 = list(ws2.iter_rows(values_only=True))
print()
print("02 表头:", r2[0])
print("02 行数:", len(r2) - 1, "| 类别:", dict(Counter(r[2] for r in r2[1:])), "| 来源:", dict(Counter(r[3] for r in r2[1:])))
badrow = [x for x in r2[1:] if x[1] not in ("是", "否") or not str(x[2]).startswith("E")]
print("02 行结构异常:", len(badrow))

# 03 / 06
r3 = list(wb["03-分校汇总"].iter_rows(values_only=True))
print()
print("03 行数:", len(r3) - 1)
for x in r3[1:]:
    if x[0] and ("小计" in str(x[0]) or "合计" in str(x[0])):
        print("   ", x)
r6 = list(wb["06-原始全科留档"].iter_rows(values_only=True))
print()
print("06 列数:", len(r6[0]), "| 行数:", len(r6) - 1, "| 来源:", dict(Counter(r[4] for r in r6[1:])))
wb.close()

# ---------------- 抽样回查
print()
print("=" * 72)
print("抽样回查（5 人，直读源 Excel）")
random.seed(20261119)
sample = random.sample(rows[1:], 5)

wb = openpyxl.load_workbook(str(EXAM / "整体成绩分析" / "总分" / "联考整体-考生成绩-总分.xlsx"), data_only=True)
src = list(wb.worksheets[0].iter_rows(values_only=True))
wb.close()
top, sub = src[0], src[1]
groups, cur = [], None
for k in range(len(top)):
    if top[k]:
        cur = {"s": str(top[k]).strip(), "c": {}}
        groups.append(cur)
    if cur is not None:
        kk = str(sub[k]).strip() if k < len(sub) and sub[k] else "c%d" % k
        cur["c"].setdefault(kk, []).append(k)
cols = {g["s"]: g["c"].get("得分", [None])[0] for g in groups}
mid_src = {}
for r in src[2:]:
    if not any(r):
        continue
    no = str(r[1]).strip()
    if no:
        mid_src[no] = {k: (float(r[c]) if c is not None and isinstance(r[c], (int, float)) else None)
                       for k, c in cols.items()}


def sv(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def nv(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(sv(v))
    except ValueError:
        return None


ZK = {
    "博雅高中": (BASE / "中考成绩" / "2026年博雅高中录取名单在读（有中考分数）名单-20261118.xlsx", "考生录取结果--院校"),
    "弘知高中": (BASE / "中考成绩" / "2026级弘知高一在校学生(1).xlsx", "Sheet"),
    "理工高中": (CONV / "2026届录取-在理工读的 - 副本.xlsx", "Sheet1"),
    "致远高中": (BASE / "中考成绩" / "增值性评价基础数据2026级（致远）(1).xlsx", "Sheet1"),
}
zk_src = {}
for sh, (p, sheetname) in ZK.items():
    wb = openpyxl.load_workbook(str(p), data_only=True)
    wsx = wb[sheetname] if sheetname in wb.sheetnames else wb.worksheets[0]
    rr = list(wsx.iter_rows(values_only=True))
    wb.close()
    h = [sv(x) for x in rr[0]]

    def idx(*c):
        for x in c:
            if x in h:
                return h.index(x)
        return None

    ci = {"name": idx("姓名"), "total": idx("总分", "中考总分"), "yw": idx("语文"), "sx": idx("数学"),
          "yy": idx("英语"), "ls": idx("历史"), "df": idx("道德与法治", "道法")}
    for r in rr[1:]:
        nm = sv(r[ci["name"]])
        if nm:
            zk_src.setdefault(sh, {}).setdefault(nm, []).append({k: nv(r[v]) for k, v in ci.items() if k != "name"})

okall = True
for r in sample:
    sid, name, school = r[0], r[1], r[2]
    print("-" * 66)
    print("%s %s %s %s" % (school, r[3], name, sid))
    m = mid_src.get(sid)
    if not m:
        print("  !! 源表无此学号"); okall = False; continue
    checks = [("期中-%s" % x, m.get(x), r[i["期中-" + x]]) for x in ["语文", "数学", "英语", "历史", "政治"]]
    checks.append(("期中-五科合计", sum(m.get(x) for x in ["语文", "数学", "英语", "历史", "政治"]), r[i["期中-五科合计"]]))
    zs = zk_src.get(school, {}).get(name, [])
    if len(zs) == 1:
        z = zs[0]
        checks += [("中考-%s" % lab, z[k], r[i["中考-" + lab]]) for lab, k in
                   (("语文", "yw"), ("数学", "sx"), ("英语", "yy"), ("历史", "ls"), ("道德与法治", "df"), ("总分", "total"))]
    else:
        print("  (中考同名 %d 条，跳过中考比对)" % len(zs))
    bad = [(lab, a, b) for lab, a, b in checks if a is None or b is None or abs(a - b) > 0.011]
    print("  比对 %d 项，不一致 %d" % (len(checks), len(bad)))
    if bad:
        okall = False
        for x in bad:
            print("    ✗", x)
    else:
        print("   ✓ 全部逐位一致")
print()
print("抽样回查:", "全部一致" if okall else "存在不一致")
