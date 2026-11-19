#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测算：若"参与计算科目"收窄，入算样本会变成多少。只读分析，不改交付物。"""
import sys
from collections import Counter
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_roster_2026 as B

mids = B.parse_midterm()
zks = {sid: B.parse_zk_file(p, sh) for sid, (p, sh) in B.ZK_SPEC.items()}

# 重建唯一姓名匹配（与构建脚本同规则）
match = {}
amb = {}
for sid, _s, _f in B.SCHOOLS:
    zmap = {}
    for z in zks[sid]:
        zmap.setdefault(z["name"], []).append(z)
    for m in mids:
        if m["sid"] != sid:
            continue
        cand = zmap.get(m["name"], [])
        if len(cand) == 1:
            match[m["studentNo"]] = cand[0]
        else:
            amb[m["studentNo"]] = len(cand)

def has(m, subs, lang="own"):
    sc = m["score"]
    for x in subs:
        if sc.get(x) is None:
            return False
    if lang == "english":
        return m["lang"] == "英语" and sc.get("英语") is not None
    if lang == "own":
        return m["lang"] is not None and sc.get(m["lang"]) is not None
    return True

OPTS = [
    ("A 语+数+历（3科）",                       ["语文", "数学", "历史"], "none"),
    ("B 语+数+历+物化（4项）",                    ["语文", "数学", "历史", "物理", "化学"], "none"),
    ("C 语+数+历+物化+外语(英语语种)（5项）",       ["语文", "数学", "历史", "物理", "化学"], "english"),
    ("D 语+数+历+外语(英语语种)（4科）",            ["语文", "数学", "历史"], "english"),
    ("E 九科齐全（现行，对照）",                   ["语文", "数学", "物理", "化学", "生物", "政治", "历史", "地理"], "own"),
]
print("%-34s %8s %8s %8s %8s" % ("科目口径", "期中齐全", "有中考", "可入算", "较3148"))
for label, subs, lang in OPTS:
    ok = [m for m in mids if has(m, subs, lang)]
    mt = [m for m in ok if m["studentNo"] in match and match[m["studentNo"]]["total"] is not None]
    print("%-34s %8d %8d %8d %+8d" % (label, len(ok), len([m for m in ok if m["studentNo"] in match]),
                                      len(mt), len(mt) - 3148))

print()
print("各校在 C 口径下的入算：", dict(Counter(B.SID2SHORT[m["sid"]] for m in mids
      if m["studentNo"] in match and has(m, ["语文", "数学", "历史", "物理", "化学"], "english"))))

# 期中各科缺失分布（这决定收窄口径能救回多少人）
print()
print("期中单科缺失人数（全体 3259）:")
for sub in ["语文", "数学", "物理", "化学", "生物", "政治", "历史", "地理"]:
    print("   %s: %d" % (sub, sum(1 for m in mids if m["score"].get(sub) is None)))
print("   外语(全日/俄): %d" % sum(1 for m in mids if m["lang"] and m["lang"] != "英语" and m["score"].get(m["lang"]) is None))
print("   外语(英语): %d" % sum(1 for m in mids if m["score"].get("英语") is None))

# 现行 84 名 E4 缺的是哪些科（看收窄能救回多少）
e4 = [m for m in mids if not m["complete"]]
print()
print("现行 E4 共 %d 人，其缺失科目组合 TOP:" % len(e4))
combos = Counter("、".join(sorted(m["missing"])) for m in e4)
for k, v in combos.most_common(10):
    print("   %-40s %d" % (k, v))
