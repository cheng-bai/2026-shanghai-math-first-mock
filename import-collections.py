import argparse
from functools import lru_cache
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parent
GAOKAO = ROOT / 'collections/gaokao'
DISTRICT = ROOT / 'collections/district-q21/index.html'
HOME = '../../index.html#collections'
ANCHOR = re.compile(r'(<a\b[^>]*\bhref=")([^"]*)("[^>]*>)(.*?)</a>', re.DOTALL)
LOCAL_PATH = re.compile(r'file:(?://|/)|/(?:Users|Volumes)/|127\.0\.0\.1|localhost:', re.I)
DISTRICT_SOURCE = re.compile(r'2026 届 · ([\u4e00-\u9fff]+)(一模|二模) · 原卷第 (\d+) 页 ↗')


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = set()
        self.links = []
        self.home_links = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        for attribute in ('href', 'src'):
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
        files[GAOKAO / source.name] = text.encode()
        for tag, href in Page(text).links:
            if tag == 'img':
                image, _ = target(source, href, gaokao)
                if image:
                    files[GAOKAO / image.relative_to(gaokao)] = image.read_bytes()
    for source in sorted((gaokao / 'assets').rglob('*')):
        if source.is_file() and source.suffix in ('.css', '.js', '.ttf', '.woff', '.woff2'):
            files[GAOKAO / source.relative_to(gaokao)] = source.read_bytes()
    files[DISTRICT] = convert(district.read_text(encoding='utf-8'), 'district').encode()
    for destination, content in files.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists() or destination.read_bytes() != content:
            destination.write_bytes(content)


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
        for href in re.findall(r'url\(\s*["\']?([^"\'\s)]+)', css.read_text(encoding='utf-8')):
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
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if not args.check and args.gaokao and args.district:
        import_readers(args.gaokao, args.district)
    elif not args.check or args.gaokao or args.district:
        parser.error('请提供两个阅读源，或仅使用 --check')
    verify()
