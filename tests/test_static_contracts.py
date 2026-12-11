import json
import tempfile
import unittest
from pathlib import Path
from check_static_contracts import (
    check_student,
    check_pdfs,
    check_papers_catalog,
    check_paper_resources,
    check_paper_blanks,
    check_gaokao_enhancements,
    RELEASE_BASE,
    ROOT,
)


class StaticContractTests(unittest.TestCase):
    paper = 'OCR 待校' + ''.join(f'<h2 id="q{i}">题</h2>' for i in range(1, 22))

    def test_student_contract(self):
        check_student(self.paper, 'sample')
        for broken in (self.paper + '<p class="teacher-only">test</p>',
                       self.paper.replace('q20', 'q21'), self.paper.replace('OCR 待校', '')):
            with self.subTest(broken=broken[-55:]), self.assertRaises(ValueError):
                check_student(broken, 'sample')

    def test_pdf_contract(self):
        base = RELEASE_BASE + 'v1/'
        row = {'path':'paper/a.pdf','filename':'a.pdf','asset':'a.pdf',
               'bytes':1,'sha256':'a'*64,'url':base+'a.pdf'}
        data = {'release':'v1','download_base':base,'count':1,'bytes':1,'files':[row]}
        check_pdfs(data, {row['url']})
        with self.assertRaises(ValueError):
            check_pdfs(data, set())
        with self.assertRaises(ValueError):
            check_pdfs({**data, 'count':2}, {row['url']})
        with self.assertRaises(ValueError):
            check_pdfs({**data, 'files':[{**row,'path':'../a.pdf'}]}, {row['url']})

    def test_papers_catalog_contract(self):
        cards = ''.join(f'<a class="catalog-paper" data-season="{s}" href="{y}-{s}.html">题</a>'
                        for y in range(2026, 2016, -1) for s in ('autumn', 'spring'))
        ok_html = cards + '<script src="assets/catalog-season.js" defer></script>'
        check_papers_catalog(ok_html, '/* clean upstream bundle */')
        with self.assertRaises(ValueError):
            check_papers_catalog(ok_html.replace('defer', ''), '/* clean */')
        with self.assertRaises(ValueError):
            check_papers_catalog(ok_html.replace('class="catalog-paper"', 'class="catalog-paper" hidden', 1), '/* clean */')
        with self.assertRaises(ValueError):
            check_papers_catalog(ok_html, 'new URLSearchParams(location.search)')

    def test_paper_resources(self):
        papers_dir = ROOT / 'collections/gaokao-papers'
        pages = ['index', *(f'{year}-{season}' for year in range(2017, 2027) for season in ('spring', 'autumn'))]
        for name in pages:
            with self.subTest(name=name):
                check_paper_resources((papers_dir / f'{name}.html').read_text(encoding='utf-8'), name)

    def test_paper_blanks(self):
        papers_dir = ROOT / 'collections/gaokao-papers'
        for paper in sorted(papers_dir.glob('[0-9]*.html')):
            with self.subTest(paper=paper.name):
                check_paper_blanks(paper.read_text(encoding='utf-8'), paper.name)

    def test_gaokao_enhancements_contract(self):
        check_gaokao_enhancements(ROOT)
        slots = ['q10', 'q11', 'q12', 'q15', 'q16', 'q19', 'q20', 'q21']
        papers = sorted(f'{y}-{s}' for y in range(2017, 2027) for s in ('spring', 'autumn'))

        def build_fixture(tmp_root, omit_paper=None, extra_q18_json=False, extra_q18_html=False,
                          q18_unmarked_enh=False, excl_in_json=False):
            pdir = tmp_root / 'collections/gaokao-papers'
            edir = pdir / 'enhancements'
            edir.mkdir(parents=True, exist_ok=True)
            for p in papers:
                if p == omit_paper:
                    continue
                qs = {q: {'topics': ['t'], 'idea': 'i！' if (excl_in_json and p == papers[0] and q == 'q10') else 'i', 'blocks': []} for q in slots}
                if extra_q18_json and p == papers[0]:
                    qs['q18'] = {'topics': ['t'], 'idea': 'i', 'blocks': []}
                (edir / f'{p}.json').write_text(json.dumps({'paper': p, 'questions': qs}, ensure_ascii=False), encoding='utf-8')
                arts = []
                for q in slots:
                    extra = '<div class="enh-knowledge"></div><figure class="enh-fig"></figure>' if q in ('q19', 'q20', 'q21') else ''
                    arts.append(
                        f'<article id="{q}"><!--enh:begin:{q}--><div class="enh-topics"></div><div class="enh-idea"></div>{extra}<!--enh:end:{q}--></article>'
                    )
                if extra_q18_html and p == papers[0]:
                    arts.append('<article id="q18"><!--enh:begin:q18--><!--enh:end:q18--></article>')
                elif q18_unmarked_enh and p == papers[0]:
                    arts.append('<article id="q18"><div class="enh-topics"></div></article>')
                else:
                    arts.append('<article id="q18"><p>plain</p></article>')
                (pdir / f'{p}.html').write_text(''.join(arts), encoding='utf-8')

        with tempfile.TemporaryDirectory() as td:
            build_fixture(Path(td))
            check_gaokao_enhancements(Path(td))
        for label, kwargs in (
            ('omit_paper', {'omit_paper': papers[-1]}),
            ('extra_q18_json', {'extra_q18_json': True}),
            ('extra_q18_html', {'extra_q18_html': True}),
            ('q18_unmarked_enh', {'q18_unmarked_enh': True}),
            ('excl_in_json', {'excl_in_json': True}),
        ):
            with self.subTest(case=label), tempfile.TemporaryDirectory() as td:
                build_fixture(Path(td), **kwargs)
                with self.assertRaises(ValueError):
                    check_gaokao_enhancements(Path(td))
        with self.subTest(case='missing_enh_dir'), tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                check_gaokao_enhancements(Path(td))
