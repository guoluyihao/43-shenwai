#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 2025级 数据集（_build_2025 里生成的）按错开 ID 并入原 2024级 dataset.js，
生成"两年级并存"的 dataset.js，写到原版原型位置。

ID 错开规则（2025级）：
  年级  G1-G4  -> G5-G8
  版本  V1-V8  -> V9-V16
  班级  Cnnn   -> C(nnn+100)；历史 Hnnn -> H(nnn+100)
  教师  Tnnn   -> T(nnn+300)
  任课  Annnn  -> A(nnnn+1000)
  考试  E1/E2  -> E3/E4
  快照  V1/V3/V5/V7 -> V9/V11/V13/V15
"""
import json, re, sys
from pathlib import Path

OLD = r"E:\1-xiangmmu\43-shenwai\_build_2025\backup_original\mock_dataset.js"  # 纯 2024 级（备份）
NEW = r"E:\1-xiangmmu\43-shenwai\_build_2025\prototype\assets\js\mock\dataset.js"
OUT = r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\dataset.js"  # 合并后写回原版位置

def load(p):
    txt = Path(p).read_text(encoding="utf-8")
    return json.loads(txt[txt.index("{"):txt.rindex("}") + 1])

def shift_grade(gid):
    return "G%d" % (int(re.search(r"\d+", gid).group()) + 4)

def shift_version(vid):
    return "V%d" % (int(re.search(r"\d+", vid).group()) + 8)

def shift_class(cid):
    m = re.match(r"([CH])(\d+)", cid)
    return "%s%03d" % (m.group(1), int(m.group(2)) + 100)

def shift_teacher(tid):
    return "T%03d" % (int(re.search(r"\d+", tid).group()) + 300)

def shift_assignment(aid):
    return "A%04d" % (int(re.search(r"\d+", aid).group()) + 1000)

def shift_exam(eid):
    return {"E1": "E3", "E2": "E4"}.get(eid, eid)

def remap_teacher_or_none(v):
    return shift_teacher(v) if v else v

def shift_student(s):
    s = dict(s)
    s["gradeId"] = shift_grade(s.get("gradeId", ""))
    if s.get("classId"):
        s["classId"] = shift_class(s["classId"])
    if s.get("classByExam"):
        s["classByExam"] = {shift_exam(k): (shift_class(v) if v else v) for k, v in s["classByExam"].items()}
    s["homeroomTeacherId"] = remap_teacher_or_none(s.get("homeroomTeacherId"))
    return s

def shift_class_obj(c):
    c = dict(c)
    c["id"] = shift_class(c["id"])
    c["gradeId"] = shift_grade(c.get("gradeId", ""))
    c["homeroomTeacherId"] = remap_teacher_or_none(c.get("homeroomTeacherId"))
    return c

def main():
    old = load(OLD)
    new = load(NEW)

    # ---- 对 2025级(new) 做 ID 错开 ----
    n_grades = [dict(g, id=shift_grade(g["id"])) for g in new["grades"]]
    n_versions = [dict(v, id=shift_version(v["id"]), gradeId=shift_grade(v["gradeId"])) for v in new["versions"]]
    n_classes = [shift_class_obj(c) for c in new["classes"]]
    n_students = [shift_student(s) for s in new["students"]]
    n_teachers = [dict(t, id=shift_teacher(t["id"])) for t in new["teachers"]]
    n_assignments = [dict(a, id=shift_assignment(a["id"]), classId=shift_class(a["classId"]),
                          teacherId=remap_teacher_or_none(a.get("teacherId"))) for a in new["assignments"]]
    n_exams = []
    for e in new["exams"]:
        e = dict(e)
        e["id"] = shift_exam(e["id"])
        cfg = {}
        for sid, c in e.get("schoolConfig", {}).items():
            c = dict(c)
            c["versionId"] = shift_version(c["versionId"])
            if c.get("gradeId"):
                c["gradeId"] = shift_grade(c["gradeId"])
            cfg[sid] = c
        e["schoolConfig"] = cfg
        n_exams.append(e)

    n_scores = []
    for row in new["scores"]:
        r = list(row)
        r[0] = shift_exam(r[0])          # examId
        if r[5]:
            r[5] = shift_class(r[5])     # classId
        r[11] = remap_teacher_or_none(r[11])  # teacherId
        n_scores.append(r)

    n_batches = [dict(b, id=("IMP-" + shift_exam(b["examId"]) + "-" + b["schoolId"]),
                       examId=shift_exam(b["examId"])) for b in new["importBatches"]]

    n_snapshots = {}
    for k, snap in new.get("snapshots", {}).items():
        nk = shift_version(k)
        n_snapshots[nk] = {
            "classes": [shift_class_obj(c) for c in snap.get("classes", [])],
            "students": [shift_student(s) for s in snap.get("students", [])],
        }

    # ---- 合并 ----
    combined = {
        "meta": {
            "generatedAt": "2026-11-17",
            "phase": "evaluation",
            "confidential": True,
            "note": "高中园四校两年级并存：2024级（2027届高三）+ 2025级（2028届高二）。内部数据，含真实姓名/学号，请勿公开传播。",
            "corrections": old["meta"].get("corrections", []) + new["meta"].get("corrections", []),
            "counts": {
                "schools": len(old["schools"]),
                "grades": len(old["grades"]) + len(n_grades),
                "versions": len(old["versions"]) + len(n_versions),
                "currentClasses": len(old["classes"]) + len(n_classes),
                "historicalClasses": sum(len(v.get("classes", [])) for v in old.get("snapshots", {}).values()) + sum(len(v.get("classes", [])) for v in n_snapshots.values()),
                "currentStudents": len(old["students"]) + len(n_students),
                "historicalStudents": sum(len(v.get("students", [])) for v in old.get("snapshots", {}).values()) + sum(len(v.get("students", [])) for v in n_snapshots.values()),
                "teachers": len(old["teachers"]) + len(n_teachers),
                "assignments": len(old["assignments"]) + len(n_assignments),
                "exams": len(old["exams"]) + len(n_exams),
                "scoreRecords": len(old["scores"]) + len(n_scores),
                "importBatches": len(old["importBatches"]) + len(n_batches),
            },
            "subjects": old["meta"]["subjects"],
        },
        "schools": old["schools"],
        "grades": old["grades"] + n_grades,
        "versions": old["versions"] + n_versions,
        "classes": old["classes"] + n_classes,
        "students": old["students"] + n_students,
        "teachers": old["teachers"] + n_teachers,
        "assignments": old["assignments"] + n_assignments,
        "exams": old["exams"] + n_exams,
        "scores": old["scores"] + n_scores,
        "importBatches": old["importBatches"] + n_batches,
        "snapshots": dict(old.get("snapshots", {}), **n_snapshots),
    }

    text = ("/* 高中园四校两年级并存数据（2024级 + 2025级）· 由 merge_dataset.py 生成。\n"
            " * 内部数据，含真实姓名/学号，请勿公开传播。\n */\n"
            "window.DATASET = " + json.dumps(combined, ensure_ascii=False, separators=(",", ":")) + ";\n")
    Path(OUT).write_text(text, encoding="utf-8")

    # 校验：ID 无重复
    def check_dup(label, items, key):
        keys = [it[key] for it in items]
        dup = len(keys) - len(set(keys))
        print("%s: %d 个, 重复=%d" % (label, len(keys), dup))
    check_dup("grades", combined["grades"], "id")
    check_dup("versions", combined["versions"], "id")
    check_dup("classes", combined["classes"], "id")
    check_dup("students", combined["students"], "id")
    check_dup("teachers", combined["teachers"], "id")
    check_dup("assignments", combined["assignments"], "id")
    check_dup("exams", combined["exams"], "id")
    print("counts:", json.dumps(combined["meta"]["counts"], ensure_ascii=False))
    print("exams:", [(e["id"], e["name"]) for e in combined["exams"]])
    print("grades:", [(g["id"], g["name"], g["schoolId"]) for g in combined["grades"]])

if __name__ == "__main__":
    main()
