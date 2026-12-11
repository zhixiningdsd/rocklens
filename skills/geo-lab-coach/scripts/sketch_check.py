#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sketch_check.py —— 素描图规范检查，输出检查表（Markdown）。

检查 SVG 或 UTF-8 文本记录。使用 --minerals 时启用逐矿物核对及水印检查。
手绘纸图请用 references/cards/drawing-spec.md 的自检表人工核。

用法：python sketch_check.py --file a.svg
"""
import argparse
import re
import sys

RULES = [
    ("比例尺", lambda t: ("scalebar" in t.lower() or "比例尺" in t), "没有比例尺。补一条黑白相间线段并标实际长度（如 1 mm）。"),
    ("比例尺实际长度", lambda t: re.search(r"scalebar_mm\s*=", t) is not None or re.search(r"\d+(\.\d+)?\s*mm", t) is not None, "比例尺没写实际长度。"),
    ("图签", lambda t: ("titleblock" in t.lower() or "图签" in t), "缺图签（样品号/对象/放大倍数/偏光条件/绘图人/日期）。"),
    ("放大倍数或视域", lambda t: ("放大倍数" in t) or re.search(r"\d+\s*x", t) is not None or ("物方" in t), "图签缺放大倍数或物方视域。"),
    ("偏光条件", lambda t: ("偏光" in t), "图签缺偏光条件（单偏光/正交偏光/锥光）——镜下图必须写。"),
    ("图例", lambda t: ("legend" in t.lower() or "图例" in t), "缺图例。"),
    # 纯文本记录（无 SVG 标签）不参与线条计数，避免把「说明文字」误判成「没画线」。
    ("边界线", lambda t: ("<" not in t) or (t.lower().count("<path") + t.lower().count("<polyline") + t.lower().count("<line")) >= 3, "没画到 3 条线以上，边界可能还没开始画或未闭合。"),
    ("AI 生成标注", lambda t: ("AI" in t and ("骨架" in t or "辅助" in t)), "缺 AI 辅助生成标注（竞赛要求 AI 生成内容必须标注）。"),
]


def mineral_rules(minerals):
    for mineral in minerals:
        # Require a status attached to the mineral, not just somewhere in the file.
        marker = re.compile(
            r"(?<!\w)" + re.escape(mineral)
            + r"(?!\w)[ \t]*(?:[:：=（(][ \t]*)?(?:已核|待核)",
            re.IGNORECASE,
        )
        yield (
            "矿物核对（%s）" % mineral,
            marker.search,
            "缺 %s 的核对状态。请记录“%s：已核”或“%s：待核”。" % (mineral, mineral, mineral),
        )
    yield (
        "AI 辅助底图水印",
        lambda t: re.search(r"AI\s*辅助|\bwatermarked\b", t, re.IGNORECASE),
        "缺 AI 辅助底图水印。请标注“AI 辅助底图”或“watermarked”。",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--minerals", help="需核对的矿物，逗号分隔，如 Qz,Pl")
    args = ap.parse_args()
    try:
        with open(args.file, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("读取失败: %s" % e)
        return 2
    except UnicodeDecodeError:
        print("这不是文本文件（图片或二进制）：%s" % args.file)
        print("本脚本只核对**文字标注**（SVG / .txt 图签说明），不识别图像内容。")
        print("正确用法：python sketch_check.py --file 你的图签.txt --minerals Qz,Pl")
        return 3

    m = re.search(r"field_mm=([\d.]+)", text)
    field = m.group(1) if m else "未声明"

    rows = []
    passed = 0
    warns = 0
    placeholder = "比例尺待实测" in text
    rules = RULES
    if args.minerals is not None:
        labels = {name.casefold(): name for name in re.split(r"[,，\s]+", args.minerals) if name}
        rules = RULES[:-1] + list(mineral_rules(labels.values()))
    for name, fn, fix in rules:
        try:
            ok = bool(fn(text))
        except Exception:
            ok = False
        if ok:
            if placeholder and name == "比例尺实际长度":
                warns += 1
                rows.append((name, "WARN", "视域未实测：交作业前须补测直径，把占位值换成实测值。"))
                continue
            passed += 1
        rows.append((name, "通过" if ok else "未通过", "" if ok else fix))

    print("# 素描图检查表")
    print("")
    print("- 文件：%s" % args.file)
    print("- 视域：%s mm" % field)
    print("- 结果：%d/%d 项通过%s" % (passed, len(rows), "，%d 项 WARN（待补测）" % warns if warns else ""))
    print("")
    print("| 检查项 | 结果 | 改法 |")
    print("|---|---|---|")
    for name, ok, fix in rows:
        print("| %s | %s | %s |" % (name, ok, fix if fix else "—"))
    print("")
    if passed + warns < len(rows):
        print("下一步只改第一条“未通过”，改完再跑一次本检查。")
    elif warns:
        print("格式项已齐，但比例尺是占位值：交作业前补测视域直径，重出一版底图再检查。")
    else:
        print("规范项已齐。下一步：核对图例编号与图中编号是否一一对应，并确认没有未观测的细节。")
    print("")
    print("> 核验边界：比例尺、偏光条件、图签、水印等**格式要素**由本脚本自动核查；**矿物轮廓与结构内容的准确性须人眼对照镜下复核**。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
