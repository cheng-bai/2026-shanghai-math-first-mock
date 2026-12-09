const { chromium } = require('/Users/thj/game-anything/node_modules/playwright-core');
const path = require('path');
const fs = require('fs');
const ROOT = '/Users/thj/Documents/ChatGPT/学校试卷数据库项目/outputs/2026一模分类汇编-公开网站/2027-mock';
const FILE = 'file://' + path.join(ROOT, 'xuhui-first.html');
const DL = path.join(ROOT, 'downloads');

const HIDE_COMMON = `
  .question-nav, .pdf-downloads, .breadcrumb, .footer,
  .site-answer-bar, .sh-board, .sh-q-tools, .sh-q-btn,
  .masthead .src-note { display: none !important; }
  body { background: #fff !important; }
  .wrap { max-width: 100% !important; }
  @page { margin: 14mm 12mm; }
`;

(async () => {
  const browser = await chromium.launch({
    executablePath: '/Users/thj/Library/Caches/ms-playwright/chromium-1255/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
    args: ['--no-sandbox'],
  });
  const page = await browser.newPage({ viewport: { width: 1100, height: 1400 } });
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

  await page.goto(FILE, { waitUntil: 'load' });
  await page.waitForFunction(() => document.querySelectorAll('.math .katex').length === document.querySelectorAll('.math').length, { timeout: 8000 });
  await page.waitForTimeout(500);

  // ---------- 教师版（全卷详解，保留附录与难度透视） ----------
  await page.addStyleTag({ content: HIDE_COMMON });
  await page.emulateMedia({ media: 'print' });
  await page.pdf({
    path: path.join(DL, 'xuhui-first-teacher.pdf'),
    format: 'A4', printBackground: true,
    margin: { top: '12mm', bottom: '12mm', left: '10mm', right: '10mm' },
    preferCSSPageSize: false,
  });
  console.log('teacher pdf done');

  // ---------- 学生版（纯试题，隐藏答案/解析/附录/导航/工具栏） ----------
  await page.reload({ waitUntil: 'load' });
  await page.waitForFunction(() => document.querySelectorAll('.math .katex').length === document.querySelectorAll('.math').length, { timeout: 8000 });
  await page.waitForTimeout(500);
  await page.addStyleTag({ content: HIDE_COMMON + `
    .answer, .solution, section.appendix, #tx, .dx { display: none !important; }
    article.question { margin-bottom: .55em; }
  ` });
  await page.evaluate(() => {
    const h = document.querySelector('h1');
    if (h) h.textContent = '2027 届徐汇区高三数学一模 · 学生版';
  });
  await page.emulateMedia({ media: 'print' });
  await page.pdf({
    path: path.join(DL, 'xuhui-first-student.pdf'),
    format: 'A4', printBackground: true,
    margin: { top: '12mm', bottom: '12mm', left: '10mm', right: '10mm' },
  });
  console.log('student pdf done');
  console.log('errors:', JSON.stringify(errs));
  await browser.close();
})();
