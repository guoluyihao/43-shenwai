import json, re
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\mock\dataset.js")
txt = p.read_text(encoding="utf-8")
d = json.loads(txt[txt.index("{"): txt.rindex("}")+1])
print("size MB: %.2f" % (p.stat().st_size/1024/1024))
print("meta.counts:", json.dumps(d["meta"]["counts"], ensure_ascii=False))
print("meta.note:", d["meta"].get("note"))
print("subjects:", d["meta"].get("subjects"))
print()
print("grades:")
for g in d["grades"]:
    print("  ", g["id"], g["schoolId"], g["name"], g.get("gradeLevel"), g.get("entryYear"), g.get("status"))
print()
print("exams:")
for e in d["exams"]:
    print("  ", e["id"], e["name"], "| date", e.get("date"), "| gradeLevel", e.get("gradeLevel"), "| type", e.get("type"), "| status", e.get("status"))
print()
print("versions (%d):" % len(d["versions"]))
for v in d["versions"][:12]:
    print("  ", v["id"], v["schoolId"], v["gradeId"], v["name"], v.get("status"), v.get("current"))
print()
print("importBatches:", len(d["importBatches"]))
for b in d["importBatches"][:10]:
    print("  ", b["id"], b["examId"], b["schoolName"], b.get("target"), b.get("rows"), b.get("status"))
print()
print("snapshots keys:", list(d.get("snapshots", {}).keys()))
