# -*- coding: utf-8 -*-
"""
2024级（2027届高三）新增考试 E13：深外高中园高三期中考跨校考试
- 入口：E1 2024级高二期末联考（已存在）
- 评价：E13 2024级高三期中考（跨校考试）（本脚本写入）
用法：
  python _build_2024/build_exam_2024.py            # 只体检，不写文件
  python _build_2024/build_exam_2024.py --write    # 备份后写入 dataset.js
"""
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "value-added-evaluation-system-v3.1" / "prototype" / "assets" / "js" / "mock" / "dataset.js"
BACKUP = ROOT / "_build_2024" / "backup"
SRC_PHYS = ROOT / "高中园2024级" / "深外高中园高三期中考跨校考试学生成绩物理.xls"
SRC_HIST = ROOT / "高中园2024级" / "深外高中园高三期中历史类跨校考试学生成绩.xls"

EXAM_ID = "E13"
EXAM_NAME = "2024级高三期中考（跨校考试）"
EXAM_DATE = "未标注"
IMPORT_TIME = "2026-12-07 21:40"

SUBJECTS = ["语文", "数学", "英语", "日语", "俄语", "物理", "化学", "生物", "历史", "政治", "地理"]
ASSIGNED = {"化学", "生物", "政治", "地理"}

MISSING = {"", "-", "—", "–", "缺", "缺考", "无", "nan", "NaN", "None"}


def num(v):
    if v is None:
        return None
    if isinstance(v, float) and pd.isna(v):
        return None
    s = str(v).strip()
    if s in MISSING:
        return None
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def load_dataset():
    text = DATASET.read_text(encoding="utf-8")
    json_text = text[text.index("=") + 1:].rstrip().rstrip(";")
    return json.loads(json_text)


def parse_sheet(path):
    df = pd.read_excel(path, header=None)
    r0 = df.iloc[0].ffill()
    r1 = df.iloc[1]
    col = {}
    for i in range(df.shape[1]):
        subj = str(r0[i]).strip()
        field = str(r1[i]).strip()
        if subj in ("nan", "") or field in ("nan", ""):
            continue
        col.setdefault(subj, {})[field] = i
    body = df.iloc[2:]
    rows = []
    for _, r in body.iterrows():
        school = str(r[0]).strip()
        if "深圳外国语" not in school:
            continue
        rec = {
            "school": school,
            "name": str(r[1]).strip(),
            "className": str(r[2]).strip(),
            "studentNo": str(r[3]).strip(),
            "subjects": {},
            "total": {"raw": None, "assigned": None},
        }
        if "总分" in col:
            rec["total"]["raw"] = num(r[col["总分"]["原始分"]])
            rec["total"]["assigned"] = num(r[col["总分"]["赋分"]])
        for subj, fields in col.items():
            if subj in ("学校", "姓名", "班级", "学号", "考号", "学籍号", "总分"):
                continue
            item = {"raw": None, "assigned": None}
            if "得分" in fields:
                item["raw"] = num(r[fields["得分"]])
            if "原始分" in fields:
                item["raw"] = num(r[fields["原始分"]])
            if "赋分" in fields:
                item["assigned"] = num(r[fields["赋分"]])
            rec["subjects"][subj] = item
        rows.append(rec)
    return rows


def class_num(name):
    m = re.search(r"(\d+)", str(name))
    return int(m.group(1)) if m else None


def main(write=False):
    d = load_dataset()
    schools = {s["fullName"]: s for s in d["schools"]}
    students = d["students"]

    grade_ids = {"G1", "G2", "G3", "G4"}  # 2024级（2027届高三）
    by_no = {}
    for s in students:
        if s["gradeId"] in grade_ids:
            by_no.setdefault(s["studentNo"], []).append(s)
    dup = {k: v for k, v in by_no.items() if len(v) > 1}
    print(f"[学生] 2024级学生 {sum(len(v) for v in by_no.values())} 人，学号去重后 {len(by_no)} 个，重号 {len(dup)} 组")

    cls_map = {}
    for c in d["classes"]:
        if c["gradeId"] not in grade_ids:
            continue
        n = class_num(c["name"])
        if n is not None:
            cls_map[(c["schoolId"], n)] = c
    print(f"[班级] 2024级当前班级 {len(cls_map)} 个")

    rows = parse_sheet(SRC_PHYS) + parse_sheet(SRC_HIST)
    print(f"[源表] 记录 {len(rows)} 条（物理 {len(parse_sheet(SRC_PHYS))} / 历史 {len(parse_sheet(SRC_HIST))}）")

    # E1 / E2 现有成绩（用于教师归属与样本预估）
    sc = d["scores"]
    e1 = defaultdict(dict)
    e2 = defaultdict(dict)
    for r in sc:
        if r[0] == "E1":
            e1[r[1]][r[7]] = r
        elif r[0] == "E2":
            e2[r[1]][r[7]] = r

    asg = {}
    for a in d["assignments"]:
        asg[(a["classId"], a["subject"])] = a.get("teacherId")

    st = Counter()
    by_school = Counter()
    new_scores = []
    unmapped = []
    no_class = []
    subj_diff = []
    sel_diff = []
    total_bad = []
    incomplete_examples = []
    added_ids = set()

    for rec in rows:
        st["源表行"] += 1
        sid = rec["studentNo"]
        stu = by_no.get(sid, [None])[0] if sid in by_no else None
        if stu is None:
            unmapped.append(rec)
            st["未匹配到学生"] += 1
            continue
        if stu["studentNo"] != sid:
            st["学号非主键"] += 1
        school_id = schools[rec["school"]]["id"]
        if stu["schoolId"] != school_id:
            st["学校不一致"] += 1
        cn = class_num(rec["className"])
        cls = cls_map.get((school_id, cn))
        if cls is None:
            no_class.append((sid, rec["school"], rec["className"]))
            st["班级未映射"] += 1
            continue
        if cls["id"] != stu["classId"]:
            st["班级与当前班级不同"] += 1

        # 选科一致性
        file_subs = [s for s in rec["subjects"] if rec["subjects"][s]["raw"] is not None]
        stu_subs = list(stu.get("subjects") or [])
        if set(file_subs) != set(stu_subs):
            sel_diff.append((sid, stu["name"], rec["studentNo"], stu.get("selection"), sorted(stu_subs), sorted(file_subs)))
            st["选科集合不一致"] += 1
        if len(file_subs) != len(stu_subs):
            st["科目数不一致"] += 1

        # 总分校验（6 科原始分之和）
        if len(file_subs) == 6 and rec["total"]["raw"] is not None:
            s6 = sum(rec["subjects"][s]["raw"] for s in file_subs)
            if abs(s6 - rec["total"]["raw"]) > 0.02:
                total_bad.append((sid, rec["total"]["raw"], round(s6, 2)))
                st["总分与分科之和不符"] += 1

        cls_name = cls["name"]
        cls_id = cls["id"]
        if "E13" not in stu.setdefault("classByExam", {}):
            st["classByExam 新增"] += 1
        stu["classByExam"]["E13"] = cls_id

        # 生成成绩记录：只写该生 6 科；缺考也写一条
        for subj in stu_subs or file_subs:
            item = rec["subjects"].get(subj, {"raw": None, "assigned": None})
            raw = item["raw"]
            assigned = item["assigned"] if subj in ASSIGNED else None
            status = "正常" if raw is not None else "缺考"
            if status == "缺考":
                st["缺考记录"] += 1
            teacher = (e2.get(sid, {}).get(subj) or [None] * 12)[11] if e2.get(sid, {}).get(subj) else asg.get((cls_id, subj))
            new_scores.append([EXAM_ID, sid, sid, stu["name"], school_id, cls_id, cls_name, subj,
                               raw, assigned, status, teacher])
            added_ids.add(sid)
        by_school[school_id] += 1
        st["入算学生"] += 1

    print("\n== 体检 ==")
    for k, v in st.items():
        print(f"  {k}: {v}")
    print("  各校（源表）：", {k: v for k, v in sorted(by_school.items())})
    if unmapped:
        print("  未匹配学生示例：", [(x["studentNo"], x["name"], x["school"]) for x in unmapped[:8]])
    if no_class:
        print("  班级未映射示例：", no_class[:8])
    if sel_diff:
        print("  选科不一致示例：", sel_diff[:6])
    if total_bad:
        print("  总分不符示例：", total_bad[:5])
    print(f"  将写入成绩记录 {len(new_scores)} 条，涉及学生 {len(added_ids)} 人")

    # 样本预估：E1 与 E13 均 6 科正常
    e13 = defaultdict(dict)
    for r in new_scores:
        e13[r[1]][r[7]] = r

    both6 = 0
    for sid, stu in ((s["studentNo"], s) for s in students if s["gradeId"] in grade_ids):
        subs = stu.get("subjects") or []
        if len(subs) != 6:
            continue
        ok = True
        for s in subs:
            a = e1.get(sid, {}).get(s)
            b = e13.get(sid, {}).get(s)
            if not (a and b and a[10] == "正常" and b[10] == "正常" and a[8] is not None and b[8] is not None):
                ok = False
                break
        if ok:
            both6 += 1
    print(f"[预估] 双向 6 科完整可入算：{both6} 人")

    if not write:
        print("\n（dry-run，未写文件；加 --write 生效）")
        return

    # ---- 写入 dataset.js ----
    BACKUP.mkdir(parents=True, exist_ok=True)
    bak = BACKUP / "dataset.before_E13.js"
    if not bak.exists():
        shutil.copy2(DATASET, bak)
        print(f"[备份] {bak.name}")

    d["scores"] = [r for r in d["scores"] if r[0] != EXAM_ID] + new_scores
    d["importBatches"] = [b for b in d["importBatches"] if b.get("examId") != EXAM_ID]
    d["exams"] = [e for e in d["exams"] if e["id"] != EXAM_ID]

    template = next(e for e in d["exams"] if e["id"] == "E2")
    exam = json.loads(json.dumps(template))
    exam.update({
        "id": EXAM_ID,
        "name": EXAM_NAME,
        "date": EXAM_DATE,
        "note": "评价考试之三：深外高中园高三期中考跨校考试；物理/历史用原始分，化学/生物/政治/地理用源表赋分",
    })
    d["exams"].append(exam)

    for school_id in ["S04", "S01", "S02", "S03"]:
        if school_id not in by_school:
            continue
        d["importBatches"].append({
            "id": f"IMP-{EXAM_ID}-{school_id}",
            "examId": EXAM_ID,
            "schoolId": school_id,
            "schoolName": schools_by_id(d, school_id)["name"],
            "file": f"{schools_by_id(d, school_id)['name']}_高三期中考跨校考试（原始分+赋分）.xls",
            "target": "成绩",
            "rows": by_school[school_id],
            "success": by_school[school_id],
            "skipped": 0,
            "failed": 0,
            "status": "已入库",
            "confidence": 99,
            "user": "系统导入",
            "time": IMPORT_TIME,
        })

    # 学校统一排序：致远 → 博雅 → 弘知 → 理工 → 燕川
    order = ["S04", "S01", "S02", "S03", "S05"]
    d["schools"].sort(key=lambda s: order.index(s["id"]))
    for e in d["exams"]:
        if e.get("schools"):
            e["schools"].sort(key=lambda sid: order.index(sid) if sid in order else 99)

    counts = d["meta"]["counts"]
    counts["exams"] = len(d["exams"])
    counts["scoreRecords"] = len(d["scores"])
    counts["importBatches"] = len(d["importBatches"])
    note = f"{EXAM_NAME}：源表 2466 人（物理类 1789 / 历史类 677），学号匹配基准 E1；物理/历史原始分、四门再选源表赋分"
    if note not in d["meta"]["corrections"]:
        d["meta"]["corrections"].append(note)

    header = (
        "/* 五校并存数据（高中园四校 × 三学年 + 燕川中学 × 两年级）· 由 _build_yc 合并生成。\n"
        " * 燕川：2025级 高二上→高二下期中（6 科原始分，物理类/历史类分组）；\n"
        " *       2026级 中考→高一期中（仅语数英 3 科）。\n"
        " * 2024级：新增 E13 高三期中考跨校考试（_build_2024/build_exam_2024.py 写入）。\n"
        " * 内部数据，含真实姓名/学号，请勿公开传播。\n"
        " */\n"
    )
    DATASET.write_text(header + "window.DATASET = " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n",
                       encoding="utf-8")
    print(f"[写入] dataset.js：exams={counts['exams']} scores={counts['scoreRecords']} batches={counts['importBatches']}")


def schools_by_id(d, sid):
    return next(s for s in d["schools"] if s["id"] == sid)


if __name__ == "__main__":
    main("--write" in sys.argv)
