#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 frag_yc.json 并入 v3.1 原型 dataset.js（五校并存，幂等）。"""
import json
import re
import shutil
from pathlib import Path

PROTO = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\dataset.js")
FRAGS = [Path(r"E:\1-xiangmmu\43-shenwai\_build_yc\out\frag_yc.json"),
         Path(r"E:\1-xiangmmu\43-shenwai\_build_yc\out\frag_yc2024.json")]
BACKUP = Path(r"E:\1-xiangmmu\43-shenwai\_build_yc\out\dataset.before_yc.js")

SID = "S05"
YC_EXAMS = ("E9", "E10", "E11", "E12", "E15", "E16")
YC_VERSIONS = ("V25", "V26", "V27", "V28", "V29", "V30")


def load(path):
    text = path.read_text(encoding="utf-8")
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def main():
    old = load(PROTO)
    if not BACKUP.exists():
        shutil.copyfile(PROTO, BACKUP)

    new = json.loads(FRAGS[0].read_text(encoding="utf-8"))
    new2024 = json.loads(FRAGS[1].read_text(encoding="utf-8"))

    # 幂等：先剔除已存在的燕川记录（含 2024 级）
    old["grades"] = [x for x in old["grades"] if x.get("schoolId") != SID]
    old["versions"] = [x for x in old["versions"] if x.get("schoolId") != SID]
    old["classes"] = [x for x in old["classes"] if x.get("schoolId") != SID]
    old["students"] = [x for x in old["students"] if x.get("schoolId") != SID]
    old["teachers"] = [x for x in old["teachers"] if x.get("schoolId") != SID]
    old["assignments"] = [x for x in old["assignments"] if x.get("schoolId") != SID]
    old["exams"] = [x for x in old["exams"] if x["id"] not in YC_EXAMS]
    old["scores"] = [r for r in old["scores"] if r[0] not in YC_EXAMS and r[4] != SID]
    old["importBatches"] = [b for b in old["importBatches"] if b.get("schoolId") != SID]
    for key in YC_VERSIONS:
        old.get("snapshots", {}).pop(key, None)

    combined = {
        "meta": dict(old["meta"]),
        "schools": old["schools"],
        "grades": old["grades"] + new["grades"] + new2024["grades"],
        "versions": old["versions"] + new["versions"] + new2024["versions"],
        "classes": old["classes"] + new["classes"] + new2024["classes"],
        "students": old["students"] + new["students"] + new2024["students"],
        "teachers": old["teachers"] + new["teachers"] + new2024["teachers"],
        "assignments": old["assignments"] + new["assignments"] + new2024["assignments"],
        "exams": old["exams"] + new["exams"] + new2024["exams"],
        "scores": old["scores"] + new["scores"] + new2024["scores"],
        "importBatches": old["importBatches"] + new["importBatches"] + new2024["importBatches"],
        "snapshots": dict(old.get("snapshots", {}), **new["snapshots"], **new2024["snapshots"]),
    }

    # 学校表补 S05（保留原有四校顺序），并统一按编号排序
    if not any(s.get("id") == SID for s in combined["schools"]):
        combined["schools"].append({
            "id": SID, "name": "燕川中学", "fullName": "深圳市燕川中学",
            "code": "YCGZ", "admin": "ycadmin", "enabled": True, "city": "深圳市",
        })
    ORDER = ["S04", "S01", "S02", "S03", "S05"]
    combined["schools"].sort(key=lambda s: ORDER.index(s["id"]) if s["id"] in ORDER else 99)

    # 燕川年级按 高三 → 高二 → 高一 排列；其余学校年级顺序不变
    s05_grades = sorted([g for g in combined["grades"] if g.get("schoolId") == SID],
                        key=lambda g: int(g.get("entryYear") or 0))
    combined["grades"] = [g for g in combined["grades"] if g.get("schoolId") != SID] + s05_grades

    combined["meta"]["generatedAt"] = "2026-12-08"
    combined["meta"]["note"] = (
        "高中园四校三学年（2024级/2025级/2026级）+ 燕川中学三届（2024级高三/2025级高二/2026级高一）。"
        "内部数据，含真实姓名/学号，请勿公开传播。"
    )
    corrections = [c for c in old["meta"].get("corrections", [])]
    corrections += [
        "燕川中学：2025级入口=2025-2026学年第二学期高一期末（2026-07-10）、评价=2026-2027学年第一学期高二期中（2026-11-10）",
        "燕川中学：2025级两场考试学号被重新编排（1117 人同人不同号），按姓名关联；仅入口 9 人、仅出口 3 人",
        "燕川中学：2025级无赋分，6 科（语数英+物理/历史+2 再选）全部用原始分；俄语（A卷）并入俄语",
        "燕川中学：2026级只比对语文/数学/英语三科，其余六科本轮不入库",
        "燕川中学：2026级中考无学号，按姓名唯一匹配 1097/1113；重名 3 组（张皓轩、李思琪、李紫涵）未匹配",
        "燕川中学：2024级两场学号一致按学号关联（1061 人）；21班期中仅 1 人有成绩，按缺考剔除并在报告注明",
        "燕川中学：2024级含日语考生 35 人、俄语 9 人；考试日期源表未标注，统一记“未标注”",
    ]
    combined["meta"]["corrections"] = corrections
    combined["meta"]["counts"] = {
        "schools": len(combined["schools"]),
        "grades": len(combined["grades"]),
        "versions": len(combined["versions"]),
        "currentClasses": len(combined["classes"]),
        "historicalClasses": sum(len(v.get("classes", [])) for v in combined["snapshots"].values()),
        "currentStudents": len(combined["students"]),
        "historicalStudents": sum(len(v.get("students", [])) for v in combined["snapshots"].values()),
        "teachers": len(combined["teachers"]),
        "assignments": len(combined["assignments"]),
        "exams": len(combined["exams"]),
        "scoreRecords": len(combined["scores"]),
        "importBatches": len(combined["importBatches"]),
    }

    # 唯一性校验
    for key, label in (("grades", "id"), ("versions", "id"), ("classes", "id"),
                       ("students", "id"), ("teachers", "id"), ("assignments", "id"),
                       ("exams", "id"), ("schools", "id")):
        keys = [x[label] for x in combined[key]]
        dup = len(keys) - len(set(keys))
        print("%-12s n=%-6d 重复=%d" % (key, len(keys), dup))
        if dup:
            dup_keys = sorted({k for k in keys if keys.count(k) > 1})
            raise SystemExit("ID 重复: %s %s" % (key, dup_keys[:8]))

    header = ("/* 五校并存数据（高中园四校 × 三学年 + 燕川中学 × 三届）· 由 _build_yc 合并生成。\n"
              " * 燕川：2024级 宝一模→高三期中（6 科原始分）；2025级 高二上→高二下期中（6 科原始分）；\n"
              " *       2026级 中考→高一期中（仅语数英 3 科）。\n"
              " * 内部数据，含真实姓名/学号，请勿公开传播。\n */\n")
    text = header + "window.DATASET = " + json.dumps(combined, ensure_ascii=False, separators=(",", ":")) + ";\n"
    PROTO.write_text(text, encoding="utf-8")

    print("counts:", json.dumps(combined["meta"]["counts"], ensure_ascii=False))
    print("size MB: %.2f" % (PROTO.stat().st_size / 1024 / 1024))
    print("schools:", [(s["id"], s["name"]) for s in combined["schools"]])
    print("燕川 grades:", [(g["id"], g["name"]) for g in combined["grades"] if g.get("schoolId") == SID])
    print("燕川 exams:", [(e["id"], e["name"], e["subjects"]) for e in combined["exams"] if e["id"] in YC_EXAMS])


if __name__ == "__main__":
    main()
