#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""燕川中学（S05）数据接入：2025级高二 + 2026级高一。

源数据：
  燕川中学2025级/燕川高二上学期总分成绩单.xls        → 入口 E9
  燕川中学2025级/燕川高二下学期期中总分成绩单.xls    → 评价 E10
  燕川中学2026级/2026级高一新生中考成绩.xlsx         → 入口 E11（仅语数英）
  燕川中学2026级/高一期中考总分成绩单 (3).xls        → 评价 E12（仅语数英）
  燕川中学2026级/教师列表.xlsx                       → 教师与任课

口径（已与用户确认）：
  2025级：6 科（语数英 + 物理/历史 + 2 再选），原始分（源表无赋分），物理类/历史类分组。
  2026级：只比语数英 3 科，原始分；中考按姓名唯一匹配；其余科目不入库。

关键数据事实：
  2025级 两场考试的学号被重新编排（1117 人同人不同号），只能按姓名关联；
  姓名在两场唯一，交集 1145 人。当前名册取“高二下学期期中”，入口快照保留“高二上学期”全量。

输出：_build_yc/out/frag_yc.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
import xlrd

ROOT = Path(r"E:\1-xiangmmu\43-shenwai")
YC25 = ROOT / "燕川中学2025级"
YC26 = ROOT / "燕川中学2026级"
OUT = Path(__file__).resolve().parent / "out"

SHORT = "燕川中学"
FULL = "深圳市燕川中学"
SID = "S05"
CODE = "YCGZ"
ADMIN = "ycadmin"

SUBJECT_ORDER = ["语文", "数学", "英语", "日语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"]
SECOND_SUBJECTS = ["化学", "生物", "政治", "地理"]
FIRST_SUBJECTS = ["物理", "历史"]
LANGUAGE_SUBJECTS = ["英语", "日语", "俄语"]

GRADE_2025 = {"id": "G13", "name": "2025级高二", "level": "高二", "entry": 2025,
              "ver_entry": "V25", "ver_cur": "V26", "exam_entry": "E9", "exam_exit": "E10"}
GRADE_2026 = {"id": "G14", "name": "2026级高一", "level": "高一", "entry": 2026,
              "ver_entry": "V27", "ver_cur": "V28", "exam_entry": "E11", "exam_exit": "E12"}

CLASS_BASE = 261
TEACHER_BASE = 688
ASSIGN_BASE = 2596
C26_SUBJECTS = ["语文", "数学", "英语"]


def cell_str(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def cell_num(value):
    if isinstance(value, (int, float)):
        return float(value)
    text = cell_str(value)
    if text in ("", "-", "—", "缺", "缺考", "无"):
        return None
    try:
        return float(text)
    except ValueError:
        return None


def class_no(raw):
    text = cell_str(raw)
    if not text:
        return None
    match = re.search(r"(\d+)\s*班", text)
    if match:
        return int(match.group(1))
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None


def subject_key(name):
    text = cell_str(name)
    if text.startswith("俄语"):
        return "俄语"
    return text


# ---------------------------------------------------------------------------
# 成绩单
# ---------------------------------------------------------------------------

def read_score_sheet(path: Path):
    """返回 [{no, name, cls, cls_no, scores}]；学号在本表内唯一。"""
    workbook = xlrd.open_workbook(str(path))
    sheet = workbook.sheet_by_name("原始成绩总表")
    top = [cell_str(sheet.cell_value(0, col)) for col in range(sheet.ncols)]
    sub = [cell_str(sheet.cell_value(1, col)) for col in range(sheet.ncols)]

    groups = []
    current = None
    for col in range(sheet.ncols):
        if top[col]:
            current = {"subject": top[col], "cols": {}}
            groups.append(current)
        if current is not None:
            current["cols"].setdefault(sub[col] or f"c{col}", []).append(col)

    rows = []
    for row in range(2, sheet.nrows):
        name = cell_str(sheet.cell_value(row, 1))
        number = cell_str(sheet.cell_value(row, 3))
        if not name or not number:
            continue
        scores = {}
        for group in groups:
            subject = subject_key(group["subject"])
            if subject in ("学校", "姓名", "班级", "学号", "考号", "座位号", "学籍号", "总分"):
                continue
            col = None
            for field in ("得分", "原始分"):
                if field in group["cols"]:
                    col = group["cols"][field][0]
                    break
            if col is None:
                continue
            value = cell_num(sheet.cell_value(row, col))
            if value is not None:
                prev = scores.get(subject)
                scores[subject] = value if prev is None else max(prev, value)
        cls = cell_str(sheet.cell_value(row, 2))
        rows.append({"no": number, "name": name, "cls": cls, "cls_no": class_no(cls), "scores": scores})
    return rows


def bundle_six(scores):
    """6 科口径：语数英 + 首选 + 2 再选。(language, first, seconds, subjects)"""
    language = next((s for s in LANGUAGE_SUBJECTS if scores.get(s) is not None), None)
    first = next((s for s in FIRST_SUBJECTS if scores.get(s) is not None), None)
    seconds = [s for s in SECOND_SUBJECTS if scores.get(s) is not None]
    subjects = ["语文", "数学"]
    if language:
        subjects.append(language)
    if first:
        subjects.append(first)
    subjects.extend(seconds)
    return language, first, seconds, subjects


# ---------------------------------------------------------------------------
# 中考成绩
# ---------------------------------------------------------------------------

def read_zk(path: Path):
    workbook = openpyxl.load_workbook(str(path), data_only=True)
    sheet = workbook.worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    workbook.close()
    header = [cell_str(x) for x in rows[0]]
    idx = {h: i for i, h in enumerate(header)}

    def pick(*names):
        for name in names:
            if name in idx:
                return idx[name]
        return None

    cols = {
        "name": pick("姓名"), "gender": pick("性别"),
        "语文": pick("语文"), "数学": pick("数学"), "英语": pick("英语"),
    }
    out = []
    for row in rows[1:]:
        if not row or not row[cols["name"]]:
            continue
        out.append({
            "name": cell_str(row[cols["name"]]),
            "gender": cell_str(row[cols["gender"]]) if cols["gender"] is not None else "",
            "scores": {s: cell_num(row[cols[s]]) for s in C26_SUBJECTS if cols.get(s) is not None},
        })
    return out


# ---------------------------------------------------------------------------
# 教师列表
# ---------------------------------------------------------------------------

def read_teachers(path: Path):
    workbook = openpyxl.load_workbook(str(path), data_only=True)
    sheet = workbook.worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    workbook.close()
    header = [cell_str(x) for x in rows[1]]
    idx = {h: i for i, h in enumerate(header)}

    def get(row, key):
        i = idx.get(key)
        return cell_str(row[i]) if i is not None and i < len(row) else ""

    def classes(text):
        out = []
        for token in re.split(r"[,，、;；\s]+", text or ""):
            number = class_no(token)
            if number is not None:
                out.append(number)
        return out

    records = []
    for row in rows[2:]:
        if not row or not get(row, "教师姓名(必填)"):
            continue
        # 源表占位账号（如“懂你老师”“42”），不是真人，直接跳过
        placeholder = get(row, "教师姓名(必填)")
        if "懂你" in placeholder or placeholder in ("42",):
            continue
        records.append({
            "name": get(row, "教师姓名(必填)"),
            "account": get(row, "教师账号(必填)"),
            "duty": get(row, "职务"),
            "grade": get(row, "年级"),
            "course": subject_key(get(row, "课程")),
            "classes": classes(get(row, "班级名称")),
        })
    return records


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def build():
    A = read_score_sheet(YC25 / "燕川2025-2026学年第二学期高一年级期末考总分成绩单.xls")
    B = read_score_sheet(YC25 / "燕川2026-202学年第一学期高二级期中考试总分成绩单.xls")
    M = read_score_sheet(YC26 / "高一期中考总分成绩单 (3).xls")
    ZK = read_zk(YC26 / "2026级高一新生中考成绩.xlsx")
    TROWS = read_teachers(YC26 / "教师列表.xlsx")
    print("源表：2025上 %d / 2025下 %d / 2026期中 %d / 中考 %d / 教师 %d"
          % (len(A), len(B), len(M), len(ZK), len(TROWS)))

    # ---------------- 2025级：按姓名关联（学号被重排，不可用） ----------------
    a_by_name = {r["name"]: r for r in A}
    b_by_name = {r["name"]: r for r in B}
    assert len(a_by_name) == len(A) and len(b_by_name) == len(B), "姓名存在重复，需人工处理"

    students_2025 = []
    for b in B:
        a = a_by_name.get(b["name"])
        language, first, seconds, subjects = bundle_six(b["scores"])
        if not (language and first and len(seconds) == 2) and a:
            language, first, seconds, subjects = bundle_six(a["scores"])
        students_2025.append({
            "id": b["no"], "studentNo": b["no"], "name": b["name"], "cls_no": b["cls_no"],
            "entry": a,
            "language": language, "first": first, "seconds": seconds, "subjects": subjects,
            "selection": "物理类" if first == "物理" else ("历史类" if first == "历史" else "—"),
        })
    entry_only = [a for a in A if a["name"] not in b_by_name]
    exit_only = [b for b in B if b["name"] not in a_by_name]

    # ---------------- 2026级：期中为名册，中考按姓名唯一匹配 ----------------
    zk_by_name = defaultdict(list)
    for z in ZK:
        zk_by_name[z["name"]].append(z)
    m_by_name = defaultdict(list)
    for m in M:
        m_by_name[m["name"]].append(m)

    students_2026 = []
    matched = 0
    dup_names = []
    for m in M:
        z = None
        if len(m_by_name[m["name"]]) == 1 and len(zk_by_name.get(m["name"], [])) == 1:
            z = zk_by_name[m["name"]][0]
            matched += 1
        elif len(zk_by_name.get(m["name"], [])) > 1:
            dup_names.append(m["name"])
        students_2026.append({
            "id": m["no"], "studentNo": m["no"], "name": m["name"], "cls_no": m["cls_no"],
            "zk": z, "scores": m["scores"],
            "language": "英语", "first": None, "seconds": [], "subjects": C26_SUBJECTS[:],
            "selection": "—",
        })
    unmatched = [s for s in students_2026 if not s["zk"]]

    # ---------------- 班级 ----------------
    numbers_2025 = sorted({s["cls_no"] for s in students_2025} | {r["cls_no"] for r in A if r["cls_no"]})
    numbers_2026 = sorted({s["cls_no"] for s in students_2026})

    cur_classes, hist_classes = [], []
    cid25, hid25, cid26, hid26 = {}, {}, {}, {}
    seq = 0
    for grade, numbers, cid_of, hid_of, prefix in (
        (GRADE_2025, numbers_2025, cid25, hid25, "高二"),
        (GRADE_2026, numbers_2026, cid26, hid26, "高一"),
    ):
        for number in numbers:
            seq += 1
            cid = "C%03d" % (CLASS_BASE + seq - 1)
            hid = "H%03d" % (CLASS_BASE + seq - 1)
            cid_of[number] = cid
            hid_of[number] = hid
            name = "%s%d班" % (prefix, number)
            cur_classes.append({"id": cid, "schoolId": SID, "gradeId": grade["id"], "name": name,
                                "homeroomTeacherId": None, "size": 0, "classNum": number})
            hist_classes.append({"id": hid, "schoolId": SID, "gradeId": grade["id"], "name": name,
                                 "homeroomTeacherId": None, "size": 0, "classNum": number})

    for c in cur_classes:
        if c["gradeId"] == GRADE_2025["id"]:
            members = [s for s in students_2025 if s["cls_no"] == c["classNum"]]
            c["size"] = len(members)
            c["langExcluded"] = sum(1 for s in members if s["language"] == "俄语")
        else:
            c["size"] = sum(1 for s in students_2026 if s["cls_no"] == c["classNum"])
            c["langExcluded"] = 0
    for c in hist_classes:
        if c["gradeId"] == GRADE_2025["id"]:
            c["size"] = sum(1 for r in A if r["cls_no"] == c["classNum"])
            same = next((x for x in cur_classes if x["id"] == cid25.get(c["classNum"])), None)
            c["langExcluded"] = same["langExcluded"] if same else 0
        else:
            same = next((x for x in cur_classes if x["id"] == cid26.get(c["classNum"])), None)
            c["size"] = same["size"] if same else 0
            c["langExcluded"] = 0

    # ---------------- 教师 ----------------
    def is_needed(grade, rec):
        if rec["duty"] == "班主任":
            return True
        return rec["course"] in (SUBJECT_ORDER if grade is GRADE_2025 else C26_SUBJECTS)

    class_subjects_2025 = defaultdict(set)
    for s in students_2025:
        b = b_by_name.get(s["name"])
        if not b:
            continue
        for subject in s["subjects"]:
            if b["scores"].get(subject) is not None:
                class_subjects_2025[s["cls_no"]].add(subject)
    class_subjects_2026 = defaultdict(set)
    for s in students_2026:
        for subject in C26_SUBJECTS:
            if s["scores"].get(subject) is not None:
                class_subjects_2026[s["cls_no"]].add(subject)

    teachers, assignments = [], []
    homeroom_by_teacher = {}
    tseq, aseq = 0, 0

    for grade in (GRADE_2025, GRADE_2026):
        grade_label = "2025级高二" if grade is GRADE_2025 else "2026级高一"
        allowed = SUBJECT_ORDER if grade is GRADE_2025 else C26_SUBJECTS
        cid_of = cid25 if grade is GRADE_2025 else cid26
        class_subjects = class_subjects_2025 if grade is GRADE_2025 else class_subjects_2026

        registry = {}
        for rec in TROWS:
            if rec["grade"] != grade_label or not is_needed(grade, rec):
                continue
            key = (rec["name"], rec["account"])
            item = registry.setdefault(key, {
                "name": rec["name"], "account": rec["account"],
                "duty": "", "courses": set(), "homeroom": set(), "teach": set(),
            })
            if rec["course"] in allowed:
                item["courses"].add(rec["course"])
            if rec["duty"] == "班主任":
                item["duty"] = "班主任"
                item["homeroom"].update(rec["classes"])
            else:
                item["teach"].update(rec["classes"])

        for key, item in registry.items():
            tseq += 1
            tid = "T%03d" % (TEACHER_BASE + tseq - 1)
            subjects = sorted(item["courses"], key=lambda s: SUBJECT_ORDER.index(s))
            teachers.append({
                "id": tid, "schoolId": SID, "name": item["name"],
                "employeeNo": "YC%03d" % tseq,
                "subject": "、".join(subjects) if subjects else "未标注",
                "subjects": subjects,
                "subjectGroup": "外语" if any(x in LANGUAGE_SUBJECTS for x in subjects) else "",
                "language": next((x for x in subjects if x in LANGUAGE_SUBJECTS), ""),
                "homeroomClassId": None, "status": "在职",
            })
            for number in sorted(item["homeroom"]):
                cid = cid_of.get(number)
                target = next((c for c in cur_classes if c["id"] == cid), None)
                if target and not target["homeroomTeacherId"]:
                    target["homeroomTeacherId"] = tid
                    homeroom_by_teacher[tid] = cid
            for number in sorted(item["teach"]):
                cid = cid_of.get(number)
                if not cid:
                    continue
                for subject in subjects:
                    if subject not in allowed or subject not in class_subjects.get(number, set()):
                        continue
                    aseq += 1
                    assignments.append({
                        "id": "A%04d" % (ASSIGN_BASE + aseq - 1),
                        "schoolId": SID, "classId": cid,
                        "subject": subject, "teacherId": tid, "main": True,
                    })

    for teacher in teachers:
        teacher["homeroomClassId"] = homeroom_by_teacher.get(teacher["id"])

    seen = set()
    for item in assignments:
        key = (item["classId"], item["subject"])
        if key in seen:
            item["main"] = False
        else:
            seen.add(key)

    homeroom_of = {c["id"]: c["homeroomTeacherId"] for c in cur_classes}

    # ---------------- 学生对象 ----------------
    students, hist_students = [], []

    for s in students_2025:
        cid = cid25[s["cls_no"]]
        a = s["entry"]
        name = "%s%d班" % ("高二", s["cls_no"])
        base = {
            "id": s["id"], "schoolId": SID, "gradeId": GRADE_2025["id"],
            "studentNo": s["studentNo"], "name": s["name"], "gender": "—",
            "selection": s["selection"], "firstSubject": s["first"],
            "secondSubjects": s["seconds"], "language": s["language"] or "英语",
            "subjects": s["subjects"], "status": "在读",
            "homeroomTeacherId": homeroom_of.get(cid),
        }
        class_by_exam = {GRADE_2025["exam_exit"]: cid}
        if a:
            class_by_exam[GRADE_2025["exam_entry"]] = hid25[a["cls_no"]]
        students.append(dict(base, classId=cid, className=name, classByExam=class_by_exam))

    # 入口快照：高二上学期全量（含已转出的 9 人，ID 加 X 前缀避免与现学号冲突）
    current_id_by_name = {s["name"]: s["id"] for s in students_2025}
    exit_cid_by_name = {s["name"]: cid25[s["cls_no"]] for s in students_2025}
    for a in A:
        sid = current_id_by_name.get(a["name"], "X" + a["no"])
        no = a["no"]
        xname = "%s%d班" % ("高二", a["cls_no"])
        hist_students.append({
            "id": sid, "schoolId": SID, "gradeId": GRADE_2025["id"],
            "studentNo": no, "name": a["name"], "gender": "—",
            "selection": "—", "firstSubject": None, "secondSubjects": [],
            "language": "英语", "subjects": ["语文", "数学"], "status": "在读",
            "classId": hid25[a["cls_no"]], "className": xname,
            "homeroomTeacherId": None,
            "classByExam": {GRADE_2025["exam_entry"]: hid25[a["cls_no"]],
                            GRADE_2025["exam_exit"]: exit_cid_by_name.get(a["name"])},
        })

    for s in students_2026:
        cid = cid26[s["cls_no"]]
        hid = hid26[s["cls_no"]]
        name = "%s%d班" % ("高一", s["cls_no"])
        base = {
            "id": s["id"], "schoolId": SID, "gradeId": GRADE_2026["id"],
            "studentNo": s["studentNo"], "name": s["name"],
            "gender": (s["zk"] or {}).get("gender") or "—",
            "selection": "—", "firstSubject": None, "secondSubjects": [],
            "language": "英语", "subjects": C26_SUBJECTS[:], "status": "在读",
            "homeroomTeacherId": homeroom_of.get(cid),
        }
        students.append(dict(base, classId=cid, className=name,
                             classByExam={GRADE_2026["exam_entry"]: hid, GRADE_2026["exam_exit"]: cid}))
        hist_students.append(dict(base, classId=hid, className=name,
                                  classByExam={GRADE_2026["exam_entry"]: hid, GRADE_2026["exam_exit"]: cid}))

    # ---------------- 成绩 ----------------
    class_subject_teacher = {}
    for item in assignments:
        if item["main"]:
            class_subject_teacher.setdefault((item["classId"], item["subject"]), item["teacherId"])

    exit_exams = (GRADE_2025["exam_exit"], GRADE_2026["exam_exit"])
    scores = []

    def push(exam_id, sid, student_no, name, cid, cname, subjects, source):
        for subject in subjects:
            value = source.get(subject)
            scores.append([
                exam_id, sid, student_no, name, SID, cid, cname, subject, value, None,
                "正常" if value is not None else "缺考",
                class_subject_teacher.get((cid, subject)) if exam_id in exit_exams else None,
            ])

    # E9 入口：取高二上学期原始记录，按姓名映射到当前学生 ID
    for a in A:
        cur = next((s for s in students_2025 if s["name"] == a["name"]), None)
        sid = cur["id"] if cur else "X" + a["no"]
        sno = cur["studentNo"] if cur else a["no"]
        subjects = cur["subjects"] if cur else bundle_six(a["scores"])[3]
        push(GRADE_2025["exam_entry"], sid, sno, a["name"], hid25[a["cls_no"]],
             "%s%d班" % ("高二", a["cls_no"]), subjects, a["scores"])

    # E10 评价：高二下学期期中
    for s in students_2025:
        b = b_by_name[s["name"]]
        push(GRADE_2025["exam_exit"], s["id"], s["studentNo"], s["name"], cid25[s["cls_no"]],
             "%s%d班" % ("高二", s["cls_no"]), s["subjects"], b["scores"])

    # E11 入口（中考，仅匹配到的人）/ E12 评价（高一期中，仅语数英）
    for s in students_2026:
        cname = "%s%d班" % ("高一", s["cls_no"])
        if s["zk"]:
            push(GRADE_2026["exam_entry"], s["id"], s["studentNo"], s["name"], hid26[s["cls_no"]],
                 cname, C26_SUBJECTS, s["zk"]["scores"])
        push(GRADE_2026["exam_exit"], s["id"], s["studentNo"], s["name"], cid26[s["cls_no"]],
             cname, C26_SUBJECTS, s["scores"])

    # ---------------- 年级 / 版本 / 考试 / 批次 / 快照 ----------------
    grades = [
        {"id": GRADE_2025["id"], "schoolId": SID, "name": GRADE_2025["name"], "stage": "高中",
         "gradeLevel": "高二", "entryYear": 2025, "status": "在读", "dirty": False},
        {"id": GRADE_2026["id"], "schoolId": SID, "name": GRADE_2026["name"], "stage": "高中",
         "gradeLevel": "高一", "entryYear": 2026, "status": "在读", "dirty": False},
    ]
    versions = [
        {"id": GRADE_2025["ver_entry"], "schoolId": SID, "gradeId": GRADE_2025["id"],
         "name": "高一期末（入口）", "status": "已停用", "date": "2026-07-10", "publisher": "系统导入",
         "note": "2025-2026学年第二学期高一年级期末考成绩名单快照", "source": "导入生成", "current": False, "versionNo": 1},
        {"id": GRADE_2025["ver_cur"], "schoolId": SID, "gradeId": GRADE_2025["id"],
         "name": "高二期中（当前）", "status": "已保存", "date": "2026-11-10", "publisher": "系统导入",
         "note": "2026-2027学年第一学期高二年级期中当前班级、学生、班主任与科任", "source": "导入生成", "current": True, "versionNo": 2},
        {"id": GRADE_2026["ver_entry"], "schoolId": SID, "gradeId": GRADE_2026["id"],
         "name": "2026级高一入学（中考后）", "status": "已停用", "date": "2026-09-01", "publisher": "系统导入",
         "note": "中考录取后班级、学生名单快照", "source": "导入生成", "current": False, "versionNo": 1},
        {"id": GRADE_2026["ver_cur"], "schoolId": SID, "gradeId": GRADE_2026["id"],
         "name": "2026级高一期中（当前）", "status": "已保存", "date": "2026-11-10", "publisher": "系统导入",
         "note": "高一期中当前班级、学生、班主任与科任", "source": "导入生成", "current": True, "versionNo": 2},
    ]

    exams = [
        {"id": "E9", "name": "燕川中学2025级高一期末（入口）", "date": "2026-07-10", "type": "校内考试",
         "stage": "高中", "gradeLevel": "高二", "status": "已发布", "schools": [SID],
         "schoolConfig": {SID: {"gradeId": GRADE_2025["id"], "versionId": GRADE_2025["ver_entry"],
                                "gradeLabel": "2025级高二"}},
         "subjects": ["语文", "数学", "英语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"],
         "note": "入口考试：2025-2026学年第二学期高一年级期末考，6 科原始分"},
        {"id": "E10", "name": "燕川中学2025级高二期中（评价）", "date": "2026-11-10", "type": "校内考试",
         "stage": "高中", "gradeLevel": "高二", "status": "已发布", "schools": [SID],
         "schoolConfig": {SID: {"gradeId": GRADE_2025["id"], "versionId": GRADE_2025["ver_cur"],
                                "gradeLabel": "2025级高二"}},
         "subjects": ["语文", "数学", "英语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"],
         "note": "评价考试：2026-2027学年第一学期高二年级期中考试，6 科原始分"},
        {"id": "E11", "name": "燕川中学2026级中考（入口）", "date": "2026-06-26", "type": "中考",
         "stage": "高中", "gradeLevel": "高一", "status": "已发布", "schools": [SID],
         "schoolConfig": {SID: {"gradeId": GRADE_2026["id"], "versionId": GRADE_2026["ver_entry"],
                                "gradeLabel": "2026级高一"}},
         "subjects": C26_SUBJECTS[:],
         "note": "入口考试：中考语文/数学/英语原始分；按姓名唯一匹配，仅比对语数英"},
        {"id": "E12", "name": "燕川中学2026级高一期中（评价）", "date": "2026-11-10", "type": "校内考试",
         "stage": "高中", "gradeLevel": "高一", "status": "已发布", "schools": [SID],
         "schoolConfig": {SID: {"gradeId": GRADE_2026["id"], "versionId": GRADE_2026["ver_cur"],
                                "gradeLabel": "2026级高一"}},
         "subjects": C26_SUBJECTS[:],
         "note": "评价考试：高一期中语文/数学/英语原始分；其余科目本轮不入库"},
    ]

    batches = []
    for exam in exams:
        label = {"E9": "高一期末", "E10": "高二期中", "E11": "中考", "E12": "高一期中"}[exam["id"]]
        count = sum(1 for row in scores if row[0] == exam["id"])
        batches.append({
            "id": "IMP-%s-%s" % (exam["id"], SID), "examId": exam["id"], "schoolId": SID,
            "schoolName": SHORT, "file": "%s_%s成绩.xls" % (SHORT, label),
            "target": "成绩", "rows": count, "success": count, "skipped": 0, "failed": 0,
            "status": "已入库", "confidence": 99, "user": "系统导入",
            "time": {"E9": "2026-07-10 18:00", "E10": "2026-11-10 18:00",
                     "E11": "2026-09-01 10:00", "E12": "2026-11-11 09:00"}[exam["id"]],
        })

    snapshots = {
        GRADE_2025["ver_entry"]: {
            "classes": [c for c in hist_classes if c["gradeId"] == GRADE_2025["id"]],
            "students": [s for s in hist_students if s["gradeId"] == GRADE_2025["id"]],
        },
        GRADE_2026["ver_entry"]: {
            "classes": [c for c in hist_classes if c["gradeId"] == GRADE_2026["id"]],
            "students": [s for s in hist_students if s["gradeId"] == GRADE_2026["id"]],
        },
    }

    frag = {
        "grades": grades, "versions": versions, "classes": cur_classes,
        "historicalClasses": hist_classes, "students": students,
        "historicalStudents": hist_students, "teachers": teachers,
        "assignments": assignments, "exams": exams, "scores": scores,
        "importBatches": batches, "snapshots": snapshots,
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frag_yc.json").write_text(json.dumps(frag, ensure_ascii=False), encoding="utf-8")

    # ---------------- 校验摘要 ----------------
    n25 = [s for s in students if s["gradeId"] == GRADE_2025["id"]]
    n26 = [s for s in students if s["gradeId"] == GRADE_2026["id"]]
    sc = {}
    for row in scores:
        sc.setdefault((row[0], row[1]), {})[row[7]] = row[8]

    def complete(sid, exam):
        stu = next(s for s in n25 if s["id"] == sid)
        m = sc.get((exam, sid), {})
        return len(stu["subjects"]) == 6 and all(m.get(x) is not None for x in stu["subjects"])

    sample25 = [s for s in n25 if ("E9", s["id"]) in sc and complete(s["id"], "E9") and complete(s["id"], "E10")]
    sample26 = [s for s in n26 if all(sc.get(("E11", s["id"]), {}).get(x) is not None for x in C26_SUBJECTS)
                and all(sc.get(("E12", s["id"]), {}).get(x) is not None for x in C26_SUBJECTS)]
    missing_homeroom = [c["name"] for c in cur_classes if not c["homeroomTeacherId"]]

    lines = [
        "frag_yc.json 生成",
        "年级 %d / 版本 %d / 班级 %d / 历史班级 %d" % (len(grades), len(versions), len(cur_classes), len(hist_classes)),
        "学生 %d（2025级 %d / 2026级 %d）/ 历史学生 %d" % (len(students), len(n25), len(n26), len(hist_students)),
        "教师 %d / 任课 %d / 考试 %d / 成绩 %d / 批次 %d"
        % (len(teachers), len(assignments), len(exams), len(scores), len(batches)),
        "2025级 姓名交集 %d，仅入口(转出) %d，仅出口(转入) %d" % (len(n25), len(entry_only), len(exit_only)),
        "2025级 两场六科齐全样本 %d（%s）"
        % (len(sample25), dict(Counter("物理类" if s["selection"] == "物理类" else "历史类" for s in sample25))),
        "2026级 中考唯一匹配 %d / %d，未匹配 %d 人（重名：%s）"
        % (matched, len(students_2026), len(unmatched), "、".join(sorted(set(dup_names))) or "无"),
        "2026级 三科齐全样本 %d" % len(sample26),
        "缺班主任班级 %d %s" % (len(missing_homeroom), missing_homeroom[:6]),
        "任课覆盖 %s" % dict(Counter(item["subject"] for item in assignments)),
        "文件大小 MB %.2f" % ((OUT / "frag_yc.json").stat().st_size / 1024 / 1024),
    ]
    text = "\n".join(lines)
    print(text)
    (OUT / "_yc_summary.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build()
