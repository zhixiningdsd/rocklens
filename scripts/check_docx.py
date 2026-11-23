# -*- coding: utf-8 -*-
"""验收 提交/石镜RockLens-石镜团队.docx：结构、封面、图、表、禁词、分页。"""
import os, re, sys, zipfile
from docx import Document
from docx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_c = [os.path.join(ROOT, u"提交", n) for n in os.listdir(os.path.join(ROOT, u"提交"))
      if n.endswith(".docx") and not n.startswith("~$")]
assert len(_c) == 1, _c
DOCX = _c[0]

z = zipfile.ZipFile(DOCX)
assert z.testzip() is None, "zip 损坏"
rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
assert "NULL" not in rels, "rels 里还有 NULL 引用"

doc = Document(DOCX)
paras = doc.paragraphs
texts = [p.text.strip() for p in paras]
full = "\n".join(texts)

secs = [t for t in texts if re.match(u"^[一二三四五六七]、", t)]
need_secs = [u"一、需求痛点", u"二、创意思路", u"三、预期功能",
             u"四、现有进度与使用流程", u"五、应用价值", u"六、安全风险说明", u"七、AI 使用声明"]
assert secs == need_secs, secs

subs = [t for t in texts if re.match(u"^（[一二三四五六]）", t)]
for s in [u"（四）与同类学习型 skill 的差异", u"（五）可行性分析", u"（六）分阶段推进",
          u"（一）已经具备", u"（二）正在进行", u"（三）一次使用中学生做什么", u"（四）输出样例"]:
    assert s in subs, u"缺子标题 " + s

cover = [u"作品名称：石镜", u"团队名称：等鲸鲸吃点白饭", u"叶辰宇", u"地球科学学院",
         u"组员：叶家兴", u"学业学习类：☑"]
for c in cover:
    assert c in full, u"封面缺 " + c

for c in [u"图 1", u"图 2", u"图 3", u"github.com/zhixiningdsd/rocklens",
          u"技能广场", u"夸克网盘", u"TeleAgent", u"审核通过"]:
    assert c in full, u"正文缺 " + c
assert u"审核中" not in full, u"仍有审核中字样"
for w in [u"访谈", u"前期准备", u"实验课的教师", u"科研训练的导师"]:
    assert w in full, u"正文缺 " + w
cap1 = [t for t in texts if t.startswith(u"图 1")]
assert cap1 and u"我的技能" in cap1[0] and u"技能广场" in cap1[0], u"图 1 图注未写上下两联"

ban = ["v0.1", "v0.2", u"已完成", u"完成度", u"更新", u"本次提交", u"复赛", u"初赛",
       u"演示方案", u"待补", u"待填", ".py", "scripts/", "SKILL"]
hit = [b for b in ban if b in full]
assert not hit, u"禁词命中: %r" % hit

assert len(doc.inline_shapes) == 3, "图数 %d" % len(doc.inline_shapes)
assert len(doc.tables) == 4, "表数 %d" % len(doc.tables)
assert [len(t.rows) for t in doc.tables] == [4, 7, 7, 9], [len(t.rows) for t in doc.tables]

body = doc.element.body.xml
assert body.count(u'w:type="page"') == 0, "仍有手动分页符"
assert body.count("<w:pageBreakBefore") == 1, "pageBreakBefore 数量异常"

chars = sum(len(t) for t in texts) + sum(len(c.text) for t in doc.tables for r in t.rows for c in r.cells)
print("paragraphs:", len(paras), "chars:", chars, "size:", os.path.getsize(DOCX))
print("tables:", [len(t.rows) for t in doc.tables], "images:", len(doc.inline_shapes))
print("sections:", secs)
print("CHECK OK")
