# -*- coding: utf-8 -*-
"""生成《石镜（RockLens）》作品创意方案文档：官方封面模板 + 正文（文字取自 创意方案.md）。

用法：
    python make_docx.py            # 生成 docx
    python make_docx.py --check    # 只校验已生成的 docx
"""
import copy
import io
import os
import re
import sys
import zipfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, Cm, RGBColor
from docx.text.paragraph import Paragraph

TEMPLATE = r"C:\Users\ZhiXin\Downloads\ai作品竞赛封面模板(3)(1).docx"
OUTDIR = r"F:\ws\地质学\石镜\提交"
OUT = os.environ.get("ROCKLENS_OUT") or os.path.join(OUTDIR, "石镜RockLens-石镜团队.docx")
TMP = os.path.join(OUTDIR, ".template_fixed.docx")

WORK = "石镜（RockLens）——地质实验课 AI 助教与制图员"
TEAM = "石镜"
LEADER = "叶辰宇"
MEMBER = "叶家兴"
COLLEGE = "地球科学学院"


def fix_template(src, dst):
    """剔除 Target='NULL' 的坏关系，其余原样复制。"""
    with zipfile.ZipFile(src) as zin:
        names = zin.namelist()
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
            for n in names:
                data = zin.read(n)
                if n.endswith(".rels"):
                    txt = data.decode("utf-8")
                    txt = re.sub(r'<Relationship[^>]*Target="[^"]*NULL[^"]*"[^>]*/>', "", txt)
                    data = txt.encode("utf-8")
                zout.writestr(n, data)


def set_text(p, text):
    """保留段落格式与首个 run 的字体，替换整段文字。"""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def cn(run, size=12, bold=False, font="宋体", color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Times New Roman"
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    rf.set(qn("w:eastAsia"), font)
    if color:
        run.font.color.rgb = color
    return run


def trim(p, before=0, after=0, line=1.5, indent_chars=0):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent_chars:
        pf.first_line_indent = Pt(12 * indent_chars)
    return p


def body_para(doc, text, size=12, bold=False, indent=2, before=0, after=0, line=1.5, align=None):
    p = doc.add_paragraph()
    cn(p.add_run(text), size=size, bold=bold)
    trim(p, before, after, line)
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * indent)
    if align is not None:
        p.alignment = align
    return p


def body_head(doc, text):
    p = doc.add_paragraph()
    cn(p.add_run(text), size=14, bold=True, font="黑体")
    trim(p, before=12, after=6, line=1.5)
    return p


def body_sub(doc, text):
    p = doc.add_paragraph()
    cn(p.add_run(text), size=12, bold=True, font="黑体")
    trim(p, before=6, after=2, line=1.5)
    p.paragraph_format.first_line_indent = Pt(0)
    return p


def set_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "808080")
        borders.append(el)
    tblPr.append(borders)


def make_table(doc, rows, widths=None, header=True, size=10.5):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.autofit = True
    set_borders(t)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            cn(p.add_run(val), size=size, bold=(header and i == 0), font="宋体")
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            if j > 0:
                cell.width = Cm(widths[j]) if widths else cell.width
    return t


MD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '创意方案.md')


def parse_md(path):
    out = []
    tbl = []

    def flush():
        if tbl:
            n = max(len(r) for r in tbl)
            out.append(('TABLE', [r + [''] * (n - len(r)) for r in tbl]))
            del tbl[:]

    first_h1 = True
    for raw in io.open(path, encoding='utf-8'):
        s = raw.strip()
        if not s:
            continue
        if s.startswith('|'):
            cells = [c.strip().replace('**', '') for c in s.strip('|').split('|')]
            if all(set(c) <= set('-: ') for c in cells):
                continue
            tbl.append(cells)
            continue
        flush()
        if s.startswith('# '):
            if first_h1:
                first_h1 = False
                continue
            out.append(('H1', s[2:].strip()))
        elif s.startswith('## '):
            out.append(('H1', s[3:].strip()))
        elif s.startswith('### '):
            out.append(('SUB', s[4:].strip()))
        elif s.startswith('---'):
            continue
        else:
            t = s.replace('**', '')
            if t.startswith('- '):
                t = t[2:].strip()
            out.append(('P', t))
    flush()
    return out


BODY = parse_md(MD)


def build():
    os.makedirs(OUTDIR, exist_ok=True)
    fix_template(TEMPLATE, TMP)
    doc = Document(TMP)

    p_name = p_team = p_dir = None
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("作品名称"):
            p_name = p
        elif t.startswith("团队名称"):
            p_team = p
        elif "求职结业类" in t:
            p_dir = p
    if p_name is None or p_team is None or p_dir is None:
        raise SystemExit("封面模板段落未找到：name=%s team=%s dir=%s" % (p_name, p_team, p_dir))

    set_text(p_name, "作品名称：" + WORK)
    set_text(p_team, "团队名称：" + TEAM + "　　团队负责人：" + LEADER + "　　学院：" + COLLEGE)
    set_text(p_dir, "求职结业类：□　　学业学习类：☑　　校园生活类：□")

    # 插入“组员”一行（复制团队名称行的段落格式）
    new_el = copy.deepcopy(p_team._p)
    p_team._p.addnext(new_el)
    p_member = Paragraph(new_el, p_team._parent)
    set_text(p_member, "组员：" + MEMBER)

    # 分页
    brk = doc.add_paragraph()
    brk.add_run().add_break(WD_BREAK.PAGE)

    body_para(doc, WORK, size=18, bold=True, indent=0, after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
    body_para(doc, "AI 创意作品竞赛 · 创意方案（学业学习类）", size=12, indent=0, after=10,
              align=WD_ALIGN_PARAGRAPH.CENTER)

    for kind, val in BODY:
        if kind == "H1":
            body_head(doc, val)
        elif kind == "SUB":
            body_sub(doc, val)
        elif kind == "P":
            body_para(doc, val)
        elif kind == "TABLE":
            n = max(len(r) for r in val)
            w = [2.2, 5.0, 8.0] if n == 3 else [15.2 / n] * n
            make_table(doc, val, widths=w)
            body_para(doc, "", size=6, indent=0)

    doc.save(OUT)
    print("saved:", OUT, os.path.getsize(OUT), "bytes")


def check():
    doc = Document(OUT)
    texts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            texts.extend(c.text for c in row.cells)
    full = "\n".join(texts)

    doc = Document(OUT)
    texts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            texts.extend(c.text for c in row.cells)
    full = "\n".join(texts)

    need = ["作品名称：", "团队名称：", "叶辰宇", "叶家兴", "地球科学学院", "学业学习类：☑",
            "一、需求痛点", "二、创意思路", "三、预期功能", "四、应用价值", "五、安全风险说明", "六、AI 使用声明"]
    miss = [n for n in need if n not in full]
    ban = ["v0.1", "v0.2", "已完成", "完成度", "更新", "本次提交", "复赛", "初赛", "演示方案",
           "待补", "（待填）", "待填", "一句话：", "一句话定位", "痛点不是", "空白就在于",
           "SKILL", "references/", "scripts/", ".py", "annotate", "sketch_", "SVG"]
    bad = [s for s in ban if s in full]
    md = io.open(MD, encoding="utf-8").read()
    md_bad = [s for s in ["——", "一句话：", "不是…是", "·"] if s in md]
    n = len(full)
    print("段落数:", len(doc.paragraphs), "表格数:", len(doc.tables), "字符数:", n)
    print("缺失:", miss if miss else "无")
    print("禁词命中:", bad if bad else "无")
    print("正文源 AI 味:", md_bad if md_bad else "无")
    errs = []
    if miss:
        errs.append("缺字段")
    if bad:
        errs.append("禁词")
    if md_bad:
        errs.append("md 仍有 AI 味")
    if len(doc.tables) != 3:
        errs.append("表格数不是3")
    if not (3800 <= n <= 5600):
        errs.append("字符数越界")
    if errs:
        print("FAIL:", "；".join(errs))
        sys.exit(1)

    print("CHECK OK")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        build()
        check()
