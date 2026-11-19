#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测算新口径：语文/数学/英语/历史/道德与法治(政治)；去掉物化、体育、生物、地理。"""
import sys
from collections import Counter
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_roster_2026 as B

mids = B.parse_midterm()
zks = {sid: B.parse_zk_file(p, sh) for sid, (p, sh) in B.ZK_SPEC.items()}

match = {}
for sid, _s, _f in B.SCHOOLS:
    zmap = {}
    for z in zks[sid]:
        zmap.setdefault(z["name"], []).append(z)
    for m in mids:
        if m["sid"] != sid:
            continue
        c = zmap.get(m["name"], [])
        if len(c) == 1:
            match[m["studentNo"]] = c[0]


def has(m, subs, lang):
    sc = m["score"]
    if any(sc.get(x) is None for x in subs):
        return False
    if lang == "english":
        return m["lang"] == "英语" and sc.get("英语") is not None
    return m["lang"] is not None and sc.get(m["lang"]) is not None


NEW = ["语文", "数学", "历史", "政治"]
print("## 新口径样本（期中：语/数/历/政治 + 外语）")
for label, lang in (("外语=仅英语语种", "english"), ("外语=本人语种(含日俄)", "own")):
    ok = [m for m in mids if has(m, NEW, lang)]
    mt = [m for m in ok if m["studentNo"] in match and match[m["studentNo"]]["total"] is not None]
    print("   %-22s 期中齐全=%-5d 有中考=%-5d 可入算=%-5d" % (label, len(ok), len([m for m in ok if m["studentNo"] in match]), len(mt)))
    print("        分学校:", dict(Counter(B.SID2SHORT[m["sid"]] for m in mt)))

print()
print("## 各科缺失（全体3259）")
for s_ in ["语文", "数学", "历史", "政治", "生物", "地理", "物理", "化学"]:
    print("   %s: %d" % (s_, sum(1 for m in mids if m["score"].get(s_) is None)))

# 道法 <-> 政治 可比性
pairs = []
for m in mids:
    z = match.get(m["studentNo"])
    if not z or z["total"] is None:
        continue
    a, b = z["df"], m["score"].get("政治")
    if a is not None and b is not None:
        pairs.append((a, b, z["total"], m["score"]["总分"]))
print()
print("## 道德与法治(中考) ↔ 政治(期中) 可比性, n=%d" % len(pairs))


def pearson(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy) if sx and sy else None


print("   r(道法, 政治) = %.3f" % pearson([p[0] for p in pairs], [p[1] for p in pairs]))
print("   r(道法, 中考总分) = %.3f" % pearson([p[0] for p in pairs], [p[2] for p in pairs]))
print("   r(政治, 期中总分) = %.3f" % pearson([p[1] for p in pairs], [p[3] for p in pairs]))
for other, k in (("语文", "语文"), ("历史", "历史"), ("数学", "数学"), ("英语", "英语")):
    p2 = [(match[m["studentNo"]], m) for m in mids if m["studentNo"] in match and match[m["studentNo"]]["total"] is not None]
    zkkey = {"语文": "yw", "数学": "sx", "英语": "yy", "历史": "ls"}[other]
    xs = [z[zkkey] for z, mm in p2 if z[zkkey] is not None and mm["score"].get(k) is not None]
    ys = [mm["score"][k] for z, mm in p2 if z[zkkey] is not None and mm["score"].get(k) is not None]
    print("   r(%s中考, %s期中) = %.3f  (n=%d)" % (other, k, pearson(xs, ys), len(xs)))

# 若 中考合计=5科之和 vs 官方原总分，两种入口的排名差异
print()
print("## 若按“5科之和”做中考入口，与原中考总分的位次一致性")
sub = [(z["yw"] + z["sx"] + z["yy"] + z["ls"] + z["df"], z["total"])
       for m in mids if m["studentNo"] in match
       for z in [match[m["studentNo"]]]
       if all(z[k] is not None for k in ("yw", "sx", "yy", "ls", "df"))]
print("   n=%d  r(5科和, 官方总分) = %.4f" % (len(sub), pearson([a for a, b in sub], [b for a, b in sub])))
print("   5科和范围: %s ~ %s ；官方总分范围: %s ~ %s" % (
    min(a for a, b in sub), max(a for a, b in sub), min(b for a, b in sub), max(b for a, b in sub)))
