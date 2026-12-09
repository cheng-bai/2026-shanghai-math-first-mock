/* perfect-freehand 1.2.3 MIT https://github.com/steveruizok/perfect-freehand */
const{PI:e}=Math,t=e+1e-4,n=.5,r=[1,1];function i(e,t,n,r=e=>e){return e*r(.5-t*(.5-n))}const{min:a}=Math;function o(e,t,n){let r=a(1,t/n);return a(1,e+(a(1,1-r)-e)*(r*.275))}function s(e){return[-e[0],-e[1]]}function c(e,t){return[e[0]+t[0],e[1]+t[1]]}function l(e,t,n){return e[0]=t[0]+n[0],e[1]=t[1]+n[1],e}function u(e,t){return[e[0]-t[0],e[1]-t[1]]}function d(e,t,n){return e[0]=t[0]-n[0],e[1]=t[1]-n[1],e}function f(e,t){return[e[0]*t,e[1]*t]}function p(e,t,n){return e[0]=t[0]*n,e[1]=t[1]*n,e}function m(e,t){return[e[0]/t,e[1]/t]}function h(e){return[e[1],-e[0]]}function g(e,t){let n=t[0];return e[0]=t[1],e[1]=-n,e}function ee(e,t){return e[0]*t[0]+e[1]*t[1]}function _(e,t){return e[0]===t[0]&&e[1]===t[1]}function v(e){return Math.hypot(e[0],e[1])}function y(e,t){let n=e[0]-t[0],r=e[1]-t[1];return n*n+r*r}function b(e){return m(e,v(e))}function x(e,t){return Math.hypot(e[1]-t[1],e[0]-t[0])}function S(e,t,n){let r=Math.sin(n),i=Math.cos(n),a=e[0]-t[0],o=e[1]-t[1],s=a*i-o*r,c=a*r+o*i;return[s+t[0],c+t[1]]}function C(e,t,n,r){let i=Math.sin(r),a=Math.cos(r),o=t[0]-n[0],s=t[1]-n[1],c=o*a-s*i,l=o*i+s*a;return e[0]=c+n[0],e[1]=l+n[1],e}function w(e,t,n){return c(e,f(u(t,e),n))}function te(e,t,n,r){let i=n[0]-t[0],a=n[1]-t[1];return e[0]=t[0]+i*r,e[1]=t[1]+a*r,e}function T(e,t,n){return c(e,f(t,n))}const E=[0,0],D=[0,0],O=[0,0];function k(e,n){let r=T(e,b(h(u(e,c(e,[1,1])))),-n),i=[],a=1/13;for(let n=a;n<=1;n+=a)i.push(S(r,e,t*2*n));return i}function A(e,n,r){let i=[],a=1/r;for(let r=a;r<=1;r+=a)i.push(S(n,e,t*r));return i}function j(e,t,n){let r=u(t,n),i=f(r,.5),a=f(r,.51);return[u(e,i),u(e,a),c(e,a),c(e,i)]}function M(e,n,r,i){let a=[],o=T(e,n,r),s=1/i;for(let n=s;n<1;n+=s)a.push(S(o,e,t*3*n));return a}function ne(e,t,n){return[c(e,f(t,n)),c(e,f(t,n*.99)),u(e,f(t,n*.99)),u(e,f(t,n))]}function N(e,t,n){return e===!1||e===void 0?0:e===!0?Math.max(t,n):e}function re(e,t,n){return e.slice(0,10).reduce((e,r)=>{let i=r.pressure;return t&&(i=o(e,r.distance,n)),(e+i)/2},e[0].pressure)}function P(e,n={}){let{size:r=16,smoothing:a=.5,thinning:f=.5,simulatePressure:m=!0,easing:_=e=>e,start:v={},end:b={},last:x=!1}=n,{cap:S=!0,easing:w=e=>e*(2-e)}=v,{cap:T=!0,easing:P=e=>--e*e*e+1}=b;if(e.length===0||r<=0)return[];let F=e[e.length-1].runningLength,I=N(v.taper,r,F),L=N(b.taper,r,F),R=(r*a)**2,z=[],B=[],V=re(e,m,r),H=i(r,f,e[e.length-1].pressure,_),U,W=e[0].vector,G=e[0].point,K=G,q=G,J=K,Y=!1;for(let n=0;n<e.length;n++){let{pressure:a}=e[n],{point:s,vector:h,distance:v,runningLength:b}=e[n],x=n===e.length-1;if(!x&&F-b<3)continue;f?(m&&(a=o(V,v,r)),H=i(r,f,a,_)):H=r/2,U===void 0&&(U=H);let S=b<I?w(b/I):1,T=F-b<L?P((F-b)/L):1;H=Math.max(.01,H*Math.min(S,T));let k=(x?e[n]:e[n+1]).vector,A=x?1:ee(h,k),j=ee(h,W)<0&&!Y,M=A!==null&&A<0;if(j||M){g(E,W),p(E,E,H);for(let e=0;e<=1;e+=.07692307692307693)d(D,s,E),C(D,D,s,t*e),q=[D[0],D[1]],z.push(q),l(O,s,E),C(O,O,s,t*-e),J=[O[0],O[1]],B.push(J);G=q,K=J,M&&(Y=!0);continue}if(Y=!1,x){g(E,h),p(E,E,H),z.push(u(s,E)),B.push(c(s,E));continue}te(E,k,h,A),g(E,E),p(E,E,H),d(D,s,E),q=[D[0],D[1]],(n<=1||y(G,q)>R)&&(z.push(q),G=q),l(O,s,E),J=[O[0],O[1]],(n<=1||y(K,J)>R)&&(B.push(J),K=J),V=a,W=h}let X=[e[0].point[0],e[0].point[1]],Z=e.length>1?[e[e.length-1].point[0],e[e.length-1].point[1]]:c(e[0].point,[1,1]),Q=[],$=[];if(e.length===1){if(!(I||L)||x)return k(X,U||H)}else{I||L&&e.length===1||(S?Q.push(...A(X,B[0],13)):Q.push(...j(X,z[0],B[0])));let t=h(s(e[e.length-1].vector));L||I&&e.length===1?$.push(Z):T?$.push(...M(Z,t,H,29)):$.push(...ne(Z,t,H))}return z.concat($,B.reverse(),Q)}const F=[0,0];function I(e){return e!=null&&e>=0}function L(e,t={}){let{streamline:i=.5,size:a=16,last:o=!1}=t;if(e.length===0)return[];let s=.15+(1-i)*.85,l=Array.isArray(e[0])?e:e.map(({x:e,y:t,pressure:r=n})=>[e,t,r]);if(l.length===2){let e=l[1];l=l.slice(0,-1);for(let t=1;t<5;t++)l.push(w(l[0],e,t/4))}l.length===1&&(l=[...l,[...c(l[0],r),...l[0].slice(2)]]);let u=[{point:[l[0][0],l[0][1]],pressure:I(l[0][2])?l[0][2]:.25,vector:[...r],distance:0,runningLength:0}],f=!1,p=0,m=u[0],h=l.length-1;for(let e=1;e<l.length;e++){let t=o&&e===h?[l[e][0],l[e][1]]:w(m.point,l[e],s);if(_(m.point,t))continue;let r=x(t,m.point);if(p+=r,e<h&&!f){if(p<a)continue;f=!0}d(F,m.point,t),m={point:t,pressure:I(l[e][2])?l[e][2]:n,vector:b(F),distance:r,runningLength:p},u.push(m)}return u[0].vector=u[1]?.vector||[0,0],u}function R(e,t={}){return P(L(e,t),t)}var z=R;globalThis.PerfectFreehand={getStroke:R,getStrokeOutlinePoints:P,getStrokePoints:L};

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

  /* ---------- Per-question inline tools (+ 组卷 / 投屏) ---------- */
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
      <canvas class="sh-ink-canvas" data-layer="dry"></canvas>
      <canvas class="sh-ink-canvas sh-ink-wet" data-layer="wet" aria-hidden="true"></canvas>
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
  const inkBtn = board.querySelector('[data-act="ink"]');
  const themeBtn = board.querySelector('[data-act="theme"]');
  const canvas = board.querySelector('.sh-ink-canvas[data-layer="dry"]');
  const wetCanvas = board.querySelector('.sh-ink-canvas[data-layer="wet"]');
  const ctx = canvas.getContext('2d', { desynchronized: true }) || canvas.getContext('2d');
  const wetCtx = wetCanvas.getContext('2d', { desynchronized: true }) || wetCanvas.getContext('2d');
  const boardBody = board.querySelector('.sh-board-body');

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
  const strokes = [];
  let currentStroke = null;
  let canvasRect = null;
  let wetFrame = 0;

  function syncCanvasRect() {
    canvasRect = canvas.getBoundingClientRect();
  }

  function clearLayer(context, layer) {
    context.save();
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.clearRect(0, 0, layer.width, layer.height);
    context.restore();
  }

  function inkColor() {
    return board.dataset.theme === 'dark' ? '#ff7b5c' : '#c83e2b';
  }

  function pointFromEvent(e) {
    if (!canvasRect) syncCanvasRect();
    const pressure = typeof e.pressure === 'number' ? e.pressure : 0.5;
    return [e.clientX - canvasRect.left, e.clientY - canvasRect.top, pressure];
  }

  function appendSamples(target, e) {
    let events = null;
    if (typeof e.getCoalescedEvents === 'function') events = e.getCoalescedEvents();
    if (!events || !events.length) events = [e];
    for (const ev of events) target.push(pointFromEvent(ev));
  }

  function predictedPoints(e) {
    if (typeof e.getPredictedEvents !== 'function') return [];
    const predicted = e.getPredictedEvents();
    if (!predicted || !predicted.length) return [];
    return predicted.map(pointFromEvent);
  }

  function pressureVaries(points) {
    let min = Infinity;
    let max = -Infinity;
    for (const point of points) {
      const pressure = point[2];
      if (typeof pressure !== 'number') continue;
      if (pressure < min) min = pressure;
      if (pressure > max) max = pressure;
    }
    return max - min > 0.04;
  }

  function strokeOutline(points, last) {
    const getStroke = globalThis.PerfectFreehand && globalThis.PerfectFreehand.getStroke;
    if (!getStroke || !points.length) return [];
    return getStroke(points, {
      size: 5.4,
      thinning: 0.62,
      smoothing: 0.58,
      streamline: 0.42,
      simulatePressure: !pressureVaries(points),
      start: { taper: 6, cap: true },
      end: { taper: 14, cap: true },
      last,
    });
  }

  function fillOutline(context, outline, color) {
    if (!outline || outline.length < 3) return;
    context.fillStyle = color;
    context.beginPath();
    context.moveTo(outline[0][0], outline[0][1]);
    for (let i = 1; i < outline.length; i++) {
      const [x0, y0] = outline[i];
      const [x1, y1] = outline[(i + 1) % outline.length];
      context.quadraticCurveTo(x0, y0, (x0 + x1) / 2, (y0 + y1) / 2);
    }
    context.closePath();
    context.fill();
  }

  function paintStroke(context, stroke, last) {
    fillOutline(context, strokeOutline(stroke.points, last), stroke.color);
  }

  function redrawDry() {
    clearLayer(ctx, canvas);
    for (const stroke of strokes) paintStroke(ctx, stroke, true);
  }

  function paintWet() {
    wetFrame = 0;
    clearLayer(wetCtx, wetCanvas);
    if (!currentStroke) return;
    const preview = currentStroke.predicted.length
      ? currentStroke.points.concat(currentStroke.predicted)
      : currentStroke.points;
    paintStroke(wetCtx, { points: preview, color: currentStroke.color }, false);
  }

  function scheduleWet() {
    if (wetFrame) return;
    wetFrame = requestAnimationFrame(paintWet);
  }

  function resizeCanvas() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = boardBody.clientWidth;
    const h = boardBody.clientHeight;
    for (const [layer, context] of [[canvas, ctx], [wetCanvas, wetCtx]]) {
      layer.width = Math.floor(w * dpr);
      layer.height = Math.floor(h * dpr);
      context.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    syncCanvasRect();
    redrawDry();
    paintWet();
  }

  function clearInk() {
    strokes.length = 0;
    currentStroke = null;
    drawing = false;
    clearLayer(ctx, canvas);
    clearLayer(wetCtx, wetCanvas);
  }

  function isInkPointer(e) {
    // Apple Pencil is "pen". Mouse is allowed so the stroke can be checked on a computer.
    // Finger ("touch") is left for scrolling the two panes.
    return e.pointerType === 'pen' || e.pointerType === 'mouse';
  }

  function finishStroke() {
    if (!currentStroke) {
      drawing = false;
      return;
    }
    if (currentStroke.points.length) {
      strokes.push({ points: currentStroke.points, color: currentStroke.color });
    }
    currentStroke = null;
    drawing = false;
    clearLayer(wetCtx, wetCanvas);
    redrawDry();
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
    boardBody.dataset.ink = 'false';
    inkBtn.setAttribute('aria-pressed', 'false');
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
  inkBtn.addEventListener('click', () => {
    inkOn = !inkOn;
    canvas.dataset.active = String(inkOn);
    boardBody.dataset.ink = String(inkOn);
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

  boardBody.addEventListener('pointerdown', e => {
    if (!inkOn || !isInkPointer(e)) return;
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    e.preventDefault();
    syncCanvasRect();
    drawing = true;
    currentStroke = { points: [], predicted: [], color: inkColor(), pointerId: e.pointerId };
    appendSamples(currentStroke.points, e);
    try { boardBody.setPointerCapture(e.pointerId); } catch {}
    scheduleWet();
  }, { capture: true });
  boardBody.addEventListener('pointermove', e => {
    if (!drawing || !currentStroke || e.pointerId !== currentStroke.pointerId) return;
    e.preventDefault();
    appendSamples(currentStroke.points, e);
    currentStroke.predicted = predictedPoints(e);
    scheduleWet();
  }, { capture: true });
  const endInkPointer = e => {
    if (!drawing || !currentStroke || e.pointerId !== currentStroke.pointerId) return;
    finishStroke();
  };
  boardBody.addEventListener('pointerup', endInkPointer, { capture: true });
  boardBody.addEventListener('pointercancel', endInkPointer, { capture: true });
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
