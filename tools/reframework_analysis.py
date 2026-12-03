#!/usr/bin/env python3
"""把最新一期（2026-12-03）币种分析改为三板块 + 独立企业建议结构。

用法：python tools/reframework_analysis.py [index.html 路径]
幂等：已改过的币种不会重复写入。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from reframework_text import DAILY, MONTHLY

ROOT = Path(__file__).resolve().parent.parent
HTML = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "index.html"

OLD_HEADINGS = "^(现在的位置|为什么这么走|企业怎么办|盯什么|本月走势|驱动因素|下月盯什么|现在的位置)\\s*(.*)$"
NEW_HEADINGS = "^(基本面分析|技术面分析|未来大事件驱动|企业怎么办)\\s*(.*)$"


def main() -> None:
    src = HTML.read_text(encoding="utf-8")
    match = re.search(r"const REPORTS = (\[.*?\]);\n", src, re.S)
    if not match:
        raise SystemExit("未找到 REPORTS 数据块")
    reports = json.loads(match.group(1))

    changed = 0
    for report in reports:
        if report["id"] != "2026-12-03":
            continue
        for tab_key, texts in (("daily", DAILY), ("monthly", MONTHLY)):
            for currency in report["tabs"][tab_key]["extra"]["currencies"]:
                name = currency["name"]
                if name in texts and not currency["text"].startswith("基本面分析："):
                    currency["text"] = texts[name]
                    changed += 1

    src = src[: match.start(1)] + json.dumps(reports, ensure_ascii=False, separators=(",", ":")) + src[match.end(1) :]

    if OLD_HEADINGS in src:
        src = src.replace(OLD_HEADINGS, NEW_HEADINGS, 1)

    HTML.write_text(src, encoding="utf-8")
    print(f"已重写 {changed} 个币种区块；最新一期结构：基本面 / 技术面 / 未来大事件 / 企业怎么办")


if __name__ == "__main__":
    main()
