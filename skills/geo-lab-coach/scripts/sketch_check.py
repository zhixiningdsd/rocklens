#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sketch_check.py —— 素描图规范检查，输出检查表（Markdown）。

只检 SVG（sketch_frame.py 生成的，或学生自己画的 SVG）。
手绘纸图请用 references/cards/drawing-spec.md 的自检表人工核。

用法：python sketch_check.py --file a.svg
"""
import argparse
import re
import sys

RULES = [
    ("比例尺", lambda t: ("scalebar" in t or "scalebar" in t.lower()), "没有比例尺。补一条黑白相间线段并标实际长度（如 1 mm）。"),
    ("比例尺实际长度", lambda t: re.search(r"scalebar_mm\s*=", t) is not None or re.search(r"\d+(\.\d+)?\s*mm", t) is not None, "比例尺没写实际长度。"),
    ("图签", lambda t: "titleblock" in t.lower(), "缺图签（样品号/对象/放大倍数/偏光条件/绘图人/日期）。"),
    ("放大倍数或视域", lambda t: ("放大倍数" in t) or re.search(r"\d+\s*x", t) is not None or ("物方" in t), "图签缺放大倍数或物方视域。"),
    ("偏光条件", lambda t: ("偏光" in t), "图签缺偏光条件（单偏光/正交偏光/锥光）——镜下图必须写。"),
    ("图例", lambda t: "legend" in t.lower(), "缺图例。"),
    ("边界线", lambda t: (t.lower().count("<path") + t.lower().count("<polyline") + t.lower().count("<line")) >= 3, "没画到 3 条线以上，边界可能还没开始画或未闭合。"),
    ("AI 生成标注", lambda t: ("AI" in t and ("骨架" in t or "辅助" in t)), "缺 AI 辅助生成标注（竞赛要求 AI 生成内容必须标注）。"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    args = ap.parse_args()
    try:
        with open(args.file, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("读取失败: %s" % e)
        return 2

    m = re.search(r"field_mm=([\d.]+)", text)
    field = m.group(1) if m else "未声明"

    rows = []
    passed = 0
    for name, fn, fix in RULES:
        try:
            ok = bool(fn(text))
        except Exception:
            ok = False
        if ok:
            passed += 1
        rows.append((name, ok, "" if ok else fix))

    print("# 素描图检查表")
    print("")
    print("- 文件：%s" % args.file)
    print("- 视域：%s mm" % field)
    print("- 结果：%d/%d 项通过" % (passed, len(rows)))
    print("")
    print("| 检查项 | 结果 | 改法 |")
    print("|---|---|---|")
    for name, ok, fix in rows:
        print("| %s | %s | %s |" % (name, "通过" if ok else "未通过", fix if fix else "—"))
    print("")
    if passed < len(rows):
        print("下一步只改第一条“未通过”，改完再跑一次本检查。")
    else:
        print("规范项已齐。下一步：核对图例编号与图中编号是否一一对应，并确认没有未观测的细节。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
