/* 试卷库考次深链接：?season=spring 或 ?season=autumn。
   没有脚本、或 season 无效时，目录保持全部 20 套试卷可见。 */
(() => {
  const KEY = 'season';
  const VALID = new Set(['spring', 'autumn']);
  const LABELS = new Map([['全部', 'all'], ['秋考', 'autumn'], ['春考', 'spring']]);

  const host = document.querySelector('#season-filter');
  if (!host) {
    const returnLink = document.querySelector('.paper-tools-inner > a');
    const season = readUrlSeason();
    if (returnLink && VALID.has(season)) {
      const target = new URL(returnLink.href);
      target.searchParams.set(KEY, season);
      returnLink.href = target.href;
    }
    return;
  }

  const paperLinks = [...document.querySelectorAll('.catalog-paper[data-season]')];

  function readUrlSeason() {
    const values = new URLSearchParams(location.search).getAll(KEY);
    return values.length === 1 && VALID.has(values[0]) ? values[0] : 'all';
  }

  function tabs() {
    return [...host.querySelectorAll('[role="radio"]')];
  }

  function tabSeason(tab) {
    return LABELS.get((tab.textContent || '').trim()) || null;
  }

  function selectedSeason() {
    const tab = tabs().find(node => node.getAttribute('aria-checked') === 'true');
    return tab ? tabSeason(tab) : null;
  }

  /* 只增删 season，其余查询参数、年份片段和页面旧地址原样保留 */
  function writeUrl(season) {
    if (season !== 'all' && !VALID.has(season)) return;
    const url = new URL(location.href);
    if (season === 'all') {
      if (!url.searchParams.has(KEY)) return;
      url.searchParams.delete(KEY);
    } else {
      const values = url.searchParams.getAll(KEY);
      if (values.length === 1 && values[0] === season) return;
      url.searchParams.delete(KEY);
      url.searchParams.set(KEY, season);
    }
    if (url.href === location.href) return;
    try {
      history.replaceState(history.state, '', url.href);
    } catch (error) {
      /* 地址栏不可写时仍保留筛选结果 */
    }
  }

  function applySeason(season, attempt = 0) {
    if (!VALID.has(season) && season !== 'all') return;
    const tab = tabs().find(node => tabSeason(node) === season);
    if (!tab || tab.getAttribute('aria-checked') === 'true') return;
    tab.click();
    if (attempt < 4) requestAnimationFrame(() => applySeason(season, attempt + 1));
  }

  let ready = false;
  let desired = readUrlSeason();
  let linkSeason;

  function setPaperLinks(season) {
    if (linkSeason === season) return;
    linkSeason = season;
    for (const link of paperLinks) {
      const target = new URL(link.href);
      if (season === link.dataset.season) target.searchParams.set(KEY, season);
      else target.searchParams.delete(KEY);
      link.href = target.href;
    }
  }

  /* 就绪前只还原考次，就绪后把用户操作同步回地址栏 */
  function settle() {
    if (!tabs().length) return;
    const season = selectedSeason();
    if (!season) return;
    if (!ready && season !== desired) {
      applySeason(desired);
      return;
    }
    setPaperLinks(season);
    if (ready) writeUrl(season);
    ready = true;
  }

  new MutationObserver(settle).observe(host, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ['aria-checked'],
  });

  window.addEventListener('popstate', () => {
    desired = readUrlSeason();
    if (ready) applySeason(desired);
  });

  settle();
})();
