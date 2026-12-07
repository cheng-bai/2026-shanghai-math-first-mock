#!/usr/bin/env python3
"""Guard student HTML (PDF sources) and keep the live site teacher-reading-only.

1) Any *学生*/*student* HTML must not carry teacher answer-mount chrome.
2) Non-student HTML (首页、入口、目录、教师页等) must not link to student HTML
   as a reading edition, and must not offer「切换学生版」.
Student PDFs remain available from teacher pages' download chooser.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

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

STUDENT_HREF = re.compile(r'(学生版\.html|/学生版\.html|-student\.html)$', re.I)
SWITCH_STUDENT = re.compile(r'切换至?学生版')


class HrefParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        href = dict(attrs).get('href')
        if href:
            self.hrefs.append(href)


class CatalogHrefParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs: list[str] = []
        self._in_catalog = False

    def handle_comment(self, data):
        if 'BEGIN GENERATED CATALOG' in data:
            self._in_catalog = True
        elif 'END GENERATED CATALOG' in data:
            self._in_catalog = False

    def handle_starttag(self, tag, attrs):
        if not self._in_catalog or tag != 'a':
            return
        href = dict(attrs).get('href')
        if href:
            self.hrefs.append(href)


def student_pages(root: Path):
    for path in root.rglob('*.html'):
        if 'node_modules' in path.parts:
            continue
        if STUDENT_NAME.search(path.name):
            yield path


def is_student_html(path: Path) -> bool:
    return bool(STUDENT_NAME.search(path.name))


def href_targets_student(href: str) -> bool:
    path = unquote(urlsplit(href).path)
    name = Path(path).name
    return bool(STUDENT_HREF.search(name) or (STUDENT_NAME.search(name) and name.endswith('.html')))


def check_student_chrome() -> list[str]:
    failures = []
    for path in sorted(student_pages(ROOT)):
        text = path.read_text(encoding='utf-8')
        for pattern, hint in FORBIDDEN:
            if pattern.search(text):
                failures.append(f'{path.relative_to(ROOT)}: {hint}')
                break
    return failures


def check_homepage_no_student_reading() -> list[str]:
    index = ROOT / 'index.html'
    parser = CatalogHrefParser()
    parser.feed(index.read_text(encoding='utf-8'))
    failures = []
    for href in parser.hrefs:
        if href_targets_student(href):
            failures.append(f'index.html catalog links to student HTML: {href}')
    return failures


def check_site_nav_no_student_reading() -> list[str]:
    """Any non-student HTML that still links to student HTML is a reading-nav weed."""
    failures = []
    for path in sorted(ROOT.rglob('*.html')):
        if 'node_modules' in path.parts or is_student_html(path):
            continue
        text = path.read_text(encoding='utf-8')
        rel = path.relative_to(ROOT)
        if SWITCH_STUDENT.search(text):
            failures.append(f'{rel}: 去掉「切换学生版／切换至学生版」（网页阅读只保留教师版）')
        parser = HrefParser()
        parser.feed(text)
        for href in parser.hrefs:
            if href_targets_student(href):
                failures.append(f'{rel}: 不得链到学生 HTML 作阅读入口: {href}')
                break
    return failures


def main() -> int:
    failures = (
        check_student_chrome()
        + check_homepage_no_student_reading()
        + check_site_nav_no_student_reading()
    )
    if failures:
        print('站点版别检查未通过：', file=sys.stderr)
        for line in failures:
            print(f'  {line}', file=sys.stderr)
        print('网页阅读只保留教师版；学生 HTML 仅作 PDF 源且不得带答案机。', file=sys.stderr)
        return 1
    count = sum(1 for _ in student_pages(ROOT))
    print(
        f'已核对 {count} 个学生版 HTML：无答案展开脚本／答案块；'
        '首页与各入口／目录／教师页未链到学生 HTML。'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
