"""Check committed outputs without private inputs or network access."""
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
RELEASE_BASE = 'https://github.com/cheng-bai/2026-shanghai-math-first-mock/releases/download/'


def require(condition, message):
    if not condition:
        raise ValueError(message)


class StudentPage(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.questions = []
        self.private = []
        self.links = set()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        anchor = a.get('id', '')
        if re.fullmatch(r'q\d+', anchor):
            self.questions.append(anchor)
        classes = set(a.get('class', '').split())
        if classes & {'answer', 'answer-body', 'answer-disclosure', 'solution', 'teacher-only'} or 'data-lazy-answer' in a:
            self.private.append(tag)
        if tag == 'a' and a.get('href'):
            self.links.add(a['href'])


def check_student(html, label):
    page = StudentPage(html)
    require(page.questions == [f'q{i}' for i in range(1, 22)], f'{label}: missing, duplicate or reordered question anchors')
    require(not page.private, f'{label}: teacher/answer markup in student page')
    require('OCR 待校' in html, f'{label}: missing OCR notice')


def check_pdfs(manifest, links):
    base = RELEASE_BASE + quote(manifest['release'], safe='') + '/'
    require(manifest['download_base'].rstrip('/') + '/' == base, 'Unexpected PDF release location')
    rows = manifest['files']
    require(manifest['count'] == len(rows), 'PDF manifest count mismatch')
    require(manifest['bytes'] == sum(row['bytes'] for row in rows), 'PDF manifest byte count mismatch')
    for key in ('asset', 'path'):
        require(len({row[key] for row in rows}) == len(rows), f'Duplicate PDF {key}')
    for row in rows:
        path = PurePosixPath(row['path'])
        require(not path.is_absolute() and '..' not in path.parts and path.name == row['filename'], f'Invalid source path: {path}')
        require(re.fullmatch(r'[a-zA-Z0-9_.-]+\.pdf', row['asset']) and row['bytes'] > 0, f"Invalid PDF asset: {row['asset']}")
        require(re.fullmatch('[0-9a-f]{64}', row['sha256']), f'Invalid SHA-256: {path}')
        require(row['url'] == base + quote(row['asset'], safe='') and row['url'] in links, f'Missing or mismatched download link: {path}')


class CatalogPage(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.papers = []
        self.hidden = []
        self.scripts = []
        self.styles = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and 'catalog-paper' in a.get('class', '').split():
            self.papers.append((a.get('data-season'), a.get('href')))
            if 'hidden' in a:
                self.hidden.append(a.get('href'))
        if tag == 'script' and a.get('src'):
            self.scripts.append((a['src'], 'defer' in a))
        if tag == 'link' and a.get('rel') == 'stylesheet':
            self.styles.append(a.get('href'))


def check_papers_catalog(html, site_js):
    page = CatalogPage(html)
    expected = [(s, f'{y}-{s}.html') for y in range(2026, 2016, -1) for s in ('autumn', 'spring')]
    require(page.papers == expected, 'papers catalog: missing, duplicate or reordered 20 exam links')
    require(not page.hidden, 'papers catalog: papers must remain visible without JavaScript')
    require(page.scripts.count(('assets/catalog-season.js', True)) == 1,
            'papers catalog: catalog-season.js must be loaded once with defer')
    require('URLSearchParams' not in site_js,
            'papers catalog: do not patch minified site.js inline; keep deep-link logic in assets/catalog-season.js')


def check_paper_resources(html, label):
    page = CatalogPage(html)
    require(page.scripts.count(('assets/catalog-season.js', True)) == 1,
            f'{label}: missing or duplicate season round-trip script')
    require(page.styles.count('assets/paper-layout.css') == 1,
            f'{label}: missing or duplicate paper layout stylesheet')


def check_paper_blanks(html, label):
    fill_questions = re.findall(r'<article\b[^>]*\bid="q([1-9]|1[0-2])"[^>]*>(.*?)</article>', html, re.DOTALL)
    require([number for number, _ in fill_questions] == [str(number) for number in range(1, 13)],
            f'{label}: missing or reordered fill-in questions')
    for number, question in fill_questions:
        stem = question.partition('<div class="reading stem">')[2].partition('<details')[0]
        visible = re.sub(r'<annotation\b[^>]*>[^<]*</annotation>|<[^>]*>', '', stem)
        require(visible.count('_') == 1 and '＿' not in visible and r'\underline{\qquad\qquad}' not in stem,
                f'{label} q{number}: expected one ASCII underscore for the answer blank')


def check_2027_published_review_pages(root):
    mock = root / '2027-mock'
    index = (mock / 'index.html').read_text(encoding='utf-8')
    require(
        '<title>27 年模考 · 上海高三数学试卷与专题</title>' in index,
        '2027-mock/index.html is no longer the district directory',
    )
    require('教师讲评版' in index, '2027-mock/index.html no longer labels teacher review pages')
    cmp_match = re.search(r'<!--cx:begin-->(.*?)<!--cx:end-->', index, re.S)
    require(cmp_match is not None, '2027-mock/index.html missing <!--cx:begin-->...<!--cx:end--> comparison board')
    cmp_html = cmp_match.group(1)
    first_pages = sorted(mock.glob('*-first.html'))
    require(len(first_pages) >= 9, f'Expected at least 9 2027-mock/*-first.html pages, found {len(first_pages)}')
    for page_path in first_pages:
        slug = page_path.stem.removesuffix('-first')
        require(
            f'href="{slug}-first.html"' in index,
            f'2027-mock/index.html missing paper link for {slug}-first.html',
        )
        require(
            f'href="{slug}-first.html#tx"' in index,
            f'2027-mock/index.html missing #difficulty link for {slug}-first.html#tx (re-run build_compare.py build --inject 2027-mock/index.html)',
        )
        m_name = re.search(rf'href="{re.escape(slug)}-first\.html"><span><strong>([^<]+)</strong>', index)
        require(m_name is not None, f'2027-mock/index.html missing district label for {slug}')
        require(
            m_name.group(1) in cmp_html,
            f'2027-mock/index.html comparison board missing {m_name.group(1)} (re-run build_compare.py build --inject 2027-mock/index.html)',
        )
        page = page_path.read_text(encoding='utf-8')
        require(
            '· 教师讲评版</title>' in page,
            f'2027-mock/{slug}-first.html is no longer a teacher review page',
        )
        require(
            '<strong>答案</strong>' in page,
            f'2027-mock/{slug}-first.html no longer contains answer blocks',
        )


def check_gaokao_enhancements(root):
    papers_dir = root / 'collections/gaokao-papers'
    enh_dir = papers_dir / 'enhancements'
    require(enh_dir.is_dir(), 'gaokao enhancements: missing collections/gaokao-papers/enhancements directory')
    expected_slots = ['q10', 'q11', 'q12', 'q15', 'q16', 'q19', 'q20', 'q21']
    spec_paths = sorted(enh_dir.glob('*.json'))
    expected_papers = sorted(f'{y}-{s}' for y in range(2017, 2027) for s in ('spring', 'autumn'))
    require([p.stem for p in spec_paths] == expected_papers,
            f'gaokao enhancements: expected all 20 papers, found {len(spec_paths)}')
    for spec_path in spec_paths:
        raw = spec_path.read_text(encoding='utf-8')
        require('！' not in raw, f'{spec_path.name}: full-width exclamation mark forbidden in enhancement copy')
        spec = json.loads(raw)
        require(spec.get('paper') == spec_path.stem,
                f'{spec_path.name}: paper field mismatch ({spec.get("paper")!r})')
        paper_name = f"{spec['paper']}.html"
        html = (papers_dir / paper_name).read_text(encoding='utf-8')
        require('katex-error' not in html, f'{paper_name}: contains .katex-error')
        require('<!--enh:begin:q18-->' not in html and '<!--enh:end:q18-->' not in html and 'q18' not in (spec.get('questions') or {}),
                f'{paper_name}: q18 must be excluded from enhancements')
        m_q18 = re.search(r'<article\b[^>]*\bid="q18"[^>]*>(.*?)</article>', html, re.DOTALL)
        if m_q18 is not None:
            q18_article = m_q18.group(1)
            require('class="enh-topics"' not in q18_article and 'class="enh-idea"' not in q18_article,
                    f'{paper_name}: q18 article must not contain enhancement blocks')
        require(sorted((spec.get('questions') or {}).keys()) == sorted(expected_slots),
                f'{paper_name}: expected slots {expected_slots}, found {sorted((spec.get("questions") or {}).keys())}')
        for q_id, q_data in (spec.get('questions') or {}).items():
            m = re.search(rf'<article\b[^>]*\bid="{re.escape(q_id)}"[^>]*>(.*?)</article>', html, re.DOTALL)
            require(m is not None, f'{paper_name}: missing article #{q_id}')
            article = m.group(1)
            begin_tag = f'<!--enh:begin:{q_id}-->'
            end_tag = f'<!--enh:end:{q_id}-->'
            require(begin_tag in article and end_tag in article,
                    f'{paper_name} #{q_id}: missing enhancement markers (run: node apply_gaokao_enhancements.mjs)')
            require('class="enh-topics"' in article and 'class="enh-idea"' in article,
                    f'{paper_name} #{q_id}: missing .enh-topics or .enh-idea')
            if q_id in ('q19', 'q20', 'q21'):
                require('class="enh-knowledge"' in article, f'{paper_name} #{q_id}: essay question missing .enh-knowledge')
                require('class="enh-fig"' in article, f'{paper_name} #{q_id}: essay question missing .enh-fig')
            enh_chunk = article.split(begin_tag, 1)[1].split(end_tag, 1)[0]
            visible_chunk = re.sub(r'<annotation\b[^>]*>.*?</annotation>', '', enh_chunk, flags=re.DOTALL)
            require(not re.search(r'(?:\\(?:frac|dfrac|sqrt|times|cdot|mapsto|le|ge|in|mathbb|mathrm)\b|\$)', visible_chunk),
                    f'{paper_name} #{q_id}: unrendered LaTeX or raw $ in enhanced HTML')
            for block in q_data.get('blocks') or []:
                if block.get('type') == 'figure':
                    fig = papers_dir / block['src']
                    require(fig.is_file(), f'{paper_name} #{q_id}: missing figure {block["src"]}')
                    require(f'src="{block["src"]}"' in article, f'{paper_name} #{q_id}: figure not linked {block["src"]}')
    fig_src_dir = enh_dir / 'figures'
    if fig_src_dir.is_dir():
        for tex_path in sorted(fig_src_dir.glob('*/*_tikz.tex')):
            require('！' not in tex_path.read_text(encoding='utf-8'),
                    f'{tex_path.relative_to(root)}: full-width exclamation mark forbidden in TikZ source')


def check_no_temp_artifacts(root):
    junk = [p.relative_to(root).as_posix() for p in root.glob('.tmp-*')]
    require(not junk, f'Unexpected temporary directories in repo root: {junk}')


def main():
    editions = ROOT / '2024届模卷'
    for name in ('一模', '二模'):
        students = sorted((editions / name).glob('*/学生版.html'))
        teachers = sorted((editions / name).glob('*/教师版.html'))
        require(len(students) == 16 and {p.parent for p in students} == {p.parent for p in teachers}, f'{name}: teacher/student coverage mismatch')
        for path in students:
            check_student(path.read_text(encoding='utf-8'), path.relative_to(ROOT))
    pdf_dir = ROOT / 'source-pdfs'
    check_pdfs(json.loads((pdf_dir / 'manifest.json').read_text(encoding='utf-8')),
               StudentPage((pdf_dir / 'index.html').read_text(encoding='utf-8')).links)
    papers_dir = ROOT / 'collections/gaokao-papers'
    check_papers_catalog((papers_dir / 'index.html').read_text(encoding='utf-8'),
                         (papers_dir / 'assets/site.js').read_text(encoding='utf-8'))
    for paper in sorted(papers_dir.glob('*.html')):
        html = paper.read_text(encoding='utf-8')
        check_paper_resources(html, paper.name)
        if paper.stem != 'index':
            check_paper_blanks(html, paper.name)
    for required in ('paper-builder/index.html', 'answer-check/review.js', '阅读模板/解析工具栏.js', '阅读模板/解析工具栏.css'):
        require((ROOT / required).is_file(), f'Missing workbench asset: {required}')
    dock_css = (ROOT / '阅读模板/解析工具栏.css').read_text(encoding='utf-8')
    dock_js = (ROOT / '阅读模板/解析工具栏.js').read_text(encoding='utf-8')
    require('@media print' in dock_css and '[data-answer-screen-hidden]{display:revert !important}' in dock_css,
            '阅读模板/解析工具栏.css must restore collapsed screen answers in print media')
    require("querySelectorAll(script.dataset.answerPanels || '')" not in dock_js,
            '阅读模板/解析工具栏.js must guard empty answerPanels selector so student/index pages never throw')
    check_2027_published_review_pages(ROOT)
    check_gaokao_enhancements(ROOT)
    check_no_temp_artifacts(ROOT)
    print('Checked 32 OCR student pages, PDF release manifest, 20-paper no-JS catalog contract, workbench assets, and clean root.')


if __name__ == '__main__':
    main()
