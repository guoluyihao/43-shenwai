#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 2026级高一 作为第三年级装配进 v3.1 原型数据集。
  建立年级 → 基础数据（班级/学生/教师/任课）→ 成绩（中考 E5 / 期中 E6）
输出：_build_2026/out/frag2026.json （供 merge 脚本并入 dataset.js）
"""
from __future__ import annotations
import json, re, math
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

BASE = Path(r"E:\1-xiangmmu\43-shenwai\高中园2026级")
CONV = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\xlsx")
EXAM = BASE / "原始（英语150）-（高一）深外高中园2026-2027学年第一学期期中考试"
MAPF = BASE / "中考成绩匹配异常_博雅高中 - 副本(1).xlsx"
OUT = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\out")

SCHOOLS = [("S01", "博雅高中", "深圳外国语学校博雅高中", "BYGZ", "byadmin"),
           ("S02", "弘知高中", "深圳外国语学校弘知高中", "HZGZ", "hzadmin"),
           ("S03", "理工高中", "深圳外国语学校理工高中", "LGGZ", "lgadmin"),
           ("S04", "致远高中", "深圳外国语学校致远高中", "ZYGZ", "zyadmin")]
FULL2SID = {full: sid for sid, _s, full, _c, _a in SCHOOLS}
SID2SHORT = {sid: s for sid, s, _f, _c, _a in SCHOOLS}

SUBJECT_ORDER = ["语文", "数学", "英语", "日语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"]
CALC5 = ["语文", "数学", "英语", "历史", "政治"]          # 学生 subjects（总分口径）
MID_STORE = ["语文", "数学", "英语", "日语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"]
ZK_STORE = [("语文", "yw"), ("数学", "sx"), ("英语", "yy"), ("历史", "ls"), ("政治", "df")]

GRADE_ID = {"S01": "G9", "S02": "G10", "S03": "G11", "S04": "G12"}
VER_ENTRY = {"S01": "V17", "S02": "V19", "S03": "V21", "S04": "V23"}
VER_CUR = {"S01": "V18", "S02": "V20", "S03": "V22", "S04": "V24"}
EXAM_ENTRY, EXAM_EXIT = "E5", "E6"
EXAM_TOTAL_ENTRY, EXAM_TOTAL_EXIT = "E7", "E8"
CLASS_BASE, HCLASS_BASE = 200, 200
TEACHER_BASE, ASSIGN_BASE = 500, 2000

ZK_SPEC = {
    "S01": (BASE / "中考成绩" / "2026年博雅高中录取名单在读（有中考分数）名单-20261118.xlsx", "考生录取结果--院校"),
    "S02": (BASE / "中考成绩" / "2026级弘知高一在校学生(1).xlsx", "Sheet"),
    "S03": (CONV / "2026届录取-在理工读的 - 副本.xlsx", "Sheet1"),
    "S04": (BASE / "中考成绩" / "增值性评价基础数据2026级（致远）(1).xlsx", "Sheet1"),
}
RENKE = {"S01": CONV / "博雅任课.xlsx", "S02": CONV / "弘知任课.xlsx",
         "S03": CONV / "理工任课.xlsx", "S04": CONV / "致远任课.xlsx"}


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


# ---------------------------------------------------------------- 期中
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
    cols = {g["subject"]: g["cols"].get("得分", [None])[0] for g in groups}
    out = []
    for r in rows[2:]:
        if not any(r):
            continue
        name = s(r[6])
        if not name:
            continue
        sc = {k: num(r[c]) for k, c in cols.items() if c is not None}
        lang = s(r[8]) if s(r[8]) in ("英语", "日语", "俄语") else None
        if lang is None:
            for l in ("英语", "日语", "俄语"):
                if sc.get(l) is not None:
                    lang = l
                    break
        out.append({"sid": FULL2SID.get(s(r[0])), "studentNo": s(r[1]), "name": name,
                    "cls": class_no(r[5]), "clsRaw": s(r[5]), "lang": lang, "score": sc})
    return out


# ---------------------------------------------------------------- 中考
def parse_zk():
    res = {}
    for sid, (p, sh) in ZK_SPEC.items():
        wb = openpyxl.load_workbook(str(p), data_only=True)
        ws = wb[sh] if sh in wb.sheetnames else wb.worksheets[0]
        rows = list(ws.iter_rows(values_only=True))
        wb.close()
        hdr = [s(x) for x in rows[0]]

        def idx(*c):
            for x in c:
                if x in hdr:
                    return hdr.index(x)
            return None

        ci = {"name": idx("姓名"), "cls": idx("班级1", "班级"), "total": idx("总分", "中考总分"),
              "yw": idx("语文"), "sx": idx("数学"), "yy": idx("英语"), "ls": idx("历史"),
              "df": idx("道德与法治", "道法"), "kh": idx("考生号"), "gender": idx("性别"),
              "lang": idx("外语语种")}
        recs = []
        for r in rows[1:]:
            if not any(r):
                continue
            name = s(r[ci["name"]])
            if not name:
                continue
            rec = {"name": name, "kh": s(r[ci["kh"]]) if ci["kh"] is not None else "",
                   "gender": s(r[ci["gender"]]) if ci["gender"] is not None else "",
                   "lang": s(r[ci["lang"]]) if ci["lang"] is not None else ""}
            for k in ("total", "yw", "sx", "yy", "ls", "df"):
                rec[k] = num(r[ci[k]]) if ci[k] is not None else None
            recs.append(rec)
        res[sid] = recs
    return res


def parse_mapping():
    wb = openpyxl.load_workbook(str(MAPF), data_only=True)
    rows = list(wb.worksheets[0].iter_rows(values_only=True))
    wb.close()
    hdr = [s(x) for x in rows[0]]
    ix = {h: i for i, h in enumerate(hdr)}
    out = {}
    for r in rows[1:]:
        no = s(r[ix["学号"]])
        kh = s(r[ix["中考考生号"]])
        if not no or not kh or no in out:
            continue
        out[no] = kh
    return out


# ---------------------------------------------------------------- 任课
def parse_renke(path):
    wb = openpyxl.load_workbook(str(path), data_only=True)
    ws = wb.worksheets[0]
    grid = list(ws.iter_rows(values_only=True))
    wb.close()
    header_row = None
    headers = []
    for i in range(min(10, len(grid))):
        vals = [s(c) for c in grid[i]]
        c1 = vals[1] if len(vals) > 1 else ""
        c2 = vals[2] if len(vals) > 2 else ""
        if "班级" in c1 and "班主任" in c2 and "语文" in vals:
            header_row, headers = i, vals
            break
    if header_row is None:
        raise ValueError("找不到表头: %s" % path.name)
    subj_cols = [(i, h) for i, h in enumerate(headers) if h in SUBJECT_ORDER]
    rows = []
    for i in range(header_row + 1, len(grid)):
        vals = [s(c) for c in grid[i]]
        if not any(vals):
            continue
        if "2026级" not in vals[0]:
            continue
        no = class_no(vals[1]) if len(vals) > 1 else None
        if no is None:
            continue
        assigns = []
        for col, subj in subj_cols:
            nm = vals[col] if col < len(vals) else ""
            acc = vals[col + 1] if col + 1 < len(vals) else ""
            if not nm or nm in ("42", "懂你"):
                continue
            assigns.append((subj, nm, acc))
        rows.append({"cls": no, "homeroom": vals[2] if len(vals) > 2 else "",
                     "homeroom_acc": vals[3] if len(vals) > 3 else "", "assigns": assigns})
    return rows


def build():
    mids = parse_midterm()
    zks = parse_zk()
    mapping = parse_mapping()

    # ---- 匹配（考生号优先，其次唯一姓名）
    kh_index = {}
    for sid, lst in zks.items():
        for z in lst:
            if z["kh"]:
                kh_index[(sid, z["kh"])] = z
    for m in mids:
        sid = m["sid"]
        z = None
        kh = mapping.get(m["studentNo"])
        if kh and (sid, kh) in kh_index:
            z = kh_index[(sid, kh)]
            m["_via"] = "考生号"
        else:
            same = [x for x in zks.get(sid, []) if x["name"] == m["name"]]
            if len(same) == 1:
                z = same[0]
                m["_via"] = "姓名"
        m["zk"] = z

    # ---- 班级
    classes_by_school = defaultdict(list)
    for m in mids:
        classes_by_school[m["sid"]].append(m["cls"])
    cur_classes, hist_classes = [], []
    cid_of, hid_of = {}, {}
    n = 0
    for sid, _sn, _fn, _code, _adm in SCHOOLS:
        for no in sorted({c for c in classes_by_school[sid] if c}):
            n += 1
            cid = "C%03d" % (CLASS_BASE + n)
            hid = "H%03d" % (HCLASS_BASE + n)
            cid_of[(sid, no)] = cid
            hid_of[(sid, no)] = hid
            name = "高一%d班" % no
            cur_classes.append({"id": cid, "schoolId": sid, "gradeId": GRADE_ID[sid], "name": name,
                                "homeroomTeacherId": None, "size": 0, "classNum": no})
            hist_classes.append({"id": hid, "schoolId": sid, "gradeId": GRADE_ID[sid], "name": name,
                                 "homeroomTeacherId": None, "size": 0, "classNum": no})
    for c in cur_classes:
        c["size"] = sum(1 for m in mids if cid_of[(m["sid"], m["cls"])] == c["id"])
    for c in hist_classes:
        c["size"] = sum(1 for m in mids if hid_of[(m["sid"], m["cls"])] == c["id"])
    # 语种剔除人数：期中无英语成绩（日语/俄语考生）——占比高说明班级样本非随机，不参与排名
    for c in cur_classes:
        no = c["classNum"]
        c["langExcluded"] = sum(1 for m in mids
                                if m["sid"] == c["schoolId"] and m["cls"] == no and m["score"].get("英语") is None)
    for c in hist_classes:
        no = c["classNum"]
        c["langExcluded"] = next((x["langExcluded"] for x in cur_classes
                                  if x["schoolId"] == c["schoolId"] and x["classNum"] == no), 0)

    # ---- 教师 + 任课
    teachers, assignments = [], []
    tseq, aseq = 0, 0
    teacher_key = {}
    class_subject_teacher = {}       # (classId, subject) -> teacherId
    homeroom_of = {}                 # classId -> teacherId
    for sid, sn, _fn, _code, _adm in SCHOOLS:
        rows = parse_renke(RENKE[sid])
        reg = {}
        for r in rows:
            if r["homeroom"]:
                k = (r["homeroom"], r["homeroom_acc"])
                reg.setdefault(k, {"name": r["homeroom"], "acc": r["homeroom_acc"],
                                   "subjects": set(), "homeroom": set(), "cs": set()})
                reg[k]["homeroom"].add(r["cls"])
            for subj, nm, acc in r["assigns"]:
                k = (nm, acc)
                reg.setdefault(k, {"name": nm, "acc": acc, "subjects": set(), "homeroom": set(), "cs": set()})
                reg[k]["subjects"].add(subj)
                reg[k]["cs"].add((r["cls"], subj))
        for k, v in reg.items():
            tseq += 1
            tid = "T%03d" % (TEACHER_BASE + tseq)
            teacher_key[(sid,) + k] = tid
            subs = sorted(v["subjects"], key=lambda x: SUBJECT_ORDER.index(x) if x in SUBJECT_ORDER else 99)
            teachers.append({"id": tid, "schoolId": sid, "name": v["name"],
                             "employeeNo": "%s%03d" % ({"S01": "BY", "S02": "HZ", "S03": "LG", "S04": "ZY"}[sid], tseq),
                             "subject": "、".join(subs) if subs else "未标注", "subjects": subs,
                             "subjectGroup": "外语" if any(x in ("英语", "日语", "俄语") for x in subs) else "",
                             "language": next((x for x in subs if x in ("英语", "日语", "俄语")), ""),
                             "homeroomClassId": None, "status": "在职"})
            for cls_no, subj in sorted(v["cs"]):
                cid = cid_of.get((sid, cls_no))
                if not cid:
                    continue
                aseq += 1
                assignments.append({"id": "A%04d" % (ASSIGN_BASE + aseq), "schoolId": sid,
                                    "classId": cid, "subject": subj, "teacherId": tid, "main": True})
                class_subject_teacher.setdefault((cid, subj), tid)
            for cls_no in sorted(v["homeroom"]):
                cid = cid_of.get((sid, cls_no))
                if cid:
                    homeroom_of[cid] = tid
        # 双向回填
        for t in teachers:
            for cid, tid in homeroom_of.items():
                if tid == t["id"]:
                    t["homeroomClassId"] = cid
                    break
    for c in cur_classes:
        c["homeroomTeacherId"] = homeroom_of.get(c["id"])
    for c in hist_classes:
        c["homeroomTeacherId"] = homeroom_of.get(c["id"])

    # ---- 学生
    students, hist_students = [], []
    for m in mids:
        sid = m["sid"]
        cid = cid_of[(sid, m["cls"])]
        hid = hid_of[(sid, m["cls"])]
        cname = "高一%d班" % m["cls"]
        z = m.get("zk")
        gender = (z or {}).get("gender") or "—"
        # 留级生学号沿用旧年级前缀，会与既有年级 ID 冲突：内部 ID 加前缀，显示学号不变
        pid = m["studentNo"] if m["studentNo"].startswith("2026") else "26" + m["studentNo"]
        m["_pid"] = pid
        base = {"id": pid, "schoolId": sid, "gradeId": GRADE_ID[sid],
                "studentNo": m["studentNo"], "name": m["name"], "gender": gender,
                "selection": "—", "firstSubject": None, "secondSubjects": [],
                "language": m["lang"] or "英语", "subjects": CALC5[:],
                "status": "在读", "homeroomTeacherId": homeroom_of.get(cid)}
        students.append(dict(base, classId=cid, className=cname,
                             classByExam={EXAM_ENTRY: hid, EXAM_EXIT: cid}))
        hist_students.append(dict(base, classId=hid, className=cname,
                                  classByExam={EXAM_ENTRY: hid, EXAM_EXIT: cid}))

    # ---- 成绩
    scores = []
    for m in mids:
        sid = m["sid"]
        cid = cid_of[(sid, m["cls"])]
        cname = "高一%d班" % m["cls"]
        for subj in MID_STORE:
            v = m["score"].get(subj)
            if subj in ("日语", "俄语") and v is None:
                continue
            if subj == "英语" and v is None:
                continue
            if v is None and subj not in ("语文", "数学", "物理", "化学", "生物", "政治", "历史", "地理"):
                continue
            scores.append([EXAM_EXIT, m["_pid"], m["studentNo"], m["name"], sid, cid, cname,
                           subj, v, None, "正常" if v is not None else "缺考",
                           class_subject_teacher.get((cid, subj))])
        z = m.get("zk")
        if z:
            for subj, k in ZK_STORE:
                v = z.get(k)
                scores.append([EXAM_ENTRY, m["_pid"], m["studentNo"], m["name"], sid, hid_of[(sid, m["cls"])],
                               cname, subj, v, None, "正常" if v is not None else "缺考", None])
        # 总分口径（T4）：总分作为唯一科目，独立成两场数据源
        if z and z.get("total") is not None:
            scores.append([EXAM_TOTAL_ENTRY, m["_pid"], m["studentNo"], m["name"], sid,
                           hid_of[(sid, m["cls"])], cname, "总分", z["total"], None, "正常", None])
        _t = m["score"].get("总分")
        if _t is not None and _t > 0:
            scores.append([EXAM_TOTAL_EXIT, m["_pid"], m["studentNo"], m["name"], sid,
                           cid, cname, "总分", _t, None, "正常", None])

    # ---- 年级 / 版本 / 快照
    grades, versions, snapshots = [], [], {}
    for sid, sn, _fn, _code, _adm in SCHOOLS:
        gid = GRADE_ID[sid]
        grades.append({"id": gid, "schoolId": sid, "name": "2026级高一", "stage": "高中",
                       "gradeLevel": "高一", "entryYear": 2026, "status": "在读", "dirty": False})
        versions.append({"id": VER_ENTRY[sid], "schoolId": sid, "gradeId": gid,
                         "name": "2026级高一入学（中考后）", "status": "已停用", "date": "2026-09-01",
                         "publisher": "系统导入", "note": "中考录取后班级、学生名单快照",
                         "source": "导入生成", "current": False, "versionNo": 1})
        versions.append({"id": VER_CUR[sid], "schoolId": sid, "gradeId": gid,
                         "name": "2026级高一期中（当前）", "status": "已保存", "date": "2026-11-10",
                         "publisher": "系统导入", "note": "高一期中当前班级、学生、班主任与科任",
                         "source": "导入生成", "current": True, "versionNo": 2})
        snapshots[VER_ENTRY[sid]] = {
            "classes": [c for c in hist_classes if c["schoolId"] == sid],
            "students": [x for x in hist_students if x["schoolId"] == sid],
        }

    # ---- 考试
    exams = [
        {"id": EXAM_ENTRY, "name": "2026级中考（入口）", "date": "2026-06-26", "type": "中考",
         "stage": "高中", "gradeLevel": "高一", "status": "已发布",
         "schools": [sid for sid, *_r in SCHOOLS],
         "schoolConfig": {sid: {"gradeId": GRADE_ID[sid], "versionId": VER_ENTRY[sid], "gradeLabel": "2026级高一"}
                          for sid, *_r in SCHOOLS},
         "subjects": CALC5[:],
         "note": "入口考试：中考五科（道德与法治计为政治）；总分为五科之和，不用官方含体育/物化的总分"},
        {"id": EXAM_EXIT, "name": "2026级高一期中（评价）", "date": "2026-11-10", "type": "联考",
         "stage": "高中", "gradeLevel": "高一", "status": "已发布",
         "schools": [sid for sid, *_r in SCHOOLS],
         "schoolConfig": {sid: {"gradeId": GRADE_ID[sid], "versionId": VER_CUR[sid], "gradeLabel": "2026级高一"}
                          for sid, *_r in SCHOOLS},
         "subjects": SUBJECT_ORDER[:],
         "note": "评价考试：高一期中九科；参与计算科目为语文/数学/英语/历史/政治"},
        {"id": EXAM_TOTAL_ENTRY, "name": "2026级中考总分（入口·总分口径）", "date": "2026-06-26",
         "type": "中考", "stage": "高中", "gradeLevel": "高一", "status": "已发布",
         "schools": [sid for sid, *_r in SCHOOLS],
         "schoolConfig": {sid: {"gradeId": GRADE_ID[sid], "versionId": VER_ENTRY[sid], "gradeLabel": "2026级高一"}
                          for sid, *_r in SCHOOLS},
         "subjects": ["总分"],
         "note": "仅用于总分口径分析：语文+数学+英语+物理与化学+历史+道德与法治+体育（不含生地）"},
        {"id": EXAM_TOTAL_EXIT, "name": "2026级高一期中总分（评价·总分口径）", "date": "2026-11-10",
         "type": "联考", "stage": "高中", "gradeLevel": "高一", "status": "已发布",
         "schools": [sid for sid, *_r in SCHOOLS],
         "schoolConfig": {sid: {"gradeId": GRADE_ID[sid], "versionId": VER_CUR[sid], "gradeLabel": "2026级高一"}
                          for sid, *_r in SCHOOLS},
         "subjects": ["总分"],
         "note": "仅用于总分口径分析：期中源表总分（九科原始分之和，满分 1050）"},
    ]

    # ---- 导入批次
    batches = []
    for eid, label, when in ((EXAM_ENTRY, "中考", "2026-09-01 10:00"), (EXAM_EXIT, "高一期中", "2026-11-11 09:00"),
                             (EXAM_TOTAL_ENTRY, "中考总分", "2026-09-01 10:20"),
                             (EXAM_TOTAL_EXIT, "高一期中总分", "2026-11-11 09:20")):
        for sid, sn, _fn, _code, _adm in SCHOOLS:
            cnt = sum(1 for x in mids if x["sid"] == sid)
            batches.append({"id": "IMP-%s-%s" % (eid, sid), "examId": eid, "schoolId": sid,
                            "schoolName": sn, "file": "%s_2026级%s成绩.xlsx" % (sn, label),
                            "target": "成绩", "rows": cnt, "success": cnt, "skipped": 0, "failed": 0,
                            "status": "已入库", "confidence": 99, "user": "系统导入", "time": when})

    frag = {"grades": grades, "versions": versions, "classes": cur_classes,
            "historicalClasses": hist_classes, "students": students,
            "historicalStudents": hist_students, "teachers": teachers,
            "assignments": assignments, "exams": exams, "scores": scores,
            "importBatches": batches, "snapshots": snapshots}

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frag2026.json").write_text(json.dumps(frag, ensure_ascii=False), encoding="utf-8")

    # ---- 摘要
    by_via = Counter(m.get("_via", "未匹配") for m in mids)
    matched = [m for m in mids if m.get("zk")]
    ok5 = [m for m in mids if m["lang"] == "英语" and all(m["score"].get(x) is not None for x in CALC5)
           and m.get("zk") and m["zk"].get("total") is not None]
    lines = []
    lines.append("frag2026.json 生成")
    lines.append("年级 %d / 版本 %d / 班级 %d / 历史班级 %d" % (len(grades), len(versions), len(cur_classes), len(hist_classes)))
    lines.append("学生 %d / 历史学生 %d / 教师 %d / 任课 %d" % (len(students), len(hist_students), len(teachers), len(assignments)))
    lines.append("考试 %d / 成绩 %d / 批次 %d / 快照 %d" % (len(exams), len(scores), len(batches), len(snapshots)))
    lines.append("匹配方式: %s" % dict(by_via))
    lines.append("中考匹配 %d / 期中 %d" % (len(matched), len(mids)))
    lines.append("可入算(英语+5科齐+中考齐) = %d" % len(ok5))
    lines.append("分学校入算: %s" % dict(Counter(SID2SHORT[m["sid"]] for m in ok5)))
    lines.append("班级数分学校: %s" % dict(Counter(SID2SHORT[c["schoolId"]] for c in cur_classes)))
    lines.append("任课覆盖5科: %s" % dict(Counter(a["subject"] for a in assignments if a["subject"] in CALC5)))
    lines.append("缺班主任班级: %d" % sum(1 for c in cur_classes if not c["homeroomTeacherId"]))
    lines.append("文件大小 MB: %.2f" % ((OUT / "frag2026.json").stat().st_size / 1024 / 1024))
    txt = "\n".join(lines)
    print(txt)
    (OUT / "_frag_summary.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    build()
