const fs = require('fs');
const path = require('path');
const ROOT = '/Users/thj/Documents/ChatGPT/学校试卷数据库项目/outputs/2026一模分类汇编-公开网站/2027-mock';
const VENDOR = path.join(ROOT, '..', 'FY27分类汇编', 'vendor', 'katex');
const OUT = '/Users/thj/Documents/数学/ai 处理的成品/2026-12-09-徐汇2027高三一模数学-图文精解双版';

const read = p => fs.readFileSync(p, 'utf8');
const readB = p => fs.readFileSync(p);

let kxCss = read(path.join(VENDOR, 'katex.min.css'));
kxCss = kxCss.replace(/url\(fonts\/([^)]+)\)/g, (m, f) => {
  const b = readB(path.join(VENDOR, 'fonts', f));
  return `url(data:font/woff2;base64,${b.toString('base64')})`;
});
const mockCss = read(path.join(ROOT, 'mock.css'));
const combinedCss = `<style>\n${kxCss}\n${mockCss}\n.reading{grid-template-columns:1fr !important}\n</style>`;

const kxJs = read(path.join(VENDOR, 'katex.min.js'));
const renderJs = read(path.join(ROOT, 'render-math.js'));
const combinedJs = `<script>\n${kxJs}\n${renderJs}\n</script>`;

let html = read(path.join(ROOT, 'xuhui-first.html'));

// 图片转 base64
html = html.replace(/src="images\/xuhui\/([^"]+)"/g, (m, f) => {
  const b = readB(path.join(ROOT, 'images', 'xuhui', f));
  return `src="data:image/png;base64,${b.toString('base64')}"`;
});

// 移除全部外部 CSS/JS 引用
html = html.replace(/<link[^>]*href="[^"]*katex\.min\.css[^"]*"[^>]*>/g, '');
html = html.replace(/<link[^>]*href="mock\.css"[^>]*>/g, '');
html = html.replace(/<link[^>]*href="[^"]*(%E5%B7%A5%E5%85%B7%E6%A0%8F|工具栏)\.css[^"]*"[^>]*>/g, '');
html = html.replace(/<script[^>]*src="[^"]*(katex\.min\.js|render-math\.js|%E5%B7%A5%E5%85%B7%E6%A0%8F\.js|工具栏\.js)[^"]*"[^>]*><\/script>/g, '');
html = html.replace(/<link rel="icon"[^>]*>/g, '');

// 内联块插到 head 末尾 / body 末尾
html = html.replace(/<\/head>/, combinedCss + '\n</head>');
html = html.replace(/<\/body>/, combinedJs + '\n</body>');

// 移除导航、下载区、面包屑、页脚、来源注记
html = html.replace(/<nav class="breadcrumb".*?<\/nav>/gs, '');
html = html.replace(/<nav class="question-nav".*?<\/nav>/gs, '');
html = html.replace(/<div class="pdf-downloads".*?<\/div>/gs, '');
html = html.replace(/<footer class="wrap footer">.*?<\/footer>/gs, '');
html = html.replace(/<p class="src-note">.*?<\/p>/gs, '');
html = html.replace(/<!-- answer toolbar -->/g, '');

function studentStrip(h) {
  h = h.replace(/<div class="answer">.*?<\/div>/gs, '');
  h = h.replace(/<div class="solution">.*?<\/div>/gs, '');
  h = h.replace(/<section class="wrap directory appendix"[\s\S]*?<!--dx:end-->\s*<\/section>/, '');
  return h;
}

const teacher = html
  .replace(/<h1>.*?<\/h1>/, '<h1>2027 届徐汇区高三数学一模 · 教师讲评版</h1>')
  .replace(/<title>.*?<\/title>/, '<title>2027 届徐汇区高三数学一模 · 教师讲评版</title>');

let student = studentStrip(html)
  .replace(/<h1>.*?<\/h1>/, '<h1>2027 届徐汇区高三数学一模 · 学生版</h1>')
  .replace(/<title>.*?<\/title>/, '<title>2027 届徐汇区高三数学一模 · 学生版</title>');

fs.writeFileSync(path.join(OUT, '徐汇2027一模数学-教师版.html'), teacher);
fs.writeFileSync(path.join(OUT, '徐汇2027一模数学-学生版.html'), student);
console.log('teacher bytes', teacher.length, 'student bytes', student.length);
