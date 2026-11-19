# -*- coding: utf-8 -*-
import sys, json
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
CALC5 = B.CALC5
py5 = {}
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
    if not z:
        continue
    if m["lang"] != "英语":
        continue
    if not all(m["score"].get(x) is not None for x in CALC5):
        continue
    if not all(z.get({"语文":"yw","数学":"sx","英语":"yy","历史":"ls","政治":"df"}[x]) is not None for x in CALC5):
        continue
    py5[m["studentNo"]] = m
print("Python 五科可入算: %d" % len(py5))

t3 = json.loads(open(r"E:\1-xiangmmu\43-shenwai\_build_2026\out\t3_totals.json", encoding="utf-8").read())
sysids = {x["id"] for lst in t3.values() for x in lst}
print("系统入算: %d" % len(sysids))
only_sys = sysids - set(py5)
only_py = set(py5) - sysids
print("仅系统: %d" % len(only_sys))
for sid_ in only_sys:
    m = next((x for x in mids if x["studentNo"] == sid_), None)
    print("   ", B.SID2SHORT[m["sid"]], sid_, m["name"], m["cls"], "lang=", m["lang"],
          "英语=", m["score"].get("英语"), "语=", m["score"].get("语文"),
          "政=", m["score"].get("政治"), "历=", m["score"].get("历史"), "数=", m["score"].get("数学"))
print("仅Python: %d %s" % (len(only_py), list(only_py)[:5]))
