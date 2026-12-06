#!/usr/bin/env python3
"""Fail when a student edition carries teacher answer-mount chrome or answer bodies.

Student pages must not include answer-disclosure details, lazy answer payloads,
or the shared reading-feature-script that expands answers. Teacher pages keep those.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STUDENT_NAME = re.compile(r'(学生|student)', re.I)
FORBIDDEN = [
    (re.compile(r'<script\b[^>]*\bid=["\']reading-feature-script["\']', re.I),
     '去掉 <script id="reading-feature-script">（学生版不要挂载答案展开逻辑）'),
    (re.compile(r'\bfunction\s+mountAnswer\b'),
     '去掉 mountAnswer（学生版不要挂载答案）'),
    (re.compile(r'<details\b[^>]*\bclass=["\'][^"\']*\banswer-disclosure\b', re.I),
     '去掉 details.answer-disclosure（学生版不得含答案块）'),
    (re.compile(r'<details\b[^>]*\bclass=["\'][^"\']*\b(?:source-answer|matched-answer)\b', re.I),
     '去掉 source-answer/matched-answer（学生版不得含答案块）'),
    (re.compile(r'\bclass=["\'][^"\']*\b(?:source-answer|matched-answer)\b', re.I),
     '去掉 class="source-answer|matched-answer"'),
    (re.compile(r'<noscript\b[^>]*\bdata-lazy-answer\b', re.I),
     '去掉 noscript[data-lazy-answer]（学生版不得内嵌答案）'),
    (re.compile(r'全部展开答案与解析'),
     '去掉「全部展开答案与解析」文案与按钮逻辑'),
]


def student_pages(root: Path):
    for path in root.rglob('*.html'):
        if STUDENT_NAME.search(path.name):
            yield path


def main() -> int:
    failures = []
    for path in sorted(student_pages(ROOT)):
        text = path.read_text(encoding='utf-8')
        for pattern, hint in FORBIDDEN:
            if pattern.search(text):
                failures.append(f'{path.relative_to(ROOT)}: {hint}')
                break
    if failures:
        print('学生版混入了答案机或答案块：', file=sys.stderr)
        for line in failures:
            print(f'  {line}', file=sys.stderr)
        print('请从学生版去掉答案展开脚本/答案 details，保留教师版。', file=sys.stderr)
        return 1
    count = sum(1 for _ in student_pages(ROOT))
    print(f'已核对 {count} 个学生版页面：无答案展开脚本，无答案块。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
