const { chromium } = require('/Users/thj/game-anything/node_modules/playwright-core');
const path = require('path');
const ROOT = '/Users/thj/Documents/ChatGPT/学校试卷数据库项目/outputs/2026一模分类汇编-公开网站/2027-mock';
const FILE = 'file://' + path.join(ROOT, 'xuhui-first.html');

(async () => {
  const browser = await chromium.launch({
    executablePath: '/Users/thj/Library/Caches/ms-playwright/chromium-1255/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
    args: ['--no-sandbox'],
  });
  const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } });
  const errors = [], consoleErrs = [], broken = [];
  page.on('console', m => { if (m.type() === 'error') consoleErrs.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('requestfailed', r => broken.push(r.url()));

  await page.goto(FILE, { waitUntil: 'load' });
  await page.waitForFunction(() => !window.katex || document.querySelectorAll('.katex').length > 0, { timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(800);

  const stats = await page.evaluate(() => {
    const math = [...document.querySelectorAll('.math')];
    const unrendered = math.filter(el => /\\(dfrac|frac|sin|cos|omega|sqrt|pi|dfrac|begin|sum|overrightarrow|mathbb|dfrac)/.test(el.textContent));
    const imgs = [...document.querySelectorAll('img')].map(i => ({ src: i.getAttribute('src'), ok: i.naturalWidth > 0 }));
    return {
      questions: document.querySelectorAll('article.question').length,
      katex: document.querySelectorAll('.katex').length,
      mathSpans: math.length,
      unrendered: unrendered.map(el => el.textContent.slice(0, 40)),
      imgs,
      dx: !!document.querySelector('#tx'),
      answers: document.querySelectorAll('div.answer').length,
      solutions: document.querySelectorAll('div.solution').length,
    };
  });
  console.log('STATS', JSON.stringify(stats, null, 1));
  console.log('CONSOLE_ERR', JSON.stringify(consoleErrs));
  console.log('PAGE_ERR', JSON.stringify(errors));
  console.log('REQ_FAIL', JSON.stringify(broken));
  await page.screenshot({ path: path.join(__dirname, 'shot_top.png'), fullPage: false });
  await browser.close();
})();
