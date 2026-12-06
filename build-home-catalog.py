import argparse
import json
import posixpath
import re
from collections import defaultdict
from dataclasses import dataclass, field
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent
FY = 'FY27分类汇编'
ARCHIVE = '多年度分类汇编扩展/多年度阅读入口.html'
FIRST_MOCK = '2026一模-全卷分类汇编-进行中/阅读入口.html'
OCR_ARCHIVE = '2024届模卷/sources.json'
OCR_EDITIONS = '2024届模卷/review.json'
YEARS = ('2026一模', '2026二模', '2025一模', '2025二模')
SITE = 'https://cheng-bai.github.io/2026-shanghai-math-first-mock/'
VOID_TAGS = set('area base br col embed hr img input link meta param source track wbr'.split())
CATALOG_START = '    <!-- BEGIN GENERATED CATALOG -->\n'
CATALOG_END = '    <!-- END GENERATED CATALOG -->'


@dataclass
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    @property
    def text(self):
        return ''.join(child if isinstance(child, str) else child.text for child in self.children).strip()

    def find_all(self, tag, *, class_name=None, element_id=None):
        for child in self.children:
            if isinstance(child, str):
                continue
            if (child.tag == tag
                and (not class_name or class_name in (child.attrs.get('class') or '').split())
                and (not element_id or child.attrs.get('id') == element_id)):
                yield child
            yield from child.find_all(tag, class_name=class_name, element_id=element_id)


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.root = Element('document')
        self.stack = [self.root]
        self.feed((ROOT / path).read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        child = Element(tag, dict(attrs))
        self.stack[-1].children.append(child)
        if tag not in VOID_TAGS:
            self.stack.append(child)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Element(tag, dict(attrs)))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, text):
        self.stack[-1].children.append(text)


@dataclass
class Entry:
    name: str
    links: list
    aliases: str = ''


def site_path(source, href):
    parts = urlsplit(href)
    if href.startswith(SITE):
        path = unquote(urlsplit(href.removeprefix(SITE)).path)
    elif not (parts.scheme or parts.netloc or parts.path.startswith('/')):
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(parts.path)))
    else:
        raise ValueError(f'不是站内地址：{source} → {href}')
    if path.startswith('../') or not (ROOT / path).is_file():
        raise ValueError(f'链接目标不存在：{source} → {href}')
    return parts._replace(scheme='', netloc='', path=path).geturl()


def edition_links(source, anchors):
    labels = {'学生版': '学生版', '教师版': '教师版', '原卷 · 答案可展开': '原卷（含答案）', '阅读整卷解析': '整卷解析'}
    return [(labels[anchor.text.removesuffix(' →')], site_path(source, anchor.attrs['href'])) for anchor in anchors]


def reading_links(links):
    """Homepage catalogs link to teacher/analysis pages only; student HTML is PDF-only."""
    kept = [(label, href) for label, href in links if label != '学生版']
    if not kept and links:
        raise ValueError(f'过滤学生版后没有可读链接：{links}')
    return kept


def district_aliases(district, cycle):
    year, exam = cycle[:4], cycle[4:]
    return f'{year}{district}{exam} {year}{district}区{exam} {cycle}{district}'


def archive_entries(document, section_id):
    section = next(document.find_all('section', element_id=section_id))
    groups = defaultdict(list)
    for detail in section.find_all('details', class_name='entry'):
        name = next(detail.find_all('span', class_name='entry-title')).text
        for row in detail.find_all('li'):
            cycle = next(row.find_all('span', class_name='cycle')).text
            links = reading_links(edition_links(ARCHIVE, row.find_all('a')))
            aliases = district_aliases(detail.attrs['data-name'], cycle) if section_id == 'district' else f'{cycle}{name}'
            groups[cycle].append(Entry(name, links, aliases))
    if set(groups) != set(YEARS) or any(not entries for entries in groups.values()):
        raise ValueError(f'目录缺少届次：{section_id}')
    return groups


def fy_papers():
    source = f'{FY}/来源卷.html'
    for detail in Document(source).root.find_all('details'):
        if not detail.attrs.get('id', '').startswith('source-'):
            continue
        name = next(detail.find_all('h2')).text
        links = reading_links(
            edition_links(source, detail.find_all('a', class_name='edition-link'))
            + edition_links(source, detail.find_all('a', class_name='primary-link'))
        )
        exam = re.fullmatch(r'(\d{4})(.+)([一二]模)', name)
        aliases = ''
        if exam:
            year, district, round_name = exam.groups()
            aliases = district_aliases(district, year + round_name)
        yield Entry(name, links, aliases)


def fy_topics():
    source = f'{FY}/教师版-01.html'
    for anchor in Document(source).root.find_all('a', class_name='outline-enter'):
        name = anchor.text.removeprefix('进入').removesuffix('专题')
        href = anchor.attrs['href']
        yield Entry(name, [('教师版', site_path(source, href))])


def first_mock_topics():
    for section in Document(FIRST_MOCK).root.find_all('section'):
        name = next(section.find_all('h2')).text
        yield Entry(name, reading_links(edition_links(FIRST_MOCK, section.find_all('a'))), f'2026一模{name}')


def ocr_paper_groups():
    groups = {'一模': [], '二模': []}
    seen = set()
    edition_records = json.loads((ROOT / OCR_EDITIONS).read_text(encoding='utf-8'))
    actual_editions = {(item['round'], item['district']): item['student'] for item in edition_records}
    if len(actual_editions) != len(edition_records):
        raise ValueError('2024 届实际版别记录重复')
    for record in json.loads((ROOT / OCR_ARCHIVE).read_text(encoding='utf-8')):
        district, round_name = record['district'], record['round']
        if (round_name, district) in seen:
            raise ValueError(f'重复的 2024 届试卷：{round_name} {district}')
        seen.add((round_name, district))
        name = district + ('新区' if district == '浦东' else '区')
        # 即使源里有学生 HTML，首页也只链教师版；学生版改为教师页上的 PDF 选项。
        links = [('教师版', site_path(OCR_ARCHIVE, f'{round_name}/{district}/教师版.html'))]
        aliases = f'{district_aliases(district, f"2024{round_name}")} 2024届{round_name} 2024届{district}{round_name} 2024届{name}{round_name} 2024{round_name}{name}'
        groups[round_name].append(Entry(name, links, aliases))
    if seen != set(actual_editions):
        raise ValueError('2024 届实际版别与来源清单的考次、区不一致')
    for round_name, entries in groups.items():
        if len(entries) != 16:
            raise ValueError(f'2024 届{round_name}不是 16 区：{len(entries)}')
        yield f'2024{round_name}', entries


def render_column(column_id, title, groups):
    yield f'    <section class="catalog-column" id="{column_id}" aria-labelledby="{column_id}-title">'
    yield f'      <h2 id="{column_id}-title">{title}</h2>'
    if column_id == 'papers':
        yield ('      <div class="catalog-group"><ul><li class="catalog-item" '
               'data-search="27 年模考 2027届 2027一模 崇明区 崇明一模 教师版 全卷详解">'
               '<a class="single-edition" href="2027-mock/index.html"><span class="item-name">27 年模考</span>'
               '<span class="edition-label">查看试卷 ›</span></a></li></ul></div>')
    for group_name, entries in groups:
        yield f'      <details class="catalog-group"><summary>{escape(group_name)} <span class="group-count">{len(entries)} 项</span></summary><ul>'
        for entry in entries:
            if not entry.links:
                raise ValueError(f'资料没有正文链接：{group_name} {entry.name}')
            search = escape(' '.join((entry.name, group_name, entry.aliases, *(label for label, _ in entry.links))).strip())
            name = f'<span class="item-name">{escape(entry.name)}</span>'
            if len(entry.links) == 1:
                label, href = entry.links[0]
                accessible_name = escape(f'{group_name} {entry.name}：{label}')
                content = f'<a class="single-edition" href="{escape(href)}" aria-label="{accessible_name}">{name}<span class="edition-label">{escape(label)}</span></a>'
            else:
                links = ''.join(
                    f'<a href="{escape(href)}" aria-label="{escape(f"{label}：{group_name} {entry.name}")}">{escape(label)}</a>'
                    for label, href in entry.links
                )
                content = f'{name}<span class="item-links">{links}</span>'
            yield f'        <li class="catalog-item" data-search="{search}">{content}</li>'
        yield '      </ul></details>'
    yield '    </section>'


def render_districts(papers):
    by_district = defaultdict(dict)
    for cycle, entries in papers.items():
        for entry in entries:
            if cycle in by_district[entry.name]:
                raise ValueError(f'重复的区卷：{cycle} {entry.name}')
            by_district[entry.name][cycle] = entry.links
    yield '    <section class="district-directory" id="districts" aria-labelledby="districts-title">'
    yield '      <h2 id="districts-title">按区查卷</h2>'
    yield '      <nav class="district-jumps" aria-label="选择区">'
    for district in by_district:
        yield f'        <a href="#district-{escape(district)}">{escape(district)}</a>'
    yield '      </nav>'
    for district, exams in by_district.items():
        panel_id = f'district-{escape(district)}'
        yield f'      <section class="district-panel" id="{panel_id}" aria-labelledby="{panel_id}-title">'
        yield f'        <div class="district-panel-heading"><h3 id="{panel_id}-title">{escape(district)}</h3><a href="#districts">切换区</a></div>'
        yield '        <div class="district-years">'
        for year in sorted({cycle[:4] for cycle in exams}):
            note = ' <span>OCR 待校</span>' if year == '2024' else ''
            yield f'          <div class="district-year"><h4>{year}届{note}</h4>'
            for exam in ('一模', '二模'):
                cycle = year + exam
                editions = exams.get(cycle)
                links = '暂未收录' if not editions else ''.join(
                    f'<a href="{escape(href)}" aria-label="{escape(f"{district} {cycle} {label}")}">{escape(label)}</a>'
                    for label, href in editions
                )
                yield f'            <div class="district-exam"><strong>{exam}</strong><span class="district-editions">{links}</span></div>'
            yield '          </div>'
        yield '        </div>'
        yield '      </section>'
    yield '    </section>'


def build():
    archive = Document(ARCHIVE).root
    papers = archive_entries(archive, 'district')
    topics = archive_entries(archive, 'topic')
    new_topics = list(first_mock_topics())
    by_links = {tuple(entry.links) for entry in new_topics}
    new_topics.extend(entry for entry in topics[YEARS[0]] if tuple(entry.links) not in by_links)
    paper_groups = [(f'{YEARS[0]} · 各区原卷', papers[YEARS[0]]), ('FY27 专题选编 · 来源整卷（重排版）', list(fy_papers()))]
    paper_groups.extend((f'{cycle} · 各区试卷', papers[cycle]) for cycle in YEARS[1:])
    ocr_groups = dict(ocr_paper_groups())
    paper_groups.extend((f'{cycle} · 各区试卷（OCR 待校）', entries) for cycle, entries in ocr_groups.items())
    topic_groups = [('FY27 分类汇编', list(fy_topics())), (f'{YEARS[0]} · 专题汇编', new_topics)]
    topic_groups.extend((f'{cycle} · 专题汇编', topics[cycle]) for cycle in YEARS[1:])
    district_papers = {**papers, **ocr_groups}
    lines = [*render_column('papers', '试卷', paper_groups), *render_column('topics', '专题', topic_groups), *render_districts(district_papers)]
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description='从现有阅读目录生成首页的静态直达链接。')
    parser.add_argument('--check', action='store_true', help='只检查首页与目录来源是否同步')
    args = parser.parse_args()
    homepage = ROOT / 'index.html'
    current = homepage.read_text(encoding='utf-8')
    before, previous = current.split(CATALOG_START)
    _, after = previous.split(CATALOG_END)
    updated = before + CATALOG_START + build() + CATALOG_END + after
    if args.check and current != updated:
        parser.exit(1, '首页目录未同步，请运行 python3 build-home-catalog.py。\n')
    if not args.check and current != updated:
        homepage.write_text(updated, encoding='utf-8')


if __name__ == '__main__':
    main()
