#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2026级 高一期中 × 中考 增值评价 · 底表 v2（5 科口径）
  出口（评价）= 2026-2027学年第一学期期中考试（原始·英语150版）
  入口（基准）= 2026年中考成绩

口径（用户确认 1A/2A/3A）：
  参与科目 5 科：语文、数学、英语、历史、政治（中考侧=道德与法治）
  去掉：中考 物理与化学（合卷）、体育；期中 物理、化学、生物、地理
  中考总分 = 官方原总分（含物化/体育，不重算）
  期中合计 = 5 科之和（满分 650）
  语种：仅期中语种=英语者入算；日语/俄语整生剔除（E8）
  留档：不参与科目进 06-原始全科留档

输出 7 Sheet：
  00-说明 / 01-参与计算名单 / 02-异常学生 / 03-分校汇总 / 04-分布核对 / 05-增值中间量 / 06-原始全科留档
"""
from __future__ import annotations
import re, math, json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE = Path(r"E:\1-xiangmmu\43-shenwai\高中园2026级")
CONV = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\xlsx")
EXAM = BASE / "原始（英语150）-（高一）深外高中园2026-2027学年第一学期期中考试"
OUTDIR = Path(r"E:\1-xiangmmu\43-shenwai\_deliverables\20261118-2026级高一期中")
OUTFILE = OUTDIR / "01-底表-参与计算学生与成绩-v2.xlsx"
OUTFILE_CANON = OUTDIR / "01-底表-参与计算学生与成绩.xlsx"

SCHOOLS = [("S01", "博雅高中", "深圳外国语学校博雅高中"),
           ("S02", "弘知高中", "深圳外国语学校弘知高中"),
           ("S03", "理工高中", "深圳外国语学校理工高中"),
           ("S04", "致远高中", "深圳外国语学校致远高中")]
FULL2SID = {full: sid for sid, _s, full in SCHOOLS}
SID2SHORT = {sid: s for sid, s, _f in SCHOOLS}
SHORT2SID = {s: sid for sid, s, _f in SCHOOLS}
SID_ORDER = {sid: i for i, (sid, *_r) in enumerate(SCHOOLS)}

LANGS = ["英语", "日语", "俄语"]
MID_ALL9 = ["语文", "数学", "物理", "化学", "生物", "政治", "历史", "地理"]  # 另加外语
MID_CALC = ["语文", "数学", "英语", "历史", "政治"]                          # 参与计算的期中 5 科
ZK_CALC = [("语文", "yw"), ("数学", "sx"), ("英语", "yy"), ("历史", "ls"), ("道德与法治", "df")]

ZK_SPEC = {
    "S01": (BASE / "中考成绩" / "2026年博雅高中录取名单在读（有中考分数）名单-20261118.xlsx", "考生录取结果--院校"),
    "S02": (BASE / "中考成绩" / "2026级弘知高一在校学生(1).xlsx", "Sheet"),
    "S03": (CONV / "2026届录取-在理工读的 - 副本.xlsx", "Sheet1"),
    "S04": (BASE / "中考成绩" / "增值性评价基础数据2026级（致远）(1).xlsx", "Sheet1"),
}


def s(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    t = s(v)
    if t in ("", "-", "—", "缺", "缺考", "无"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def class_no(raw):
    t = s(raw)
    if not t:
        return None
    m = re.search(r"(\d+)\s*班", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)", t)
    return int(m.group(1)) if m else None


def r2(v):
    return None if v is None else round(v, 2)


def parse_midterm():
    p = EXAM / "整体成绩分析" / "总分" / "联考整体-考生成绩-总分.xlsx"
    wb = openpyxl.load_workbook(str(p), data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    top, sub = rows[0], rows[1]
    groups, cur = [], None
    for i in range(len(top)):
        if top[i]:
            cur = {"subject": s(top[i]), "cols": {}}
            groups.append(cur)
        if cur is not None:
            key = s(sub[i]) if i < len(sub) and sub[i] else "c%d" % i
            cur["cols"].setdefault(key, []).append(i)
    keep = ("总分",) + tuple(MID_ALL9) + tuple(LANGS)
    cols = {g["subject"]: g["cols"].get("得分", [None])[0] for g in groups}
    cols = {k: v for k, v in cols.items() if v is not None and k in keep}
    out = []
    for r in rows[2:]:
        if not any(r):
            continue
        name = s(r[6])
        if not name:
            continue
        sc = {k: num(r[c]) for k, c in cols.items()}
        lang = s(r[8]) if s(r[8]) in LANGS else None
        if lang is None:
            for l in LANGS:
                if sc.get(l) is not None:
                    lang = l
                    break
        missing9 = [x for x in MID_ALL9 if sc.get(x) is None]
        if lang is None or sc.get(lang) is None:
            missing9.append("外语")
        calc5 = {"语文": sc.get("语文"), "数学": sc.get("数学"), "英语": sc.get("英语"),
                 "历史": sc.get("历史"), "政治": sc.get("政治")}
        ok5 = (lang == "英语" and all(v is not None for v in calc5.values())
               and (sc.get("总分") or 0) > 0)
        out.append({
            "sid": FULL2SID.get(s(r[0])), "studentNo": s(r[1]), "name": name,
            "clsRaw": s(r[5]), "cls": class_no(r[5]), "lang": lang,
            "score": sc, "complete9": not missing9, "missing9": missing9,
            "calc5": calc5,
            "total5": (sum(calc5.values()) if all(v is not None for v in calc5.values()) else None),
            "ok5": ok5,
        })
    return out


def parse_zk_file(path, sheetname):
    wb = openpyxl.load_workbook(str(path), data_only=True)
    ws = wb[sheetname] if sheetname in wb.sheetnames else wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    hdr = [s(x) for x in rows[0]]

    def idx(*cands):
        for c in cands:
            if c in hdr:
                return hdr.index(c)
        return None

    ci = {"name": idx("姓名"), "cls": idx("班级1", "班级"), "total": idx("总分", "中考总分"),
          "yw": idx("语文"), "sx": idx("数学"), "yy": idx("英语"), "wlhx": idx("物理与化学", "物化"),
          "ls": idx("历史"), "df": idx("道德与法治", "道法"), "ty": idx("体育"), "sd": idx("生地"),
          "kh": idx("考生号"), "lang": idx("外语语种")}
    recs = []
    for r in rows[1:]:
        if not any(r):
            continue
        name = s(r[ci["name"]]) if ci["name"] is not None else ""
        if not name:
            continue
        rec = {"name": name,
               "cls": class_no(r[ci["cls"]]) if ci["cls"] is not None else None,
               "kh": s(r[ci["kh"]]) if ci["kh"] is not None else "",
               "lang": s(r[ci["lang"]]) if ci["lang"] is not None else ""}
        for k in ("total", "yw", "sx", "yy", "wlhx", "ls", "df", "ty", "sd"):
            rec[k] = num(r[ci[k]]) if ci[k] is not None else None
        recs.append(rec)
    return recs


Z_BANDS = [1.75, 1.25, 0.75, 0.25, -0.25, -0.75, -1.25, -1.75]
KEEP_T, STEP = 0.25, 0.5


def grade_for_z(z):
    for i, b in enumerate(Z_BANDS):
        if z > b:
            return i + 1
    return 9


def mean_std(vals):
    n = len(vals)
    if n == 0:
        return None, None
    m = sum(vals) / n
    if n < 2:
        return m, 0.0
    return m, math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1))


def apply_z(recs, key, prefix):
    vals = [r[key] for r in recs]
    m, sd = mean_std(vals)
    mx = max(vals)
    ordered = sorted(recs, key=lambda r: -r[key])
    rank, prev = 1, None
    for i, r in enumerate(ordered):
        if prev is None or r[key] != prev:
            rank = i + 1
        prev = r[key]
        r[prefix + "rank"] = rank
    for r in recs:
        z = 3.1 if r[key] == mx else ((r[key] - m) / sd if sd else 0.0)
        r[prefix + "z"] = max(-3.1, min(3.1, z))
        r[prefix + "grade"] = grade_for_z(r[prefix + "z"])
    return {"n": len(recs), "mean": m, "sd": sd, "min": min(vals), "max": mx}


def judge(dz):
    if abs(dz) <= KEEP_T:
        return "保持", 0
    if dz > KEEP_T:
        return "进步", 1 + int(math.floor((dz - KEEP_T) / STEP))
    return "退步", -(1 + int(math.floor((abs(dz) - KEEP_T) / STEP)))


def main():
    mids = parse_midterm()
    zks = {sid: parse_zk_file(p, sh) for sid, (p, sh) in ZK_SPEC.items()}

    matched = {}
    anom_mid = {}
    used_zk = set()
    e6_flags = []

    for sid, _short, _full in SCHOOLS:
        mlist = [m for m in mids if m["sid"] == sid]
        zmap = defaultdict(list)
        for z in zks[sid]:
            zmap[z["name"]].append(z)

        for m in mlist:
            key = m["name"]
            if key not in zmap:
                base = re.sub(r"\d+$", "", key)
                if base != key and base in zmap:
                    key = base
            cand = zmap.get(key, [])
            if len(cand) == 1:
                m["_zk"], m["_amb"] = cand[0], 0
                used_zk.add(id(cand[0]))
            else:
                m["_zk"], m["_amb"] = None, len(cand)

        for m in mlist:
            z = m.get("_zk")
            amb = m.get("_amb") or 0
            # 1) 语种
            if m["lang"] in ("日语", "俄语"):
                anom_mid[m["studentNo"]] = ("E8", "期中外语语种为%s，中考无对应语种成绩，整生不纳入" % m["lang"])
                continue
            if m["lang"] is None:
                anom_mid[m["studentNo"]] = ("E4", "期中缺科：外语全缺（九科不齐）")
                continue
            # 2) 5 科齐备
            if not m["ok5"]:
                miss = [k for k, v in m["calc5"].items() if v is None]
                notes = []
                if z and z["lang"] and z["lang"] != m["lang"]:
                    notes.append("外语语种 中考%s→期中%s" % (z["lang"], m["lang"]))
                if amb > 1:
                    notes.append("中考表同名 %d 条" % amb)
                elif not z:
                    notes.append("中考无同名记录")
                anom_mid[m["studentNo"]] = (
                    "E4", "期中5科不全，缺：%s%s" % ("、".join(miss) or "总分",
                                                  "；另：" + "；".join(notes) if notes else ""))
                continue
            # 3) 匹配
            if amb > 1:
                anom_mid[m["studentNo"]] = ("E3", "中考表同名 %d 条，无法唯一匹配" % amb)
                continue
            if not z:
                anom_mid[m["studentNo"]] = ("E1", "中考表无同名记录（仅期中）")
                continue
            # 4) 中考分齐备
            if z["total"] is None or any(z[k] is None for _n, k in ZK_CALC):
                anom_mid[m["studentNo"]] = ("E7", "中考总分或参与科目分为空")
                continue
            matched[m["studentNo"]] = (m, z)
            if z["lang"] and z["lang"] != m["lang"]:
                e6_flags.append({"studentNo": m["studentNo"], "name": m["name"], "sid": sid,
                                 "cls": m["cls"], "zk_lang": z["lang"], "mid_lang": m["lang"],
                                 "total_zk": z["total"], "total_mid": m["score"].get("总分")})

    anom_zk = []
    for sid, _short, _full in SCHOOLS:
        zlist = zks[sid]
        names = Counter(z["name"] for z in zlist)
        for z in zlist:
            if id(z) in used_zk:
                continue
            if names[z["name"]] > 1:
                anom_zk.append((sid, z, "E3", "中考表同名 %d 条，无法唯一匹配" % names[z["name"]]))
            else:
                anom_zk.append((sid, z, "E2", "期中表无同名记录（仅中考）"))

    per_school = {sid: [] for sid, *_r in SCHOOLS}
    for no, (m, z) in matched.items():
        m["zk"] = z
        per_school[m["sid"]].append(m)
    for sid in per_school:
        per_school[sid].sort(key=lambda x: (x["cls"] or 99, x["studentNo"]))

    # ---------------- 增值中间量
    items = ["总分", "语文", "数学", "英语", "历史", "政治"]
    ITEM_NOTE = {
        "总分": "入口=官方中考总分；出口=期中语文+数学+英语+历史+政治",
        "语文": "中考语文 → 期中语文",
        "数学": "中考数学 → 期中数学",
        "英语": "中考英语 → 期中英语（仅英语语种入算）",
        "历史": "中考历史 → 期中历史",
        "政治": "中考道德与法治 → 期中政治（两试命题差异大，结论需谨慎）",
    }

    def build_item(item):
        out = []
        for sid in per_school:
            for m in per_school[sid]:
                z = m["zk"]
                if item == "总分":
                    e, x = z["total"], m["total5"]
                elif item == "政治":
                    e, x = z["df"], m["score"].get("政治")
                else:
                    k = {"语文": "yw", "数学": "sx", "英语": "yy", "历史": "ls"}[item]
                    e, x = z[k], m["score"].get(item)
                if e is not None and x is not None:
                    out.append({"m": m, "entry": e, "exit": x})
        st_e = apply_z(out, "entry", "e_")
        st_x = apply_z(out, "exit", "x_")
        for r in out:
            r["dz_raw"] = r["x_z"] - r["e_z"]
            r["status"], r["level"] = judge(r["dz_raw"])
        return out, st_e, st_x

    item_data = {}
    stats_rows = []
    for it in items:
        recs, st_e, st_x = build_item(it)
        item_data[it] = recs
        stats_rows.append({"item": it, "st_e": st_e, "st_x": st_x, "n": len(recs)})

    # 判定不可复算（4 位小数边界）
    bad_boundary = 0
    for it in items:
        for r in item_data[it]:
            d = round(r["dz_raw"], 4)
            if abs(d) <= KEEP_T:
                exp = ("保持", 0)
            elif d > KEEP_T:
                exp = ("进步", 1 + int(math.floor((d - KEEP_T) / STEP)))
            else:
                exp = ("退步", -(1 + int(math.floor((abs(d) - KEEP_T) / STEP))))
            if (r["status"], r["level"]) != exp:
                bad_boundary += 1

    total_mid = len(mids)
    total_zk = sum(len(v) for v in zks.values())
    zk_none_total = sum(1 for v in zks.values() for z in v if z["total"] is None)
    total_in = len(matched)
    e_counts = Counter(v[0] for v in anom_mid.values())
    e_counts_zk = Counter(a[2] for a in anom_zk)

    # ---------------- Excel
    OUTDIR.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    H_FILL = PatternFill("solid", fgColor="FF1F3864")
    H_FONT = Font(bold=True, color="FFFFFFFF", size=10, name="微软雅黑")
    G_FILL = PatternFill("solid", fgColor="FFD9E2F3")
    G_FONT = Font(bold=True, color="FF1F3864", size=10, name="微软雅黑")
    BODY = Font(size=10, name="微软雅黑")
    TITLE = Font(bold=True, size=14, name="微软雅黑", color="FF1F3864")
    THIN = Side(style="thin", color="BFBFBF")
    BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
    CENTER = Alignment(horizontal="center", vertical="center")
    LEFT = Alignment(horizontal="left", vertical="center")

    def style_header(ws, row=1, ncol=None, wrap=False, height=None):
        ncol = ncol or ws.max_column
        for c in range(1, ncol + 1):
            cell = ws.cell(row=row, column=c)
            cell.fill = H_FILL
            cell.font = H_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=wrap)
            cell.border = BORDER
        if height:
            ws.row_dimensions[row].height = height

    def body_style(ws, r0=2):
        for row in ws.iter_rows(min_row=r0, max_row=ws.max_row, max_col=ws.max_column):
            for cell in row:
                if cell.font is None or not cell.font.bold:
                    cell.font = BODY
                cell.border = BORDER

    # ---------- 00-说明
    ws = wb.active
    ws.title = "00-说明"
    ws["A1"] = "2026级高一增值评价 · 底表说明（5 科口径）"
    ws["A1"].font = TITLE
    lines = [
        ("", ""),
        ("一、评价设计", ""),
        ("入口（基准）考试", "2026年中考（深圳）"),
        ("出口（评价）考试", "2026-2027学年第一学期期中考试（原始·英语150版）"),
        ("参评学校", "博雅高中、弘知高中、理工高中、致远高中（深外高中园四校）"),
        ("参与计算科目（5 科）", "语文、数学、英语、历史、政治（中考侧为“道德与法治”）"),
        ("期中合计", "语文+数学+英语+历史+政治 = 650 分（本表 01/05 用此合计，不用源表原始总分）"),
        ("中考总分", "沿用官方原总分（含物理与化学合卷、体育；不含生地），不重算"),
        ("标准化总体", "四校全体入算学生（高一未选科，无物理类/历史类分组）；单科=四校全体同科目"),
        ("算法", "标准分法：Z 限幅[-3.1,3.1]、第一名固定 3.1；G1–G9 按 Z 区间；保持阈值 0.25、每级步长 0.5；小样本 n<8 不排名"),
        ("", ""),
        ("二、科目取舍", ""),
        ("纳入", "语文、数学、英语、历史、道德与法治↔政治 —— 两试均有对应单科分"),
        ("剔除：物理与化学", "中考为合卷（物理+化学一张卷），无法拆分对应期中物理、化学两科，故整组不参与，期中物理、化学也不入算"),
        ("剔除：体育", "中考体育无期中对应（且近乎全员满分 50，无区分度）"),
        ("剔除：生物、地理", "期中无中考入口分（中考“生地”不计入中考总分）"),
        ("结论边界", "本次报告不含物理、化学、生物、地理的任何增值结论，只评价语数英历政 + 总分"),
        ("", ""),
        ("三、入算条件（同时满足）", ""),
        ("1", "期中外语语种为英语（日语/俄语考生中考只有英语分，整生剔除，见 E8）"),
        ("2", "期中 5 科齐全（语文、数学、英语、历史、政治），且期中原始总分>0"),
        ("3", "中考 5 科齐全（语文、数学、英语、历史、道德与法治）并有官方总分"),
        ("4", "期中 ↔ 中考 按“同校+姓名”唯一匹配（同名多条则整组剔除）"),
        ("", ""),
        ("四、异常分类代码", ""),
        ("E1", "仅期中：中考表无同名记录 —— 不入算"),
        ("E2", "仅中考：期中表无同名记录 —— 不入算"),
        ("E3", "重名无法唯一匹配（中考表同校同名≥2 条）—— 不入算，待学校核对"),
        ("E4", "期中 5 科不全（含外语全缺、原始总分 0）—— 不入算"),
        ("E6", "语种标注：中考表外语语种与期中不一致但期中为英语 —— 已入算，仅标注"),
        ("E7", "中考总分或参与科目分为空 —— 不入算"),
        ("E8", "期中外语语种为日语/俄语，无中考对应语种成绩 —— 整生不纳入"),
        ("", ""),
        ("五、人数勾稽", ""),
        ("期中名册", str(total_mid)),
        ("中考名册", "%d（其中 %d 人有中考总分，%d 人无）" % (total_zk, total_zk - zk_none_total, zk_none_total)),
        ("入算（参与计算）", str(total_in)),
        ("期中侧剔除", "%d = E8语种 %d + E4缺科 %d + E3重名 %d + E1仅期中 %d + E7中考缺分 %d" % (
            total_mid - total_in, e_counts.get("E8", 0), e_counts.get("E4", 0), e_counts.get("E3", 0),
            e_counts.get("E1", 0), e_counts.get("E7", 0))),
        ("中考侧未用", "%d（E2 仅中考 %d + E3 重名 %d）" % (len(anom_zk), e_counts_zk.get("E2", 0), e_counts_zk.get("E3", 0))),
        ("", ""),
        ("六、口径提示（重要）", ""),
        ("两试总分构成不同", "入口为官方中考总分（含物化合卷+体育、不含生地），出口为 5 科合计（650）。两者不是同一组科目相加。经实测：中考“5 科之和”与官方总分 r=0.9264，换用 5 科之和会使约 7% 学生位次变化；本次按要求沿用官方总分，总分增值应读作“官方入口实力 → 本期 5 科表现”。"),
        ("道法↔政治可比性", "两试对应科目相关 r=0.347，为五科中最低（英语 0.756、数学 0.568、历史 0.389、语文 0.383）。政治单科增值结论须谨慎，不宜单独下判断。"),
        ("语种处理", "期中语种为日语/俄语的考生整生不纳入（无中考对应语种成绩），其外语单科与总分均无入口。"),
        ("取整说明", "05 表 Z 与 ΔZ 保留 4 位小数；判定与级数按未取整的 ΔZ 计算（与系统一致）。本次有 %d 例 ΔZ 恰落在阈值边上，四舍五入后显示值与判定会有观感差异，属阈值边界，非计算错误。" % bad_boundary),
        ("艺体生", "源数据无艺体生标记（致远仅有“普高/走读”），未作剔除。"),
        ("留档", "物理、化学、生物、地理、体育、生地及九科原始总分等未参与科目，完整保留在 06-原始全科留档，供学校回查。"),
        ("", ""),
        ("七、数据源文件", ""),
        ("期中", "高中园2026级\\原始（英语150）-（高一）深外高中园2026-2027学年第一学期期中考试\\整体成绩分析\\总分\\联考整体-考生成绩-总分.xlsx"),
        ("中考-博雅", "高中园2026级\\中考成绩\\2026年博雅高中录取名单在读（有中考分数）名单-20261118.xlsx"),
        ("中考-弘知", "高中园2026级\\中考成绩\\2026级弘知高一在校学生(1).xlsx"),
        ("中考-理工", "高中园2026级\\中考成绩\\2026届录取-在理工读的 - 副本.xls（转 xlsx 读取）"),
        ("中考-致远", "高中园2026级\\中考成绩\\增值性评价基础数据2026级（致远）(1).xlsx"),
    ]
    for i, (k, v) in enumerate(lines, start=2):
        ws.cell(row=i, column=1, value=k).font = Font(
            bold=bool(k and not k[0].isdigit() and v == ""), size=10, name="微软雅黑", color="FF1F3864")
        ws.cell(row=i, column=2, value=v).font = BODY
        ws.cell(row=i, column=2).alignment = Alignment(wrap_text=True, vertical="top")
        if v:
            w = sum(2 if ord(ch) > 127 else 1 for ch in str(v))
            ws.row_dimensions[i].height = max(15, math.ceil(w / 116) * 14.5)
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 120
    last = ws.max_row + 2
    ws.merge_cells(start_row=last, start_column=1, end_row=last, end_column=2)
    c = ws.cell(row=last, column=1,
                value="内部资料 · 含真实姓名/学号 · 请勿公开传播　|　生成时间 %s　|　数据源文件见上"
                      % datetime.now().strftime("%Y-%m-%d %H:%M"))
    c.font = Font(bold=True, size=10, name="微软雅黑", color="FFC00000")

    # ---------- 01-参与计算名单
    ws = wb.create_sheet("01-参与计算名单")
    hdr = ["学号", "姓名", "学校", "班级", "外语语种", "中考考生号",
           "中考\n语文", "中考\n数学", "中考\n英语", "中考\n历史", "中考\n道德与法治", "中考\n总分",
           "期中\n语文", "期中\n数学", "期中\n英语", "期中\n历史", "期中\n政治", "期中\n五科合计"]
    ws.append(hdr)
    for sid, _short, _full in SCHOOLS:
        for m in per_school[sid]:
            z = m["zk"]
            sc = m["score"]
            ws.append([m["studentNo"], m["name"], SID2SHORT[sid],
                       ("高一%d班" % m["cls"]) if m["cls"] else m["clsRaw"], m["lang"], z["kh"],
                       r2(z["yw"]), r2(z["sx"]), r2(z["yy"]), r2(z["ls"]), r2(z["df"]), r2(z["total"]),
                       r2(sc.get("语文")), r2(sc.get("数学")), r2(sc.get("英语")),
                       r2(sc.get("历史")), r2(sc.get("政治")), r2(m["total5"])])
    style_header(ws, wrap=True, height=32)
    body_style(ws)
    for c in range(7, 19):
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=c).number_format = "0.00"
            ws.cell(row=row, column=c).alignment = CENTER
    for c in (1, 2, 3, 4, 5, 6):
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=c).alignment = LEFT
    for i, w in enumerate([13, 10, 9, 10, 9, 16, 9, 9, 9, 9, 11.5, 9, 9, 9, 9, 9, 9, 11], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = "A1:R%d" % ws.max_row

    # ---------- 02-异常学生
    ws = wb.create_sheet("02-异常学生")
    hdr = ["序号", "是否入算", "类别", "来源", "学校", "班级", "学号", "姓名",
           "中考考生号", "中考总分", "期中合计", "具体原因", "建议处置"]
    ws.append(hdr)
    SUGGEST = {
        "E1": "核对是否插班/转入，或中考名单遗漏",
        "E2": "核对是否转出/退学，或期中名单遗漏",
        "E3": "待学校确认同名学生的姓名-班级-中考分对应关系后回填",
        "E4": "缺考科目由学校核实；本次整生不参与计算",
        "E7": "核实中考总分/科目分缺失原因",
        "E8": "日语/俄语考生无中考对应语种成绩；如需纳入须另定口径",
    }
    rows = []
    for no, (code, reason) in anom_mid.items():
        m = next(x for x in mids if x["studentNo"] == no)
        z = m.get("_zk")
        rows.append(["否", code, "期中", SID2SHORT[m["sid"]],
                     ("高一%d班" % m["cls"]) if m["cls"] else m["clsRaw"],
                     m["studentNo"], m["name"], z["kh"] if z else "",
                     r2(z["total"]) if z else "", r2(m["total5"]), reason, SUGGEST.get(code, "")])
    for sid, z, code, reason in anom_zk:
        rows.append(["否", code, "中考", SID2SHORT[sid],
                     ("高一%d班" % z["cls"]) if z["cls"] else "",
                     "", z["name"], z["kh"], r2(z["total"]), "", reason, SUGGEST.get(code, "")])
    for f in e6_flags:
        rows.append(["是", "E6", "两者", SID2SHORT[f["sid"]],
                     ("高一%d班" % f["cls"]) if f["cls"] else "",
                     f["studentNo"], f["name"], "", r2(f["total_zk"]), "",
                     "语种标注：中考表外语语种=%s，期中语种=英语" % f["zk_lang"],
                     "已入算；中考英语分有效，外语单科照常参与"])
    rows.sort(key=lambda x: (x[1], SID_ORDER.get(SHORT2SID.get(x[3]), 9), x[6]))
    for i, row in enumerate(rows, start=1):
        ws.append([i] + row)
    style_header(ws, wrap=True, height=30)
    body_style(ws)
    for c in range(1, len(hdr) + 1):
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=c).alignment = LEFT if c in (8, 12, 13) else CENTER
    for c in (10, 11):
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=c).number_format = "0.00"
    for i, w in enumerate([6, 8, 7, 7, 10, 10, 13, 10, 16, 11, 11, 40, 36], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:M%d" % ws.max_row

    # ---------- 03-分校汇总
    ws = wb.create_sheet("03-分校汇总")
    ws.append(["学校", "班级", "名册数", "入算数", "剔除数", "剔除率", "其中语种剔除(E8)"])
    for sid, _short, _full in SCHOOLS:
        mlist = [m for m in mids if m["sid"] == sid]
        byc = defaultdict(lambda: [0, 0, 0])
        for m in mlist:
            k = m["cls"] or 0
            byc[k][0] += 1
            if m["studentNo"] in matched:
                byc[k][1] += 1
            if anom_mid.get(m["studentNo"], ("",))[0] == "E8":
                byc[k][2] += 1
        for k in sorted(byc):
            tot, inn, e8 = byc[k]
            ws.append([SID2SHORT[sid], "高一%d班" % k, tot, inn, tot - inn,
                       (tot - inn) / tot if tot else 0, e8])
        tot = len(mlist)
        inn = sum(1 for m in mlist if m["studentNo"] in matched)
        ws.append([SID2SHORT[sid] + " 小计", "", tot, inn, tot - inn, (tot - inn) / tot if tot else 0,
                   sum(1 for m in mlist if anom_mid.get(m["studentNo"], ("",))[0] == "E8")])
    gtot, ginn = len(mids), len(matched)
    ws.append(["四校合计", "", gtot, ginn, gtot - ginn, (gtot - ginn) / gtot, e_counts.get("E8", 0)])
    style_header(ws, wrap=True, height=30)
    body_style(ws)
    for row in range(2, ws.max_row + 1):
        for c in range(1, 8):
            ws.cell(row=row, column=c).alignment = CENTER if c != 2 else LEFT
        ws.cell(row=row, column=6).number_format = "0.0%"
        if s(ws.cell(row=row, column=1).value).endswith("小计") or ws.cell(row=row, column=1).value == "四校合计":
            for c in range(1, 8):
                ws.cell(row=row, column=c).fill = G_FILL
                ws.cell(row=row, column=c).font = G_FONT
    for i, w in enumerate([16, 10, 9, 9, 9, 9, 15], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    # ---------- 04-分布核对
    ws = wb.create_sheet("04-分布核对")
    ws.append(["项目", "数据源", "n", "均值", "标准差(n-1)", "最小", "最大",
               "标准差>0", "Z极值下限", "Z极值上限", "说明"])

    def dist_row(label, source, vals, note=""):
        m, sd = mean_std(vals)
        zl = max(-3.1, min(3.1, (min(vals) - m) / sd)) if sd else 0
        return [label, source, len(vals), round(m, 2), round(sd, 3), round(min(vals), 2),
                round(max(vals), 2), "是" if sd and sd > 0 else "否", round(zl, 2), 3.1, note]

    zk_all = [m["zk"] for sid in per_school for m in per_school[sid]]
    mid_all = [m for sid in per_school for m in per_school[sid]]
    ws.append(dist_row("中考总分(官方)", "中考", [z["total"] for z in zk_all],
                       "含物化合卷+体育，不含生地；入口实际使用值"))
    ws.append(dist_row("期中五科合计", "期中", [m["total5"] for m in mid_all], "语文+数学+英语+历史+政治，满分650；出口实际使用值"))
    for lab, k in (("中考-语文", "yw"), ("中考-数学", "sx"), ("中考-英语", "yy"),
                   ("中考-历史", "ls"), ("中考-道德与法治", "df")):
        ws.append(dist_row(lab, "中考", [z[k] for z in zk_all if z[k] is not None]))
    for sub in MID_CALC:
        ws.append(dist_row("期中-" + sub, "期中", [m["score"][sub] for m in mid_all if m["score"].get(sub) is not None]))
    score_last = ws.max_row
    style_header(ws, row=1, ncol=11, wrap=True, height=30)
    for rr in range(2, score_last + 1):
        for c in range(1, 12):
            cell = ws.cell(row=rr, column=c)
            cell.font = BODY
            cell.border = BORDER
            cell.alignment = LEFT if c in (1, 2, 11) else CENTER
        for c in (4, 5):
            ws.cell(row=rr, column=c).number_format = "0.00"

    ws.cell(row=score_last + 2, column=1,
            value="判定分布（保持阈值 0.25 / 每级步长 0.5 / Z 限幅 ±3.1）").font = TITLE
    hdr_row = score_last + 3
    hdr2 = ["项目", "n", "保持人数", "保持率", "进步人数", "进步率", "退步人数", "退步率",
            "平均ΔZ", "ΔZ标准差", "说明"]
    for k, h in enumerate(hdr2, start=1):
        ws.cell(row=hdr_row, column=k, value=h)
    style_header(ws, row=hdr_row, ncol=len(hdr2), wrap=True, height=30)
    rr = hdr_row
    for it in items:
        recs = item_data[it]
        n = len(recs)
        cnt = Counter(r["status"] for r in recs)
        dzs = [r["dz_raw"] for r in recs]
        mz, sdz = mean_std(dzs)
        rr += 1
        vals = [it, n, cnt["保持"], cnt["保持"] / n, cnt["进步"], cnt["进步"] / n,
                cnt["退步"], cnt["退步"] / n, round(mz, 3), round(sdz, 3),
                "级数合计 %+d；%s" % (sum(r["level"] for r in recs), ITEM_NOTE.get(it, ""))]
        for k, v in enumerate(vals, start=1):
            cell = ws.cell(row=rr, column=k, value=v)
            cell.font = BODY
            cell.border = BORDER
            cell.alignment = LEFT if k in (1, 11) else CENTER
        for k in (4, 6, 8):
            ws.cell(row=rr, column=k).number_format = "0.0%"
        for k in (9, 10):
            ws.cell(row=rr, column=k).number_format = "0.000"
    ws.auto_filter.ref = "A1:K%d" % score_last
    for i, w in enumerate([18, 10, 9, 9, 13, 9, 9, 11, 12, 12, 44], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    # ---------- 05-增值中间量
    ws = wb.create_sheet("05-增值中间量")
    fields = ["入口分", "入口Z", "入口等级", "出口分", "出口Z", "出口等级", "ΔZ", "判定", "级数"]
    for c, t in ((1, "学号"), (2, "姓名"), (3, "学校"), (4, "班级")):
        ws.cell(row=1, column=c, value=t)
        ws.merge_cells(start_row=1, start_column=c, end_row=2, end_column=c)
    for j, it in enumerate(items):
        c0 = 5 + j * len(fields)
        ws.merge_cells(start_row=1, start_column=c0, end_row=1, end_column=c0 + len(fields) - 1)
        ws.cell(row=1, column=c0, value=it).alignment = CENTER
        for k, f in enumerate(fields):
            ws.cell(row=2, column=c0 + k, value=f).alignment = CENTER
    ncol = 4 + len(items) * len(fields)
    style_header(ws, row=1, ncol=ncol, height=22)
    style_header(ws, row=2, ncol=ncol, height=22)

    idx_by_item = {it: {r["m"]["studentNo"]: r for r in item_data[it]} for it in items}
    row = 3
    for sid, _short, _full in SCHOOLS:
        for m in per_school[sid]:
            ws.cell(row=row, column=1, value=m["studentNo"])
            ws.cell(row=row, column=2, value=m["name"])
            ws.cell(row=row, column=3, value=SID2SHORT[sid])
            ws.cell(row=row, column=4, value=("高一%d班" % m["cls"]) if m["cls"] else m["clsRaw"])
            for j, it in enumerate(items):
                r = idx_by_item[it].get(m["studentNo"])
                c0 = 5 + j * len(fields)
                ws.cell(row=row, column=c0 + 0, value=r2(r["entry"]))
                ws.cell(row=row, column=c0 + 1, value=round(r["e_z"], 4))
                ws.cell(row=row, column=c0 + 2, value="G%d" % r["e_grade"])
                ws.cell(row=row, column=c0 + 3, value=r2(r["exit"]))
                ws.cell(row=row, column=c0 + 4, value=round(r["x_z"], 4))
                ws.cell(row=row, column=c0 + 5, value="G%d" % r["x_grade"])
                ws.cell(row=row, column=c0 + 6, value=round(r["dz_raw"], 4))
                ws.cell(row=row, column=c0 + 7, value=r["status"])
                ws.cell(row=row, column=c0 + 8, value=r["level"])
            row += 1
    body_style(ws, r0=3)
    for rr in range(3, ws.max_row + 1):
        for c in range(5, ncol + 1):
            ws.cell(row=rr, column=c).alignment = CENTER
            if (c - 5) % len(fields) in (0, 3):
                ws.cell(row=rr, column=c).number_format = "0.00"
            elif (c - 5) % len(fields) in (1, 4, 6):
                ws.cell(row=rr, column=c).number_format = "0.0000"
    for i, w in enumerate([13, 9, 9, 9] + [8.6] * (len(items) * len(fields)), start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "E3"

    # ---------- 06-原始全科留档
    ws = wb.create_sheet("06-原始全科留档")
    hdr = ["学号", "姓名", "学校", "班级", "来源", "外语语种", "中考考生号",
           "中考\n语文", "中考\n数学", "中考\n英语", "中考\n物理与化学", "中考\n历史",
           "中考\n道德与法治", "中考\n体育", "中考\n生地", "中考\n总分",
           "期中\n语文", "期中\n数学", "期中\n英语", "期中\n日语", "期中\n俄语",
           "期中\n物理", "期中\n化学", "期中\n生物", "期中\n政治", "期中\n历史", "期中\n地理", "期中\n总分"]
    ws.append(hdr)
    zk_used_ids = {id(m["zk"]) for sid in per_school for m in per_school[sid]}
    order = []
    for sid, _short, _full in SCHOOLS:
        for m in mids:
            if m["sid"] == sid:
                order.append(("期中", sid, m))
    for sid, z, code, reason in anom_zk:
        order.append(("中考", sid, z))
    for src, sid_, obj in order:
        if src == "期中":
            m = obj
            z = m.get("_zk")
            ws.append([m["studentNo"], m["name"], SID2SHORT[m["sid"]],
                       ("高一%d班" % m["cls"]) if m["cls"] else m["clsRaw"], "期中", m["lang"],
                       z["kh"] if z else "",
                       r2(z["yw"]) if z else "", r2(z["sx"]) if z else "", r2(z["yy"]) if z else "",
                       r2(z["wlhx"]) if z else "", r2(z["ls"]) if z else "", r2(z["df"]) if z else "",
                       r2(z["ty"]) if z else "", r2(z["sd"]) if z else "", r2(z["total"]) if z else "",
                       r2(m["score"].get("语文")), r2(m["score"].get("数学")), r2(m["score"].get("英语")),
                       r2(m["score"].get("日语")), r2(m["score"].get("俄语")),
                       r2(m["score"].get("物理")), r2(m["score"].get("化学")), r2(m["score"].get("生物")),
                       r2(m["score"].get("政治")), r2(m["score"].get("历史")), r2(m["score"].get("地理")),
                       r2(m["score"].get("总分"))])
        else:
            z = obj
            ws.append(["", z["name"], SID2SHORT[sid_], "", "中考", "",
                       z["kh"], r2(z["yw"]), r2(z["sx"]), r2(z["yy"]), r2(z["wlhx"]), r2(z["ls"]),
                       r2(z["df"]), r2(z["ty"]), r2(z["sd"]), r2(z["total"]),
                       "", "", "", "", "", "", "", "", "", "", "", ""])
    style_header(ws, wrap=True, height=32)
    body_style(ws)
    for c in range(8, 29):
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=c).number_format = "0.00"
            ws.cell(row=row, column=c).alignment = CENTER
    for c in (1, 2, 3, 4, 5, 6, 7):
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=c).alignment = LEFT
    for i, w in enumerate([13, 10, 9, 10, 7, 9, 16] + [9] * 21, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = "A1:AB%d" % ws.max_row

    wb.save(str(OUTFILE))

    # 尝试同步到正式文件名（若被 Excel 占用则跳过）
    canon_msg = ""
    try:
        import shutil
        shutil.copy2(str(OUTFILE), str(OUTFILE_CANON))
        canon_msg = "已同步覆盖 %s" % OUTFILE_CANON.name
    except Exception as ex:
        canon_msg = "正式文件名被占用（Excel 打开中），未覆盖：%s" % type(ex).__name__

    # ---------------- 摘要
    out = []
    out.append("输出: %s (%.1f MB)" % (OUTFILE, OUTFILE.stat().st_size / 1024 / 1024))
    out.append(canon_msg)
    out.append("口径: 5科(语文/数学/英语/历史/政治) | 期中合计650 | 中考用官方总分")
    out.append("期中名册=%d  中考名册=%d  入算=%d" % (total_mid, total_zk, total_in))
    out.append("期中侧剔除=%d  分类=%s" % (total_mid - total_in, dict(e_counts)))
    out.append("中考侧未用=%d  分类=%s" % (len(anom_zk), dict(e_counts_zk)))
    out.append("语种标注(E6)=%d" % len(e6_flags))
    out.append("分校入算: " + json.dumps({SID2SHORT[sid]: len(per_school[sid]) for sid in per_school}, ensure_ascii=False))
    out.append("")
    out.append("增值中间量 n / 入口均值·sd / 出口均值·sd:")
    for st in stats_rows:
        out.append("  %-4s n=%-5d 入口 %8.2f / %7.3f ｜ 出口 %8.2f / %7.3f"
                   % (st["item"], st["n"], st["st_e"]["mean"], st["st_e"]["sd"],
                      st["st_x"]["mean"], st["st_x"]["sd"]))
    out.append("")
    out.append("判定分布:")
    for it in items:
        c = Counter(r["status"] for r in item_data[it])
        n = len(item_data[it])
        out.append("  %-4s n=%-5d 保持=%d(%.1f%%) 进步=%d(%.1f%%) 退步=%d(%.1f%%)"
                   % (it, n, c["保持"], 100 * c["保持"] / n, c["进步"], 100 * c["进步"] / n,
                      c["退步"], 100 * c["退步"] / n))
    out.append("")
    out.append("取整边界不可复算例数=%d" % bad_boundary)
    out.append("等级分布(总分 出口): " + json.dumps(
        dict(Counter("G%d" % r["x_grade"] for r in item_data["总分"])), ensure_ascii=False))
    cls_sizes = [len([m for m in per_school[sid] if m["cls"] == c]) for sid in per_school for c in {m["cls"] for m in per_school[sid]}]
    out.append("班级覆盖: %d 个班, 入算最小/最大=%d/%d" % (len(cls_sizes), min(cls_sizes), max(cls_sizes)))
    text = "\n".join(out)
    print(text)
    (OUTDIR / "_01-底表_生成摘要.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
