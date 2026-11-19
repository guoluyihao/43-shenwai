# -*- coding: utf-8 -*-
from pathlib import Path
p = Path(r"E:\1-xiangmmu\43-shenwai\value-added-evaluation-system-v3.1\prototype\assets\js\pages\analysis.js")
t = p.read_text(encoding="utf-8")

# 1) 分项章：无单科时跳过 D.1
old_d = """  function chapterD(task, r, d) {
    const body = [
      chapterD1(task, r, d, true),
      chapterD2(task, r, d, true),
      chapterD3(task, r, d, true),
      chapterD4(task, r, d, true)
    ].join('');
    return chapter('D', 'an-d', '分项', '学科、班级、教师、学生，各自处在什么位置？', body, '四节');
  }"""
new_d = """  function chapterD(task, r, d) {
    const hasSub = !!(d.subjects && d.subjects.length);
    const body = [
      hasSub ? chapterD1(task, r, d, true) : '',
      chapterD2(task, r, d, true),
      chapterD3(task, r, d, true),
      chapterD4(task, r, d, true)
    ].join('');
    return chapter('D', 'an-d', '分项', hasSub ? '学科、班级、教师、学生，各自处在什么位置？' : '班级、教师、学生，各自处在什么位置？（本口径只评价总分，无单科）', body, hasSub ? '四节' : '三节');
  }"""
assert old_d in t
t = t.replace(old_d, new_d, 1)

# 2) 结构章：无单科时去掉学科流向与各科 9x9
old_c = """    <div class="an-card mt-16" data-keep="1"><h4>学科等级流向（段位）</h4>${subjectBandFlowTable((r.rows || []).filter((x) => x.schoolId === d.schoolId))}${note('段位：前 G1–G3 / 中 G4–G6 / 后 G7–G9；行=入口段、列=出口段；对角线=保持。下方为各科完整 9×9。')}</div>
    ${subjectMigrationGrid((r.rows || []).filter((x) => x.schoolId === d.schoolId))}`)}"""
new_c = """    ${(d.subjects && d.subjects.length) ? `<div class="an-card mt-16" data-keep="1"><h4>学科等级流向（段位）</h4>${subjectBandFlowTable((r.rows || []).filter((x) => x.schoolId === d.schoolId))}${note('段位：前 G1–G3 / 中 G4–G6 / 后 G7–G9；行=入口段、列=出口段；对角线=保持。下方为各科完整 9×9。')}</div>
    ${subjectMigrationGrid((r.rows || []).filter((x) => x.schoolId === d.schoolId))}` : ''}`)}"""
assert old_c in t
t = t.replace(old_c, new_c, 1)
p.write_text(t, encoding="utf-8")
print("已改：分项章跳过 D.1、结构章跳过学科流向")
