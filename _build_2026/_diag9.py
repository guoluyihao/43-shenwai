# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_cohort2026 as B
from collections import Counter
mids = B.parse_midterm()
targets = {"2026110154","2026110354","2026110125","2026110349","2026110336"}
print("%-12s %-8s %-4s %-4s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s" % (
  "学号","姓名","班","语种","语文","数学","英语","日语","俄语","物理","化学","生物","政治","历史"))
for m in mids:
    if m["studentNo"] in targets:
        sc = m["score"]
        print("%-12s %-8s %-4s %-4s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s" % (
          m["studentNo"], m["name"], m["cls"], m["lang"],
          sc.get("语文"), sc.get("数学"), sc.get("英语"), sc.get("日语"), sc.get("俄语"),
          sc.get("物理"), sc.get("化学"), sc.get("生物"), sc.get("政治"), sc.get("历史")))
print()
print("全域统计：期中同时有英语和日语分的人数 =", sum(1 for m in mids if m["score"].get("英语") is not None and m["score"].get("日语") is not None))
print("期中 lang=日语 但有英语分的人数 =", sum(1 for m in mids if m["lang"]=="日语" and m["score"].get("英语") is not None))
print("期中 lang=俄语 但有英语分的人数 =", sum(1 for m in mids if m["lang"]=="俄语" and m["score"].get("英语") is not None))
print("期中 lang=英语 但有日语分的人数 =", sum(1 for m in mids if m["lang"]=="英语" and m["score"].get("日语") is not None))
print()
print("语种分布:", dict(Counter(m["lang"] for m in mids)))
print("有英语分的人数:", sum(1 for m in mids if m["score"].get("英语") is not None))
