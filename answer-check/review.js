/* 交互式一模答题自查与本地错题复盘（仅存本机 localStorage，零上传） */
(() => {
  const STORAGE_KEY = 'shmath_answer_check_v1';
  const NEXT = { '': 'ok', ok: 'wrong', wrong: '' };
  const MARK = { '': '', ok: '√', wrong: '×' };

  function loadState() {
    try {
      const data = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
      return data && typeof data === 'object' ? data : {};
    } catch { return {}; }
  }
  function saveState(state) {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch {}
  }

  function examLink(year, district, q) {
    const qq = String(q).padStart(2, '0');
    if (year === '2026') {
      return `../${encodeURIComponent('2026一模-原卷网页制作')}/web/${encodeURIComponent(district)}.html#${encodeURIComponent(`2026一模-${district}-${qq}`)}`;
    }
    return `../${encodeURIComponent('多年度分类汇编扩展')}/${encodeURIComponent('2025一模')}/${encodeURIComponent('原卷阅读')}/${encodeURIComponent(`${district}卷`)}/${encodeURIComponent('教师版.html')}`;
  }

  const state = loadState();
  const cells = [];

  for (const year of ['2025', '2026']) {
    const sec = document.getElementById(`y${year}`);
    if (!sec) continue;
    sec.querySelectorAll('tbody tr').forEach(tr => {
      const district = (tr.querySelector('th')?.textContent || '').trim();
      if (!district) return;
      tr.querySelectorAll('td').forEach((td, i) => {
        const q = i + 1;
        const key = `${year}-${district}-${q}`;
        td.dataset.key = key;
        td.dataset.state = state[key] || '';
        td.textContent = MARK[td.dataset.state] || '';
        td.tabIndex = 0;
        td.setAttribute('role', 'button');
        td.setAttribute('aria-label', `${year}届${district}第${q}题`);
        const toggle = () => {
          const next = NEXT[td.dataset.state || ''] || '';
          td.dataset.state = next;
          td.textContent = MARK[next];
          if (next) state[key] = next;
          else delete state[key];
          saveState(state);
          renderPanel();
        };
        td.addEventListener('click', toggle);
        td.addEventListener('keydown', e => {
          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); }
        });
        cells.push({ year, district, q, key, td });
      });
    });
  }

  const panel = document.createElement('section');
  panel.className = 'review-panel';
  panel.setAttribute('aria-label', '个人错题复盘面板');
  document.querySelector('main')?.append(panel);

  function renderPanel() {
    let ok = 0;
    const wrongs = [];
    const slotCounts = new Map();

    for (const c of cells) {
      const v = state[c.key] || '';
      if (v === 'ok') ok += 1;
      else if (v === 'wrong') {
        wrongs.push(c);
        slotCounts.set(c.q, (slotCounts.get(c.q) || 0) + 1);
      }
    }
    const done = ok + wrongs.length;
    const rate = done ? Math.round((ok / done) * 100) : 0;
    const topSlots = [...slotCounts.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 6);

    panel.innerHTML = `
      <div class="review-head">
        <div>
          <h2>个人错题复盘单（仅存本机浏览器）</h2>
          <p class="review-note">直接点击上方表格任意单元格切换：空白 → <b>√</b>（做对）→ <b>×</b>（做错 / 解答有失分）。</p>
        </div>
        <div class="review-actions">
          <button type="button" id="btn-print-wrong" ${wrongs.length ? '' : 'disabled'}>打印错题复盘单</button>
          <button type="button" id="btn-reset-check" ${done ? '' : 'disabled'}>清空本机记录</button>
        </div>
      </div>
      <div class="review-stats">
        <div><span>已标记题数</span><strong>${done}</strong></div>
        <div><span>做对（√）</span><strong class="ok">${ok}</strong></div>
        <div><span>待复盘错题（×）</span><strong class="wrong">${wrongs.length}</strong></div>
        <div><span>当前正确率</span><strong>${done ? rate + '%' : '—'}</strong></div>
      </div>
      ${topSlots.length ? `
        <div class="review-hot">
          <strong>高频失分题位：</strong>
          ${topSlots.map(([q, n]) => `<a href="../collections/gaokao-papers/2026-spring.html#q${q}" target="_blank" rel="noopener">第 ${q} 题（错 ${n} 次 · 看 26 春考同题位 ↗）</a>`).join('')}
        </div>` : ''}
      ${wrongs.length ? `
        <div class="review-list">
          ${wrongs.map(w => `<a class="wrong-chip" href="${examLink(w.year, w.district, w.q)}" target="_blank" rel="noopener"><span>${w.year} 届 ${w.district} · 第 ${w.q} 题</span><b>回原卷 ↗</b></a>`).join('')}
        </div>` : '<p class="review-empty">目前还没有标记错题（×）。点一下上面表格里的任意格子试试，错题会自动汇总到这里并生成原卷直达入口。</p>'}
    `;

    panel.querySelector('#btn-print-wrong')?.addEventListener('click', () => {
      document.body.classList.add('print-review-only');
      window.print();
      setTimeout(() => document.body.classList.remove('print-review-only'), 300);
    });
    panel.querySelector('#btn-reset-check')?.addEventListener('click', () => {
      if (!confirm('确定清空本机保存的全部自查标记吗？')) return;
      for (const k of Object.keys(state)) delete state[k];
      saveState(state);
      cells.forEach(c => { c.td.dataset.state = ''; c.td.textContent = ''; });
      renderPanel();
    });
  }

  renderPanel();
})();
