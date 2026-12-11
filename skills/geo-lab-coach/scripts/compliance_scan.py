"""按固定口径扫描技能目录中的 Markdown 和 Python 文本。"""

import argparse
import json
from pathlib import Path
import re
import sys


ROCK = r"(?:深成岩|浅成岩)(?:[\s`*]*(?:[、和与及/]|以及)[\s`*]*(?:深成岩|浅成岩))?"
LINK = r"[\s`*「」『』“”]*(?:[=＝]+|也就是|就是|即是|即为|等同于|等于|即)[\s`*「」『』“”]*"
NUMBER = r"\d+(?:[.．]\d+)?"
PERCENT = NUMBER + r"\s*[%％]"
COMPARISON = r"(?:[<>＜＞][=＝]?|[≥≤]|[大小高低][于於]|[<>＜＞]于|超过|不足|不低于|不高于|至少|至多)"
THRESHOLD = re.compile(
    rf"(?:{COMPARISON}\s*{PERCENT}|{PERCENT}\s*(?:以上|以下|及以上|及以下))"
)
B5 = re.compile(r"(?<![A-Za-z0-9_])B5(?![A-Za-z0-9_])|成矿构造", re.IGNORECASE)
OPTICAL = re.compile(r"偏光|干涉色|光性|消光|多色性")
LEGACY = re.compile("粗玄岩")
# 否定句／背景说明豁免：这些行是在声明「不许这么用」，不是违规本身。
NEGATION = re.compile(
    "不进|只作|仅作|绝不|不作|不用于|禁止|排除|待核|缺失|待补|只作背景|不使用|改称|口径冲突"
)

# 行内规则依次给出规则号、级别、命中模式、同一行豁免模式和修改建议。
LINE_RULES = (
    (1, "error", re.compile(rf"{ROCK}{LINK}侵入岩|侵入岩{LINK}{ROCK}"), None,
     "改为包含关系：侵入岩包括深成岩和浅成岩。"),
    (4, "error", re.compile("变品糜陵岩"), None, "改为「变晶糜棱岩」。"),
    (4, "error", re.compile("初糜棱岩|超糜棱岩|糜棱岩化"), re.compile("参考|亚类"),
     "用「糜棱岩系列」讲解，保留亚类名时在同一行标明仅作参考。"),
    (5, "warn", re.compile(
        r"第\s*\d+\s*页|(?<![A-Za-z0-9])(?:p\s*\.\s*\d+|p\d{3,})"
        r"(?:\s*[-–—－~～至]\s*(?:p\.?\s*)?\d+)?",
        re.IGNORECASE,
    ), None, "删除硬性页号，或改用知识点名称定位。"),
    (6, "warn", re.compile(
        THRESHOLD.pattern,
        re.IGNORECASE,
    ), re.compile("本地 OCR，待核"), "复核 OCR 数值，或在同一行标注「本地 OCR，待核」。"),
)


def excerpt(line, match):
    line_start = len(line) - len(line.lstrip())
    line_end = len(line.rstrip())
    if line_end - line_start <= 80:
        return line.strip()
    start = max(line_start, match.start() - 24)
    prefix = "…" if start > line_start else ""
    end = start + 80 - len(prefix)
    if end >= line_end:
        return prefix + line[start:line_end]
    return prefix + line[start:end - 1] + "…"


def scan_file(relative_path, lines):
    findings = []
    # 三个 index-*.md 是导航索引（页号＝本地 OCR 页序，已明示非印刷页码），整文件豁免页号与旧称规则。
    is_index = relative_path.startswith("references/data/index")
    # 自编判据表（矿物/岩石/结构构造）里的百分比是判据本身，不是 OCR 待核数值，豁免 R6 阈值提醒。
    is_authored = (relative_path.startswith("references/data/rocks-")
                   or relative_path.startswith("references/data/minerals-")
                   or relative_path == "references/data/rock-textures-structures.md"
                   or relative_path == "references/data/rock-pairs-index.md")
    paragraph = []

    def report(number, line, match, rule, level, suggestion):
        findings.append({
            "file": relative_path,
            "line": number,
            "rule": rule,
            "level": level,
            "text": excerpt(line, match),
            "suggestion": suggestion,
        })

    def scan_paragraph():
        has_granulite = any("变粒岩" in line for _, line in paragraph)
        has_b5 = any(B5.search(line) for _, line in paragraph)
        for number, line in paragraph:
            if NEGATION.search(line):
                continue
            threshold = THRESHOLD.search(line) if has_granulite else None
            if threshold:
                report(number, line, threshold, 3, "error", "按课堂口径说明变粒岩，删除百分比阈值。")
            optical = OPTICAL.search(line) if has_b5 else None
            if optical:
                report(number, line, optical, 6, "error", "将 B5 构造内容移出偏光鉴定流程。")

    for number, line in enumerate(lines, 1):
        if not line.strip():
            scan_paragraph()
            paragraph.clear()
            continue
        table_row = line.lstrip().startswith("|")
        if table_row:
            scan_paragraph()
            paragraph.clear()
        paragraph.append((number, line))
        if table_row:
            scan_paragraph()
            paragraph.clear()

        for rule, level, pattern, exemption, suggestion in LINE_RULES:
            if rule in (4, 5) and is_index:
                continue
            # v2.2.2：选择题选项行（A <5% / B 5–15% / C 10–40% …）是交互档位，不是 OCR 数值。
            _opt = ("档位" in line or "三档" in line or "色率" in line or "选项" in line
                    or ("A <" in line) or ("A >" in line) or ("A 占" in line) or ("A 石英" in line)
                    or ("A 极完全" in line) or ("A 主要" in line))
            if rule == 6 and (is_authored or _opt):
                continue
            match = pattern.search(line)
            if (match and not (exemption and exemption.search(line))
                    and not NEGATION.search(line)):
                report(number, line, match, rule, level, suggestion)

        if "旧称" not in line and not is_index and not NEGATION.search(line):
            for match in LEGACY.finditer(line):
                # 换行符也计入相邻 20 字，两侧均可出现标注。
                before = ("\n".join(lines[max(0, number - 21):number - 1])
                          + "\n" + line[:match.start()])
                after = (line[match.end():] + "\n"
                         + "\n".join(lines[number:number + 20]))
                if "旧称" not in before[-20:] and "旧称" not in after[:20]:
                    report(number, line, match, 2, "error",
                           "统一改用「粒玄岩」，提及旧称时加上「旧称」标注。")
                    break

    scan_paragraph()
    return sorted(findings, key=lambda item: (item["line"], item["rule"], item["level"]))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path, help="UTF-8 JSON 输出路径")
    args = parser.parse_args()

    root = args.root.resolve()
    scanner = Path(__file__).resolve()
    findings = []
    try:
        if not root.is_dir():
            raise OSError(f"扫描目录不存在：{root}")
        paths = [root / "SKILL.md"]
        paths.extend((root / "references").rglob("*.md"))
        paths.extend((root / "scripts").glob("*.py"))
        paths = sorted(path for path in paths if path.is_file() and path.resolve() != scanner)
        if args.json and args.json.resolve() in {scanner, *(path.resolve() for path in paths)}:
            raise OSError("JSON 输出路径与扫描脚本或扫描目标重合")
        for path in paths:
            lines = path.read_text(encoding="utf-8").splitlines()
            findings.extend(scan_file(path.relative_to(root).as_posix(), lines))

        errors = sum(item["level"] == "error" for item in findings)
        warns = len(findings) - errors
        if args.json:
            result = {"findings": findings, "errors": errors, "warns": warns}
            args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"扫描失败：{exc}", file=sys.stderr)
        return 1

    for item in findings:
        print("{file}:{line} R{rule} {level} | {text} | 建议：{suggestion}".format(**item))
    print(f"汇总 | errors={errors} warns={warns} files={len(paths)}")
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
