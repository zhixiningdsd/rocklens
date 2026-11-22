# -*- coding: utf-8 -*-
"""生成《石镜（RockLens）》作品创意方案文档：官方封面模板 + 正文五段。

用法：
    python make_docx.py            # 生成 docx
    python make_docx.py --check    # 只校验已生成的 docx
"""
import copy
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
OUT = os.path.join(OUTDIR, "石镜RockLens-石镜团队.docx")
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


BODY = [
    ("TABLE", [
        ["项目", "内容"],
        ["作品名称", WORK],
        ["参赛方向", "学业学习类"],
        ["作品形态", "AI Skill（可执行技能包：流程规范 + 判据表 + 离线资料 + 无第三方依赖的脚本）"],
        ["团队名称", TEAM + "　（团队人数 2 人：负责人 " + LEADER + "，组员 " + MEMBER + "）"],
        ["所属学院", COLLEGE],
        ["一句话定位", "不赌识别，赌流程：把“看不出这块石头、这片薄片”拆成可执行的观察程序，并把素描图变成可描摹的骨架与可核对的检查表。"],
    ]),

    ("H1", "一、需求痛点"),
    ("SUB", "1.1 谁在痛"),
    ("P", "地球科学类本科二年级前后的学生。结晶学与矿物学、古生物学、光性矿物学都已经学过一遍，但知识是“碎片 + 名词”状态：课堂上听懂了，实验课上面对二十块手标本、一片薄片，知道“应该能看出点什么”，却不知道先看什么、看到什么算证据、证据不够时下一步该补哪一项。"),
    ("SUB", "1.2 具体痛在哪里"),
    ("P", "（1）没有“程序”。实验课两小时，教师讲一遍流程、演示一遍，学生围观后回到座位，剩下的动作变成了“这块是不是黄铜矿”的猜。猜对没有依据，猜错也没有下一步。"),
    ("P", "（2）不会描述，所以连 AI 也救不了。学生写不出“正交偏光下呈二级蓝绿干涉色、插入石膏板后升为一级橙黄”这样的可判读描述；直接问“这是什么矿物”，得到的只能是背下来的矿名与自信的语气——而这恰恰是最危险的一种帮助。"),
    ("P", "（3）图交不上去。手标本素描与镜下素描缺比例尺、缺视域范围、缺矿物编号与光性条件标注，被退回后学生只知道“画得不像”，不知道改哪一处。"),
    ("SUB", "1.3 已有的替代品为什么不够"),
    ("P", "通用大模型直接给结论：它不缺矿名，缺的是“你手上这片薄片长什么样”，也没有义务在证据不足时说“证据不足”。教材与鉴定表：判据齐全，但没有触发条件——学生不知道此刻该翻哪一页、该做哪一步。网课与视频：能讲一遍流程，却不能按学生手上这一块标本、这一片薄片逐句推进。"),
    ("P", "结论：缺的不是知识，而是把知识接到手上那个动作上的“程序”，以及一个肯说“还不能下结论”的陪练。"),

    ("H1", "二、创意思路"),
    ("SUB", "2.1 核心创意：不赌识别，赌流程"),
    ("P", "模型在多选题上很会认矿，在真实薄片照片上并不可靠。所以作品不去赌“识别准确率”，而是把 AI 的长处——组织流程、执行判据、检查格式、维持前后一致——放到学生最缺的那一段：从“我不知道看什么”到“我知道下一步看什么”。作品输出永远是“看什么 → 按什么顺序看 → 看到什么算证据 → 证据不足补哪一项 → 图怎么画”，而不是一个矿名。"),
    ("SUB", "2.2 细分方式：三层切分（本作品的方法论核心）"),
    ("P", "第一层，动作入口（E1 课前定位 / E2 现场分步 / E3 制图 / E4 缺口直补 / E5 实验后复盘）：先确定学生此刻站在哪一步，再决定给什么。"),
    ("P", "第二层，五个能力缺口包：观察（手标本与薄片的观察顺序）、光性（偏光显微镜的判据与操作）、分类（矿物与古生物门类的检索路径）、制图（素描规范与图面检查）、阅读（课本与文献的读法）。缺口包负责“缺什么补什么”，一包一页，不重复教材正文。"),
    ("P", "第三层，判据表索引：六张速查卡（标本检查表、薄片观察步骤、矿物光性检索、古生物门类检索、制图规范、重画提示词规范）加五份离线资料（常见矿物 30 种、干涉色色序、古生物门类、术语中英对照、课本索引）。"),
    ("P", "为什么这样切：按学科目录切，会退化成一本教材目录——学生本来就有教材；按动作切，会碎片化成几十条互不相干的提示——每次都要重新组织。三层把“什么时候用”（入口）与“用什么”（判据表）分开，学生每次只看到当前这一步。"),
    ("SUB", "2.3 五项关键设计"),
    ("P", "（1）交叉验证矩阵：任何候选结论至少要两项独立证据，其中一项必须来自正交偏光；干涉色必须插石膏板（530–575 nm）、云母板（147 nm）或石英楔并记录升降；没插板就标注“目估，需核验”。结论以“候选 × 证据 × 支持/反对/未测”的矩阵呈现，而不是一句话给答案。"),
    ("P", "（2）开场澄清六问：材料 / 偏光条件 / 已知信息 / 目的 / 资料 / 时限。前三项缺一就不进入鉴定，改为给一张填空模板——解决“学生根本不会写提示词”这个真问题。"),
    ("P", "（3）实验后复盘四段式：现象 → 判据 → 知识点 → 下次动作，把实验课的两小时落回课本的知识点，这是本作品与“AI 鉴定工具”最明显的差别。"),
    ("P", "（4）离线资料库：常见矿物、干涉色色序、古生物门类、术语中英对照、课本索引全部随 skill 走，换一台机器、换一个 agent 也不至于“没有背景资料就胡说”。"),
    ("P", "（5）网络检索规范：优先级为数据源 → 教材 → USGS/CGS/高校课程 → Mindat（仅作线索）→ 论坛（不采信）；引用统一写成“名称 | 链接 | 访问日期 | 原文短句”，避免把二手转述当判据。"),
    ("SUB", "2.4 三条自我设限"),
    ("P", "不当鉴定师：最多给 1–3 个候选，每个候选必须附区分判据和“还需补看的一项”，绝不给单一结论。不当老师：定位是辅助工具，不承诺“包学会”。不当画家：只出骨架与规范，学生给出照片时才给重画提示词，并且强制标注“AI 辅助生成骨架·细节须本人观测后补绘”。"),

    ("H1", "三、预期功能"),
    ("SUB", "3.1 作品构成"),
    ("P", "作品由四部分组成：主 skill 一个（负责入口判断与对话流程）、判据卡六张（标本检查、薄片步骤、矿物光性、古生物门类、制图规范、重画规范）、离线资料五份（常见矿物、干涉色色序、古生物门类、术语中英对照、课本索引）、轻量脚本四个（素描骨架、图面检查、重画提示词、圈注叠加）。全部只依赖 Python 标准库，断网也能用；所有输出结尾固定标注信息来源等级：教材 / 判据表 / 推断（需核验）。"),
    ("SUB", "3.2 一次典型使用（以镜下鉴定为例）"),
    ("P", "学生拍一张薄片照片并说“我不知道这是什么”→ skill 先问六问，缺偏光条件就停下补填空模板 → 得到条件后给出分步：单偏光看颜色、多色性、解理、轮廓 → 正交偏光看干涉色级序 → 插入石膏板看升降 → 给出 2 个候选与区分判据 → 在图片上圈注定位（覆盖层，不改原图）→ 最后给“还需补看的一项”与实验后复盘四段式。"),
    ("SUB", "3.3 能力边界"),
    ("P", "不代写实验报告，不代画成品素描，不承诺学会率，不上传、不建库、不采集任何师生个人信息。识别环节只给候选与判据，不给单一结论；素描只出骨架与规范，细节必须由本人观测后补绘。"),
    ("SUB", "3.4 发展路径"),
    ("P", "① 扩充矿物与古生物条目，并补齐岩浆岩、变质岩、沉积岩三类的观察程序；② 增加镜下照片的圈注与分步示例；③ 在真实实验课上做小样本试用，记录“学生下一步动作是否因此改变”；④ 逐步把判据卡做成可按学校课程顺序重排的模块。"),

    ("H1", "四、应用价值"),
    ("P", "对学生：把“实验课两小时、二十块标本、没人讲程序”变成课前十五分钟有流程卡、课上每一步有判据、课后图能交。"),
    ("P", "对教学：判据表与检查表可直接作为实验课预习材料和退图依据，教师不必把同一套程序重复讲给每一届；素描检查表把“为什么退回”变成一张可核对的清单。"),
    ("P", "可迁移：三层结构（动作入口 / 能力缺口 / 查表单元）与“不赌识别、赌流程”的思路，可平移到化学、生物、医学等一切“实验课 + 形态观察”的场景。"),
    ("P", "低成本落地：作品是纯文本加标准库脚本，无需模型微调、无需算力、无网也能用，任何支持 skill 的 AI 工具都能装。"),

    ("H1", "五、安全风险说明"),
    ("TABLE", [
        ["风险", "具体表现", "本作品的处理"],
        ["识别错误", "学生把 AI 的候选当成结论", "硬规则禁止单一结论；每个候选必须附区分判据与还需补看的一项；结论一律标注“推断，需核验”"],
        ["伪造数据", "AI 编造测角、含量、化石属种", "明确不代填测量值、不编属名；查不到就说“查检索表第几格”，不给数字"],
        ["隐私", "采集学生课堂影像与师生信息", "全程不使用任何个人信息；输入只有标本/薄片照片与学生的观察记录；不上传、不建库"],
        ["学术诚信", "代写实验报告、代画素描", "只给骨架、模板与检查表，细节与文字由本人完成；skill 内写明“不代写”"],
        ["图像造假", "AI 生成的“看起来专业”的素描被当作观察结果提交", "骨架脚本强制加水印“AI 辅助生成骨架·细节须本人观测后补绘·需核验”；检查脚本把该标注列为必检项"],
        ["重画走形", "让生图模型“画成素描”时凭想象补细节、改比例", "提示词规范要求正投影、禁透视与阴影，比例尺与标注逐项写入；附“退图 → 改哪句”对照与八项核验，出图后必须本人核对"],
        ["AI 生成内容标注", "违反竞赛关于 AI 生成内容的说明要求", "所有输出模板结尾固定标注来源等级（教材/判据表/推断）与本 skill 生成说明；本方案末节另有专用声明"],
        ["越界承诺", "让学生以为“AI 能教会我认矿”", "产品定位写死“辅助工具，不是老师”，不承诺学会率"],
    ]),

    ("H1", "六、AI 使用声明"),
    ("P", "本方案由本人主导构思与撰写，AI 工具参与文字组织、格式整理与代码实现辅助；方案中的专业判据均来自教材与实验课要求，已逐条核对，无伪造数据。作品输出中凡属推断的内容均标注来源等级与“需核验”，不做超出证据的结论。"),
]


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
            make_table(doc, val, widths=[2.2, 5.0, 8.0])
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

    need = ["作品名称：", "团队名称：", "叶辰宇", "叶家兴", "地球科学学院", "学业学习类：☑",
            "一、需求痛点", "二、创意思路", "三、预期功能", "四、应用价值", "五、安全风险说明", "六、AI 使用声明"]
    miss = [n for n in need if n not in full]
    ban = ["v0.1", "v0.2", "已完成", "完成度", "更新", "本次提交", "复赛", "初赛", "演示方案",
           "待补", "（待填）", "待填"]
    bad = [s for s in ban if s in full]
    print("段落数:", len(doc.paragraphs), "表格数:", len(doc.tables), "字符数:", len(full))
    print("缺失:", miss if miss else "无")
    print("禁词命中:", bad if bad else "无")
    if miss or bad:
        sys.exit(1)
    print("CHECK OK")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        build()
        check()
