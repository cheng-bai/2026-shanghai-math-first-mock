"""Wire the unified academic reading dock into all site HTML pages, without altering content or leaking answers into student editions."""
import argparse
from collections import Counter
from html import escape
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
ASSETS = '阅读模板/解析工具栏'
INJECTION = re.compile(r'<!-- answer toolbar --><link rel="stylesheet" [^>]+><script defer [^>]+></script>')
DETAILS = re.compile(r'<details\b[^>]*>', re.I)
CLASS = re.compile(r'\bclass="([^"]*)"')
ANSWER_CLASSES = ('answer', 'answer-disclosure', 'source-answer', 'answer-solution',
                  'solution', 'warmup-answer', 'answers')


def selector(path, html):
    if re.search(r'学生版|[-_]student(?:[._-]|$)', path.name, re.I):
        return ''
    classes = {name for tag in DETAILS.findall(html) for match in CLASS.findall(tag)
               for name in match.split()}
    targets = [f'details.{name}' for name in ANSWER_CLASSES if name in classes]
    if path.parts[0] == '多年度分类汇编扩展' and path.name == '教师版.html' and re.search(
            r'<details>\s*<summary>展开答案与解析</summary>', html):
        targets.append('article.read details:not([class])')
    if path.parts[0] == '2027-mock' and '<article class="question"' in html:
        targets.extend(['article.question > div.answer', 'article.question > div.solution'])
    return ', '.join(targets)


def wire(path, html):
    base = INJECTION.sub('', html)
    if base.count('</head>') != 1:
        return base
    targets = selector(path, base)
    assets = '../' * (len(path.parts) - 1) + quote(ASSETS)
    attr = f' data-answer-panels="{escape(targets, quote=True)}"' if targets else ''
    tag = (f'<!-- answer toolbar --><link rel="stylesheet" href="{assets}.css">'
           f'<script defer src="{assets}.js"{attr}></script>')
    return base.replace('</head>', tag + '</head>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for suffix in ('.css', '.js'):
        if not (ROOT / (ASSETS + suffix)).is_file():
            raise SystemExit(f'Missing toolbar asset: {ASSETS}{suffix}')
    coverage = Counter()
    with_answers = 0
    changed = []
    for path in sorted(ROOT.rglob('*.html')):
        rel = path.relative_to(ROOT)
        if any(part.startswith('.') or part == 'node_modules' for part in rel.parts):
            continue
        if rel.parts[:3] == ('2027-mock', 'source', 'out'):
            continue
        source = path.read_bytes().decode('utf-8')
        result = wire(rel, source)
        if INJECTION.search(result):
            coverage['/'.join(rel.parts[:2]) if rel.parts[0] == 'collections' else rel.parts[0]] += 1
            if 'data-answer-panels="' in result:
                with_answers += 1
        if result != source:
            changed.append(rel)
            if not args.check:
                path.write_bytes(result.encode('utf-8'))
    if args.check and changed:
        raise SystemExit('Missing or stale reading dock: ' + ', '.join(map(str, changed)))
    print(f'Reading dock: {sum(coverage.values())} total pages ({with_answers} with one-click solution toggle, {sum(coverage.values()) - with_answers} nav+theme only)')


if __name__ == '__main__':
    main()
