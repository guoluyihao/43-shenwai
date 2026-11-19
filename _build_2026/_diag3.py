# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_roster_2026 as B
from collections import Counter
zks = {sid: B.parse_zk_file(p, sh) for sid, (p, sh) in B.ZK_SPEC.items()}
allrec = [(sid, z) for sid, lst in zks.items() for z in lst]
none = [(sid, z["name"], z["total"]) for sid, z in allrec if z["total"] is None]
print("中考记录总数:", len(allrec))
print("总分为空记录数:", len(none))
for x in none: print("   ", B.SID2SHORT[x[0]], x[1], x[2])
print("有总分:", len(allrec) - len(none))
