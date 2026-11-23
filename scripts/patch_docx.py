# -*- coding: utf-8 -*-
"""就地维护参赛 docx：修封面后的空白页，插入新增小节与三张证据图，不改动手工格式。"""
import os, copy
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX = os.path.join(ROOT, u"提交", u"石镜RockLens-石镜团队.docx")
IMG = os.path.join(ROOT, "demo", "ai-output")

doc = Document(DOCX)
snap = list(doc.paragraphs)

def idx(prefix, start=0):
    for i in range(start, len(snap)):
        if snap[i].text.strip().startswith(prefix):
            return i
    raise SystemExit("not found: " + prefix)

def set_text(p, text):
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r.text = ""

def make(tpl, text):
    el = copy.deepcopy(tpl._p)
    for child in list(el):
        if not child.tag.endswith("}pPr"):
            el.remove(child)
    p = Paragraph(el, tpl._parent)
    if text:
        r = p.add_run(text)
        if tpl.runs:
            rpr = tpl.runs[0]._r.find(qn("w:rPr"))
            if rpr is not None:
                r._r.insert(0, copy.deepcopy(rpr))
    return p

def ins(ref, tpl, text):
    p = make(tpl, text)
    ref._p.addprevious(p._p)
    return p

def pic(ref, path, width_cm):
    p = ref.insert_paragraph_before()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width_cm))
    return p

def caption(ref, tpl, text):
    p = ins(ref, tpl, text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:
        r.font.size = Pt(9)
    return p

def borders(table):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000")
        b.append(e)
    look = tblPr.find(qn("w:tblLook"))
    if look is not None:
        look.addprevious(b)
    else:
        tblPr.append(b)

def cell(c, text, bold=False):
    p = c.paragraphs[0]
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(9)
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), u"宋体")

def table(ref, rows, widths):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    borders(t)
    t.autofit = False
    for row in t.rows:
        for i, c in enumerate(row.cells):
            c.width = Cm(widths[i])
    for ri, data in enumerate(rows):
        for ci, text in enumerate(data):
            cell(t.rows[ri].cells[ci], text, bold=(ri == 0))
    ref._p.addprevious(t._tbl)
    return t

# ---------- 1. 修空白页 ----------
i_break = None
for i, p in enumerate(snap):
    if i < 30 and not p.text.strip() and u'w:type="page"' in p._p.xml:
        i_break = i
        break
assert i_break is not None, u"未找到含手动分页符的空段"
body_title = None
for p in snap[i_break + 1:]:
    if p.text.strip():
        body_title = p
        break
assert body_title is not None
body_title._p.get_or_add_pPr()
el = OxmlElement("w:pageBreakBefore")
pPr = body_title._p.get_or_add_pPr()
st = pPr.find(qn("w:pStyle"))
if st is not None:
    st.addnext(el)
else:
    pPr.insert(0, el)
snap[i_break]._p.getparent().remove(snap[i_break]._p)

# 封面顶部的空段删掉两个，标语段前距收小
i_work = idx(u"作品名称：")
empties = [p for p in snap[:i_work] if not p.text.strip()]
for p in empties[:2]:
    p._p.getparent().remove(p._p)
for p in snap[:i_work + 4]:
    if u"智启创思" in p.text and p._p.pPr is not None:
        sp = p._p.pPr.find(qn("w:spacing"))
        if sp is not None:
            sp.set(qn("w:before"), "240")

# ---------- 2. 模板与落点 ----------
snap = list(doc.paragraphs)
i_h1 = idx(u"一、需求痛点")
i_sub = idx(u"（一）谁在用")
i_body = None
for i in range(i_h1 - 1, 0, -1):
    if len(snap[i].text.strip()) > 40:
        i_body = i
        break
assert i_body is not None, u"未找到正文模板段"
H1, SUB, BODY = snap[i_h1], snap[i_sub], snap[i_body]
assert H1.text.strip().startswith(u"一、") and SUB.text.strip().startswith(u"（一）")

ref_three = snap[idx(u"三、预期功能")]
ref_phase = snap[idx(u"（五）分阶段推进")]
ref_four = snap[idx(u"四、应用价值")]
ref_risk = snap[idx(u"五、安全风险说明")]
ref_decl = snap[idx(u"六、AI 使用声明")]

# ---------- 3. 二（四）与同类学习型 skill 的差异 ----------
ins(ref_three, SUB, u"（四）与同类学习型 skill 的差异")
ins(ref_three, BODY,
    u"目前公开的学习类 skill 多把人工智能放在资料侧，输入是考纲、教材、真题与可用时间，"
    u"输出是知识清单、每日课程、错题本与思维导图，学习者完成的是阅读、刷题与复习。"
    u"这类工具与本项目并不冲突，但落点不同：它们代替学生整理资料与安排进度，"
    u"本项目只教学生在实验台前如何观察、如何取证据、如何把观察画成图。具体差异见下表。")
table(ref_three, [
    [u"维度", u"以资料为中心的学习类 skill", u"本项目"],
    [u"输入", u"考纲、教材、真题、可用时间", u"手标本、薄片、偏光条件、学生自己的描述"],
    [u"AI 的作用", u"整理资料、编排计划、讲解题目", u"给观察流程、给判据表、给交叉验证路径"],
    [u"学生的动作", u"阅读、刷题、复习、看解析", u"观察、记录、取证据、动手画"],
    [u"输出形态", u"知识清单、每日课程、错题本、思维导图", u"观察记录、判据核对表、素描骨架、下一步动作"],
    [u"与课本的关系", u"以课本与考纲为内容来源", u"以课本为最终核对依据，实验后回到知识点"],
    [u"能力边界", u"追求覆盖更多考点与更高刷题效率", u"不承诺学会率，不给单一鉴定结论，成品由本人补绘"],
], [2.6, 6.3, 6.3])
ins(ref_three, BODY,
    u"两者可以并用。学生在实验课前用资料型工具把名词与体系过一遍，进入实验室后改用本项目取证据、画图、复盘；"
    u"前者解决知道什么，后者解决到了台前先做什么。")

# ---------- 4. 三（五）可行性分析 ----------
set_text(ref_phase, u"（六）分阶段推进")
ins(ref_phase, SUB, u"（五）可行性分析")
for txt in [
    u"技术路径上，五个入口与判据卡以纯文本参考文件组织，不绑定特定模型；辅助脚本只用 Python 标准库，"
    u"负责生成骨架、检查图面要素与输出标注层；图像理解使用承载平台的多模态能力，模型只做候选排序与读图估读，"
    u"结论仍由学生按判据核对。",
    u"承载平台选择 TeleAgent。它把模型能力、文件读写与外部工具连成一条可执行链路，"
    u"学生不必自己配置运行环境，也不必理解提示词写法，导入技能后按入口选择即可；"
    u"平台自带技能广场，便于后续分发与版本更新，这一点是通用对话工具不具备的。",
    u"分发方式有三种。一是在 TeleAgent 技能广场上架，学生可在客户端内检索并一键启用；"
    u"二是通过夸克网盘分享技能包，附使用说明与示例输出，适合不熟悉命令行的同学；"
    u"三是在 GitHub 开源（仓库地址 https://github.com/zhixiningdsd/rocklens），便于教师与同学自行修改判据卡。",
    u"已经验证的环节有两项。技能已在 TeleAgent 中导入并启用，当前处于审核中；"
    u"两条真实调用链已经跑通，分别是薄片正交偏光下的骨架生成与双壳类化石侧视骨架生成，输出见第四节。",
    u"风险与对策也已考虑。模型读图存在误差，因此所有圈注与候选都标注为待核；"
    u"离线资料只作线索，矿名与属名必须回教材或权威数据库核对；"
    u"平台审核与接口变化可能影响可用性，参考文件与脚本均不依赖平台专有接口，必要时可迁移到其他支持技能机制的客户端。",
]:
    ins(ref_phase, BODY, txt)

# ---------- 5. 四、现有进度与使用流程 ----------
ins(ref_four, H1, u"四、现有进度与使用流程")
ins(ref_four, SUB, u"（一）已经具备")
ins(ref_four, BODY,
    u"技能主文件与配套资料已经成形，包含五个动作入口、五类缺口包、八张判据卡、五份离线资料与四个纯标准库脚本；"
    u"判据卡覆盖标本观察、薄片步骤、矿物光性、古生物鉴定、素描规范与提示词规范；"
    u"离线资料覆盖三十种常见矿物、干涉色色序、化石门类、术语中英对照与教材索引。"
    u"导入 TeleAgent 后，技能列表可见并且已经启用，当前处于审核中，如图 1 所示。")
pic(ref_four, os.path.join(IMG, "teleagent-skills-docx.png"), 14.5)
caption(ref_four, BODY, u"图 1　TeleAgent 技能列表中的 geo-lab-coach（本地导入，已启用，审核中）")

ins(ref_four, SUB, u"（二）正在进行")
ins(ref_four, BODY,
    u"判据卡的条目正在按课程顺序重排，矿物与古生物条目继续扩充；镜下照片的圈注与分步示例正在补齐；"
    u"下一步计划在真实实验课上做小样本试用，记录学生看到输出之后下一步动作是否发生变化。")

ins(ref_four, SUB, u"（三）一次使用中学生做什么")
for txt in [
    u"第一步，学生在实验台前说明材料类型（手标本、薄片或化石）、偏光条件与本次目的，缺项时技能先追问，不进入判断。",
    u"第二步，技能给出该材料的观察程序卡，学生按顺序逐项观察，在记录表里填写自己看到的现象。",
    u"第三步，学生描述不确定的现象，技能给出两到三项候选与区分判据，指明下一步看哪里、是否要插入试板或改用单偏光。",
    u"第四步，学生按素描规范取图幅、定比例尺、勾轮廓，技能生成可叠在照片上的骨架层，学生在此基础上补绘内部构造。",
    u"第五步，技能检查图面要素是否齐全，比例尺、方位、编号与说明框缺项时退回重画。",
    u"第六步，实验结束后回到课本，技能按本节涉及的知识点做一次复盘，列出需要补的概念与对应页码。",
]:
    ins(ref_four, BODY, txt)

ins(ref_four, SUB, u"（四）输出样例")
ins(ref_four, BODY,
    u"下面两幅是在 TeleAgent 中调用该技能得到的骨架输出。"
    u"图 2 为薄片在正交偏光下的视域骨架，圆形视域、比例尺与编号引线由脚本生成，"
    u"矿物边界与内部构造需要学生对照镜下实况描摹补上；"
    u"图 3 为双壳类化石侧视骨架，放射肋与同心生长线已经勾出，"
    u"壳顶、铰合区与度量位置由学生按标本补绘。两图均带人工智能生成标记，只能作为起稿底图，不得直接作为作业提交。")
pic(ref_four, os.path.join(IMG, "thin-section-sketch-docx.png"), 10.5)
caption(ref_four, BODY, u"图 2　薄片素描骨架（正交偏光，圆形视域）")
pic(ref_four, os.path.join(IMG, "bivalve-sketch-docx.png"), 10.5)
caption(ref_four, BODY, u"图 3　双壳类化石素描骨架（侧视）")

# ---------- 6. 节号顺延 ----------
set_text(ref_four, u"五、应用价值")
set_text(ref_risk, u"六、安全风险说明")
set_text(ref_decl, u"七、AI 使用声明")
for p in doc.paragraphs:
    if u"见六、安全风险说明" in p.text:
        set_text(p, p.text.replace(u"见六、安全风险说明", u"见六、安全风险说明"))

out = DOCX + ".tmp"
doc.save(out)
os.replace(out, DOCX)
print("paragraphs:", len(doc.paragraphs))
print("tables:", len(doc.tables))
print("images:", len(doc.inline_shapes))
print("page-break-in-para:", doc.element.body.xml.count('w:type="page"'))
print("OK", DOCX)
