# -*- coding: utf-8 -*-
import sys, math
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_cohort2026 as B
from collections import Counter

mids = B.parse_midterm()
zks = B.parse_zk()
mapping = B.parse_mapping()
kh_index = {}
for sid, lst in zks.items():
    for z in lst:
        if z["kh"]:
            kh_index[(sid, z["kh"])] = z

matched = []
for m in mids:
    sid = m["sid"]
    z = None
    kh = mapping.get(m["studentNo"])
    if kh and (sid, kh) in kh_index:
        z = kh_index[(sid, kh)]
    else:
        same = [x for x in zks.get(sid, []) if x["name"] == m["name"]]
        if len(same) == 1:
            z = same[0]
    m["zk"] = z
    if z:
        matched.append(m)

print("期中名册 %d ；中考匹配 %d ；未匹配 %d" % (len(mids), len(matched), len(mids) - len(matched)))

# 期中总分一致性：总分 vs 九科之和
bad = ok = 0
for m in mids:
    sc = m["score"]
    t = sc.get("总分")
    if t is None:
        continue
    s9 = sum((sc.get(x) or 0) for x in ["语文","数学","物理","化学","生物","政治","历史","地理"]) \
         + sum((sc.get(l) or 0) for l in ("英语","日语","俄语"))
    miss = [x for x in ["语文","数学","物理","化学","生物","政治","历史","地理"] if sc.get(x) is None]
    if not miss:
        if abs(s9 - t) < 0.02: ok += 1
        else: bad += 1
print("九科齐全者：总分=九科之和 ok=%d 不一致=%d" % (ok, bad))

has_mid_total = [m for m in mids if (m["score"].get("总分") or 0) > 0]
both = [m for m in matched if (m["score"].get("总分") or 0) > 0 and m["zk"].get("total") is not None]
print()
print("有期中总分 %d ；两试都有总分 %d" % (len(has_mid_total), len(both)))
print("分学校:", dict(Counter(B.SID2SHORT[m["sid"]] for m in both)))
print("其中语种:", dict(Counter(m["lang"] for m in both)))

def pearson(xs, ys):
    n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
    sx=math.sqrt(sum((x-mx)**2 for x in xs)); sy=math.sqrt(sum((y-my)**2 for y in ys))
    return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/(sx*sy) if sx and sy else None

xs = [m["zk"]["total"] for m in both]
ys = [m["score"]["总分"] for m in both]
print()
print("中考总分: n=%d 均值=%.2f sd=%.2f 范围=%.0f~%.0f" % (len(xs), sum(xs)/len(xs), (sum((x-sum(xs)/len(xs))**2 for x in xs)/(len(xs)-1))**0.5, min(xs), max(xs)))
print("期中总分: n=%d 均值=%.2f sd=%.2f 范围=%.2f~%.2f" % (len(ys), sum(ys)/len(ys), (sum((y-sum(ys)/len(ys))**2 for y in ys)/(len(ys)-1))**0.5, min(ys), max(ys)))
print("r(中考总分, 期中总分) = %.4f" % pearson(xs, ys))

# 五科口径对比
both5 = [m for m in both if m["lang"] == "英语" and all(m["score"].get(x) is not None for x in B.CALC5)]
print()
print("对照：五科口径可入算 %d ；总分口径 %d ；多出 %d" % (len(both5), len(both), len(both) - len(both5)))
diff = [m for m in both if m not in both5]
print("总分口径多出来的构成（语种）:", dict(Counter(m["lang"] for m in diff)))
print("其中五科齐全但语种非英语:", sum(1 for m in diff if m["lang"] != "英语" and all(m["score"].get(x) is not None for x in B.CALC5)))
