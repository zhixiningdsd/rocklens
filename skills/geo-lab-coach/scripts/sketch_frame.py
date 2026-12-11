#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sketch_frame.py —— 生成素描描摹底框（SVG）。

石镜 skill 用：AI 只给骨架（视域、比例尺、网格、图例位、图签），细节由本人观测后描上去。

用法示例：
  python sketch_frame.py --out a.svg --field-mm 1.8 --title "薄片素描" --sample TH-03 \
      --mag "10x/10x" --pol "正交偏光" --legend "Qz,Pl,Bt,Op"
"""
import argparse
import datetime
import sys

CANDIDATES = [0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0]


def pick_scale(field_mm):
    target = field_mm / 3.0
    best = CANDIDATES[0]
    for v in CANDIDATES:
        if v <= target:
            best = v
    return best


def build(args):
    w, h = args.w, args.h
    margin = 36
    field_px = min(h - 2 * margin - 130, w - 2 * margin - 250)
    if field_px < 120:
        field_px = 120
    fx = margin + 10
    fy = margin + 10
    px_per_mm = field_px / float(args.field_mm)

    bar_mm = pick_scale(args.field_mm)
    bar_px = bar_mm * px_per_mm
    seg = bar_px / 5.0

    parts = []
    parts.append('<?xml version="1.0" encoding="UTF-8"?>')
    parts.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="Microsoft YaHei, SimHei, sans-serif">' % (w, h, w, h))
    parts.append('<!-- STONE-MIRROR:frame field_mm=%s field_px=%d scalebar_mm=%s placeholder=%s -->' % (args.field_mm, field_px, bar_mm, 'yes' if args.placeholder else 'no'))
    parts.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (w, h))
    parts.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="#111" stroke-width="2"/>' % (margin, margin, w - 2 * margin, h - 2 * margin))

    # 视域
    parts.append('<g id="field">')
    if args.shape == "rect":
        parts.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fcfcfc" stroke="#111" stroke-width="2.4"/>' % (fx, fy, field_px, field_px))
    else:
        r = field_px / 2.0
        parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fcfcfc" stroke="#111" stroke-width="2.4"/>' % (fx + r, fy + r, r))
    # 网格
    if args.grid and args.grid > 1:
        step = field_px / float(args.grid)
        for i in range(1, args.grid):
            x = fx + i * step
            y = fy + i * step
            parts.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#dfe6ee" stroke-width="0.8"/>' % (x, fy, x, fy + field_px))
            parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#dfe6ee" stroke-width="0.8"/>' % (fx, y, fx + field_px, y))
    parts.append('</g>')

    # 描摹顺序提示
    tip_y = fy + field_px + 26
    parts.append('<text x="%d" y="%d" font-size="12" fill="#8a94a6">描摹顺序：外轮廓 → 主要相边界 → 次要相 → 内部构造 → 编号图例</text>' % (fx, tip_y))

    # 比例尺
    sb_y = tip_y + 34
    parts.append('<g id="scalebar" class="scalebar">')
    for i in range(5):
        fill = "#111" if i % 2 == 0 else "#ffffff"
        parts.append('<rect x="%.1f" y="%d" width="%.1f" height="8" fill="%s" stroke="#111" stroke-width="1"/>' % (fx + i * seg, sb_y, seg, fill))
    parts.append('<text x="%.1f" y="%d" font-size="13" fill="#111">%s mm</text>' % (fx + bar_px + 10, sb_y + 9, bar_mm))
    if args.placeholder:
        parts.append('<text x="%d" y="%d" font-size="14" fill="#c0392b" font-weight="bold">比例尺待实测</text>' % (fx, sb_y + 30))
    parts.append('</g>')

    # 图例
    lx = fx + field_px + 26
    ly = fy
    legend = [s.strip() for s in (args.legend or "").split(",") if s.strip()]
    parts.append('<g id="legend">')
    parts.append('<text x="%d" y="%d" font-size="14" fill="#111" font-weight="bold">图例</text>' % (lx, ly + 4))
    for i, name in enumerate(legend):
        yy = ly + 30 + i * 26
        parts.append('<rect x="%d" y="%d" width="22" height="16" fill="none" stroke="#111" stroke-width="1"/>' % (lx, yy))
        parts.append('<text x="%d" y="%d" font-size="12" fill="#111">%d</text>' % (lx + 6, yy + 13, i + 1))
        parts.append('<text x="%d" y="%d" font-size="13" fill="#111">%s</text>' % (lx + 30, yy + 13, name))
    if not legend:
        parts.append('<text x="%d" y="%d" font-size="12" fill="#8a94a6">（编号与矿物名逐项填）</text>' % (lx, ly + 34))
    parts.append('</g>')

    # 图签
    tx, ty, tw, th = w - margin - 320, h - margin - 96, 310, 86
    parts.append('<g id="titleblock" class="titleblock">')
    parts.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fff" stroke="#111" stroke-width="1.6"/>' % (tx, ty, tw, th))
    rows = [
        ("样品/薄片号", args.sample),
        ("对象", args.title),
        ("放大倍数/视域", (args.mag if args.mag else ("物方 " + str(args.field_mm) + " mm")) + ("（待实测）" if args.placeholder else "")),
        ("偏光条件", args.pol),
        ("绘图人 / 日期", (args.author + " / " + datetime.date.today().isoformat())),
    ]
    for i, (k, v) in enumerate(rows):
        yy = ty + 18 + i * 15
        parts.append('<text x="%d" y="%d" font-size="11" fill="#5b6474">%s</text>' % (tx + 8, yy, k))
        parts.append('<text x="%d" y="%d" font-size="12" fill="#111">%s</text>' % (tx + 100, yy, v))
    parts.append('</g>')

    # 合规水印
    parts.append('<text x="%d" y="%d" font-size="10" fill="#b0b8c6">AI 辅助生成骨架 · 细节须本人观测后补绘 · 需核验</text>' % (margin + 4, h - margin - 6))
    parts.append('</svg>')
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser(description="生成地质素描描摹底框 SVG")
    ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int, default=860)
    ap.add_argument("--h", type=int, default=620)
    ap.add_argument("--field-mm", type=float, default=1.8, help="物方视域直径/边长（mm）")
    ap.add_argument("--placeholder", action="store_true", help="视域未实测：图上印「比例尺待实测」，供 sketch_check 记 WARN")
    ap.add_argument("--shape", choices=["circle", "rect"], default="circle")
    ap.add_argument("--grid", type=int, default=4)
    ap.add_argument("--title", default="素描")
    ap.add_argument("--sample", default="")
    ap.add_argument("--mag", default="")
    ap.add_argument("--pol", default="单偏光")
    ap.add_argument("--author", default="")
    ap.add_argument("--legend", default="")
    args = ap.parse_args()
    svg = build(args)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)
    print("written: " + args.out)
    print("field_mm=%s  scalebar=%s mm%s" % (args.field_mm, pick_scale(args.field_mm),
          "  PLACEHOLDER=比例尺待实测" if args.placeholder else ""))


if __name__ == "__main__":
    sys.exit(main())
