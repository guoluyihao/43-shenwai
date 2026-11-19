#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底表自检 + 抽样回查源表。"""
import re, random
from pathlib import Path
import openpyxl

OUT = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中\01-底表-参与计算学生与成绩.xlsx")
BASE = Path(r"E:\1-xiangmmu\43-shenwai\高中园2026级")
CONV = Path(r"E:\1-xiangmmu\43-shenwai\_inspect_2026\xlsx")
EXAM = BASE / "原始（英语150）-（高一）深外高中园2026-2027学年第一学期期中考试"

print("=" * 70)
wb = openpyxl.load_workbook(str(OUT), data_only=True)
print("Sheets:", wb.sheetnames)

ws = wb["01-参与计算名单"]
rows = list(ws.iter_rows(values_only=True))
hdr = rows[0]
print("01 表头(%d列):" % len(hdr), hdr)
print("01 数据行数:", len(rows) - 1)

# 每校
from collections import Counter, defaultdict
by_school = Counter(r[2] for r in rows[1:])
print("01 分学校:", dict(by_school))

# 总分 = 九科之和 校验
i = {str(h).replace("\n", "-"): k for k, h in enumerate(hdr)}
bad_sum = 0
bad_zk = 0
for r in rows[1:]:
    lang = r[i["外语语种"]]
    s9 = sum(r[i["期中-" + x]] for x in ["语文", "数学", "外语", "物理", "化学", "生物", "政治", "历史", "地理"])
    if abs(s9 - r[i["期中-总分"]]) > 0.011:
        bad_sum += 1
    s7 = sum(r[i["中考-" + x]] for x in ["语文", "数学", "英语", "物理与化学", "历史", "道德与法治", "体育"])
    if abs(s7 - r[i["中考-总分"]]) > 0.011:
        bad_zk += 1
print("期中总分≠九科之和:", bad_sum)
print("中考总分≠七项之和:", bad_zk)

# 空值检查
nulls = 0
for r in rows[1:]:
    for k in range(15, 25):
        if r[k] is None:
            nulls += 1
print("期中九科+总分空值数:", nulls)

# 05 中间量一致性
ws5 = wb["05-增值中间量"]
r5 = list(ws5.iter_rows(values_only=True))
print()
print("05 表头行1(前12):", r5[0][:12])
print("05 表头行2(前12):", r5[1][:12])
print("05 数据行数:", len(r5) - 2)
# 列组: 5起, 每组9列, 顺序 总分/语文/数学/历史/外语
groups = ["总分", "语文", "数学", "历史", "外语"]
bad_dz = bad_stat = 0
checked = 0
for r in r5[2:]:
    for j, g in enumerate(groups):
        c0 = 4 + j * 9
        ez, xz, dz, stat, lv = r[c0 + 1], r[c0 + 4], r[c0 + 6], r[c0 + 7], r[c0 + 8]
        if dz is None or dz == "—":
            continue
        checked += 1
        if abs(round(xz - ez, 4) - round(dz, 4)) > 0.0002:
            bad_dz += 1
        # 判定复算
        if abs(dz) <= 0.25:
            exp = ("保持", 0)
        elif dz > 0.25:
            exp = ("进步", 1 + int((dz - 0.25) // 0.5))
        else:
            exp = ("退步", -(1 + int((abs(dz) - 0.25) // 0.5)))
        if (stat, lv) != exp:
            bad_stat += 1
print("05 校验条目:", checked, "ΔZ≠出口Z-入口Z:", bad_dz, " 判定复算不符:", bad_stat)

# 02 表头/数据对齐
ws2 = wb["02-异常学生"]
r2 = list(ws2.iter_rows(values_only=True))
exp2 = ["序号", "是否入算", "类别", "来源", "学校", "班级", "学号", "姓名",
        "中考考生号", "中考总分", "期中总分", "具体原因", "建议处置"]
print()
print("02 表头:", r2[0])
print("02 表头与预期一致:", list(r2[0]) == exp2, "| 列数", len(r2[0]), "数据列数", len([c for c in r2[1]]))
bad_row = [x for x in r2[1:] if x[1] not in ("是", "否") or not str(x[2]).startswith("E")]
print("02 行结构异常数:", len(bad_row), bad_row[:3])
print("02 数据行数:", len(r2) - 1)
print("02 类别分布:", dict(Counter(r[2] for r in r2[1:])))
print("02 是否入算:", dict(Counter(r[1] for r in r2[1:])))
print("02 来源:", dict(Counter(r[3] for r in r2[1:])))

# 03 汇总
ws3 = wb["03-分校汇总"]
r3 = list(ws3.iter_rows(values_only=True))
print()
print("03 行数:", len(r3) - 1)
for x in r3[1:]:
    if x[0] and ("小计" in str(x[0]) or "合计" in str(x[0])):
        print("   ", x)

# 04
ws4 = wb["04-分布核对"]
r4 = list(ws4.iter_rows(values_only=True))
print()
print("04 行数:", len(r4) - 1)
for x in r4[1:8]:
    print("   ", x[:7])

wb.close()

# ============================================================ 抽样回查源表
print()
print("=" * 70)
print("抽样回查（5人，直接读源 Excel 比对）")
random.seed(20261118)
sample = random.sample(rows[1:], 5)

# 期中源
wb = openpyxl.load_workbook(str(EXAM / "整体成绩分析" / "总分" / "联考整体-考生成绩-总分.xlsx"), data_only=True)
ws = wb.worksheets[0]
src = list(ws.iter_rows(values_only=True))
wb.close()
top, sub = src[0], src[1]
groups_, cur = [], None
for k in range(len(top)):
    if top[k]:
        cur = {"s": str(top[k]).strip(), "c": {}}
        groups_.append(cur)
    if cur is not None:
        kk = str(sub[k]).strip() if k < len(sub) and sub[k] else "c%d" % k
        cur["c"].setdefault(kk, []).append(k)
cols = {g["s"]: g["c"].get("得分", [None])[0] for g in groups_}
mid_src = {}
for r in src[2:]:
    if not any(r):
        continue
    no = str(r[1]).strip()
    if no:
        mid_src[no] = {k: (float(r[c]) if c is not None and isinstance(r[c], (int, float)) else None) for k, c in cols.items()}
        mid_src[no]["_name"] = str(r[6]).strip() if r[6] else ""

# 中考源
def s(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()

def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(s(v))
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
    ws = wb[sheetname] if sheetname in wb.sheetnames else wb.worksheets[0]
    rr = list(ws.iter_rows(values_only=True))
    wb.close()
    h = [s(x) for x in rr[0]]
    def idx(*c):
        for x in c:
            if x in h:
                return h.index(x)
        return None
    ci = {"name": idx("姓名"), "total": idx("总分", "中考总分"), "yw": idx("语文"), "sx": idx("数学"),
          "yy": idx("英语"), "wlhx": idx("物理与化学", "物化"), "ls": idx("历史"),
          "df": idx("道德与法治", "道法"), "ty": idx("体育"), "sd": idx("生地")}
    for r in rr[1:]:
        nm = s(r[ci["name"]])
        if nm:
            zk_src.setdefault(sh, {}).setdefault(nm, []).append(
                {k: num(r[v]) for k, v in ci.items() if k != "name"})

okall = True
for r in sample:
    sid, name, school = r[0], r[1], r[2]
    print("-" * 66)
    print("%s %s %s %s" % (school, r[3], name, sid))
    m = mid_src.get(sid)
    if not m:
        print("  !! 期中源表找不到学号", sid); okall = False; continue
    checks = [("期中-语文", m.get("语文"), r[i["期中-语文"]]), ("期中-数学", m.get("数学"), r[i["期中-数学"]]),
              ("期中-外语", m.get(r[i["外语语种"]]), r[i["期中-外语"]]),
              ("期中-物理", m.get("物理"), r[i["期中-物理"]]), ("期中-化学", m.get("化学"), r[i["期中-化学"]]),
              ("期中-生物", m.get("生物"), r[i["期中-生物"]]), ("期中-政治", m.get("政治"), r[i["期中-政治"]]),
              ("期中-历史", m.get("历史"), r[i["期中-历史"]]), ("期中-地理", m.get("地理"), r[i["期中-地理"]]),
              ("期中-总分", m.get("总分"), r[i["期中-总分"]])]
    zs = zk_src.get(school, {}).get(name, [])
    if len(zs) == 1:
        z = zs[0]
        checks += [("中考-语文", z["yw"], r[i["中考-语文"]]), ("中考-数学", z["sx"], r[i["中考-数学"]]),
                   ("中考-英语", z["yy"], r[i["中考-英语"]]), ("中考-物化", z["wlhx"], r[i["中考-物理与化学"]]),
                   ("中考-历史", z["ls"], r[i["中考-历史"]]), ("中考-道法", z["df"], r[i["中考-道德与法治"]]),
                   ("中考-体育", z["ty"], r[i["中考-体育"]]), ("中考-总分", z["total"], r[i["中考-总分"]])]
    else:
        print("  (中考同名 %d 条，跳过中考比对)" % len(zs))
    bad = [(lab, a, b) for lab, a, b in checks if a is None or b is None or abs(a - b) > 0.011]
    print("  比对项 %d，不一致 %d" % (len(checks), len(bad)))
    if bad:
        okall = False
        for x in bad:
            print("    ✗", x)
    else:
        print("   ✓ 全部逐位一致")

print()
print("抽样回查结论:", "全部一致" if okall else "存在不一致，需排查")
