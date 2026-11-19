# -*- coding: utf-8 -*-
import sys, math
sys.path.insert(0, r"E:\1-xiangmmu\43-shenwai\_build_2026")
import build_cohort2026 as B
from collections import Counter, defaultdict

mids = B.parse_midterm(); zks = B.parse_zk(); mapping = B.parse_mapping()
kh = {(sid, z["kh"]): z for sid, lst in zks.items() for z in lst if z["kh"]}
rows = []
for m in mids:
    sid = m["sid"]; z = None
    k = mapping.get(m["studentNo"])
    if k and (sid, k) in kh: z = kh[(sid, k)]
    else:
        same = [x for x in zks.get(sid, []) if x["name"] == m["name"]]
        if len(same) == 1: z = same[0]
    if not z or z.get("total") is None: continue
    t = m["score"].get("总分")
    if not t or t <= 0: continue
    rows.append({"sid": sid, "cls": m["cls"], "no": m["studentNo"], "name": m["name"],
                 "lang": m["lang"], "e": z["total"], "x": t})
print("样本 %d" % len(rows))

def stat(v):
    n=len(v); m=sum(v)/n
    return m, math.sqrt(sum((x-m)**2 for x in v)/(n-1))

def grade(z):
    for i,b in enumerate([1.75,1.25,0.75,0.25,-0.25,-0.75,-1.25,-1.75]):
        if z > b: return i+1
    return 9

def applyz(key, pre):
    vals=[r[key] for r in rows]; m,sd=stat(vals); mx=max(vals)
    for r in rows:
        z = 3.1 if r[key]==mx else (r[key]-m)/sd
        r[pre]=max(-3.1,min(3.1,z)); r[pre+"g"]=grade(r[pre])
    return m, sd
me, sde = applyz("e","ez"); mx, sdx = applyz("x","xz")
print("入口均值=%.2f sd=%.2f | 出口均值=%.2f sd=%.2f" % (me,sde,mx,sdx))

W=[90,80,70,60,50,40,30,20,10]
def judge(dz):
    if abs(dz)<=0.25: return "保持",0
    if dz>0.25: return "进步", 1+int((dz-0.25)//0.5)
    return "退步", -(1+int((abs(dz)-0.25)//0.5))

for r in rows:
    dz = r["xz"]-r["ez"]; r["dz"]=dz
    r["st"], r["lv"] = judge(dz)

def agg(rs):
    n=len(rs); k=p=d=0; ks=ps=ds=0
    for r in rs:
        if r["st"]=="保持": k+=1; ks+=max(0,W[r["ezg"]-1]-10)
        elif r["st"]=="进步": p+=1; ps+=sum(W[g-1] for g in range(r["ezg"]-1, max(0,r["ezg"]-1-r["lv"]), -1))
        else:
            d+=1; lv=abs(r["lv"])
            ds+=sum(100-W[g-1] for g in range(r["ezg"]+1, min(9,r["ezg"]+lv)+1))
    rate=(ks/n + 2*ps/n)/((ds/n + 1)*1.5) if n else 0
    mean=sum(r["dz"] for r in rs)/n if n else 0
    return dict(n=n, keep=k, prog=p, decl=d, keepR=k/n if n else 0, progR=p/n if n else 0,
                declR=d/n if n else 0, meanDZ=mean, rate=round(rate,2))

print()
print("%-8s %5s %7s %7s %7s %7s %9s %7s" % ("学校","n","保持率","进步率","退步率","平均ΔZ","相对进步率","ΔZsd"))
for sid, _sn, _fn, _c, _a in B.SCHOOLS:
    rs=[r for r in rows if r["sid"]==sid]; a=agg(rs)
    sd=math.sqrt(sum((r["dz"]-a["meanDZ"])**2 for r in rs)/(len(rs)-1))
    print("%-8s %5d %6.1f%% %6.1f%% %6.1f%% %+7.3f %9.2f %7.3f" % (
        B.SID2SHORT[sid], a["n"], 100*a["keepR"], 100*a["progR"], 100*a["declR"], a["meanDZ"], a["rate"], sd))
a=agg(rows)
print("%-8s %5d %6.1f%% %6.1f%% %6.1f%% %+7.3f %9.2f" % ("全体", a["n"], 100*a["keepR"], 100*a["progR"], 100*a["declR"], a["meanDZ"], a["rate"]))

# 日语班样本是否恢复
print()
byc=defaultdict(int)
for r in rows: byc[(r["sid"], r["cls"])]+=1
for sid,cls in [("S01",10),("S03",9),("S04",9),("S01",9),("S02",20)]:
    print("   %s 高一%d班 入算=%d" % (B.SID2SHORT[sid], cls, byc[(sid,cls)]))
print("   全班最小/最大入算=%d/%d" % (min(byc.values()), max(byc.values())))

