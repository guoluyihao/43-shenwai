# -*- coding: utf-8 -*-
import sys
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
extra = []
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
    ok_mid = m["lang"] == "英语" and all(m["score"].get(x) is not None for x in CALC5)
    has5 = all(z.get({"语文":"yw","数学":"sx","英语":"yy","历史":"ls","政治":"df"}[x]) is not None for x in CALC5)
    has_total = z.get("total") is not None
    if ok_mid and has5 and not has_total:
        extra.append((B.SID2SHORT[sid], m["studentNo"], m["name"], m["cls"], z.get("total"),
                      dict(Counter({k: (v is not None) for k, v in z.items() if k in ("yw","sx","yy","ls","df")}))))
print("五科齐全但中考总分为空的学生: %d" % len(extra))
for e in extra:
    print("   ", e)
