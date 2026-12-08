import argparse
from functools import lru_cache
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit
from sync_answer_toolbar import wire


ROOT = Path(__file__).resolve().parent
GAOKAO = ROOT / 'collections/gaokao'
DISTRICT = ROOT / 'collections/district-q21/index.html'
PAPERS = ROOT / 'collections/gaokao-papers'
FINALE = ROOT / 'collections/finale/index.html'
HOME = '../../index.html#collections'
HOME_LINK = f'<a class="site-home" href="{HOME}">← 返回总首页</a>'
CSS_URL = re.compile(r'url\(\s*["\']?([^"\'\s)]+)')
SEASON_SCRIPT = PAPERS / 'assets/catalog-season.js'
SEASON_TAG = '<script src="assets/catalog-season.js" defer></script>'
PAPER_LAYOUT_STYLE = PAPERS / 'assets/paper-layout.css'
PAPER_LAYOUT_TAG = '<link rel="stylesheet" href="assets/paper-layout.css">'
EXAMS = tuple(f'{year}-{season}' for year in range(2017, 2027) for season in ('spring', 'autumn'))
ANCHOR = re.compile(r'(<a\b[^>]*\bhref=")([^"]*)("[^>]*>)(.*?)</a>', re.DOTALL)
LOCAL_PATH = re.compile(r'file:(?://|/)|/(?:Users|Volumes)/|127\.0\.0\.1|localhost:', re.I)
DISTRICT_SOURCE = re.compile(r'2026 届 · ([\u4e00-\u9fff]+)(一模|二模) · 原卷第 (\d+) 页 ↗')
KATEX_START = '<span class="katex">'
TEX_BLANK = r'\underline{\qquad\qquad}'
TEX_BLANK_ANNOTATION = re.compile(r'<annotation encoding="application/x-tex">([^<]*)' + re.escape(TEX_BLANK) + r'</annotation>')
MATHML_BLANK = '<munder accentunder="true"><mrow><mspace width="2em"/><mspace width="2em"/></mrow><mo stretchy="true">‾</mo></munder>'
KATEX_BLANK_BASE = re.compile(r'<span class="base"><span class="strut"[^>]*></span><span class="mord underline">.*?(?:</span>){8}', re.DOTALL)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = set()
        self.articles = []
        self.links = []
        self.home_links = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
            if tag == 'article':
                self.articles.append(attrs['id'])
        for attribute in ('href', 'src', 'data-home', 'data-topics'):
            if attrs.get(attribute):
                self.links.append((tag, attrs[attribute]))
        if tag == 'a' and 'site-home' in attrs.get('class', '').split():
            self.home_links.append(attrs.get('href'))


@lru_cache(maxsize=None)
def parse_file(path):
    return Page(path.read_text(encoding='utf-8'))


def target(page, href, root=ROOT):
    url = urlsplit(href)
    if url.scheme in ('http', 'https', 'data', 'mailto'):
        return None, ''
    if url.scheme or url.netloc or url.path.startswith('/'):
        raise ValueError(f'不支持的链接：{page.name} → {href}')
    path = (page.parent / unquote(url.path)).resolve() if url.path else page
    if not path.is_relative_to(root):
        raise ValueError(f'链接超出站点目录：{page.name} → {href}')
    return path, unquote(url.fragment)


def check_link(page, href):
    path, fragment = target(page, href)
    if path and (not path.is_file() or (fragment and path.suffix == '.html' and fragment not in parse_file(path).ids)):
        raise ValueError(f'找不到站内目标：{page.relative_to(ROOT)} → {href}')
    return path


def district_link(district, exam):
    if exam == '二模':
        path = f'多年度分类汇编扩展/2026二模/原卷阅读/{district}卷/学生版.html'
    elif district == '徐汇':
        path = '2026一模-原卷网页制作/web/徐汇.html'
    else:
        raise ValueError(f'尚未配置 {district}{exam} 的站内原卷')
    return f'../../{quote(path)}#{quote(f"2026{exam}-{district}-21")}'


def convert(text, kind):
    def replace(match):
        start, href, end, label = match.groups()
        if re.search(r'\bclass="site-home"', start + end):
            href = HOME
        elif kind == 'gaokao' and urlsplit(href).path.endswith('.md') and not urlsplit(href).netloc:
            if label in ('原文', '查看 Markdown'):
                label = escape(Path(unquote(urlsplit(href).path)).name)
            return f'<span>{label}</span>'
        elif kind == 'gaokao' and href == 'http://xn--03---7i9fv83hx1sif7bo1d.md':
            return f'<span>{label}</span>'
        elif kind == 'district' and urlsplit(href).scheme == 'file':
            source = DISTRICT_SOURCE.fullmatch(label)
            if not source:
                raise ValueError(f'未识别的原卷标注：{label}')
            district, exam, number = source.groups()
            href = district_link(district, exam)
            label = f'2026 届 · {district}{exam} · 原卷第 {number} 页（站内第 21 题）↗'
        return f'{start}{href}{end}{label}</a>'

    return ANCHOR.sub(replace, text)


def import_readers(gaokao, district):
    gaokao = gaokao.resolve()
    files = {}
    for source in sorted(gaokao.glob('*.html')):
        text = convert(source.read_text(encoding='utf-8'), 'gaokao')
        destination = GAOKAO / source.name
        files[destination] = wire(destination.relative_to(ROOT), text).encode()
        for tag, href in Page(text).links:
            if tag == 'img':
                image, _ = target(source, href, gaokao)
                if image:
                    files[GAOKAO / image.relative_to(gaokao)] = image.read_bytes()
    for source in sorted((gaokao / 'assets').rglob('*')):
        if source.is_file() and source.suffix in ('.css', '.js', '.ttf', '.woff', '.woff2'):
            files[GAOKAO / source.relative_to(gaokao)] = source.read_bytes()
    files[DISTRICT] = wire(DISTRICT.relative_to(ROOT), convert(district.read_text(encoding='utf-8'), 'district')).encode()
    write_files(files)


def write_files(files):
    for destination, content in files.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists() or destination.read_bytes() != content:
            destination.write_bytes(content)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'无法唯一定位导入标记：{old}')
    return text.replace(old, new, 1)


def normalize_paper_blanks(text):
    chunks = text.replace('＿＿＿＿＿＿', '_').split(KATEX_START)
    output = [chunks[0]]
    for chunk in chunks[1:]:
        annotation = TEX_BLANK_ANNOTATION.search(chunk)
        if annotation is None:
            output.append(KATEX_START + chunk)
            continue
        blank_base = KATEX_BLANK_BASE.search(chunk, annotation.end())
        if blank_base is None or chunk[:annotation.start()].count(MATHML_BLANK) != 1:
            raise ValueError('无法识别填空线的 KaTeX 结构')
        if annotation[1]:
            formula = chunk[:blank_base.start()].replace(MATHML_BLANK, '', 1).replace(TEX_BLANK, '', 1)
            output.append(KATEX_START + formula + '</span></span>_')
        else:
            output.append('_')
        output.append(chunk[blank_base.end():])
    return ''.join(output)


def paper_html(text):
    def remove_local_link(match):
        return f'<span>{match[4]}</span>' if urlsplit(match[2]).scheme == 'file' else match[0]

    text = normalize_paper_blanks(ANCHOR.sub(remove_local_link, text))
    topics = re.search(r'\bdata-topics="([^"]+)"', text)
    if not topics:
        raise ValueError('试卷页缺少分类汇编导航')
    for attribute in ('data-topics', 'href'):
        text = replace_once(text, f'{attribute}="{topics[1]}"', f'{attribute}="../gaokao/index.html"')
    text = replace_once(text, '</nav>\n</div></header>', f'</nav>\n{HOME_LINK}\n</div></header>')
    style = '<style>.masthead-inner{justify-content:flex-start;flex-wrap:wrap}.masthead-inner #library-navigation{margin-inline-start:auto}.site-home{display:inline-flex;align-items:center;min-height:44px;white-space:nowrap;font-size:.875rem}</style>'
    return replace_once(text, '</head>', f'{style}</head>')


def paper_wiring(text):
    if PAPER_LAYOUT_TAG not in text:
        text = replace_once(text, '</head>', f'{PAPER_LAYOUT_TAG}</head>')
    if SEASON_TAG not in text:
        text = replace_once(text, '</body>', f'{SEASON_TAG}</body>')
    return text


def finale_html(text):
    button = '<button class="search-trigger" id="search-open"'
    text = replace_once(text, button, f'<div class="mast-actions">{HOME_LINK}{button}')
    text = replace_once(text, '查找题目</button></div></header>', '查找题目</button></div></div></header>')
    style = '.mast-actions{margin-inline-start:auto;display:flex;align-items:center;gap:12px}.mast-actions .search-trigger{margin:0;padding-inline-start:0;white-space:nowrap}.site-home{display:inline-flex;align-items:center;min-height:44px;white-space:nowrap;font:14px var(--ui);text-decoration:underline;text-underline-offset:.24em}@media(max-width:520px){.mast{flex-wrap:wrap}.mast-actions{gap:10px}}'
    return replace_once(text, '</style></head>', f'\n{style}\n</style></head>')


def import_exam_modules(papers, finale):
    papers = papers.resolve()
    files = {}

    def add_asset(page, href):
        url = urlsplit(href)
        if url.scheme or not url.path or url.path.endswith('.html'):
            return
        source, _ = target(page, href, papers)
        relative = source.relative_to(papers)
        destination = PAPERS / relative
        if destination in (SEASON_SCRIPT, PAPER_LAYOUT_STYLE) or destination in files:
            return
        if relative.parts[0] != 'assets' or source.suffix not in ('.css', '.js', '.png', '.woff', '.woff2', '.ttf'):
            raise ValueError(f'未获准发布的依赖：{relative}')
        files[destination] = source.read_bytes()
        if source.suffix == '.css':
            for dependency in CSS_URL.findall(files[destination].decode()):
                add_asset(source, dependency)

    for name in ('index', *EXAMS):
        source = papers / f'{name}.html'
        text = paper_wiring(paper_html(source.read_text(encoding='utf-8')))
        for _, href in Page(text).links:
            add_asset(source, href)
        destination = PAPERS / source.name
        files[destination] = wire(destination.relative_to(ROOT), text).encode()
    files[FINALE] = wire(FINALE.relative_to(ROOT), finale_html(finale.read_text(encoding='utf-8'))).encode()
    write_files(files)


def verify_exam_modules():
    papers = sorted(PAPERS.glob('*.html'))
    if {page.stem for page in papers} != {'index', *EXAMS}:
        raise ValueError('整卷目录未覆盖预期的 20 套春秋考')
    expected = [f'q{number}' for number in range(1, 22)]
    for paper in papers:
        if paper.stem != 'index' and parse_file(paper).articles != expected:
            raise ValueError(f'题号不完整：{paper.name}')
        if ('nav', '../gaokao/index.html') not in parse_file(paper).links:
            raise ValueError(f'分类汇编入口异常：{paper.name}')
    expected_finale = [f'{exam}-q{number}' for exam in EXAMS for number in ('12', '16', '21-3')]
    if parse_file(FINALE).articles != expected_finale:
        raise ValueError('压轴题题号或顺序异常')
    for page in (*papers, FINALE):
        text = page.read_text(encoding='utf-8')
        if LOCAL_PATH.search(unquote(text)) or parse_file(page).home_links != [HOME]:
            raise ValueError(f'本机路径或返回首页链接异常：{page.relative_to(ROOT)}')
        for _, href in parse_file(page).links:
            check_link(page, href)
    for css in PAPERS.rglob('*.css'):
        for href in CSS_URL.findall(css.read_text(encoding='utf-8')):
            check_link(css, href)
    for page in papers:
        text = page.read_text(encoding='utf-8')
        if text.count(SEASON_TAG) != 1 or text.count(PAPER_LAYOUT_TAG) != 1:
            raise ValueError(f'试卷库的考次回链或布局资源引用异常：{page.name}')
    for page in (PAPERS / 'index.html', FINALE):
        if ('a', page.relative_to(ROOT).as_posix()) not in parse_file(ROOT / 'index.html').links:
            raise ValueError(f'首页缺少入口：{page.relative_to(ROOT)}')
    print('已核对 22 页回链、20 套整卷 420 题、60 道压轴题及站内依赖。')


def verify():
    pages = sorted(GAOKAO.glob('*.html')) + [DISTRICT]
    images = set()
    originals = set()
    for page in pages:
        text = page.read_text(encoding='utf-8')
        if LOCAL_PATH.search(text) or parse_file(page).home_links != [HOME]:
            raise ValueError(f'本机路径或返回首页链接异常：{page.name}')
        for tag, href in parse_file(page).links:
            path = check_link(page, href)
            if path and tag == 'img':
                images.add(path)
            if page == DISTRICT and path and path.suffix == '.html' and not path.is_relative_to(DISTRICT.parent) and href != HOME:
                originals.add(href)
    for css in (GAOKAO / 'assets').glob('*.css'):
        for href in CSS_URL.findall(css.read_text(encoding='utf-8')):
            check_link(css, href)
    index = (GAOKAO / 'assets/search-index.js').read_text(encoding='utf-8').strip()
    entries = json.loads(index.removeprefix('window.questionIndex = ').removesuffix(';'))
    for entry in entries:
        check_link(GAOKAO / 'index.html', entry['href'])
    for href in ('collections/gaokao/index.html', 'collections/district-q21/index.html', 'answer-check/index.html'):
        if ('a', href) not in parse_file(ROOT / 'index.html').links:
            raise ValueError(f'首页缺少入口：{href}')
        check_link(ROOT / 'index.html', href)
    if ('a', '../index.html') not in parse_file(ROOT / 'answer-check/index.html').links:
        raise ValueError('答题自查表缺少返回首页入口')
    count = (len(pages), len(images), len(originals), len(entries))
    if count != (20, 199, 17, 487):
        raise ValueError(f'汇编快照数量异常（页面、题图、原卷、搜索条目）：{count}')
    print(f'已核对 {count[0]} 页回链、{count[1]} 张题图、{count[2]} 条原卷深链、{count[3]} 条搜索锚点及站内样式字体。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='导入或验证站内阅读汇编')
    parser.add_argument('gaokao', type=Path, nargs='?')
    parser.add_argument('district', type=Path, nargs='?')
    parser.add_argument('--papers', type=Path)
    parser.add_argument('--finale', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check and not any((args.gaokao, args.district, args.papers, args.finale)):
        pass
    elif not args.check and args.gaokao and args.district and not (args.papers or args.finale):
        import_readers(args.gaokao, args.district)
    elif not args.check and args.papers and args.finale and not (args.gaokao or args.district):
        import_exam_modules(args.papers, args.finale)
    else:
        parser.error('请提供两个阅读源、--papers 与 --finale，或仅使用 --check')
    verify()
    verify_exam_modules()
