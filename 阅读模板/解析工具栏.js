(() => {
  const script = document.currentScript;
  if (!script) return;
  const panels = [...document.querySelectorAll(script.dataset.answerPanels || '')];
  if (!panels.length) return;

  const STORAGE_KEY = 'shmath_paper_basket_v1';
  const rootUrl = new URL('../', script.src);
  const builderUrl = new URL('paper-builder/index.html', rootUrl).href;
  const isDisclosure = panel => panel.localName === 'details';

  /* ---------- Basket storage (local-only, zero backend) ---------- */
  function readBasket() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const data = raw ? JSON.parse(raw) : [];
      return Array.isArray(data) ? data : [];
    } catch { return []; }
  }
  function writeBasket(items) {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(items)); } catch {}
    syncBasketBadges(items);
  }
  function hasInBasket(id) { return readBasket().some(x => x.id === id); }

  /* ---------- Universal question & answer extraction across 235 pages ---------- */
  function absolutizeAssetUrls(html, toAbsoluteUrl = false) {
    const tpl = document.createElement('template');
    tpl.innerHTML = html || '';
    tpl.content.querySelectorAll('img[src]').forEach(img => {
      const raw = img.getAttribute('src');
      if (!raw || raw.startsWith('data:') || /^https?:/i.test(raw)) return;
      try {
        const abs = new URL(raw, location.href);
        if (toAbsoluteUrl) {
          img.setAttribute('src', abs.href);
        } else if (abs.href.startsWith(rootUrl.href)) {
          img.setAttribute('src', abs.href.slice(rootUrl.href.length));
        } else {
          img.setAttribute('src', abs.href);
        }
      } catch {}
    });
    return tpl.innerHTML.trim();
  }

  function extractAnswerHtml(panel, toAbsoluteUrl = false) {
    const noscript = panel.querySelector(':scope > noscript[data-lazy-answer], :scope > noscript[data-lazy-topic-answer]');
    const body = panel.querySelector(':scope > .answer-body');
    let raw = '';
    if (body) {
      raw = body.innerHTML;
    } else if (noscript) {
      raw = noscript.textContent || '';
    } else {
      const tpl = document.createElement('template');
      tpl.innerHTML = panel.innerHTML;
      tpl.content.querySelectorAll(':scope > summary, :scope > noscript').forEach(n => n.remove());
      raw = tpl.innerHTML;
    }
    return absolutizeAssetUrls(raw, toAbsoluteUrl);
  }

  function detectQuestionNumber(anchorId, labelText) {
    const src = `${anchorId || ''} ${labelText || ''}`;
    let m = src.match(/\bq(\d{1,2})\b/i)
      || src.match(/第\s*(\d{1,2})\s*题/)
      || src.match(/-(\d{1,2})\b/)
      || (labelText || '').trim().match(/^(\d{1,2})\s*[.、．\s]/);
    if (!m) return null;
    const n = Number(m[1]);
    return n >= 1 && n <= 21 ? n : null;
  }

  /* A single question can expose several answer panels (答案 + 解析); merge them so each
     question gets exactly one tool strip and the board pane keeps the whole solution. */
  function groupPanels(panels) {
    const groups = [];
    panels.forEach(panel => {
      const container = panel.closest('article.question, article.card, article[id], section[id]');
      const flat = !container || (container.matches('article.read')
        && container.querySelectorAll(script.dataset.answerPanels).length > 1);
      if (flat) {
        groups.push({ container, panels: [panel] });
        return;
      }
      const existing = groups.find(group => group.container === container);
      if (existing) existing.panels.push(panel);
      else groups.push({ container, panels: [panel] });
    });
    return groups;
  }

  function resolveQuestion(group, idx) {
    const panel = group.panels[0];
    const container = group.container;
    const isFlatRead = !container || (container.matches('article.read') && container.querySelectorAll(script.dataset.answerPanels).length > 1);
    let headingEl = null;
    let anchorId = '';
    const flatNodes = [];

    if (!isFlatRead && container) {
      anchorId = container.id || '';
      headingEl = container.querySelector('h2, h3, h4, .question-head, .q-head, .q-title, header');
    } else {
      let cur = panel.previousElementSibling;
      while (cur) {
        if (cur.matches('details, hr')) break;
        if (!cur.classList.contains('sh-q-tools')) flatNodes.unshift(cur);
        if (cur.matches('h2, h3, h4')) {
          headingEl = cur;
          anchorId = cur.id || '';
          break;
        }
        cur = cur.previousElementSibling;
      }
    }

    function getStemHtml(toAbsoluteUrl = false) {
      const tpl = document.createElement('template');
      if (!isFlatRead && container) {
        tpl.innerHTML = container.innerHTML;
        tpl.content.querySelectorAll('details, .answer, .answer-disclosure, .source-answer, .answer-solution, .solution, .answers, .sh-q-tools, .q-actions').forEach(n => n.remove());
      } else {
        tpl.innerHTML = flatNodes.map(n => n.outerHTML).join('');
      }
      return absolutizeAssetUrls(tpl.innerHTML, toAbsoluteUrl);
    }

    const titleText = (headingEl?.textContent || '').replace(/\s+/g, ' ').trim() || `第 ${idx + 1} 题`;
    const pageTitle = (document.title || '上海数学试卷').replace(/\s+/g, ' ').trim();
    const relPage = location.href.startsWith(rootUrl.href)
      ? location.href.slice(rootUrl.href.length).split('#')[0].split('?')[0]
      : location.pathname;
    const uid = `${relPage}#${anchorId || ('item-' + (idx + 1))}`;
    const qNum = detectQuestionNumber(anchorId, titleText);

    return {
      idx,
      id: uid,
      anchorId,
      qNum,
      label: titleText.slice(0, 48),
      source: pageTitle,
      pageHref: relPage + (anchorId ? '#' + anchorId : ''),
      panel,
      mountTarget: headingEl || panel,
      getStemHtml,
      getAnswerHtml: (toAbsoluteUrl = false) => group.panels.map(p => extractAnswerHtml(p, toAbsoluteUrl)).join('\n'),
    };
  }

  const questions = groupPanels(panels).map((group, idx) => resolveQuestion(group, idx));

  /* ---------- Peer-slot popover (同题位历年真题穿透) ---------- */
  const peerPop = document.createElement('aside');
  peerPop.className = 'sh-peer-pop';
  peerPop.setAttribute('aria-label', '同题位上海高考真题');
  document.body.append(peerPop);

  function closePeerPop() { peerPop.dataset.open = 'false'; }
  document.addEventListener('click', e => {
    if (peerPop.dataset.open === 'true' && !peerPop.contains(e.target) && !e.target.closest?.('[data-peer-trigger]')) {
      closePeerPop();
    }
  });

  function openPeerPop(qNum, triggerEl) {
    const years = [2026, 2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017];
    const links = years.flatMap(y => [
      { label: `${y} 秋考 · 第${qNum}题`, href: new URL(`collections/gaokao-papers/${y}-autumn.html#q${qNum}`, rootUrl).href },
      { label: `${y} 春考 · 第${qNum}题`, href: new URL(`collections/gaokao-papers/${y}-spring.html#q${qNum}`, rootUrl).href },
    ]);
    const extras = [];
    if (qNum === 12 || qNum === 16 || qNum === 21) {
      extras.push({ label: '压轴十年专题（12/16/21 题）↗', href: new URL('collections/finale/index.html', rootUrl).href });
    }
    if (qNum === 21) {
      extras.push({ label: '区模第 21 题专题汇编 ↗', href: new URL('collections/district-q21/index.html', rootUrl).href });
    }
    peerPop.innerHTML = `
      <div class="sh-peer-head">
        <strong>上海高考同题位穿透 · 第 ${qNum} 题</strong>
        <button type="button" class="sh-peer-close" aria-label="关闭">×</button>
      </div>
      <div style="font-size:.8rem;color:#526a60">点击直达近十年上海春/秋考第 ${qNum} 题横向对标：</div>
      <div class="sh-peer-grid">${links.map(l => `<a href="${l.href}" target="_blank" rel="noopener">${l.label}<span>↗</span></a>`).join('')}</div>
      ${extras.length ? `<div class="sh-peer-extra">${extras.map(x => `<a href="${x.href}" target="_blank" rel="noopener">${x.label}</a>`).join('')}</div>` : ''}
    `;
    peerPop.querySelector('.sh-peer-close').addEventListener('click', closePeerPop);
    const rect = triggerEl.getBoundingClientRect();
    const left = Math.min(Math.max(12, rect.left), window.innerWidth - 372);
    const top = rect.bottom + 8 + 320 < window.innerHeight ? rect.bottom + 8 : Math.max(12, rect.top - 320);
    peerPop.style.left = `${left}px`;
    peerPop.style.top = `${top}px`;
    peerPop.dataset.open = 'true';
  }

  /* ---------- Per-question inline tools (+ 组卷 / 投屏 / 同题位) ---------- */
  const pickButtons = new Map();

  function togglePick(q) {
    const items = readBasket();
    const exists = items.findIndex(x => x.id === q.id);
    if (exists >= 0) {
      items.splice(exists, 1);
      writeBasket(items);
      status.textContent = `已从挑题篮移除：${q.label}`;
    } else {
      items.push({
        id: q.id,
        label: q.label,
        source: q.source,
        pageHref: q.pageHref,
        qNum: q.qNum,
        stemHtml: q.getStemHtml(),
        answerHtml: q.getAnswerHtml(),
      });
      writeBasket(items);
      status.textContent = `已加入挑题篮（共 ${items.length} 题）：${q.label}`;
    }
  }

  questions.forEach(q => {
    const strip = document.createElement('div');
    strip.className = 'sh-q-tools';

    const pickBtn = document.createElement('button');
    pickBtn.type = 'button';
    pickBtn.className = 'sh-q-btn';
    pickBtn.addEventListener('click', () => togglePick(q));
    pickButtons.set(q.id, pickBtn);

    const boardBtn = document.createElement('button');
    boardBtn.type = 'button';
    boardBtn.className = 'sh-q-btn';
    boardBtn.textContent = '投屏讲这题';
    boardBtn.addEventListener('click', () => openBoard(q.idx));

    strip.append(pickBtn, boardBtn);

    if (q.qNum) {
      const peerBtn = document.createElement('button');
      peerBtn.type = 'button';
      peerBtn.className = 'sh-q-btn';
      peerBtn.dataset.peerTrigger = '1';
      peerBtn.textContent = `同题位真题 (${q.qNum})`;
      peerBtn.addEventListener('click', e => { e.stopPropagation(); openPeerPop(q.qNum, peerBtn); });
      strip.append(peerBtn);
    }

    if (q.mountTarget === q.panel) {
      q.panel.before(strip);
    } else {
      q.mountTarget.after(strip);
    }
  });

  /* ---------- Classroom 2-column Board Mode (双栏讲评模式 + 画笔) ---------- */
  const board = document.createElement('section');
  board.className = 'sh-board';
  board.setAttribute('aria-label', '课堂双栏讲评模式');
  board.innerHTML = `
    <div class="sh-board-top">
      <div class="sh-board-group">
        <span class="sh-board-title">课堂双栏讲评</span>
        <button type="button" data-act="prev" title="上一题 (←)">← 上一题</button>
        <select data-act="jump" aria-label="切换题目"></select>
        <button type="button" data-act="next" title="下一题 (→)">下一题 →</button>
      </div>
      <div class="sh-board-group">
        <button type="button" data-act="step" title="空格 / ↓ 逐步揭示下一段">逐步揭示 (Space)</button>
        <button type="button" data-act="reveal-all">展开本题解析</button>
        <button type="button" data-act="peer" data-peer-trigger="1">同题位真题</button>
        <button type="button" data-act="pick">+ 加入挑题篮</button>
        <button type="button" data-act="ink" aria-pressed="false" title="开启手写批注">画笔</button>
        <button type="button" data-act="clear-ink" title="清空批注 (C)">清屏</button>
        <button type="button" data-act="theme" aria-pressed="false">深色护眼</button>
        <button type="button" data-act="close" title="退出 (Esc)">退出</button>
      </div>
    </div>
    <div class="sh-board-body">
      <div class="sh-board-pane">
        <div class="sh-pane-head"><span data-role="stem-meta">题干与配图（锁定常驻）</span><span data-role="page-meta"></span></div>
        <div class="sh-pane-scroll" data-role="stem"></div>
      </div>
      <div class="sh-board-pane">
        <div class="sh-pane-head"><span data-role="ans-meta">答案与解析</span><span data-role="step-progress"></span></div>
        <div class="sh-pane-scroll" data-role="answer"></div>
      </div>
      <canvas class="sh-ink-canvas"></canvas>
    </div>
  `;
  document.body.append(board);

  const jumpSel = board.querySelector('[data-act="jump"]');
  const stemBox = board.querySelector('[data-role="stem"]');
  const ansBox = board.querySelector('[data-role="answer"]');
  const stemMeta = board.querySelector('[data-role="stem-meta"]');
  const pageMeta = board.querySelector('[data-role="page-meta"]');
  const stepProgress = board.querySelector('[data-role="step-progress"]');
  const boardPickBtn = board.querySelector('[data-act="pick"]');
  const boardPeerBtn = board.querySelector('[data-act="peer"]');
  const inkBtn = board.querySelector('[data-act="ink"]');
  const themeBtn = board.querySelector('[data-act="theme"]');
  const canvas = board.querySelector('.sh-ink-canvas');
  const ctx = canvas.getContext('2d');

  questions.forEach((q, i) => {
    const opt = document.createElement('option');
    opt.value = String(i);
    opt.textContent = `${i + 1}/${questions.length} · ${q.label}`;
    jumpSel.append(opt);
  });

  let currentIdx = 0;
  let answerBlocks = [];
  let revealedCount = 0;
  let drawing = false;
  let inkOn = false;

  function resizeCanvas() {
    const body = board.querySelector('.sh-board-body');
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.floor(body.clientWidth * dpr);
    canvas.height = Math.floor(body.clientHeight * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function clearInk() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }

  function updateRevealView() {
    answerBlocks.forEach((el, i) => {
      el.classList.toggle('sh-step-hidden', i >= revealedCount);
      el.classList.toggle('sh-step-current', i === revealedCount - 1 && revealedCount < answerBlocks.length);
    });
    const hint = ansBox.querySelector('.sh-step-hint');
    if (hint) hint.style.display = revealedCount < answerBlocks.length ? '' : 'none';
    stepProgress.textContent = answerBlocks.length ? `已揭示 ${revealedCount}/${answerBlocks.length} 段` : '';
  }

  function renderBoard(idx) {
    currentIdx = Math.max(0, Math.min(questions.length - 1, idx));
    const q = questions[currentIdx];
    jumpSel.value = String(currentIdx);
    stemMeta.textContent = `${q.label}（题干常驻）`;
    pageMeta.textContent = q.source;

    stemBox.innerHTML = q.getStemHtml(true);
    ansBox.innerHTML = q.getAnswerHtml(true) || '<p>本题暂无解析内容。</p>';
    stemBox.scrollTop = 0;
    ansBox.scrollTop = 0;

    // Collect revealable blocks (paragraphs, list items, blockquotes, tables, divs)
    answerBlocks = [...ansBox.querySelectorAll(':scope > p, :scope > ul > li, :scope > ol > li, :scope > div, :scope > blockquote, :scope > table, :scope > h3, :scope > h4')];
    if (!answerBlocks.length) answerBlocks = [...ansBox.children];
    revealedCount = answerBlocks.length > 1 ? 1 : answerBlocks.length;
    if (answerBlocks.length > 1) {
      const hint = document.createElement('div');
      hint.className = 'sh-step-hint';
      hint.textContent = '按 空格键 / ↓ 或点击顶部「逐步揭示」显示下一步，也可点「展开本题解析」一次看全';
      ansBox.append(hint);
    }
    updateRevealView();

    boardPeerBtn.style.display = q.qNum ? '' : 'none';
    boardPeerBtn.textContent = q.qNum ? `同题位真题 (${q.qNum})` : '同题位真题';
    const picked = hasInBasket(q.id);
    boardPickBtn.textContent = picked ? '✓ 已在挑题篮' : '+ 加入挑题篮';
    boardPickBtn.setAttribute('aria-pressed', String(picked));
    clearInk();
  }

  function openBoard(idx = 0) {
    board.dataset.open = 'true';
    document.body.style.overflow = 'hidden';
    resizeCanvas();
    renderBoard(idx);
  }
  function closeBoard() {
    board.dataset.open = 'false';
    document.body.style.overflow = '';
    inkOn = false;
    canvas.dataset.active = 'false';
    inkBtn.setAttribute('aria-pressed', 'false');
    closePeerPop();
  }

  board.querySelector('[data-act="prev"]').addEventListener('click', () => renderBoard(currentIdx - 1));
  board.querySelector('[data-act="next"]').addEventListener('click', () => renderBoard(currentIdx + 1));
  jumpSel.addEventListener('change', () => renderBoard(Number(jumpSel.value)));
  board.querySelector('[data-act="step"]').addEventListener('click', () => {
    if (revealedCount < answerBlocks.length) {
      revealedCount += 1;
      updateRevealView();
      answerBlocks[revealedCount - 1]?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  });
  board.querySelector('[data-act="reveal-all"]').addEventListener('click', () => {
    revealedCount = answerBlocks.length;
    updateRevealView();
  });
  boardPickBtn.addEventListener('click', () => {
    const q = questions[currentIdx];
    togglePick(q);
    const picked = hasInBasket(q.id);
    boardPickBtn.textContent = picked ? '✓ 已在挑题篮' : '+ 加入挑题篮';
    boardPickBtn.setAttribute('aria-pressed', String(picked));
  });
  boardPeerBtn.addEventListener('click', e => {
    e.stopPropagation();
    const q = questions[currentIdx];
    if (q.qNum) openPeerPop(q.qNum, boardPeerBtn);
  });
  inkBtn.addEventListener('click', () => {
    inkOn = !inkOn;
    canvas.dataset.active = String(inkOn);
    inkBtn.setAttribute('aria-pressed', String(inkOn));
  });
  board.querySelector('[data-act="clear-ink"]').addEventListener('click', clearInk);
  themeBtn.addEventListener('click', () => {
    const dark = board.dataset.theme !== 'dark';
    board.dataset.theme = dark ? 'dark' : 'light';
    themeBtn.setAttribute('aria-pressed', String(dark));
    themeBtn.textContent = dark ? '宣纸日间' : '深色护眼';
  });
  board.querySelector('[data-act="close"]').addEventListener('click', closeBoard);

  canvas.addEventListener('pointerdown', e => {
    if (!inkOn) return;
    drawing = true;
    const r = canvas.getBoundingClientRect();
    ctx.beginPath();
    ctx.moveTo(e.clientX - r.left, e.clientY - r.top);
    ctx.lineWidth = 2.6;
    ctx.lineCap = 'round';
    ctx.strokeStyle = board.dataset.theme === 'dark' ? '#ff7b5c' : '#c83e2b';
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', e => {
    if (!drawing) return;
    const r = canvas.getBoundingClientRect();
    ctx.lineTo(e.clientX - r.left, e.clientY - r.top);
    ctx.stroke();
  });
  canvas.addEventListener('pointerup', () => { drawing = false; });
  window.addEventListener('resize', () => { if (board.dataset.open === 'true') resizeCanvas(); });

  document.addEventListener('keydown', e => {
    if (board.dataset.open !== 'true') return;
    if (e.key === 'Escape') closeBoard();
    else if (e.key === 'ArrowLeft') renderBoard(currentIdx - 1);
    else if (e.key === 'ArrowRight') renderBoard(currentIdx + 1);
    else if (e.key === ' ' || e.key === 'ArrowDown') {
      e.preventDefault();
      if (revealedCount < answerBlocks.length) {
        revealedCount += 1;
        updateRevealView();
        answerBlocks[revealedCount - 1]?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    } else if (e.key.toLowerCase() === 'c') {
      clearInk();
    }
  });

  /* ---------- Existing bottom-right floating toolbar (preserved + upgraded) ---------- */
  const bar = document.createElement('div');
  bar.className = 'site-answer-bar';
  const home = document.createElement('a');
  home.href = new URL('index.html#papers', rootUrl).href;
  home.textContent = '总目录';
  const actions = document.createElement('div');
  actions.setAttribute('role', 'group');
  actions.setAttribute('aria-label', '本页答案与解析');
  const status = document.createElement('span');
  status.className = 'site-answer-status';
  status.setAttribute('role', 'status');

  const legacySelectors = [
    ['[data-answer-action="expand"]', '[data-answer-action="collapse"]'],
    ['[data-answers="open"]', '[data-answers="close"]'],
    ['#open-all', '#close-all'],
    ['#open', '#close'],
  ];
  const legacy = legacySelectors.map(pair => pair.map(selector => document.querySelector(selector)))
    .find(pair => pair.every(node => node?.localName === 'button'));

  for (const open of [true, false]) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = open ? '展开全部解析' : '收起全部解析';
    button.addEventListener('click', () => {
      legacy?.[open ? 0 : 1].click();
      const mode = [...document.querySelectorAll('#paper-controls button[role="radio"]')]
        .find(node => node.textContent.trim() === (open ? '讲评' : '做题'));
      if (mode?.getAttribute('aria-checked') === 'false') mode.click();
      for (const panel of panels) {
        if (isDisclosure(panel)) panel.open = open;
        else panel.toggleAttribute('data-answer-screen-hidden', !open);
      }
      status.textContent = open ? '已展开本页全部解析' : '已收起本页全部解析';
    });
    actions.append(button);
  }

  const boardTrigger = document.createElement('button');
  boardTrigger.type = 'button';
  boardTrigger.className = 'sh-board-trigger';
  boardTrigger.textContent = '讲评投屏';
  boardTrigger.addEventListener('click', () => openBoard(0));

  const basketLink = document.createElement('a');
  basketLink.className = 'sh-basket-link';
  basketLink.href = builderUrl;
  basketLink.innerHTML = '挑题篮 <span class="sh-badge" data-empty="true">0</span>';
  const badgeEl = basketLink.querySelector('.sh-badge');

  actions.append(boardTrigger, basketLink);
  bar.append(home, actions, status);
  document.body.append(bar);
  legacy?.forEach(node => node.setAttribute('data-answer-legacy-control', ''));

  function syncBasketBadges(items = readBasket()) {
    const pickedIds = new Set(items.map(x => x.id));
    badgeEl.textContent = String(items.length);
    badgeEl.dataset.empty = String(items.length === 0);
    pickButtons.forEach((btn, id) => {
      const picked = pickedIds.has(id);
      btn.dataset.picked = String(picked);
      btn.textContent = picked ? '✓ 已选组卷' : '+ 组卷';
    });
  }

  syncBasketBadges();
  window.addEventListener('storage', e => {
    if (e.key === STORAGE_KEY) syncBasketBadges();
  });
})();
