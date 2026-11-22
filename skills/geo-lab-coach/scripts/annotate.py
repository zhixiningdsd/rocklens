#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在照片上生成圈注覆盖层（SVG），原图不改、不重编码。

用法：
  python annotate.py --img thin.jpg --marks marks.json --out thin.annotated.svg --md thin.marks.md
  python annotate.py --grid 3 --out grid3.svg          # 只出九宫格参考图

marks.json 支持两种写法：
  {"title": "薄片证据", "marks": [ ... ]}
  [ ... ]

每个 mark：
  {"n": 1, "type": "circle", "x": 0.42, "y": 0.55, "r": 0.06,
   "label": "石英", "note": "一级灰白，平行消光"}
  {"type": "arrow", "x": 0.30, "y": 0.40, "to_x": 0.42, "to_y": 0.55, "label": "解理"}
  {"type": "point", "x": 0.5, "y": 0.5}
  {"type": "box", "x": 0.2, "y": 0.2, "w": 0.2, "h": 0.1}

坐标默认归一化（0-1）；加 --pixels 时按像素读。纯标准库。
"""
import argparse
import json
import os
import sys

FONT = "'Noto Sans CJK SC','Microsoft YaHei','PingFang SC',sans-serif"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def load_marks(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if isinstance(data, dict):
        title = data.get("title", "")
        marks = data.get("marks", [])
        size = data.get("size")
        return title, marks, size
    if isinstance(data, list):
        return "", data, None
    raise SystemExit("marks.json 必须是对象或数组")


def href_for(img, out_dir):
    img_abs = os.path.abspath(img)
    try:
        rel = os.path.relpath(img_abs, os.path.abspath(out_dir))
    except ValueError:
        rel = img_abs
    return rel.replace(os.sep, "/")


def norm(v, total, pixels):
    return float(v) if pixels else float(v) * total


def build_svg(img, marks, width, height, pixels, title, out_dir):
    href = href_for(img, out_dir)
    lines = []
    pad = int(height * 0.10)
    total_h = height + pad + 30 * len(marks) + 20
    lines.append(
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'width="%d" height="%d" viewBox="0 0 %d %d">' % (width, total_h, width, total_h))
    lines.append('<rect width="100%" height="100%" fill="#ffffff"/>')
    if title:
        lines.append('<text x="16" y="28" font-family="%s" font-size="20" fill="#111">%s</text>'
                     % (FONT, esc(title)))
    top = 40 if title else 8
    lines.append('<image x="0" y="%d" width="%d" height="%d" xlink:href="%s" '
                 'preserveAspectRatio="xMidYMid meet"/>' % (top, width, height, esc(href)))
    lines.append('<rect x="0" y="%d" width="%d" height="%d" fill="none" '
                 'stroke="#333" stroke-width="1"/>' % (top, width, height))

    legend_y = top + height + 26
    for i, m in enumerate(marks):
        n = m.get("n", i + 1)
        typ = m.get("type", "circle")
        x = norm(m.get("x", 0.5), width, pixels)
        y = norm(m.get("y", 0.5), height, pixels) + top
        label = m.get("label", "")
        note = m.get("note", "")
        color = m.get("color", "#e5322d")
        if typ == "circle":
            r = norm(m.get("r", 0.05), min(width, height), pixels)
            lines.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="3"/>'
                         % (x, y, max(r, 6), esc(color)))
        elif typ == "point":
            lines.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s"/>' % (x, y, esc(color)))
        elif typ == "box":
            w = norm(m.get("w", 0.1), width, pixels)
            h = norm(m.get("h", 0.1), height, pixels)
            lines.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" '
                         'stroke="%s" stroke-width="3" stroke-dasharray="8 4"/>'
                         % (x, y, w, h, esc(color)))
        elif typ == "arrow":
            tx = norm(m.get("to_x", m.get("x", 0.5)), width, pixels)
            ty = norm(m.get("to_y", m.get("y", 0.5)), height, pixels) + top
            lines.append('<defs><marker id="ah%d" markerWidth="10" markerHeight="10" refX="8" refY="3" '
                         'orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="%s"/></marker></defs>'
                         % (i, esc(color)))
            lines.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                         'stroke-width="3" marker-end="url(#ah%d)"/>' % (x, y, tx, ty, esc(color), i))
            x, y = tx, ty
        # 编号牌
        bx = min(max(x + 10, 4), width - 34)
        by = min(max(y - 34, top + 4), top + height - 30)
        lines.append('<circle cx="%.1f" cy="%.1f" r="15" fill="%s"/>' % (bx, by, esc(color)))
        lines.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="16" fill="#fff" '
                     'text-anchor="middle">%s</text>' % (bx, by + 6, FONT, esc(n)))
        if label:
            lines.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="15" fill="#111">%s</text>'
                         % (bx + 20, by + 5, FONT, esc(label)))
        # 图例
        text = "%s%s" % (str(n) + ". ", label)
        if note:
            text += "  — " + note
        lines.append('<text x="16" y="%d" font-family="%s" font-size="15" fill="#222">%s</text>'
                     % (legend_y + i * 28, FONT, esc(text)))
    lines.append('</svg>')
    return chr(10).join(lines)


def build_grid(n, width, height):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
             % (width, height, width, height),
             '<rect width="100%" height="100%" fill="#fafafa"/>']
    step_x = width / float(n)
    step_y = height / float(n)
    for i in range(1, n):
        lines.append('<line x1="%.1f" y1="0" x2="%.1f" y2="%d" stroke="#999" stroke-width="1" '
                     'stroke-dasharray="6 4"/>' % (i * step_x, i * step_x, height))
        lines.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="#999" stroke-width="1" '
                     'stroke-dasharray="6 4"/>' % (i * step_y, width, i * step_y))
    names = {2: ["1", "2"], 3: ["上左", "上中", "上右", "中左", "中", "中右", "下左", "下中", "下右"],
             4: [str(i) for i in range(1, 17)]}
    cells = names.get(n) or [str(i) for i in range(1, n * n + 1)]
    for r in range(n):
        for c in range(n):
            idx = r * n + c
            if idx < len(cells):
                lines.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="18" fill="#666" '
                             'text-anchor="middle">%s</text>'
                             % (c * step_x + step_x / 2, r * step_y + step_y / 2, FONT, cells[idx]))
    lines.append('</svg>')
    return chr(10).join(lines)


def to_md(marks, title):
    out = ["# 标注清单", ""]
    if title:
        out.append("**%s**" % title)
        out.append("")
    out.append("| 编号 | 名称 | 位置 | 依据/备注 |")
    out.append("|---|---|---|---|")
    for i, m in enumerate(marks):
        n = m.get("n", i + 1)
        pos = "x=%.2f, y=%.2f" % (float(m.get("x", 0)), float(m.get("y", 0)))
        out.append("| %s | %s | %s | %s |" % (n, m.get("label", ""), pos, m.get("note", "")))
    out.append("")
    out.append("位置为归一化坐标（0–1，原点在左上）。")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="照片圈注覆盖层（SVG）")
    ap.add_argument("--img", help="原图路径（不修改）")
    ap.add_argument("--marks", help="标注 JSON")
    ap.add_argument("--out", required=True, help="输出 SVG")
    ap.add_argument("--md", help="同时输出标注清单 Markdown")
    ap.add_argument("--size", help="画布 WxH，如 1200x900；默认从 marks 或 1200x900")
    ap.add_argument("--pixels", action="store_true", help="坐标按像素读")
    ap.add_argument("--grid", type=int, default=0, help="只出 N×N 九宫格参考图")
    ap.add_argument("--title", default="", help="图题")
    args = ap.parse_args()

    width, height = 1200, 900
    if args.size:
        try:
            width, height = [int(v) for v in args.size.lower().split("x")]
        except ValueError:
            raise SystemExit("--size 需形如 1200x900")

    out_dir = os.path.dirname(os.path.abspath(args.out)) or "."

    if args.grid:
        svg = build_grid(args.grid, width, height)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(svg)
        print("grid %dx%d -> %s" % (args.grid, args.grid, args.out))
        return

    if not args.img or not args.marks:
        raise SystemExit("需要 --img 与 --marks（或用 --grid）")
    if not os.path.exists(args.img):
        raise SystemExit("找不到原图：%s" % args.img)

    title, marks, size = load_marks(args.marks)
    title = args.title or title
    if size and not args.size and isinstance(size, (list, tuple)) and len(size) == 2:
        width, height = int(size[0]), int(size[1])
    if not marks:
        raise SystemExit("marks 为空")

    svg = build_svg(args.img, marks, width, height, args.pixels, title, out_dir)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)

    if args.md:
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(to_md(marks, title))

    print("annotated %d marks -> %s" % (len(marks), args.out))
    if args.md:
        print("legend -> %s" % args.md)


if __name__ == "__main__":
    main()
