#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sketch_prompt.py - 生成"照片 -> 地质素描"的生图提示词（可复现）。

用法:
  python sketch_prompt.py --list
  python sketch_prompt.py --kind specimen --sample 方铅矿 --scale-mm 20 --minerals "Gn,Sp" --title "图1 方铅矿手标本素描"
  python sketch_prompt.py --kind section  --pol ppl --field-mm 1.8 --mag 50 --minerals "Qz,Pl,Bt"
  python sketch_prompt.py --kind fossil   --sample 腕足类 --view 背视
  python sketch_prompt.py --kind outcrop  --sample "交错层理砂岩露头" --scale-mm 1000

输出: 图种说明 / 正向提示词(EN) / 中文对照 / 负向提示词 / 参考图参数 / 出图核验 8 项。
只拼文本，不联网、不调模型。数据留空由本人填，脚本不代填测量值。
"""
from __future__ import print_function

import argparse
import sys

KINDS = {
    "specimen": "P1 手标本：正投影正视或约15度俯视；只画轮廓/晶面/颗粒边界/解理；禁止透视与阴影",
    "section": "P2 镜下薄片：圆形视域正投影；颗粒轮廓+解理+双晶纹+消光域留白；禁止立体感与真实色",
    "fossil": "P3 化石标本：定向视图正投影；保留生长线/放射肋/缝合线/壳饰",
    "outcrop": "P4 露头或剖面：允许透视与阴影线；必须方位、比例尺、地层代号、花纹图例",
}

CHECK = [
    "比例尺画出并标数字",
    "比例尺数值与实际视域/标本尺寸一致",
    "有图签（图名+图号+标本号）",
    "薄片图有放大倍数或视域直径",
    "薄片图有偏光条件",
    "有图例且编号与图内标注一致",
    "至少有 3 条边界线/分区线",
    "有『AI 辅助生成，细节经本人核验』标注",
]

NEG_COMMON = [
    "photorealistic", "3d render", "digital painting", "watercolour", "oil painting",
    "anime", "concept art", "sketchy scribbles", "ink splatter", "signature",
    "watermark", "decorative border", "gradient shading", "soft shading",
    "cast shadow", "specular highlight", "dramatic lighting", "bokeh", "vignette",
    "hdr", "background scenery", "extra objects", "human hands", "blurry lines",
    "colour", "invented details",
]

NEG_BY_KIND = {
    "specimen": ["perspective distortion", "vanishing point", "floating object", "glossy reflection"],
    "section": ["depth of field", "3d grains", "rainbow interference colours", "blurred field edge"],
    "fossil": ["decorative ornament", "dramatic side light"],
    "outcrop": ["flat orthographic", "cut-out silhouette", "isolated specimen", "blank background"],
}

POL = {
    "ppl": "plane-polarised light (single polariser)",
    "xpl": "crossed polars",
    "cono": "conoscopic (convergent light)",
}

POL_ZH = {"ppl": "单偏光", "xpl": "正交偏光", "cono": "锥光"}


def _human(v):
    if v >= 1000:
        t = "%.1f" % (v / 1000.0)
        return (t[:-2] if t.endswith(".0") else t) + " m"
    if v >= 10:
        return "%.0f cm" % (v / 10.0)
    return ""


def scale_text(mm):
    s = str(mm).strip()
    try:
        v = float(s)
    except ValueError:
        return s + " mm scale bar with numeric label", s + " mm 比例尺并标数字"
    h = _human(v)
    if h:
        return ("%s mm (%s) scale bar with numeric label" % (s, h),
                "%s mm（%s）比例尺并标数字" % (s, h))
    return s + " mm scale bar with numeric label", s + " mm 比例尺并标数字"


def minerals_part(mn):
    if not mn:
        return ("", "")
    return ("distinguish mineral domains by hatch pattern and line density only, label them with standard "
            "abbreviations (%s) using leader lines to at least three domains; " % mn,
            "相邻矿物只用花纹与线密度区分，用引线标注矿物缩写（%s）并指向至少 3 处；" % mn)


def build_specimen(a):
    en_s, zh_s = scale_text(a.scale_mm)
    mn_en, mn_zh = minerals_part(a.minerals)
    en = ("Geological hand-specimen sketch, orthographic front view (or 15 degrees top-down) of a single %s, "
          "monochrome black-ink line drawing on plain white background, flat even lighting, no perspective, "
          "specimen fully inside the frame and not foreshortened; two line types only: continuous crisp outline "
          "for the silhouette and crystal faces, and fine parallel hatching inside each mineral domain; "
          "line hierarchy: outer boundary thick, crystal-face and grain edges medium, cleavage traces fine; "
          "%s"
          "mandatory annotations: a %s, a title block reading '%s', a specimen number, an orientation mark "
          "labelled 'front view', and leader lines to labelled domains; textbook geological drawing style, "
          "black and white, high contrast, clean geometry."
          % (a.sample, mn_en, en_s, a.title))
    zh = ("地质手标本素描：单件%s的正投影正视（或约15度俯视），纯黑白线条，白底均匀光，无透视，标本完整不缩短；"
          "只允许两类线：连续外轮廓与晶面棱线、矿物区内的平行细排线；线宽分级：外轮廓粗、晶面与颗粒边界中、解理纹细；"
          "%s必须出现：%s、图名『%s』、标本号、方位或『正视』标记、以及指向标注域的引线；风格为教科书式地质线描，"
          "黑白高对比，几何干净。" % (a.sample, mn_zh, zh_s, a.title))
    return en, zh


def build_section(a):
    en_s, zh_s = scale_text(a.scale_mm)
    mn_en, mn_zh = minerals_part(a.minerals)
    pol = POL.get(a.pol, a.pol)
    polzh = POL_ZH.get(a.pol, a.pol)
    mag_en = ("magnification %sx" % a.mag) if a.mag else "blank magnification field to be filled by hand"
    mag_zh = ("放大倍数 %sx" % a.mag) if a.mag else "放大倍数留空待本人填"
    en = ("Petrographic thin-section sketch, circular field of view of %s mm diameter, %s condition, "
          "monochrome black-line drawing on white, no colour, no relief shading, no depth of field; grains drawn "
          "as closed outlines with line weight following grain size; cleavage as sets of straight parallel fine "
          "lines; twinning as paired parallel bands; extinct domains left blank; %s"
          "mandatory annotations: field boundary circle, a %s, %s, the polarisation condition '%s', and a title "
          "block reading '%s'; textbook petrographic drawing style."
          % (a.field_mm, pol, mn_en, en_s, mag_en, pol, a.title))
    zh = ("镜下薄片素描：直径 %s mm 的圆形视域，%s，纯黑线条白底，无颜色、无浮雕感、无景深；颗粒画成闭合轮廓并按粒级分线粗；"
          "解理为一组平行细线；双晶纹为成对平行带；消光域留白；%s必须出现：视域边界圆、%s、%s、偏光条件『%s』、"
          "图名『%s』；风格为教科书式岩石薄片线描。" % (a.field_mm, polzh, mn_zh, zh_s, mag_zh, polzh, a.title))
    return en, zh


def build_fossil(a):
    en_s, zh_s = scale_text(a.scale_mm)
    en = ("Fossil specimen sketch, %s view, orthographic, monochrome ink line drawing on white, flat even "
          "lighting, no perspective; growth lines, radial ribs, suture lines, aperture margin and surface "
          "ornamentation kept as continuous precise lines; cut sections filled with parallel hatching only; "
          "mandatory annotations: a %s, an orientation note '%s', and a title block reading '%s'; no decorative "
          "shading, no beautifying of ornament." % (a.view, en_s, a.view, a.title))
    zh = ("化石素描：%s，正投影，纯墨线白底，均匀光，无透视；生长线、放射肋、缝合线、壳口边缘与壳饰保持为连续精确的线；"
          "切面只用平行排线充填；必须出现：%s、定向说明『%s』、图名『%s』；不做装饰性明暗，不美化纹饰。"
          % (a.view, zh_s, a.view, a.title))
    return en, zh


def build_outcrop(a):
    en_s, zh_s = scale_text(a.scale_mm)
    en = ("Field outcrop sketch, perspective allowed (distant objects smaller, higher and paler; near objects "
          "larger and crisper), monochrome pencil line drawing on white; outline first from near to far, then "
          "shadow hatching that follows surface relief, dense in shade and sparse in light; irrelevant vegetation "
          "omitted, joint sets and cross-bedding emphasised; different intrusive phases separated by standard "
          "geological hatch patterns; mandatory annotations: north arrow, a %s, stratigraphic and lithological "
          "symbols, a legend matching the hatching, and a title block reading '%s' with locality; subject: %s."
          % (en_s, a.title, a.sample))
    zh = ("露头素描：允许透视（远物更小更高更淡，近物更大更清），纯铅笔线条白底；先勾勒轮廓（由近及远），再加随面走的阴影线，"
          "明疏暗密；舍去干扰性植被，强调节理组与交错层理；不同期次岩体用标准地质花纹区分；必须出现：方位箭头、%s、"
          "地层与岩性符号、与花纹对应的图例、含地点与图名『%s』的图签；对象：%s。"
          % (zh_s, a.title, a.sample))
    return en, zh


BUILDERS = {
    "specimen": build_specimen,
    "section": build_section,
    "fossil": build_fossil,
    "outcrop": build_outcrop,
}


def print_list():
    print("可用图种（--kind）：")
    for k in ("specimen", "section", "fossil", "outcrop"):
        print("  %-9s %s" % (k, KINDS[k]))
    print("")
    print("示例：")
    print("  python sketch_prompt.py --kind specimen --sample 方铅矿 --scale-mm 20 --minerals \"Gn,Sp\"")
    print("  python sketch_prompt.py --kind section --pol xpl --field-mm 1.8 --mag 50 --minerals \"Qz,Pl,Bt\"")
    print("  python sketch_prompt.py --kind outcrop --sample \"交错层理砂岩露头\" --scale-mm 1000")


def main(argv=None):
    p = argparse.ArgumentParser(description="生成照片->地质素描的生图提示词")
    p.add_argument("--list", action="store_true", help="列出图种与示例")
    p.add_argument("--kind", choices=sorted(BUILDERS.keys()), help="图种")
    p.add_argument("--sample", default="样品", help="标本/化石/露头名称")
    p.add_argument("--title", default="图1 素描", help="图名")
    p.add_argument("--scale-mm", default=None, help="比例尺长度(mm)，由本人实测；缺省按图种给常见值")
    p.add_argument("--minerals", default="", help="矿物缩写，逗号分隔，如 Qz,Pl,Bt")
    p.add_argument("--pol", default="ppl", choices=["ppl", "xpl", "cono"], help="偏光条件")
    p.add_argument("--field-mm", default="1.8", help="薄片视域直径(mm)")
    p.add_argument("--mag", default="", help="放大倍数，留空表示待本人填")
    p.add_argument("--view", default="正视", help="化石定向视图")
    p.add_argument("--extra", default="", help="附加要求，原样追加到正向提示词")
    a = p.parse_args(argv)

    if a.scale_mm is None and not a.list:
        a.scale_mm = {"section": "0.5", "outcrop": "1000"}.get(a.kind or "", "20")

    if a.list:
        print_list()
        return 0
    if not a.kind:
        p.print_help()
        print("\n至少要给 --kind，或用 --list 看图种。")
        return 2

    en, zh = BUILDERS[a.kind](a)
    if a.extra:
        en = en + " " + a.extra
        zh = zh + " " + a.extra

    neg = NEG_COMMON + NEG_BY_KIND[a.kind]

    print("图种: %s" % a.kind)
    print(KINDS[a.kind])
    print("")
    print("--- 正向提示词（EN，直接贴给生图模型）---")
    print(en)
    print("")
    print("--- 中文对照（核验用，不贴给模型）---")
    print(zh)
    print("")
    print("--- 负向提示词 ---")
    print(", ".join(neg))
    print("")
    print("--- 参考图参数 ---")
    print("图生图重绘强度 0.35-0.5；参考图先去背景（只留标本/视域圆），薄片裁剪到视域边界。")
    print("一次只出一种图种。")
    print("")
    print("--- 出图后核验（8 项，配 scripts/sketch_check.py）---")
    for i, item in enumerate(CHECK, 1):
        print("%d. [ ] %s" % (i, item))
    return 0


if __name__ == "__main__":
    sys.exit(main())
