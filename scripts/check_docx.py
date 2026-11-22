# -*- coding: utf-8 -*-
import sys, zipfile, re
from docx import Document
P = r"F:\ws\地质学\石镜\提交\石镜RockLens-石镜团队.docx"
z = zipfile.ZipFile(P)
bad = z.testzip()
print("zip.testzip:", bad)
rels = [n for n in z.namelist() if n.endswith(".rels")]
nullhit = []
for n in rels:
    t = z.read(n).decode("utf-8", "ignore")
    if "NULL" in t:
        nullhit.append(n)
print("rels 含 NULL:", nullhit if nullhit else "无")
doc = Document(P)
paras = [p.text.strip() for p in doc.paragraphs]
heads = [t for t in paras if re.match(r"^[一二三四五六七]、", t)]
print("节标题:", heads)
full = "\n".join(paras) + "\n" + "\n".join(c.text for tb in doc.tables for row in tb.rows for c in row.cells)
ban = ["v0.1","v0.2","已完成","完成度","更新","本次提交","复赛","初赛","演示方案","待补","待填"]
print("禁词命中:", [s for s in ban if s in full] or "无")
# 封面字段
for k in ["作品名称","团队名称","负责人","组员","学院","学业学习类"]:
    hit = [t for t in paras[:20] if k in t]
    print("封面", k, ":", hit[0][:70] if hit else "缺失")
print("表格行数:", [len(tb.rows) for tb in doc.tables])
print("字符数:", len(full))
