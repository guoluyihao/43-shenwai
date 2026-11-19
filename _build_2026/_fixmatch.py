from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\evaluations.js")
t = p.read_text(encoding="utf-8")
pairs = [
 ("window.MOCK.helpers.matchStats(w.config.entryExamId, w.config.exitExamId, w.config.totalSubjects)",
  "window.MOCK.helpers.matchStats(w.config.entryExamId, w.config.exitExamId, w.config.totalSubjects, w.config.totalFromScore)"),
 ("window.MOCK.helpers.matchStats(c.entryExamId, c.exitExamId, c.totalSubjects)",
  "window.MOCK.helpers.matchStats(c.entryExamId, c.exitExamId, c.totalSubjects, c.totalFromScore)"),
 ("window.MOCK.helpers.matchStats(task.entryExamId, task.exitExamId, task.totalSubjects)",
  "window.MOCK.helpers.matchStats(task.entryExamId, task.exitExamId, task.totalSubjects, task.totalFromScore)"),
]
for a, b in pairs:
    n = t.count(a)
    t = t.replace(a, b)
    print("替换 %d 处" % n)
p.write_text(t, encoding="utf-8")
