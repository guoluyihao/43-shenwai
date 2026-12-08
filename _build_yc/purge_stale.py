#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一次性清理：移除 2026-12-08 误用 E13/E14 编号写入的燕川 2024 级考试（已改用 E15/E16）。

只删除“schools 里含 S05”的 E13/E14 考试及其 S05 成绩/批次，不会碰 _build_2024 写入的
高中园 E13（其 schools 为 S01–S04）。
"""
import json
from pathlib import Path

PROTO = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\dataset.js")
SID = "S05"
STALE = ("E13", "E14")


def load(path):
    text = path.read_text(encoding="utf-8")
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def main():
    d = load(PROTO)
    drop = [e["id"] for e in d["exams"] if e["id"] in STALE and SID in (e.get("schools") or [])]
    if not drop:
        print("无需清理：未发现燕川的 E13/E14")
        return
    d["exams"] = [e for e in d["exams"] if e["id"] not in drop]
    d["scores"] = [r for r in d["scores"] if not (r[0] in drop and r[4] == SID)]
    d["importBatches"] = [b for b in d["importBatches"] if not (b.get("examId") in drop and b.get("schoolId") == SID)]
    d["meta"]["counts"]["exams"] = len(d["exams"])
    d["meta"]["counts"]["scoreRecords"] = len(d["scores"])
    d["meta"]["counts"]["importBatches"] = len(d["importBatches"])
    header = ("/* 五校并存数据（高中园四校 × 三学年 + 燕川中学 × 三届）· 由 _build_yc 合并生成。\n"
              " * 内部分析数据，含真实姓名/学号，请勿公开传播。\n */\n")
    PROTO.write_text(header + "window.DATASET = " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n",
                     encoding="utf-8")
    print("已清理燕川的", drop, "→ exams", len(d["exams"]), "scores", len(d["scores"]))


if __name__ == "__main__":
    main()
