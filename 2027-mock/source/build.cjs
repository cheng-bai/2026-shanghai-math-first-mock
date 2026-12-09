// 构建单文件离线 HTML：KaTeX 服务端预渲染，woff2 字体内联，SVG 配图内联
// 输出：合卷 source/out/bundle.html；单卷 HTML 写入临时目录供 Chrome 打印三份 PDF
const fs = require("fs");
const os = require("os");
const path = require("path");
const { PAPERS } = require("./content.cjs");
const { FIG } = require("./figures.cjs");

const KDIR = path.resolve(__dirname, "..", "..", "FY27分类汇编", "vendor", "katex");
const KATEX_JS = path.join(KDIR, "katex.min.js");
const KATEX_CSS = path.join(KDIR, "katex.min.css");
const KATEX_FONTS = path.join(KDIR, "fonts");
for (const searched of [KATEX_JS, KATEX_CSS, KATEX_FONTS]) {
  if (!fs.existsSync(searched)) {
    console.error("找不到 KaTeX 文件:", searched);
    process.exit(1);
  }
}
let katex;
try {
  katex = require(KATEX_JS);
} catch (err) {
  console.error("无法加载 KaTeX:", KATEX_JS);
  console.error(err && err.message ? err.message : err);
  process.exit(1);
}
if (!katex || typeof katex.renderToString !== "function") {
  console.error("KaTeX 已加载，但没有 renderToString:", KATEX_JS);
  process.exit(1);
}

// ---------- KaTeX CSS 内联（仅保留 woff2，base64 嵌入） ----------
function embedKatexCss() {
  let css = fs.readFileSync(path.join(KDIR, "katex.min.css"), "utf8");
  css = css.replace(/url\(fonts\/([^)/]+)\.(woff2|woff|ttf)\)\s*format\("[^"]+"\)/g, (m, name, ext) => {
    if (ext !== "woff2") return "";
    const b = fs.readFileSync(path.join(KDIR, "fonts", `${name}.woff2`)).toString("base64");
    return `url(data:font/woff2;base64,${b})`;
  });
  css = css.replace(/src:\s*,/g, "src:");
  css = css.replace(/,\s*}/g, "}");
  return css;
}

// ---------- 数学式渲染 ----------
function tx(tex, display = false) {
  return katex.renderToString(tex, {
    displayMode: display,
    throwOnError: false,
    strict: false,
    output: "html",
  });
}
function renderMath(s) {
  return s
    .replace(/\$\$([\s\S]+?)\$\$/g, (m, x) => tx(x, true))
    .replace(/\$([^$]+)\$/g, (m, x) => tx(x, false));
}

// ---------- 片段构建 ----------
function renderTable(t) {
  const head = t.header
    .map((h) => `<th>${renderMath(h)}</th>`)
    .join("");
  const rows = t.rows
    .map((r) => `<tr>${r.map((c) => `<td>${renderMath(c)}</td>`).join("")}</tr>`)
    .join("");
  return `<figure class="tbl-wrap"><table><caption>${renderMath(t.caption)}</caption><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></figure>`;
}

function renderSubs(subs) {
  if (!subs || !subs.length) return "";
  return `<div class="subs">${subs
    .map((s) => {
      const label = s.label ? `<span class="sub-label">${renderMath(s.label)}</span>` : "";
      return `<p class="sub">${label}<span class="sub-body">${renderMath(s.body)}</span></p>`;
    })
    .join("")}</div>`;
}

function renderOpts(opts) {
  if (!opts || !opts.length) return "";
  return `<div class="opts">${opts
    .map((o) => `<div class="opt"><span class="opt-label">${o.label}</span><span class="opt-text">${renderMath(o.text)}</span></div>`)
    .join("")}</div>`;
}

// 作答区行数：2 小题 6 行，3 小题 7 行，更多小问 8 行；行距统一 0.82cm
function ansRowCount(subs) {
  const k = subs ? subs.length : 0;
  if (k >= 4) return 8;
  if (k === 3) return 7;
  return 6;
}

function renderQuestion(q, idx, kind) {
  const fig = q.fig ? `<figure class="fig-wrap">${FIG[q.fig]}<figcaption>图 ${q.n}</figcaption></figure>` : "";
  const head = q.head ? `<p class="q-head">${renderMath(q.head)}</p>` : "";
  const body = q.body ? `<p class="q-body">${renderMath(q.body)}</p>` : "";
  const table = q.table ? renderTable(q.table) : "";
  const ans = kind === "short"
    ? `<div class="answer-space"><span class="ans-label">作答区</span><div class="ans-lines">${Array.from({ length: ansRowCount(q.subs) }, () => `<div class="ans-line"></div>`).join("")}</div></div>`
    : "";
  return `<div class="q" data-q="${q.n}">
    <div class="q-main"><span class="q-num">${q.n}</span><div class="q-text">${head}${body}${table}${renderSubs(q.subs)}</div></div>
    ${fig}
    ${renderOpts(q.opts)}
    ${ans}
  </div>`;
}

function renderSection(sec) {
  const blocks = sec.questions.map((q, i) => {
    // 解答题章节标题绑定在首题块上，避免标题单独落在上一页末尾
    const titleHtml = sec.kind === "short" && i === 0
      ? `<h2 class="sec-title">${sec.title}</h2><p class="sec-note">${renderMath(sec.note)}</p>`
      : "";
    const cls = sec.kind === "short" ? "sec-block break-before" : "sec-block";
    return `<div class="${cls}">${titleHtml}${renderQuestion(q, i, sec.kind)}</div>`;
  }).join("");
  return `<section class="sec">${blocks}</section>`;
}

function renderPaper(paper) {
  const secs = paper.sections.map(renderSection).join("");
  const notice = `<div class="notice"><h3 class="notice-title">考生注意</h3><ol>${paper.notice.map((n) => `<li>${renderMath(n)}</li>`).join("")}</ol></div>`;
  return `<article class="paper" id="paper-${paper.id}">
    <header class="paper-head">
      <p class="paper-sub">${paper.subtitle}</p>
      <h1 class="paper-title">${paper.title}高三数学一模试题</h1>
      <p class="paper-meta">${paper.meta}</p>
    </header>
    ${notice}
    ${secs}
  </article>`;
}

// ---------- 样式 ----------
const baseCss = `
:root{
  --paper:#f5f2ea; --card:#fffdf8; --ink:#1d1c18; --body:#3c3931; --muted:#8b8474;
  --line:#e2dccb; --accent:#33507a; --soft:#ece4d2; --soft-2:#f3edde;
  --serif:"Songti SC","Noto Serif SC","Source Han Serif SC",STSong,serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--body);font-family:var(--serif);font-size:15.5px;line-height:1.9;-webkit-font-smoothing:antialiased}
.wrap{max-width:900px;margin:0 auto;padding:0 26px}
.topnav{position:sticky;top:0;z-index:20;background:rgba(245,242,234,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.topnav .wrap{display:flex;align-items:center;gap:10px;padding-top:12px;padding-bottom:12px}
.brand{font-weight:700;color:var(--ink);letter-spacing:.04em;margin-right:auto}
.tab{font-family:var(--serif);font-size:14px;color:var(--body);background:var(--soft-2);border:1px solid var(--line);border-radius:999px;padding:6px 16px;cursor:pointer;transition:all .18s ease}
.tab:hover{border-color:var(--accent);color:var(--accent)}
.tab.active{background:var(--accent);color:#fff;border-color:var(--accent)}
.hero{padding:56px 0 30px;border-bottom:1px solid var(--line)}
.hero .kicker{font-size:13px;letter-spacing:.28em;color:var(--accent);margin:0 0 14px}
.hero h1{font-size:32px;line-height:1.4;color:var(--ink);margin:0 0 14px;font-weight:700}
.hero p.lead{margin:0;color:var(--muted);font-size:15px;max-width:640px}
.hero .chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.chip{font-size:12.5px;color:var(--muted);border:1px solid var(--line);border-radius:6px;padding:4px 10px;background:var(--card)}
.paper{padding:38px 0 10px}
.paper-head{margin-bottom:24px}
.paper-sub{color:var(--accent);font-size:14px;letter-spacing:.12em;margin:0 0 8px}
.paper-title{font-size:26px;color:var(--ink);margin:0 0 10px;font-weight:700}
.paper-meta{color:var(--muted);font-size:13.5px;margin:0}
.notice{background:var(--card);border-left:3px solid var(--accent);border-radius:0 10px 10px 0;padding:16px 22px;margin:0 0 26px;box-shadow:0 1px 2px rgba(60,50,30,.06)}
.notice-title{margin:0 0 8px;font-size:15px;color:var(--ink)}
.notice ol{margin:0;padding-left:1.4em}
.notice li{margin:4px 0}
.sec{margin:34px 0}
.sec-title{font-size:19px;color:var(--ink);margin:0 0 8px;padding-bottom:8px;border-bottom:1px solid var(--line);font-weight:700}
.sec-note{color:var(--muted);font-size:13.5px;margin:0 0 18px}
.q-list{display:flex;flex-direction:column;gap:22px}
.q{display:grid;grid-template-columns:1fr 220px;gap:16px;align-items:start}
.q-main{display:flex;gap:12px}
.q-num{flex:0 0 1.7em;font-weight:700;color:var(--accent);font-size:16px;line-height:1.9}
.q-text{flex:1;min-width:0}
.q-head{color:var(--muted);font-size:13.5px;margin:0 0 6px}
.q-body{margin:0}
.subs{margin-top:8px}
.sub{display:flex;gap:10px;margin:6px 0}
.sub-label{flex:0 0 3.4em;color:var(--ink);font-weight:600}
.sub-body{flex:1;min-width:0}
.opts{grid-column:1 / -1;display:grid;grid-template-columns:1fr 1fr;gap:8px 26px;margin-top:4px}
.opt{display:flex;gap:10px}
.opt-label{flex:0 0 1.6em;font-weight:700;color:var(--accent)}
.opt-text{flex:1;min-width:0}
.fig-wrap{margin:6px 0 0;text-align:center}
.fig-wrap figcaption{font-size:12px;color:var(--muted);margin-top:4px}
.fig{width:100%;max-width:210px;height:auto}
.answer-space{position:relative;margin:12px 0 2px;border:1px solid var(--line);border-radius:10px;background:var(--card);padding:16px 10px 8px}
.ans-lines{display:flex;flex-direction:column}
.ans-line{height:.82cm;border-bottom:1px solid #e9e1cf}
.ans-line:last-child{border-bottom:0}
.ans-label{position:absolute;top:5px;left:12px;font-size:11.5px;color:var(--muted);background:var(--card);padding:0 6px}
.tbl-wrap{margin:12px 0;overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}
table{width:100%;min-width:0;border-collapse:collapse;font-size:14px;table-layout:fixed}
caption{caption-side:top;text-align:center;color:var(--muted);font-size:12.5px;margin-bottom:8px}
th,td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:center}
thead th{background:var(--soft-2);color:var(--ink);font-weight:600}
tbody td:first-child,thead th:first-child{text-align:left}
.foot{margin:40px 0 60px;padding-top:22px;border-top:1px solid var(--line);color:var(--muted);font-size:12.5px;line-height:1.8}
.katex{font-size:1.04em}
@media (max-width:680px){
  .wrap{padding:0 18px}
  .hero h1{font-size:25px}
  .q{grid-template-columns:1fr}
  .opts{grid-template-columns:1fr}
  .fig{max-width:230px}
}
/* 打印 / PDF */
@media print{
  @page{size:A4;margin:14mm 13mm}
  *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body{background:#fff;color:#111}
  .topnav{display:none}
  .wrap{max-width:100%;padding:0}
  .hero{padding:16px 0 10px}
  .hero h1{font-size:23px}
  .hero p.lead{font-size:13px}
  .paper{padding:16px 0 4px}
  .paper + .paper{break-before:page}
  .paper-title{font-size:21px}
  .q{grid-template-columns:1fr;gap:6px;break-inside:avoid}
  .sec-block{break-inside:avoid}
  .break-before{break-before:page}
  .fig-wrap,.tbl-wrap,.opts,.notice,.answer-space{break-inside:avoid}
  .fig-wrap{max-width:250px;margin:6px auto}
  .fig{max-width:250px}
  .opts{grid-template-columns:1fr 1fr}
  .tbl-wrap{overflow:visible}
  table{font-size:12.5px}
  th,td{padding:6px 7px}
  .notice{box-shadow:none}
  .foot{margin:16px 0 0;font-size:11.5px}
}`;

// ---------- 外壳组装 ----------
const css = embedKatexCss();

function shell({ tabs = "", main = "", title = "2027 届高三数学一模试题集 · 黄浦 / 普陀 / 浦东" }) {
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<!--
  试题转录自微信公众号「日日新学习频道」2026-12-08 转载合集
  整理：chengbai　配图：TikZ 重绘（SVG 内联）　数学排版：KaTeX
  本文件为纯试题集，不含答案解析。
-->
<style>
${css}
${baseCss}
</style>
</head>
<body>
<nav class="topnav"><div class="wrap">
  <span class="brand">2027 届高三数学一模</span>
  ${tabs}
</div></nav>
<main class="wrap">
${main}
</main>
<script>
(function(){
  var tabs=document.querySelectorAll(".tab");
  tabs.forEach(function(t){
    t.addEventListener("click",function(){
      tabs.forEach(function(x){x.classList.remove("active")});
      t.classList.add("active");
      var el=document.getElementById(t.dataset.target);
      if(el) el.scrollIntoView({behavior:"smooth",block:"start"});
    });
  });
})();
</script>
</body>
</html>`;
}

const heroHtml = `
  <header class="hero">
    <p class="kicker">SHANGHAI · 高三第一次质量调研</p>
    <h1>黄浦 · 普陀 · 浦东<br>高三数学一模试题集</h1>
    <p class="lead">三份试卷按原卷顺序转录，公式以 KaTeX 排版，几何示意图经 TikZ 重绘。本集仅收录试题，不含答案与解析。</p>
    <div class="chips">
      <span class="chip">2027 届</span><span class="chip">满分 150 分 / 120 分钟</span><span class="chip">每份 21 题</span><span class="chip">试题来源：日日新学习频道（2026-12-08）</span>
    </div>
  </header>`;

const footHtml = `
  <footer class="foot">
    <p>说明：本文件试题转录自公开微信公众号文章，仅用于教研与个人学习；题目文字、数据已对照原卷逐题校核，配图为依据题意重绘的示意图，不代表原卷图形比例。答案解析未收录，如需教师版请另行整理。</p>
  </footer>`;

// 合卷 bundle.html
const papersHtml = PAPERS.map(renderPaper).join("");
const tabs = PAPERS.map((p, i) => `<button class="tab${i === 0 ? " active" : ""}" data-target="paper-${p.id}">${p.title}</button>`).join("");
const outDir = path.join(__dirname, "out");
const bundleFile = path.join(outDir, "bundle.html");

function resolvedOutputPath(file) {
  const abs = path.resolve(file);
  try {
    return fs.realpathSync(abs);
  } catch (err) {
    try {
      return path.join(fs.realpathSync(path.dirname(abs)), path.basename(abs));
    } catch (parentErr) {
      return abs;
    }
  }
}

function assertNotPublishedPage(file) {
  const resolved = resolvedOutputPath(file);
  const mockDir = resolvedOutputPath(path.join(__dirname, ".."));
  if (resolved === path.join(mockDir, "index.html")) {
    console.error("拒绝写入已发布目录页:", resolved);
    process.exit(1);
  }
  if (path.dirname(resolved) === mockDir && path.basename(resolved).endsWith("-first.html")) {
    console.error("拒绝写入已发布教师讲评页:", resolved);
    process.exit(1);
  }
}

assertNotPublishedPage(bundleFile);
fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(bundleFile, shell({ tabs, main: heroHtml + papersHtml + footHtml }), "utf8");

// 单卷 HTML（临时目录，供打印 PDF）
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "yimo-"));
for (const paper of PAPERS) {
  fs.writeFileSync(path.join(tmpDir, `${paper.id}.html`), shell({ main: renderPaper(paper) + footHtml, title: `${paper.title}高三数学一模试题` }), "utf8");
}
console.log("written:", bundleFile);
console.log("tmp:", tmpDir);
