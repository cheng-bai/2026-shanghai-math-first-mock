// 由 source/content.cjs + source/figures.cjs 生成三卷学生版试题页面
// 用法：node build-student-pages.cjs
// 输出：source/out/*-first-student.html。写入前若目标是已发布目录页或教师讲评页，直接退出。
const fs = require("fs");
const path = require("path");
const { PAPERS } = require("./source/content.cjs");
const { FIG } = require("./source/figures.cjs");

const SRC_URL = "https://mp.weixin.qq.com/s/hzQFwCn6Q-_prIFPB5yX2g";
const SLUG = { huangpu: "huangpu", putuo: "putuo", pd: "pudong" };
const GROUP = { fill: "填空题", choice: "选择题", short: "解答题" };

function esc(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function mathify(text) {
  return String(text)
    .replace(/\$\$([\s\S]+?)\$\$/g, (m, x) => `<span class="math display">${esc(x)}</span>`)
    .replace(/\$([^$]+)\$/g, (m, x) => `<span class="math inline">${esc(x)}</span>`);
}

function renderTable(t) {
  const head = t.header.map((h) => `<th>${mathify(h)}</th>`).join("");
  const rows = t.rows.map((r) => `<tr>${r.map((c) => `<td>${mathify(c)}</td>`).join("")}</tr>`).join("");
  return `<figure class="tbl-wrap"><table><caption>${mathify(t.caption)}</caption><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></figure>`;
}

function renderOpts(opts) {
  return `<div class="options" aria-label="选项"><ul>${opts
    .map((o) => `<li>${o.label}. ${mathify(o.text)}</li>`)
    .join("")}</ul></div>`;
}

function renderSubs(subs) {
  return `<div class="subs">${subs
    .map((s) => `<p><span class="sub-label">${mathify(s.label)}</span> ${mathify(s.body)}</p>`)
    .join("")}</div>`;
}

function article(q) {
  const head = q.head ? `<p class="q-head">${mathify(q.head)}</p>` : "";
  const body = q.body ? `<p>${mathify(q.body)}</p>` : "";
  const table = q.table ? renderTable(q.table) : "";
  const fig = q.fig ? `<figure class="stem-fig">${FIG[q.fig]}<figcaption>图 ${q.n}</figcaption></figure>` : "";
  const opts = q.opts ? renderOpts(q.opts) : "";
  const subs = q.subs ? renderSubs(q.subs) : "";
  return `<article class="question" id="q${q.n}" aria-labelledby="qt${q.n}"><div class="stem">
<h3 id="qt${q.n}">第${q.n}题</h3>
${head}${body}${table}${fig}${opts}${subs}
</div></article>`;
}

function nav(sections) {
  return `<nav class="question-nav" aria-label="按题号跳转">${sections
    .map(
      (sec) => `<div class="jump-group"><h2>${GROUP[sec.kind]}</h2><ul>${sec.questions
        .map((q) => `<li><a href="#q${q.n}" aria-label="第${q.n}题">${q.n}</a></li>`)
        .join("")}</ul></div>`
    )
    .join("")}</nav>`;
}

function exam(sections) {
  return sections
    .map(
      (sec) => `<h2>${sec.title}</h2>
<p class="sec-note">${mathify(sec.note)}</p>
${sec.questions.map((q) => article(q)).join("")}`
    )
    .join("");
}

function shell(paper) {
  const slug = SLUG[paper.id];
  const pdfName = `2027届${paper.title}高三一模数学-学生版.pdf`;
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#edf5f0">
<meta name="author" content="chengbai">
<meta name="description" content="2027 届${paper.title}高三数学一模试题卷（学生版），仅收录试题与配图，不含答案解析。">
<title>2027 届${paper.title}高三数学一模 · 试题卷</title>
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../FY27分类汇编/vendor/katex/katex.min.css">
<link rel="stylesheet" href="mock.css">
<script defer src="../FY27分类汇编/vendor/katex/katex.min.js"></script>
<script defer src="render-math.js"></script>
</head>
<body id="top">
<header class="masthead">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="当前位置"><a href="../index.html#papers">试卷</a><span aria-hidden="true">›</span><a href="index.html">27 年模考</a></nav>
    <h1>2027 届${paper.title}高三数学一模</h1>
    <div class="pdf-downloads" role="group" aria-label="下载 PDF">
      <a href="downloads/${slug}-first-student.pdf" download="${pdfName}">下载学生版 PDF</a>
    </div>
  </div>
</header>
<main class="wrap reading">
  ${nav(paper.sections)}
  <div class="exam">
  ${exam(paper.sections)}
  </div>
</main>
<footer class="wrap footer">
  <div class="source-links">来源：<a href="${SRC_URL}">试卷原文</a> · 试题转录自公开公众号文章，配图裁自原卷；本页仅收录试题，不含答案解析。</div>
  <a href="#top">回到顶部</a>
</footer>
</body>
</html>`;
}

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
  const mockDir = resolvedOutputPath(__dirname);
  if (resolved === path.join(mockDir, "index.html")) {
    console.error("拒绝写入已发布目录页:", resolved);
    process.exit(1);
  }
  if (path.dirname(resolved) === mockDir && path.basename(resolved).endsWith("-first.html")) {
    console.error("拒绝写入已发布教师讲评页:", resolved);
    process.exit(1);
  }
}

const outDir = path.join(__dirname, "source", "out");
for (const paper of PAPERS) {
  const slug = SLUG[paper.id];
  const file = path.join(outDir, `${slug}-first-student.html`);
  assertNotPublishedPage(file);
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(file, shell(paper), "utf8");
  console.log("written:", path.relative(__dirname, file));
}
