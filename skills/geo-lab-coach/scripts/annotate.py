#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为照片生成编号标注，保留原图。

默认 --tier auto：Windows 有 PowerShell 且输入为 PNG/JPEG/BMP 时优先生成位图；
否则有 --out 时生成 SVG，剩余情况生成 Markdown 方位表。
--tier 1 强制尝试 Windows 位图，失败后尝试 SVG。
--tier 2 强制尝试跨平台 SVG，--tier 3 直接生成跨平台 Markdown 方位表。
位图默认写到原图旁的 <原图名>_numbered.png，可用 --numbered 指定路径。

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
import math
import os
import shutil
import subprocess
import sys
import tempfile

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
    raise ValueError("marks.json 必须是对象或数组")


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


def find_powershell():
    if os.name == "nt":
        return shutil.which("powershell") or shutil.which("pwsh")
    return None


def check_output(path, img):
    if img and (os.path.normcase(os.path.realpath(path)) ==
                os.path.normcase(os.path.realpath(img)) or
                (os.path.exists(path) and os.path.exists(img) and os.path.samefile(path, img))):
        raise ValueError("输出路径指向原图")


def write_output(path, content, img):
    check_output(path, img)
    # v2.2.1：改用同级显式暂存（tempfile.TemporaryDirectory 在本机报 WinError 5）。
    target = os.path.abspath(path)
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    staged = target + ".part"
    try:
        with open(staged, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(staged, target)
    finally:
        try:
            if os.path.isfile(staged):
                os.remove(staged)
        except OSError:
            pass


def mark_position(mark):
    # 箭头以箭头尖端为锚点，与 SVG 编号位置一致。
    x, y = mark.get("x", 0.5), mark.get("y", 0.5)
    if mark.get("type") == "arrow":
        x, y = mark.get("to_x", x), mark.get("to_y", y)
    x, y = float(x), float(y)
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ValueError("坐标必须是有限数值")
    return x, y


DRAW_NUMBERED = r"""
$ErrorActionPreference = 'Stop'
try {
    Add-Type -AssemblyName System.Drawing
    $job = [Console]::In.ReadToEnd() | ConvertFrom-Json
    [IO.File]::Copy($job.img, $job.copy)
    $source = [Drawing.Bitmap]::new([string]$job.copy)
    try {
        $bitmap = [Drawing.Bitmap]::new($source.Width, $source.Height)
        try {
            $g = [Drawing.Graphics]::FromImage($bitmap)
            try {
                $g.DrawImageUnscaled($source, 0, 0)
                $g.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
                $g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
                $r = [Math]::Min([Math]::Max(18, [Math]::Round($bitmap.Width * 0.022)),
                                 [Math]::Min($bitmap.Width, $bitmap.Height) / 2.0)
                $font = [Drawing.Font]::new('Microsoft YaHei', [single]($r * 0.95),
                    [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
                if ($font.Name -ne 'Microsoft YaHei') {
                    $font.Dispose()
                    $font = [Drawing.Font]::new('Arial', [single]($r * 0.95),
                        [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
                }
                $format = [Drawing.StringFormat]::new()
                $pen = [Drawing.Pen]::new([Drawing.Color]::Black, [single]([Math]::Max(2, $r / 8)))
                try {
                    if ($font.Name -notin @('Microsoft YaHei', 'Arial')) {
                        throw 'Microsoft YaHei or Arial is unavailable'
                    }
                    $format.Alignment = [Drawing.StringAlignment]::Center
                    $format.LineAlignment = [Drawing.StringAlignment]::Center
                    foreach ($mark in $job.marks) {
                        $x = [double]$mark.x
                        $y = [double]$mark.y
                        if (-not $job.pixels) {
                            $x *= $bitmap.Width
                            $y *= $bitmap.Height
                        }
                        $x = [Math]::Min([Math]::Max($x, $r), $bitmap.Width - $r)
                        $y = [Math]::Min([Math]::Max($y, $r), $bitmap.Height - $r)
                        $box = [Drawing.RectangleF]::new(($x - $r), ($y - $r), ($r * 2), ($r * 2))
                        $g.FillEllipse([Drawing.Brushes]::White, $box)
                        $g.DrawEllipse($pen, $box.X, $box.Y, $box.Width, $box.Height)
                        $g.DrawString([string]$mark.n, $font, [Drawing.Brushes]::Black, $box, $format)
                        if ($mark.tag) {
                            $tagWidth = $g.MeasureString([string]$mark.tag, $font).Width
                            $tagX = $box.Right
                            if ($tagX + $tagWidth -gt $bitmap.Width) {
                                $tagX = [Math]::Max(0, $box.Left - $tagWidth)
                            }
                            $tagBox = [Drawing.RectangleF]::new($tagX, ($y - $r * 0.65),
                                $tagWidth, ($r * 1.3))
                            $g.FillRectangle([Drawing.Brushes]::White, $tagBox)
                            $g.DrawString([string]$mark.tag, $font, [Drawing.Brushes]::Black,
                                $tagBox, $format)
                        }
                    }
                } finally {
                    $pen.Dispose()
                    $format.Dispose()
                    $font.Dispose()
                }
            } finally { $g.Dispose() }
            $bitmap.Save([string]$job.output, [Drawing.Imaging.ImageFormat]::Png)
        } finally { $bitmap.Dispose() }
    } finally { $source.Dispose() }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
"""


def draw_numbered(powershell, img, path, marks, pixels):
    check_output(path, img)
    points = []
    for i, mark in enumerate(marks):
        x, y = mark_position(mark)
        number = str(mark.get("n", i + 1))
        number = number.translate(str.maketrans("①②③④⑤⑥⑦⑧⑨", "123456789"))
        tag = number if number.startswith("S") and number[1:].isascii() and number[1:].isdigit() else ""
        points.append({"x": x, "y": y, "n": number[1:] if tag else number, "tag": tag})
    # v2.2.1：不用 TemporaryDirectory（本机实测 WinError 5），改用同级显式暂存文件。
    parent = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(parent, exist_ok=True)
    staged = os.path.abspath(path) + ".part"
    copy_src = os.path.abspath(path) + ".src"
    job = {"img": os.path.abspath(img), "copy": copy_src,
           "output": staged, "marks": points, "pixels": pixels}
    try:
        result = subprocess.run([powershell, "-NoProfile", "-Command", DRAW_NUMBERED],
                                input=json.dumps(job), encoding="utf-8", errors="replace",
                                capture_output=True, timeout=60)
        if result.returncode or not os.path.isfile(staged):
            raise RuntimeError(result.stderr.strip() or "PowerShell 未生成 PNG")
        os.replace(staged, path)
    finally:
        for p in (staged, copy_src):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except OSError:
                pass


def md_cell(value):
    return str(value if value is not None else "").replace("\\", "\\\\").replace("|", "\\|").replace(
        "\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")


def anchor_table(marks, title, width, height, pixels):
    cells = (("左上", "中上", "右上"), ("左中", "中心", "右中"), ("左下", "中下", "右下"))
    rows = ["# " + md_cell(title or "方位锚点"), "",
            "| 编号 | 九宫格方位 | 钟面方位 | 相对位置百分比 | 显著外观特征 |",
            "|---|---|---|---|---|"]
    for i, mark in enumerate(marks):
        try:
            x, y = mark_position(mark)
            if pixels:
                x, y = x / width, y / height
            col = 0 if x < 1 / 3 else 1 if x < 2 / 3 else 2
            row = 0 if y < 1 / 3 else 1 if y < 2 / 3 else 2
            sector = cells[row][col]
            angle = math.atan2(x - 0.5, 0.5 - y)
            hour = math.floor(angle * 6 / math.pi + 0.5) % 12 or 12
            clock = "中心" if (x, y) == (0.5, 0.5) else "%d 点方向" % hour
            position = "x=%.1f%%, y=%.1f%%" % (x * 100, y * 100)
        except (ValueError, TypeError, OverflowError):
            sector = clock = position = ""
        feature = " — ".join(str(mark[key]) for key in ("label", "description", "note")
                             if mark.get(key))
        rows.append("| %s | %s | %s | %s | %s |" %
                    (md_cell(mark.get("n", i + 1)), sector, clock, position, md_cell(feature)))
    return "\n".join(rows) + "\n"


def reason(error):
    return " ".join(str(error).split())[:250] or type(error).__name__


def output_svg(args, marks, title, width, height):
    if not args.out:
        raise ValueError("缺少 --out")
    if args.grid:
        if args.grid < 0:
            raise ValueError("--grid 需为正整数")
        svg = build_grid(args.grid, width, height)
    else:
        if not args.img or not os.path.isfile(args.img):
            raise ValueError("找不到原图")
        svg = build_svg(args.img, marks, width, height, args.pixels, title,
                        os.path.dirname(os.path.abspath(args.out)))
    write_output(args.out, svg, args.img)


def main():
    ap = argparse.ArgumentParser(description="照片编号位图、SVG 覆盖层或方位锚点表")
    ap.add_argument("--img", help="原图路径（不修改）")
    ap.add_argument("--marks", help="标注 JSON")
    ap.add_argument("--out", help="输出 SVG")
    ap.add_argument("--md", help="输出 Markdown")
    ap.add_argument("--size", help="画布 WxH，如 1200x900；默认从 marks 或 1200x900")
    ap.add_argument("--pixels", action="store_true", help="坐标按像素读")
    ap.add_argument("--grid", type=int, default=0, help="只出 N×N 九宫格参考图")
    ap.add_argument("--title", default="", help="图题")
    ap.add_argument("--tier", choices=("auto", "1", "2", "3"), default="auto")
    ap.add_argument("--numbered", help="输出编号 PNG")
    try:
        args = ap.parse_args()
    except SystemExit as error:
        if error.code:
            print(anchor_table([], "", 1200, 900, False), end="")
            print("TIER=3 OUT=stdout")
        return

    marks, title, size = [], args.title, None
    if args.marks:
        try:
            loaded_title, loaded_marks, size = load_marks(args.marks)
            if not isinstance(loaded_marks, list):
                raise ValueError("marks 必须是数组")
            marks = [mark for mark in loaded_marks if isinstance(mark, dict)]
            title = title or loaded_title
        except Exception as error:
            print("marks: " + reason(error))

    width, height = 1200, 900
    try:
        dimensions = args.size.lower().split("x") if args.size else size
        if dimensions is not None:
            w, h = map(int, dimensions)
            if w <= 0 or h <= 0:
                raise ValueError("宽高须为正整数")
            width, height = w, h
    except (ValueError, TypeError, OverflowError) as error:
        print("size: " + reason(error))

    powershell = None
    try:
        if args.tier in ("auto", "1") and not args.grid:
            powershell = find_powershell()
    except Exception as error:
        print("PowerShell: " + reason(error))
    tier = args.tier
    if tier == "auto":
        supported = args.img and os.path.splitext(args.img)[1].lower() in (".png", ".jpg", ".jpeg", ".bmp")
        tier = "1" if supported and powershell else "2" if args.out else "3"
    if tier == "1" and args.grid:
        tier = "2"

    output = "stdout"
    if tier == "1":
        try:
            if not powershell:
                raise RuntimeError("PowerShell 不可用")
            if not args.img:
                raise ValueError("缺少 --img")
            numbered = args.numbered or os.path.splitext(args.img)[0] + "_numbered.png"
            draw_numbered(powershell, args.img, numbered, marks, args.pixels)
            output = numbered
        except Exception as error:
            print("tier=2 (tier1 failed: %s)" % reason(error))
            tier = "2"
        else:
            if args.out:
                try:
                    if os.path.normcase(os.path.realpath(args.out)) == os.path.normcase(os.path.realpath(numbered)):
                        raise ValueError("--out 与 --numbered 指向同一路径")
                    output_svg(args, marks, title, width, height)
                except Exception as error:
                    print("SVG: " + reason(error))

    if tier == "2":
        try:
            output_svg(args, marks, title, width, height)
            output = args.out
            if args.grid:
                print("grid %dx%d -> %s" % (args.grid, args.grid, args.out))
            else:
                print("annotated %d marks -> %s" % (len(marks), args.out))
        except Exception as error:
            print("tier=3 (tier2 failed: %s)" % reason(error))
            tier = "3"

    if tier == "3":
        table = anchor_table(marks, title, width, height, args.pixels)
        if args.md:
            try:
                write_output(args.md, table, args.img)
                output = args.md
            except Exception as error:
                print("Markdown: " + reason(error))
        if output == "stdout":
            print(table, end="")
    elif args.md and not args.grid:
        try:
            if os.path.normcase(os.path.realpath(args.md)) in {
                    os.path.normcase(os.path.realpath(path)) for path in (output, args.out) if path}:
                raise ValueError("--md 与图形输出指向同一路径")
            write_output(args.md, to_md(marks, title), args.img)
            print("legend -> %s" % args.md)
        except Exception as error:
            print("Markdown: " + reason(error))

    print("TIER=%s OUT=%s" % (tier, output))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    main()
