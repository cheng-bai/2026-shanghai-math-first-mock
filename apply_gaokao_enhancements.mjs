#!/usr/bin/env node
/**
 * apply_gaokao_enhancements.mjs
 *
 * Idempotently injects structured medium-hard/hard solution enhancements
 * (考点标注, 思路引导, 核心知识点, 分步解析, LaTeX/TikZ SVG 配图)
 * from collections/gaokao-papers/enhancements/*.json into the corresponding
 * collections/gaokao-papers/<paper>.html pages.
 *
 * Usage:
 *   node apply_gaokao_enhancements.mjs           # render & inject all JSON files
 *   node apply_gaokao_enhancements.mjs --check   # verify committed HTML & SVGs (no KaTeX needed, CI-safe)
 */

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const PAPERS_DIR = path.join(ROOT, 'collections', 'gaokao-papers');
const ENH_DIR = path.join(PAPERS_DIR, 'enhancements');
const CHECK_ONLY = process.argv.includes('--check');
const EXPECTED_SLOTS = ['q10', 'q11', 'q12', 'q15', 'q16', 'q19', 'q20', 'q21'];
const EXPECTED_PAPERS = Array.from({ length: 10 }, (_, idx) => 2017 + idx)
  .flatMap((year) => [`${year}-spring`, `${year}-autumn`])
  .sort();

function loadKatex() {
  const require = createRequire(import.meta.url);
  const candidates = [
    'katex',
    path.join(ROOT, 'node_modules', 'katex'),
    '/Users/thj/Documents/黑客松/outputs/上海高考数学真题试卷库/node_modules/katex',
  ];
  for (const id of candidates) {
    try {
      return require(id);
    } catch {
      // try next candidate
    }
  }
  throw new Error(
    'KaTeX package not found. Install katex or run in an environment with local katex available.'
  );
}

const KATEX_OPTS = {
  throwOnError: true,
  strict: 'ignore',
  macros: {
    '\\i': '\\mathrm{i}',
    '\\e': '\\mathrm{e}',
  },
};

function escapeHtml(str) {
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function renderInline(text, katex) {
  // Split on inline $...$ (ignoring escaped \$)
  const parts = [];
  let i = 0;
  let buf = '';
  while (i < text.length) {
    if (text[i] === '$' && (i === 0 || text[i - 1] !== '\\')) {
      let j = i + 1;
      while (j < text.length && !(text[j] === '$' && text[j - 1] !== '\\')) {
        j += 1;
      }
      if (j < text.length) {
        if (buf) {
          parts.push({ type: 'text', value: buf });
          buf = '';
        }
        parts.push({ type: 'math', value: text.slice(i + 1, j) });
        i = j + 1;
        continue;
      }
    }
    buf += text[i];
    i += 1;
  }
  if (buf) parts.push({ type: 'text', value: buf });

  return parts
    .map((part) => {
      if (part.type === 'math') {
        return katex.renderToString(part.value, { ...KATEX_OPTS, displayMode: false });
      }
      // Escape HTML and support **bold**
      const escaped = escapeHtml(part.value);
      return escaped.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    })
    .join('');
}

function renderEnhancementHtml(qId, data, katex) {
  const out = [];
  out.push(`<!--enh:begin:${qId}-->`);

  // 1. 考点标注
  if (Array.isArray(data.topics) && data.topics.length > 0) {
    const pills = data.topics
      .map((t) => `<span class="enh-topic-pill">${renderInline(t, katex)}</span>`)
      .join('');
    out.push(
      `<div class="enh-topics" aria-label="考点标注"><span class="enh-topics-label">考点</span>${pills}</div>`
    );
  }

  // 2. 思路引导
  if (data.idea) {
    out.push(
      `<div class="enh-idea"><span class="enh-badge">思路突破</span><p>${renderInline(data.idea, katex)}</p></div>`
    );
  }

  // 3. 核心知识点（解答题前置）
  if (Array.isArray(data.knowledge) && data.knowledge.length > 0) {
    const items = data.knowledge
      .map((item) => `<li>${renderInline(item, katex)}</li>`)
      .join('');
    out.push(
      `<div class="enh-knowledge"><div class="enh-knowledge-title">核心知识点与用法</div><ul>${items}</ul></div>`
    );
  }

  // 4. 分步解析与矢量配图
  for (const block of data.blocks || []) {
    if (block.type === 'step') {
      out.push(`<h5 class="enh-step">${renderInline(block.title, katex)}</h5>`);
    } else if (block.type === 'p') {
      out.push(`<p>${renderInline(block.text, katex)}</p>`);
    } else if (block.type === 'math') {
      const rendered = katex.renderToString(block.tex, { ...KATEX_OPTS, displayMode: true });
      out.push(`<div class="enh-math">${rendered}</div>`);
    } else if (block.type === 'figure') {
      const figPath = path.join(PAPERS_DIR, block.src);
      if (!fs.existsSync(figPath)) {
        throw new Error(`Missing figure asset for ${qId}: ${block.src}`);
      }
      const captionHtml = block.caption ? `<figcaption>${renderInline(block.caption, katex)}</figcaption>` : '';
      out.push(
        `<figure class="enh-fig"><img src="${escapeHtml(block.src)}" alt="${escapeHtml(block.alt || qId + ' 矢量示意图')}" decoding="async">${captionHtml}</figure>`
      );
    } else {
      throw new Error(`Unknown block type "${block.type}" in ${qId}`);
    }
  }

  out.push(`<!--enh:end:${qId}-->`);
  return out.join('\n');
}

function findArticleRange(html, qId) {
  const openRe = new RegExp(`<article\\b[^>]*\\bid="${qId}"[^>]*>`);
  const m = openRe.exec(html);
  if (!m) throw new Error(`Article #${qId} not found`);
  const endIdx = html.indexOf('</article>', m.index);
  if (endIdx < 0) throw new Error(`Closing </article> for #${qId} not found`);
  return [m.index, endIdx + '</article>'.length];
}

function replaceSolutionReading(articleHtml, qId, newBodyHtml) {
  const solStart = articleHtml.indexOf('<details class="solution">');
  if (solStart < 0) throw new Error(`No <details class="solution"> in #${qId}`);
  const solEnd = articleHtml.indexOf('</details>', solStart);
  if (solEnd < 0) throw new Error(`Unclosed <details class="solution"> in #${qId}`);

  let solHtml = articleHtml.slice(solStart, solEnd);
  const labelMarker = '<h4 class="answer-label">解析</h4><div class="reading">';
  let labelIdx = solHtml.indexOf(labelMarker);
  if (labelIdx < 0) {
    const placeholder = '<p class="question-note">题源未附本题解析。</p>';
    const phIdx = solHtml.indexOf(placeholder);
    if (phIdx < 0) {
      throw new Error(`Missing "${labelMarker}" and no missing-explanation placeholder in #${qId}`);
    }
    solHtml =
      solHtml.replace('<summary>查看答案</summary>', '<summary>查看答析</summary>').replace(
        placeholder,
        `<section class="answer-pair">${labelMarker}\n${newBodyHtml}\n</div></section>`
      );
    return articleHtml.slice(0, solStart) + solHtml + articleHtml.slice(solEnd);
  }
  const readingContentStart = labelIdx + labelMarker.length;
  const sectionCloseIdx = solHtml.indexOf('</div></section>', readingContentStart);
  if (sectionCloseIdx < 0) {
    throw new Error(`Missing closing </div></section> for 解析 in #${qId}`);
  }

  const updatedSol =
    solHtml.slice(0, readingContentStart) +
    '\n' +
    newBodyHtml +
    '\n' +
    solHtml.slice(sectionCloseIdx);

  return articleHtml.slice(0, solStart) + updatedSol + articleHtml.slice(solEnd);
}

function validateSpec(spec, expectedPaper) {
  if (expectedPaper && spec.paper !== expectedPaper) {
    throw new Error(`${expectedPaper}.json: paper field mismatch (${spec.paper})`);
  }
  if (JSON.stringify(spec).includes('！')) {
    throw new Error(`${spec.paper}: full-width exclamation mark '！' is forbidden in enhancement copy`);
  }
  const questions = spec.questions || {};
  if (Object.prototype.hasOwnProperty.call(questions, 'q18')) {
    throw new Error(`${spec.paper}: q18 must be excluded from enhancements`);
  }
  const actualSlots = Object.keys(questions).sort();
  if (actualSlots.join(',') !== [...EXPECTED_SLOTS].sort().join(',')) {
    throw new Error(`${spec.paper}: expected slots ${EXPECTED_SLOTS.join(', ')}, found ${actualSlots.join(', ')}`);
  }
  const slashRe = /(?<![\\:/])\/(?![/\\])/;
  const combRe = /\\binom\b/;
  const checkMath = (qId, label, tex) => {
    if (slashRe.test(tex)) {
      throw new Error(`${spec.paper} #${qId} ${label}: slash fraction forbidden in math ("${tex.slice(0, 60)}")`);
    }
    if (combRe.test(tex)) {
      throw new Error(`${spec.paper} #${qId} ${label}: use \\mathrm{C}_{n}^{m} instead of \\binom`);
    }
  };
  const checkInlineText = (qId, label, text) => {
    let i = 0;
    while (i < text.length) {
      if (text[i] === '$' && (i === 0 || text[i - 1] !== '\\')) {
        let j = i + 1;
        while (j < text.length && !(text[j] === '$' && text[j - 1] !== '\\')) j += 1;
        if (j < text.length) {
          checkMath(qId, label, text.slice(i + 1, j));
          i = j + 1;
          continue;
        }
        throw new Error(`${spec.paper} #${qId} ${label}: unbalanced '$'`);
      }
      i += 1;
    }
  };

  for (const [qId, qData] of Object.entries(questions)) {
    if (!Array.isArray(qData.topics) || qData.topics.length === 0) {
      throw new Error(`${spec.paper} #${qId}: missing topics`);
    }
    if (!qData.idea || !String(qData.idea).trim()) {
      throw new Error(`${spec.paper} #${qId}: missing idea`);
    }
    for (const t of qData.topics) checkInlineText(qId, 'topic', t);
    checkInlineText(qId, 'idea', qData.idea);
    if (['q19', 'q20', 'q21'].includes(qId)) {
      if (!Array.isArray(qData.knowledge) || qData.knowledge.length === 0) {
        throw new Error(`${spec.paper} #${qId}: essay question must include knowledge points`);
      }
      const hasFigure = (qData.blocks || []).some((b) => b.type === 'figure');
      if (!hasFigure) {
        throw new Error(`${spec.paper} #${qId}: essay question must include at least one TikZ SVG figure`);
      }
    }
    for (const k of qData.knowledge || []) checkInlineText(qId, 'knowledge', k);
    for (const block of qData.blocks || []) {
      if (block.type === 'math') checkMath(qId, 'math', block.tex);
      else if (block.type === 'p') checkInlineText(qId, 'p', block.text);
      else if (block.type === 'step') checkInlineText(qId, 'step', block.title);
      else if (block.type === 'figure' && block.caption) checkInlineText(qId, 'caption', block.caption);
    }
  }
}

function verifyPaper(spec, expectedPaper) {
  validateSpec(spec, expectedPaper);
  const htmlPath = path.join(PAPERS_DIR, `${spec.paper}.html`);
  if (!fs.existsSync(htmlPath)) {
    throw new Error(`Paper HTML missing: ${htmlPath}`);
  }
  const html = fs.readFileSync(htmlPath, 'utf-8');
  if (html.includes('katex-error')) {
    throw new Error(`${spec.paper}.html contains .katex-error`);
  }
  if (
    html.includes('<!--enh:begin:q18-->') ||
    html.includes('<!--enh:end:q18-->') ||
    Object.prototype.hasOwnProperty.call(spec.questions || {}, 'q18')
  ) {
    throw new Error(`${spec.paper}: q18 must be excluded from enhancements`);
  }
  try {
    const [q18Start, q18End] = findArticleRange(html, 'q18');
    const q18Html = html.slice(q18Start, q18End);
    if (q18Html.includes('class="enh-topics"') || q18Html.includes('class="enh-idea"')) {
      throw new Error(`${spec.paper}: q18 article must not contain enhancement blocks`);
    }
  } catch (err) {
    if (!String(err.message).includes('not found')) throw err;
  }
  const qIds = Object.keys(spec.questions || {});
  for (const qId of qIds) {
    const qData = spec.questions[qId];
    const [start, end] = findArticleRange(html, qId);
    const articleHtml = html.slice(start, end);
    const beginTag = `<!--enh:begin:${qId}-->`;
    const endTag = `<!--enh:end:${qId}-->`;
    if (!articleHtml.includes(beginTag) || !articleHtml.includes(endTag)) {
      throw new Error(`${spec.paper}.html #${qId} missing enhancement markers (run: node apply_gaokao_enhancements.mjs)`);
    }
    if (!articleHtml.includes('class="enh-topics"')) {
      throw new Error(`${spec.paper}.html #${qId} missing .enh-topics`);
    }
    const enhChunk = articleHtml.slice(articleHtml.indexOf(beginTag), articleHtml.indexOf(endTag));
    const visibleChunk = enhChunk.replace(/<annotation\b[^>]*>[\s\S]*?<\/annotation>/g, '');
    if (/(?:\\(?:frac|dfrac|sqrt|times|cdot|mapsto|le|ge|in|mathbb|mathrm)\b|\$)/.test(visibleChunk)) {
      throw new Error(`${spec.paper}.html #${qId} contains unrendered LaTeX or raw '$' in enhanced HTML`);
    }
    for (const block of qData.blocks || []) {
      if (block.type === 'figure') {
        const figPath = path.join(PAPERS_DIR, block.src);
        if (!fs.existsSync(figPath)) {
          throw new Error(`Missing SVG asset: ${block.src}`);
        }
        if (!articleHtml.includes(`src="${block.src}"`)) {
          throw new Error(`${spec.paper}.html #${qId} missing figure ${block.src}`);
        }
      }
    }
  }
  return qIds.length;
}

function main() {
  if (!fs.existsSync(ENH_DIR)) {
    throw new Error(`Missing enhancements directory: ${ENH_DIR}`);
  }
  const jsonFiles = fs
    .readdirSync(ENH_DIR)
    .filter((f) => f.endsWith('.json'))
    .sort();
  const actualPapers = jsonFiles.map((f) => f.replace(/\.json$/, ''));
  if (actualPapers.join(',') !== EXPECTED_PAPERS.join(',')) {
    throw new Error(
      `Expected all ${EXPECTED_PAPERS.length} papers (${EXPECTED_PAPERS[0]}..${EXPECTED_PAPERS.at(-1)}), found ${actualPapers.length}`
    );
  }

  if (CHECK_ONLY) {
    let total = 0;
    for (const file of jsonFiles) {
      const spec = JSON.parse(fs.readFileSync(path.join(ENH_DIR, file), 'utf-8'));
      total += verifyPaper(spec, file.replace(/\.json$/, ''));
    }
    console.log(`Checked ${jsonFiles.length} enhancement file(s), ${total} enhanced question(s): all OK.`);
    return;
  }

  const katex = loadKatex();
  let totalQuestions = 0;

  for (const file of jsonFiles) {
    const expectedPaper = file.replace(/\.json$/, '');
    const spec = JSON.parse(fs.readFileSync(path.join(ENH_DIR, file), 'utf-8'));
    validateSpec(spec, expectedPaper);
    const htmlPath = path.join(PAPERS_DIR, `${spec.paper}.html`);
    if (!fs.existsSync(htmlPath)) {
      throw new Error(`Paper HTML not found: ${htmlPath}`);
    }
    let html = fs.readFileSync(htmlPath, 'utf-8');
    const qIds = Object.keys(spec.questions || {});
    for (const qId of qIds) {
      const qData = spec.questions[qId];
      const rendered = renderEnhancementHtml(qId, qData, katex);
      const [start, end] = findArticleRange(html, qId);
      const updatedArticle = replaceSolutionReading(html.slice(start, end), qId, rendered);
      html = html.slice(0, start) + updatedArticle + html.slice(end);
      totalQuestions += 1;
    }
    fs.writeFileSync(htmlPath, html, 'utf-8');
    verifyPaper(spec, expectedPaper);
    console.log(`Enhanced ${spec.paper}.html (${qIds.length} questions: ${qIds.join(', ')})`);
  }

  console.log(`Done. Enhanced ${totalQuestions} question(s) across ${jsonFiles.length} paper(s).`);
}

main();
