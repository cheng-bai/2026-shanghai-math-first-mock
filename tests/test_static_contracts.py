import unittest
from check_static_contracts import check_student, check_pdfs, check_papers_catalog, check_paper_resources, check_paper_blanks, RELEASE_BASE, ROOT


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
