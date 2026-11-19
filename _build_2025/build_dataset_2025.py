#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 高中园2025级/ 的两场考试（高一期末=基准E1、高二期中=评价E2）
「物理类/历史类（赋分+剔除）」的联考整体-考生成绩-总分.xlsx，
以及 4 校任课.xlsx（过滤 2025级高二）生成新年级（2028届高二）数据集 dataset.js。

不覆盖 2024 级任何数据；输出到独立目录。

用法：
    python build_dataset_2025.py --source <高中园2025级> --renke <任课xlsx目录> --output <dataset.js>
"""
from __future__ import annotations
import argparse, json, os, re, glob
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

# ---------------------------------------------------------------------------
# 固定定义
# ---------------------------------------------------------------------------
SCHOOL_DEFS = [
    ("S01", "博雅高中", "深圳外国语学校博雅高中", "BYGZ", "byadmin"),
    ("S02", "弘知高中", "深圳外国语学校弘知高中", "HZGZ", "hzadmin"),
    ("S03", "理工高中", "深圳外国语学校理工高中", "LGGZ", "lgadmin"),
    ("S04", "致远高中", "深圳外国语学校致远高中", "ZYGZ", "zyadmin"),
]
SCHOOL_ID_BY_FULL = {full: sid for sid, _s, full, _c, _a in SCHOOL_DEFS}
SCHOOL_ID_BY_SHORT = {short: sid for sid, short, _f, _c, _a in SCHOOL_DEFS}

SUBJECT_ORDER = ["语文", "数学", "英语", "日语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"]
CORE_SUBJECTS = ["语文", "数学"]
LANGUAGE_SUBJECTS = ["英语", "日语", "俄语"]
FIRST_SUBJECTS = ["物理", "历史"]
SECOND_SUBJECTS = ["化学", "生物", "政治", "地理"]
RESELECT_SUBJECTS = set(SECOND_SUBJECTS)

# 任课表：11 科科目名（用于表头匹配）
ASSIGN_SUBJECTS = set(SUBJECT_ORDER)

# 班主任补正：致远高中（S04）2025级高二，依据《致远高二班主任及联系方式》图片。
# 源任课表里致远班主任为"甲,乙"双人名，且高二8班主班主任为"姚弘轶"，图片口径班主任为"赵梦瑶"。
HOMEROOM_FIXES = {
    "S04": {
        1: ("肖姚", "13243847853"),
        2: ("李教辉", "17327090759"),
        3: ("陈静", "13423833862"),
        4: ("朱煜升", "13243723455"),
        5: ("孙学敏", "13707207394"),
        6: ("陈超", "13632507428"),
        7: ("高翔", "13087326015"),
        8: ("赵梦瑶", "15937830797"),
        9: ("刘燕", "13970122396"),
        10: ("肖林山", "15979742248"),
        11: ("郭嘉欣", "19121700069"),
        12: ("邓敏", "17876251778"),
    }
}

# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------
def cell_str(value):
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

def class_number(raw):
    text = cell_str(raw)
    if not text:
        return None
    m = re.search(r"(\d+)\s*班", text)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)", text)
    return int(m.group(1)) if m else None

def school_id_from_name(name):
    for sid in SCHOOL_ID_BY_FULL:
        if sid in name:
            return SCHOOL_ID_BY_FULL[sid]
    for s in SCHOOL_ID_BY_SHORT:
        if s in name:
            return SCHOOL_ID_BY_SHORT[s]
    raise ValueError("无法识别学校：%s" % name)

# ---------------------------------------------------------------------------
# 任课表解析（openpyxl，过滤 2025级高二）
# ---------------------------------------------------------------------------
def parse_teacher_workbook(path: Path):
    """返回 [(class_num, homeroom, homeroom_account, [(subject, name, account)])]，
    仅保留 2025级高二 行。"""
    wb = openpyxl.load_workbook(str(path), data_only=True)
    sheet = wb.worksheets[0]

    header_row = None
    headers = []
    for row_idx in range(min(10, sheet.max_row)):
        values = [cell_str(cell.value) for cell in sheet[row_idx + 1]]
        c1 = values[1] if len(values) > 1 else ""
        c2 = values[2] if len(values) > 2 else ""
        if "班级" in c1 and "班主任" in c2 and "语文" in values:
            header_row = row_idx
            headers = values
            break
    if header_row is None:
        raise ValueError("任课表找不到表头：%s" % path.name)

    # 科目列：每个科目占两列（姓名、账号）
    subject_cols = [(idx, head) for idx, head in enumerate(headers) if head in ASSIGN_SUBJECTS]

    rows = []
    for row_idx in range(header_row + 1, sheet.max_row):
        values = [cell_str(cell.value) for cell in sheet[row_idx + 1]]
        if not any(values):
            continue
        grade = values[0] if len(values) > 0 else ""
        if "2025级" not in grade:
            continue  # 只保留 2025级高二
        number = class_number(values[1] if len(values) > 1 else "")
        if number is None:
            continue
        homeroom = values[2] if len(values) > 2 else ""
        homeroom_account = values[3] if len(values) > 3 else ""
        assignments = []
        for col, subject in subject_cols:
            name = values[col] if col < len(values) else ""
            account = values[col + 1] if col + 1 < len(values) else ""
            if not name or name in ("42", "懂你"):
                continue
            assignments.append({"subject": subject, "name": name, "account": account})
        rows.append({
            "class_num": number,
            "homeroom": homeroom,
            "homeroom_account": homeroom_account,
            "assignments": assignments,
        })
    return rows

def build_teacher_registry(school_id, rows):
    registry = {}

    def touch(name, account, subject=None, class_num=None, homeroom=False):
        if not name or name in ("42", "懂你"):
            return None
        key = (name, account or "")
        item = registry.setdefault(key, {
            "name": name, "account": account or "",
            "subjects": set(), "homeroom_classes": set(),
        })
        if subject:
            item["subjects"].add(subject)
        if subject and class_num is not None:
            item.setdefault("class_subjects", set()).add((class_num, subject))
        if homeroom and class_num is not None:
            item["homeroom_classes"].add(class_num)
        return key

    for row in rows:
        if row["homeroom"]:
            touch(row["homeroom"], row["homeroom_account"], class_num=row["class_num"], homeroom=True)
        for a in row["assignments"]:
            touch(a["name"], a["account"], subject=a["subject"], class_num=row["class_num"])

    teachers = []
    for key, item in registry.items():
        subjects = sorted(item["subjects"], key=lambda s: SUBJECT_ORDER.index(s) if s in SUBJECT_ORDER else 999)
        teachers.append({
            "schoolId": school_id,
            "name": item["name"],
            "account": item["account"],
            "subject": "、".join(subjects) if subjects else "未标注",
            "subjects": subjects,
            "homeroomClasses": sorted(item["homeroom_classes"]),
            "classSubjects": sorted(item.get("class_subjects", set()), key=lambda p: (p[0], SUBJECT_ORDER.index(p[1]) if p[1] in SUBJECT_ORDER else 999)),
        })
    teachers.sort(key=lambda t: (t["name"], t["account"]))
    return teachers

# ---------------------------------------------------------------------------
# 成绩解析（联考整体-考生成绩-总分.xlsx）
# ---------------------------------------------------------------------------
def parse_score_file(path: Path):
    """解析单个联考整体-考生成绩-总分.xlsx。
    返回 [{school, name, class, studentNo, selection(首选), seconds, language, subjects:{subject:{raw,assigned}}}]"""
    wb = openpyxl.load_workbook(str(path), data_only=True)
    sheet = wb.worksheets[0]

    top = [cell_str(c.value) for c in sheet[1]]
    sub = [cell_str(c.value) for c in sheet[2]]

    # 建组：subject -> {field: [col,...]}
    groups = []
    current = None
    for col in range(len(top)):
        if top[col]:
            current = {"subject": top[col], "cols": {}}
            groups.append(current)
        if current is not None:
            key = sub[col] or ("c%d" % col)
            current["cols"].setdefault(key, []).append(col)
    group_map = {g["subject"]: g for g in groups}

    def col_of(subject, *fields):
        g = group_map.get(subject)
        if not g:
            return None
        for f in fields:
            if f in g["cols"]:
                return g["cols"][f][0]
        return None

    rows = []
    for row_idx in range(2, sheet.max_row):
        values = [c.value for c in sheet[row_idx + 1]]
        if not any(cell_str(v) for v in values):
            continue
        school = cell_str(values[0])
        name = cell_str(values[6])
        cls = cell_str(values[5])
        studentNo = cell_str(values[1])
        xk = cell_str(values[7])   # 选考科目
        wy = cell_str(values[8])   # 外语类型
        if not school or not studentNo:
            continue

        # 选科解析
        first = None
        seconds = []
        if xk:
            c0 = xk[0]
            if c0 in FIRST_SUBJECTS:
                first = c0
            for c in xk[1:]:
                if c in SECOND_SUBJECTS:
                    seconds.append(c)
        language = wy if wy in LANGUAGE_SUBJECTS else None

        subjects = {}
        for subject in SUBJECT_ORDER:
            if subject == "总分":
                continue
            if subject in SECOND_SUBJECTS:
                raw_col = col_of(subject, "原始分", "得分")
                ass_col = col_of(subject, "赋分", "得分")
                raw = cell_num(values[raw_col]) if raw_col is not None else None
                assigned = cell_num(values[ass_col]) if ass_col is not None else None
            else:
                raw_col = col_of(subject, "得分", "原始分")
                raw = cell_num(values[raw_col]) if raw_col is not None else None
                assigned = None
            if raw is not None or assigned is not None:
                subjects[subject] = {"raw": raw, "assigned": assigned}

        # 首选/再选兜底：按本场实际有分的科目推导
        if first is None:
            for s in FIRST_SUBJECTS:
                if s in subjects and subjects[s].get("raw") is not None:
                    first = s
                    break
        if not seconds:
            for s in SECOND_SUBJECTS:
                if s in subjects and (subjects[s].get("raw") is not None or subjects[s].get("assigned") is not None):
                    seconds.append(s)
        if language is None:
            for s in LANGUAGE_SUBJECTS:
                if s in subjects and subjects[s].get("raw") is not None:
                    language = s
                    break

        rows.append({
            "school": school, "name": name, "class": cls, "studentNo": studentNo,
            "selection": first, "seconds": seconds, "language": language,
            "subjects": subjects,
        })
    return rows

def has_any_score(record):
    return any(v.get("raw") is not None or v.get("assigned") is not None for v in record.get("subjects", {}).values())

# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def build_dataset(source_dir: Path, renke_dir: Path):
    # 1. 任课表
    teacher_files = {
        "S01": renke_dir / "博雅任课.xlsx",
        "S02": renke_dir / "弘知任课.xlsx",
        "S03": renke_dir / "理工任课.xlsx",
        "S04": renke_dir / "致远任课.xlsx",
    }
    teacher_rows = {}
    for sid, p in teacher_files.items():
        if not p.exists():
            raise FileNotFoundError(p)
        teacher_rows[sid] = parse_teacher_workbook(p)

    # 班主任补正（按图片口径覆盖）：致远高中 2025级高二 1–12 班
    applied_homeroom = []
    for sid, fixes in HOMEROOM_FIXES.items():
        for row in teacher_rows.get(sid, []):
            if row["class_num"] in fixes:
                name, phone = fixes[row["class_num"]]
                row["homeroom"] = name
                row["homeroom_account"] = phone
                applied_homeroom.append("%s 高二%d班 班主任=%s" % (sid, row["class_num"], name))

    # 2. 成绩：定位两场考试的 物理类/历史类 联考整体文件
    exam_dirs = {}
    for ex in os.listdir(source_dir):
        ep = source_dir / ex
        if not ep.is_dir():
            continue
        if "高二" in ex and "期中" in ex:
            exam_dirs["E2"] = ep
        elif "高一" in ex and "期末" in ex:
            exam_dirs["E1"] = ep
    if "E1" not in exam_dirs or "E2" not in exam_dirs:
        raise RuntimeError("找不到高一期末/高二期中目录：%s" % exam_dirs)

    def load_exam(ep):
        rows = []
        for f in glob.glob(str(ep / "**" / "联考整体-考生成绩-总分.xlsx"), recursive=True):
            rel = f.replace(str(ep) + os.sep, "")
            if not ("物理类" in rel or "历史类" in rel):
                continue
            rows.extend(parse_score_file(Path(f)))
        return rows

    exam_rows = {"E1": load_exam(exam_dirs["E1"]), "E2": load_exam(exam_dirs["E2"])}

    # 3. 学校 / 年级
    schools = [{"id": sid, "name": short, "fullName": full, "code": code, "admin": admin, "enabled": True, "city": "深圳市"}
               for sid, short, full, code, admin in SCHOOL_DEFS]
    grades = [{"id": "G%d" % (i + 1), "schoolId": sid, "name": "2028届高二", "stage": "高中", "gradeLevel": "高二", "entryYear": 2025, "status": "在读", "dirty": False}
              for i, (sid, *_rest) in enumerate(SCHOOL_DEFS)]
    grade_by_school = {g["schoolId"]: g["id"] for g in grades}

    # 4. 班级
    current_classes = []
    historical_classes = []
    class_map = {}
    class_name_map = {}
    for exam_id, label in (("E2", "高二"), ("E1", "高一")):
        grouped = defaultdict(list)
        for row in exam_rows[exam_id]:
            try:
                sid = school_id_from_name(row["school"])
            except ValueError:
                continue
            number = class_number(row["class"])
            if number is None:
                continue
            grouped[(sid, number)].append(row)
        for (sid, number), students in sorted(grouped.items(), key=lambda it: (it[0][0], it[0][1])):
            prefix = "C" if exam_id == "E2" else "H"
            idx = len(current_classes if exam_id == "E2" else historical_classes) + 1
            class_id = "%s%03d" % (prefix, idx)
            display = "%s%d班" % (label, number)
            class_map[(exam_id, sid, number)] = class_id
            class_name_map[(exam_id, sid, number)] = display
            item = {"id": class_id, "schoolId": sid, "gradeId": grade_by_school[sid], "name": display,
                    "homeroomTeacherId": None, "size": len(students), "classNum": number}
            (current_classes if exam_id == "E2" else historical_classes).append(item)

    # 5. 教师
    all_teachers = []
    teacher_keys = {}
    for sid, rows in teacher_rows.items():
        registry = build_teacher_registry(sid, rows)
        prefix = {"S01": "BY", "S02": "HZ", "S03": "LG", "S04": "ZY"}[sid]
        for index, item in enumerate(registry, start=1):
            tid = "T%03d" % (len(all_teachers) + 1)
            teacher_keys[(sid, item["name"], item["account"])] = tid
            all_teachers.append({
                "id": tid, "schoolId": sid, "name": item["name"],
                "employeeNo": "%s%03d" % (prefix, index),
                "subject": item["subject"], "subjects": item["subjects"],
                "subjectGroup": "外语" if item["subject"] in LANGUAGE_SUBJECTS else "",
                "language": item["subject"] if item["subject"] in LANGUAGE_SUBJECTS else "",
                "homeroomClassId": None, "status": "在职", "account": item["account"],
            })

    current_class_by_school_class = {(c["schoolId"], c["classNum"]): c for c in current_classes}
    for teacher in all_teachers:
        sid = teacher["schoolId"]
        reg = next((t for t in build_teacher_registry(sid, teacher_rows[sid])
                    if t["name"] == teacher["name"] and t["account"] == teacher["account"]), None)
        if not reg:
            continue
        for number in reg["homeroomClasses"]:
            target = current_class_by_school_class.get((sid, number))
            if target:
                target["homeroomTeacherId"] = teacher["id"]
                teacher["homeroomClassId"] = target["id"]
                break

    # 6. 任课关系
    assignments = []
    for teacher in all_teachers:
        sid = teacher["schoolId"]
        reg = next((t for t in build_teacher_registry(sid, teacher_rows[sid])
                    if t["name"] == teacher["name"] and t["account"] == teacher["account"]), None)
        if not reg:
            continue
        for number, subject in reg["classSubjects"]:
            target = current_class_by_school_class.get((sid, number))
            if not target:
                continue
            assignments.append({"id": "A%04d" % (len(assignments) + 1), "schoolId": sid,
                                "classId": target["id"], "subject": subject, "teacherId": teacher["id"], "main": True})
    seen_assignment = set()
    for a in assignments:
        key = (a["classId"], a["subject"])
        if key in seen_assignment:
            a["main"] = False
        else:
            seen_assignment.add(key)

    # 7. 学生
    current_students = []
    historical_students = []
    all_numbers = sorted(set(r["studentNo"] for r in exam_rows["E1"]) | set(r["studentNo"] for r in exam_rows["E2"]))
    rows_by_no = {"E1": {r["studentNo"]: r for r in exam_rows["E1"]},
                  "E2": {r["studentNo"]: r for r in exam_rows["E2"]}}

    def bundle(record, fallback):
        language = (record or {}).get("language")
        language = language or (fallback or {}).get("language")
        first = (record or {}).get("selection")
        first = first or (fallback or {}).get("selection")
        seconds = (record or {}).get("seconds") or []
        if not seconds and fallback:
            seconds = (fallback or {}).get("seconds") or []
        subj = list(CORE_SUBJECTS)
        if language:
            subj.append(language)
        if first:
            subj.append(first)
        for s in SECOND_SUBJECTS:
            if s in seconds:
                subj.append(s)
        selection = "物理类" if first == "物理" else ("历史类" if first == "历史" else "—")
        return language, first, seconds, subj, selection

    for number in all_numbers:
        r1 = rows_by_no["E1"].get(number)
        r2 = rows_by_no["E2"].get(number)
        present = r2 or r1
        if not present:
            continue
        sid = school_id_from_name(present["school"])
        name = (r2 or r1)["name"]

        if r2:
            language, first, seconds, subj, selection = bundle(r2, r1)
            cn = class_number(r2["class"])
            cur_class = current_class_by_school_class.get((sid, cn))
            cid = cur_class["id"] if cur_class else None
            cname = cur_class["name"] if cur_class else r2["class"]
            homeroom_id = cur_class["homeroomTeacherId"] if cur_class else None
            class_by_exam = {"E2": cid}
            if r1:
                hn = class_number(r1["class"])
                class_by_exam["E1"] = class_map.get(("E1", sid, hn))
            current_students.append({"id": number, "schoolId": sid, "gradeId": grade_by_school[sid],
                                     "studentNo": number, "name": name, "gender": "—", "classId": cid,
                                     "className": cname, "selection": selection, "firstSubject": first,
                                     "secondSubjects": seconds, "language": language, "subjects": subj,
                                     "status": "在读", "homeroomTeacherId": homeroom_id, "classByExam": class_by_exam})
        if r1:
            language, first, seconds, subj, selection = bundle(r1, r2)
            cn = class_number(r1["class"])
            hid = class_map.get(("E1", sid, cn))
            hname = class_name_map.get(("E1", sid, cn), r1["class"])
            class_by_exam = {"E1": hid}
            if r2:
                cn2 = class_number(r2["class"])
                class_by_exam["E2"] = class_map.get(("E2", sid, cn2))
            historical_students.append({"id": number, "schoolId": sid, "gradeId": grade_by_school[sid],
                                        "studentNo": number, "name": name, "gender": "—", "classId": hid,
                                        "className": hname, "selection": selection, "firstSubject": first,
                                        "secondSubjects": seconds, "language": language, "subjects": subj,
                                        "status": "在读", "homeroomTeacherId": None, "classByExam": class_by_exam})

    # 8. 版本
    versions = []
    for index, (sid, *_rest) in enumerate(SCHOOL_DEFS):
        versions.append({"id": "V%d" % (index * 2 + 1), "schoolId": sid, "gradeId": grade_by_school[sid],
                         "name": "高一期末（分班后）", "status": "已停用", "date": "2026-07-10", "publisher": "系统导入",
                         "note": "高一期末成绩名单快照", "source": "导入生成", "current": False, "versionNo": 1})
        versions.append({"id": "V%d" % (index * 2 + 2), "schoolId": sid, "gradeId": grade_by_school[sid],
                         "name": "高二开学调整后", "status": "已保存", "date": "2026-09-01", "publisher": "系统导入",
                         "note": "高二当前班级、学生、班主任与科任", "source": "导入生成", "current": True, "versionNo": 2})

    # 9. 考试
    exams = [
        {"id": "E1", "name": "2025级高一期末联考（入口）", "date": "2026-07-10", "type": "联考", "stage": "高中",
         "gradeLevel": "高一", "status": "已发布", "schools": [sid for sid, *_ in SCHOOL_DEFS],
         "schoolConfig": {sid: {"gradeId": grade_by_school[sid], "versionId": "V%d" % (i * 2 + 1), "gradeLabel": "2025级高一"}
                          for i, (sid, *_rest) in enumerate(SCHOOL_DEFS)},
         "subjects": SUBJECT_ORDER[:], "note": "入口考试，使用高一期末赋分"},
        {"id": "E2", "name": "2025级高二期中联考（评价）", "date": "2026-11-10", "type": "联考", "stage": "高中",
         "gradeLevel": "高二", "status": "已发布", "schools": [sid for sid, *_ in SCHOOL_DEFS],
         "schoolConfig": {sid: {"gradeId": grade_by_school[sid], "versionId": "V%d" % (i * 2 + 2), "gradeLabel": "2028届高二"}
                          for i, (sid, *_rest) in enumerate(SCHOOL_DEFS)},
         "subjects": SUBJECT_ORDER[:], "note": "评价考试，使用高二期中赋分"},
    ]

    # 10. 成绩记录
    scores = []
    for exam_id in ("E1", "E2"):
        for row in exam_rows[exam_id]:
            number = row["studentNo"]
            sid = school_id_from_name(row["school"])
            cn = class_number(row["class"])
            class_id = class_map.get((exam_id, sid, cn))
            class_name = class_name_map.get((exam_id, sid, cn), row["class"])
            other = rows_by_no["E2" if exam_id == "E1" else "E1"].get(number)
            if not has_any_score(row) and not (other and has_any_score(other)):
                continue
            language = row["language"] or (other or {}).get("language")
            first = row["selection"] or (other or {}).get("selection")
            seconds = row["seconds"] or (other or {}).get("seconds") or []
            subj = list(CORE_SUBJECTS)
            if language:
                subj.append(language)
            if first:
                subj.append(first)
            for s in SECOND_SUBJECTS:
                if s in seconds:
                    subj.append(s)
            for subject in subj:
                v = row["subjects"].get(subject, {})
                raw = v.get("raw")
                assigned = v.get("assigned") if subject in RESELECT_SUBJECTS else None
                status = "正常" if (raw is not None or assigned is not None) else "缺考"
                teacher_id = None
                if exam_id == "E2" and class_id:
                    hit = next((a for a in assignments if a["classId"] == class_id and a["subject"] == subject and a["main"]), None)
                    teacher_id = hit["teacherId"] if hit else None
                scores.append([exam_id, number, number, row["name"], sid, class_id, class_name, subject, raw, assigned, status, teacher_id])

    # 11. 导入批次
    import_batches = []
    for exam_id, label in (("E1", "高一期末"), ("E2", "高二期中")):
        for index, (sid, short, *_rest) in enumerate(SCHOOL_DEFS):
            count = sum(1 for r in exam_rows[exam_id] if school_id_from_name(r["school"]) == sid)
            import_batches.append({"id": "IMP-%s-%s" % (exam_id, sid), "examId": exam_id, "schoolId": sid,
                                   "schoolName": short, "file": "%s_%s成绩（赋分）.xlsx" % (short, label),
                                   "target": "成绩", "rows": count, "success": count, "skipped": 0, "failed": 0,
                                   "status": "已入库", "confidence": 99, "user": "系统导入",
                                   "time": "2026-07-10 18:00" if exam_id == "E1" else "2026-11-10 18:00"})

    for teacher in all_teachers:
        teacher.pop("account", None)

    # 12. 快照
    v1_snapshots = {}
    for index, (sid, *_rest) in enumerate(SCHOOL_DEFS):
        v1_snapshots["V%d" % (index * 2 + 1)] = {
            "classes": [c for c in historical_classes if c["schoolId"] == sid],
            "students": [s for s in historical_students if s["schoolId"] == sid],
        }

    dataset = {
        "meta": {
            "generatedAt": "2026-11-17", "phase": "evaluation", "confidential": True,
            "note": "2025级（2028届高二）内部数据，含真实学生姓名/学号，请勿公开传播。",
            "corrections": applied_homeroom,
            "counts": {
                "schools": len(schools), "grades": len(grades), "versions": len(versions),
                "currentClasses": len(current_classes), "historicalClasses": len(historical_classes),
                "currentStudents": len(current_students), "historicalStudents": len(historical_students),
                "teachers": len(all_teachers), "assignments": len(assignments),
                "exams": len(exams), "scoreRecords": len(scores), "importBatches": len(import_batches),
            },
            "subjects": SUBJECT_ORDER,
        },
        "schools": schools, "grades": grades, "versions": versions,
        "classes": current_classes, "students": current_students,
        "teachers": all_teachers, "assignments": assignments,
        "exams": exams, "scores": scores, "importBatches": import_batches,
        "snapshots": v1_snapshots,
    }
    return dataset, exam_rows

# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=r"E:\1-xiangmmu\43-shenwai\高中园2025级")
    ap.add_argument("--renke", default=r"E:\1-xiangmmu\43-shenwai\_build_2025\tmp_xls")
    ap.add_argument("--output", default=r"E:\1-xiangmmu\43-shenwai\_build_2025\prototype\assets\js\mock\dataset.js")
    ap.add_argument("--log", default=r"E:\1-xiangmmu\43-shenwai\_build_2025\_build_summary.txt")
    args = ap.parse_args()

    dataset, exam_rows = build_dataset(Path(args.source), Path(args.renke))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    text = ("/* 2025级（2028届高二）数据 · 由 build_dataset_2025.py 生成，请勿手工修改。\n"
            " * 基准=高一期末(E1)、评价=高二期中(E2)；分数用赋分+剔除最终得分。\n"
            " * 内部数据，含真实姓名/学号，请勿公开传播。\n */\n"
            "window.DATASET = " + json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + ";\n")
    output.write_text(text, encoding="utf-8")

    # 汇总日志
    lines = []
    lines.append("输出: %s" % output)
    lines.append("大小MB: %.2f" % (output.stat().st_size / 1024 / 1024))
    lines.append("counts: %s" % json.dumps(dataset["meta"]["counts"], ensure_ascii=False))
    s1 = {r["studentNo"] for r in exam_rows["E1"]}
    s2 = {r["studentNo"] for r in exam_rows["E2"]}
    lines.append("高一学生数=%d 高二学生数=%d 交集=%d 仅高一=%d 仅高二=%d" % (len(s1), len(s2), len(s1 & s2), len(s1 - s2), len(s2 - s1)))
    lines.append("E1科目样本(化学): %s" % json.dumps(Counter([str(r["subjects"].get("化学",{}).get("assigned")) for r in exam_rows["E1"][:5]]), ensure_ascii=False))
    # 缺教师
    missing = [a for a in dataset["assignments"] if not a["teacherId"]]
    lines.append("assignments缺教师数=%d" % len(missing))
    Path(args.log).write_text("\n".join(lines), encoding="utf-8")
    print("build ok; wrote", len(lines), "log lines")

if __name__ == "__main__":
    main()
