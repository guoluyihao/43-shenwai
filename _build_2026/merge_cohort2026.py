#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 frag2026.json 并入 v3.1 原型 dataset.js（三学年并存）。"""
import json
from pathlib import Path

PROTO = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\dataset.js")
FRAG = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\out\frag2026.json")
BACKUP = Path(r"E:\1-xiangmmu\43-shenwai\_build_2026\out\dataset.before2026.js")


def load(p):
    txt = p.read_text(encoding="utf-8")
    return json.loads(txt[txt.index("{"): txt.rindex("}") + 1])


def main():
    old = load(PROTO)
    if not BACKUP.exists():
        BACKUP.write_text(PROTO.read_text(encoding="utf-8"), encoding="utf-8")

    new = json.loads(FRAG.read_text(encoding="utf-8"))
    # 幂等：先剔除已存在的 2026级 片段（重跑时不重复）
    old["grades"] = [g for g in old["grades"] if g["id"] not in ("G9", "G10", "G11", "G12")]
    old["versions"] = [v for v in old["versions"] if int(v["id"][1:]) <= 16]
    old["classes"] = [c for c in old["classes"] if int(c["id"][1:]) <= 200]
    old["students"] = [s for s in old["students"] if s.get("gradeId") not in ("G9", "G10", "G11", "G12")]
    old["teachers"] = [t for t in old["teachers"] if int(t["id"][1:]) <= 500]
    old["assignments"] = [a for a in old["assignments"] if int(a["id"][1:]) <= 2000]
    old["exams"] = [e for e in old["exams"] if e["id"] not in ("E5", "E6")]
    old["scores"] = [r for r in old["scores"] if r[0] not in ("E5", "E6")]
    old["importBatches"] = [b for b in old["importBatches"] if b["examId"] not in ("E5", "E6")]
    for k in list(old.get("snapshots", {}).keys()):
        if k in ("V17", "V18", "V19", "V20", "V21", "V22", "V23", "V24"):
            del old["snapshots"][k]

    combined = {
        "meta": dict(old["meta"]),
        "schools": old["schools"],
        "grades": old["grades"] + new["grades"],
        "versions": old["versions"] + new["versions"],
        "classes": old["classes"] + new["classes"],
        "students": old["students"] + new["students"],
        "teachers": old["teachers"] + new["teachers"],
        "assignments": old["assignments"] + new["assignments"],
        "exams": old["exams"] + new["exams"],
        "scores": old["scores"] + new["scores"],
        "importBatches": old["importBatches"] + new["importBatches"],
        "snapshots": dict(old.get("snapshots", {}), **new["snapshots"]),
    }
    combined["meta"]["generatedAt"] = "2026-11-18"
    combined["meta"]["note"] = ("高中园四校三学年并存：2024级（2027届高三）+ 2025级（2028届高二）"
                               "+ 2026级（2029届高一）。内部数据，含真实姓名/学号，请勿公开传播。")
    combined["meta"]["corrections"] = old["meta"].get("corrections", []) + [
        "2026级：博雅/理工 11 组重名，按《中考成绩匹配异常》考生号对应关系回填",
        "2026级：参与计算科目为语文/数学/英语/历史/政治，中考侧道德与法治计为政治",
        "2026级：日语/俄语考生无中考对应语种成绩，不进入总分样本",
    ]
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
                       ("students", "id"), ("teachers", "id"), ("assignments", "id"), ("exams", "id")):
        keys = [x[label] for x in combined[key]]
        dup = len(keys) - len(set(keys))
        print("%-12s n=%-6d 重复=%d" % (key, len(keys), dup))
        if dup:
            raise SystemExit("ID 重复: %s" % key)

    text = ("/* 高中园四校三学年并存数据（2024级 + 2025级 + 2026级）· 由 _build_2026 生成。\n"
            " * 2026级：入口=中考五科（E5），评价=高一期中（E6）；参与计算语数英历政五科。\n"
            " * 内部数据，含真实姓名/学号，请勿公开传播。\n */\n"
            "window.DATASET = " + json.dumps(combined, ensure_ascii=False, separators=(",", ":")) + ";\n")
    PROTO.write_text(text, encoding="utf-8")

    print("counts:", json.dumps(combined["meta"]["counts"], ensure_ascii=False))
    print("size MB: %.2f" % (PROTO.stat().st_size / 1024 / 1024))
    print("exams:", [(e["id"], e["name"]) for e in combined["exams"]])
    print("grades:", [(g["id"], g["schoolId"], g["name"]) for g in combined["grades"]])


if __name__ == "__main__":
    main()
