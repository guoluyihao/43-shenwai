#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""燕川中学 2024 级（高三）数据接入：宝一模（入口）→ 高三期中（评价）。

口径（已确认）：
  6 科（语数英/日/俄 + 物理/历史 + 2 再选）原始分；物理类/历史类分组；
  两场学号一致，按学号关联；考试日期源表未标注，统一记“未标注”。

输出：_build_yc/out/frag_yc2024.json（与 frag_yc.json 并列，由 merge_yc.py 一起并入）
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_yc as base

YC24 = base.ROOT / "燕川中学2024级"
OUT = Path(__file__).resolve().parent / "out"

GRADE = {"id": "G15", "name": "2024级高三", "level": "高三", "entry": 2024,
         "ver_entry": "V29", "ver_cur": "V30", "exam_entry": "E15", "exam_exit": "E16"}
CLASS_BASE = 305
TEACHER_BASE = 811
ASSIGN_BASE = 2826

SUBJECT_ORDER = base.SUBJECT_ORDER
SECOND_SUBJECTS = base.SECOND_SUBJECTS
LANGUAGE_SUBJECTS = base.LANGUAGE_SUBJECTS
SID = base.SID


def build():
    A = base.read_score_sheet(YC24 / "燕川高三宝一模入口总分成绩单 (3).xls")
    B = base.read_score_sheet(YC24 / "燕川高三期中总分成绩单 (3).xls")
    TROWS = base.read_teachers(base.YC26 / "教师列表.xlsx")
    print("源表：宝一模 %d / 高三期中 %d / 教师 %d" % (len(A), len(B), len(TROWS)))

    a_by_no = {r["no"]: r for r in A}
    b_by_no = {r["no"]: r for r in B}
    assert len(a_by_no) == len(A) and len(b_by_no) == len(B), "学号重复，需人工处理"

    # ---------------- 学生（按学号关联；当前名册取期中） ----------------
    students = []
    for b in B:
        a = a_by_no.get(b["no"])
        language, first, seconds, subjects = base.bundle_six(b["scores"])
        if not (language and first and len(seconds) == 2) and a:
            language, first, seconds, subjects = base.bundle_six(a["scores"])
        students.append({
            "id": b["no"], "studentNo": b["no"], "name": b["name"], "cls_no": b["cls_no"],
            "entry": a,
            "language": language, "first": first, "seconds": seconds, "subjects": subjects,
            "selection": "物理类" if first == "物理" else ("历史类" if first == "历史" else "—"),
        })
    entry_only = [r for r in A if r["no"] not in b_by_no]
    exit_only = [r for r in B if r["no"] not in a_by_no]

    # ---------------- 班级 ----------------
    numbers = sorted({s["cls_no"] for s in students} | {r["cls_no"] for r in A if r["cls_no"]})
    cid_of, hid_of = {}, {}
    cur_classes, hist_classes = [], []
    for index, number in enumerate(numbers, start=1):
        cid = "C%03d" % (CLASS_BASE + index - 1)
        hid = "H%03d" % (CLASS_BASE + index - 1)
        cid_of[number] = cid
        hid_of[number] = hid
        name = "%s%d班" % ("高三", number)
        cur_classes.append({"id": cid, "schoolId": SID, "gradeId": GRADE["id"], "name": name,
                            "homeroomTeacherId": None, "size": 0, "classNum": number})
        hist_classes.append({"id": hid, "schoolId": SID, "gradeId": GRADE["id"], "name": name,
                             "homeroomTeacherId": None, "size": 0, "classNum": number})
    for c in cur_classes:
        members = [s for s in students if s["cls_no"] == c["classNum"]]
        c["size"] = len(members)
        c["langExcluded"] = sum(1 for s in members if s["language"] in ("日语", "俄语"))
    for c in hist_classes:
        c["size"] = sum(1 for r in A if r["cls_no"] == c["classNum"])
        same = next((x for x in cur_classes if x["id"] == cid_of.get(c["classNum"])), None)
        c["langExcluded"] = same["langExcluded"] if same else 0

    # ---------------- 教师 / 任课 ----------------
    class_subjects = defaultdict(set)
    for s in students:
        b = b_by_no.get(s["id"])
        if not b:
            continue
        for subject in s["subjects"]:
            if b["scores"].get(subject) is not None:
                class_subjects[s["cls_no"]].add(subject)

    teachers, assignments = [], []
    homeroom_by_teacher = {}
    tseq, aseq = 0, 0
    registry = {}
    for rec in TROWS:
        if rec["grade"] != "2024级高三":
            continue
        if rec["duty"] != "班主任" and rec["course"] not in SUBJECT_ORDER:
            continue
        key = (rec["name"], rec["account"])
        item = registry.setdefault(key, {
            "name": rec["name"], "account": rec["account"],
            "duty": "", "courses": set(), "homeroom": set(), "pairs": [],
        })
        if rec["course"] in SUBJECT_ORDER:
            item["courses"].add(rec["course"])
        if rec["duty"] == "班主任":
            item["duty"] = "班主任"
            item["homeroom"].update(rec["classes"])
        elif rec["course"] in SUBJECT_ORDER:
            # 逐行配对：只按“这一行的课程 × 这一行的班级”建任课，避免多科目教师交叉污染
            for number in rec["classes"]:
                item["pairs"].append((rec["course"], number))

    covered = set()   # (subject, class_num) 已建任课

    for key, item in registry.items():
        tseq += 1
        tid = "T%03d" % (TEACHER_BASE + tseq - 1)
        subjects = sorted(item["courses"], key=lambda s: SUBJECT_ORDER.index(s))
        teachers.append({
            "id": tid, "schoolId": SID, "name": item["name"],
            "employeeNo": "YC%03d" % (43 + tseq),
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
        for subject, number in sorted(set(item["pairs"])):
            cid = cid_of.get(number)
            if not cid or subject not in class_subjects.get(number, set()):
                continue
            aseq += 1
            covered.add((subject, number))
            assignments.append({
                "id": "A%04d" % (ASSIGN_BASE + aseq - 1),
                "schoolId": SID, "classId": cid,
                "subject": subject, "teacherId": tid, "main": True,
            })

    # 日语：源表只有“日语班”分组、没有班级号；若该科仅一位教师，则补到所有有日语考生的班
    jp_teachers = [t for t in teachers if "日语" in t["subjects"]]
    if len(jp_teachers) == 1:
        jp_tid = jp_teachers[0]["id"]
        for number in sorted(n for n, subs in class_subjects.items() if "日语" in subs):
            if ("日语", number) in covered:
                continue
            cid = cid_of.get(number)
            if not cid:
                continue
            aseq += 1
            covered.add(("日语", number))
            assignments.append({
                "id": "A%04d" % (ASSIGN_BASE + aseq - 1),
                "schoolId": SID, "classId": cid,
                "subject": "日语", "teacherId": jp_tid, "main": True,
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

    # 化学任课断言：1–16 班主责教师必须与学校给定名单一致（2026-12-09 校方确认）
    CHEM_EXPECT = {
        1: "刘凤杰", 2: "程节", 3: "刘凤杰", 4: "罗亚", 5: "陈媛媛", 6: "张娟素",
        7: "陈朗昆", 8: "徐紫玥", 9: "程节", 10: "罗亚", 11: "贺岩", 12: "罗秀华",
        13: "陈媛媛", 14: "张娟素", 15: "陈朗昆", 16: "徐紫玥",
    }
    tname = {x["id"]: x["name"] for x in teachers}
    cnum = {c["id"]: c["classNum"] for c in cur_classes}
    chem_main = {}
    for item in assignments:
        if item["subject"] == "化学" and item["main"]:
            chem_main[cnum[item["classId"]]] = tname[item["teacherId"]]
    bad = {n: (CHEM_EXPECT.get(n), chem_main.get(n))
           for n in sorted(set(CHEM_EXPECT) | set(chem_main))
           if CHEM_EXPECT.get(n) != chem_main.get(n)}
    if bad:
        raise SystemExit("化学任课与学校名单不一致（班: 应为/实际）：%s" % bad)

    homeroom_of = {c["id"]: c["homeroomTeacherId"] for c in cur_classes}

    # ---------------- 学生对象 ----------------
    out_students, hist_students = [], []
    for s in students:
        cid = cid_of[s["cls_no"]]
        a = s["entry"]
        name = "%s%d班" % ("高三", s["cls_no"])
        base_obj = {
            "id": s["id"], "schoolId": SID, "gradeId": GRADE["id"],
            "studentNo": s["studentNo"], "name": s["name"], "gender": "—",
            "selection": s["selection"], "firstSubject": s["first"],
            "secondSubjects": s["seconds"], "language": s["language"] or "英语",
            "subjects": s["subjects"], "status": "在读",
            "homeroomTeacherId": homeroom_of.get(cid),
        }
        class_by_exam = {GRADE["exam_exit"]: cid}
        if a:
            class_by_exam[GRADE["exam_entry"]] = hid_of[a["cls_no"]]
        out_students.append(dict(base_obj, classId=cid, className=name, classByExam=class_by_exam))

    current_cid_by_no = {s["id"]: cid_of[s["cls_no"]] for s in students}
    for a in A:
        xname = "%s%d班" % ("高三", a["cls_no"])
        hist_students.append({
            "id": a["no"], "schoolId": SID, "gradeId": GRADE["id"],
            "studentNo": a["no"], "name": a["name"], "gender": "—",
            "selection": "—", "firstSubject": None, "secondSubjects": [],
            "language": "英语", "subjects": ["语文", "数学"], "status": "在读",
            "classId": hid_of[a["cls_no"]], "className": xname,
            "homeroomTeacherId": None,
            "classByExam": {GRADE["exam_entry"]: hid_of[a["cls_no"]],
                            GRADE["exam_exit"]: current_cid_by_no.get(a["no"])},
        })

    # ---------------- 成绩 ----------------
    class_subject_teacher = {}
    for item in assignments:
        if item["main"]:
            class_subject_teacher.setdefault((item["classId"], item["subject"]), item["teacherId"])
    exit_exam = GRADE["exam_exit"]
    scores = []

    def push(exam_id, sid, sno, name, cid, cname, subjects, source):
        for subject in subjects:
            value = source.get(subject)
            scores.append([
                exam_id, sid, sno, name, SID, cid, cname, subject, value, None,
                "正常" if value is not None else "缺考",
                class_subject_teacher.get((cid, subject)) if exam_id == exit_exam else None,
            ])

    by_no = {s["id"]: s for s in students}
    for a in A:
        cur = by_no.get(a["no"])
        subjects = cur["subjects"] if cur else base.bundle_six(a["scores"])[3]
        push(GRADE["exam_entry"], a["no"], a["no"], a["name"], hid_of[a["cls_no"]],
             "%s%d班" % ("高三", a["cls_no"]), subjects, a["scores"])
    for s in students:
        b = b_by_no[s["id"]]
        push(GRADE["exam_exit"], s["id"], s["studentNo"], s["name"], cid_of[s["cls_no"]],
             "%s%d班" % ("高三", s["cls_no"]), s["subjects"], b["scores"])

    # ---------------- 年级 / 版本 / 考试 / 批次 / 快照 ----------------
    grades = [{"id": GRADE["id"], "schoolId": SID, "name": GRADE["name"], "stage": "高中",
               "gradeLevel": "高三", "entryYear": 2024, "status": "在读", "dirty": False}]
    versions = [
        {"id": GRADE["ver_entry"], "schoolId": SID, "gradeId": GRADE["id"],
         "name": "宝一模（入口）", "status": "已停用", "date": "未标注", "publisher": "系统导入",
         "note": "宝一模成绩名单快照", "source": "导入生成", "current": False, "versionNo": 1},
        {"id": GRADE["ver_cur"], "schoolId": SID, "gradeId": GRADE["id"],
         "name": "高三期中（当前）", "status": "已保存", "date": "未标注", "publisher": "系统导入",
         "note": "高三期中当前班级、学生、班主任与科任", "source": "导入生成", "current": True, "versionNo": 2},
    ]
    exam_subjects = ["语文", "数学", "英语", "日语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"]
    exams = [
        {"id": "E15", "name": "燕川中学2024级宝一模（入口）", "date": "未标注", "type": "区统考",
         "stage": "高中", "gradeLevel": "高三", "status": "已发布", "schools": [SID],
         "schoolConfig": {SID: {"gradeId": GRADE["id"], "versionId": GRADE["ver_entry"], "gradeLabel": "2024级高三"}},
         "subjects": exam_subjects[:],
         "note": "入口考试：高三宝一模总分成绩单，6 科原始分"},
        {"id": "E16", "name": "燕川中学2024级高三期中（评价）", "date": "未标注", "type": "校内考试",
         "stage": "高中", "gradeLevel": "高三", "status": "已发布", "schools": [SID],
         "schoolConfig": {SID: {"gradeId": GRADE["id"], "versionId": GRADE["ver_cur"], "gradeLabel": "2024级高三"}},
         "subjects": exam_subjects[:],
         "note": "评价考试：高三期中总分成绩单，6 科原始分"},
    ]
    batches = []
    for exam, label in ((exams[0], "宝一模"), (exams[1], "高三期中")):
        count = sum(1 for row in scores if row[0] == exam["id"])
        batches.append({
            "id": "IMP-%s-%s" % (exam["id"], SID), "examId": exam["id"], "schoolId": SID,
            "schoolName": base.SHORT, "file": "%s_%s成绩.xls" % (base.SHORT, label),
            "target": "成绩", "rows": count, "success": count, "skipped": 0, "failed": 0,
            "status": "已入库", "confidence": 99, "user": "系统导入",
            "time": "2026-12-08 10:00" if exam["id"] == "E15" else "2026-12-08 10:10",
        })
    snapshots = {GRADE["ver_entry"]: {
        "classes": [c for c in hist_classes],
        "students": [s for s in hist_students],
    }}

    frag = {"grades": grades, "versions": versions, "classes": cur_classes,
            "historicalClasses": hist_classes, "students": out_students,
            "historicalStudents": hist_students, "teachers": teachers,
            "assignments": assignments, "exams": exams, "scores": scores,
            "importBatches": batches, "snapshots": snapshots}

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frag_yc2024.json").write_text(json.dumps(frag, ensure_ascii=False), encoding="utf-8")

    # ---------------- 校验摘要 ----------------
    sc = {}
    for row in scores:
        sc.setdefault((row[0], row[1]), {})[row[7]] = row[8]

    def complete(sid, exam):
        stu = next(x for x in out_students if x["id"] == sid)
        m = sc.get((exam, sid), {})
        return len(stu["subjects"]) == 6 and all(m.get(x) is not None for x in stu["subjects"])

    sample = [s for s in out_students if complete(s["id"], "E15") and complete(s["id"], "E16")]
    missing_homeroom = [c["name"] for c in cur_classes if not c["homeroomTeacherId"]]
    lines = [
        "frag_yc2024.json 生成",
        "年级 %d / 版本 %d / 班级 %d" % (len(grades), len(versions), len(cur_classes)),
        "学生 %d / 历史学生 %d（仅入口 %d / 仅出口 %d）"
        % (len(out_students), len(hist_students), len(entry_only), len(exit_only)),
        "教师 %d / 任课 %d / 考试 %d / 成绩 %d / 批次 %d"
        % (len(teachers), len(assignments), len(exams), len(scores), len(batches)),
        "两场六科齐全样本 %d（%s）" % (len(sample), dict(Counter(s["selection"] for s in sample))),
        "样本语种 %s" % dict(Counter(s["language"] for s in sample)),
        "缺班主任班级 %d %s" % (len(missing_homeroom), missing_homeroom[:6]),
        "任课覆盖 %s" % dict(Counter(item["subject"] for item in assignments)),
        "全缺考学生：一模 %d / 期中 %d"
        % (sum(1 for r in A if not r["scores"]), sum(1 for r in B if not r["scores"])),
        "文件大小 MB %.2f" % ((OUT / "frag_yc2024.json").stat().st_size / 1024 / 1024),
    ]
    text = "\n".join(lines)
    print(text)
    (OUT / "_yc2024_summary.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build()
