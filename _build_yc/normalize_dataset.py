#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dataset.js 归一化：考试按编号排序、学校按约定顺序、统一文件头。

可重复执行，不改变任何记录内容。
"""
import json
import re
from pathlib import Path

PROTO = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\dataset.js")
ORDER = ["S04", "S01", "S02", "S03", "S05"]

HEADER = (
    "/* 五校并存数据（高中园四校 × 三学年 + 燕川中学 × 三届）· 由 _build_yc / _build_2024 合并生成。\n"
    " * 高中园：E13 为 2024 级高三期中考（跨校考试），由 _build_2024/build_exam_2024.py 写入。\n"
    " * 燕川：2024级 E15 宝一模→E16 高三期中（6 科原始分）；\n"
    " *       2025级 E9 高二上→E10 高二下期中（6 科原始分）；\n"
    " *       2026级 E11 中考→E12 高一期中（仅语数英）。\n"
    " * 内部数据，含真实姓名/学号，请勿公开传播。\n"
    " */\n"
)


def num_id(value):
    match = re.search(r"(\d+)$", str(value))
    return int(match.group(1)) if match else 10 ** 6


def main():
    text = PROTO.read_text(encoding="utf-8")
    d = json.loads(text[text.index("{"): text.rindex("}") + 1])

    before_exams = [e["id"] for e in d["exams"]]
    d["exams"].sort(key=lambda e: num_id(e["id"]))
    d["schools"].sort(key=lambda s: ORDER.index(s["id"]) if s["id"] in ORDER else 99)
    d["meta"]["counts"]["exams"] = len(d["exams"])
    d["meta"]["counts"]["scoreRecords"] = len(d["scores"])
    d["meta"]["counts"]["importBatches"] = len(d["importBatches"])

    PROTO.write_text(HEADER + "window.DATASET = " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n",
                     encoding="utf-8")
    print("exams:", before_exams, "->", [e["id"] for e in d["exams"]])
    print("schools:", [s["id"] for s in d["schools"]])
    print("counts:", json.dumps(d["meta"]["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
