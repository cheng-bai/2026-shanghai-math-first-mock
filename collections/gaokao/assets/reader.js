(() => {
  const query = document.querySelector('#query');
  if (query && Array.isArray(window.questionIndex)) {
    const chapter = document.querySelector('#chapter-filter');
    const results = document.querySelector('#search-results');
    const status = document.querySelector('#search-status');
    const more = document.querySelector('#more-results');
    const normalize = text => text.normalize('NFKC').toLowerCase();
    const data = window.questionIndex.map(item => ({ ...item, titleKey: normalize(item.title), text: normalize([item.title, item.category, item.chapter, item.origin, item.point, item.stem].join(' ')) }));
    const pageSize = 18;
    let matches = [];
    let shown = 0;

    function appendResults() {
      const items = matches.slice(shown, shown + pageSize);
      const fragment = document.createDocumentFragment();
      for (const item of items) {
        const row = document.createElement('li');
        const link = document.createElement('a');
        const title = document.createElement('strong');
        const context = document.createElement('small');
        const point = document.createElement('span');
        link.href = item.href;
        title.textContent = item.title;
        context.textContent = `${item.chapter} / ${item.category}`;
        point.textContent = item.point;
        point.className = 'result-point';
        link.append(title, context, point);
        row.append(link);
        fragment.append(row);
      }
      results.append(fragment);
      shown += items.length;
      results.hidden = shown === 0;
      more.hidden = shown >= matches.length;
      status.textContent = matches.length ? `找到 ${matches.length} 题${more.hidden ? '' : ` · 已显示 ${shown} 题`}` : '没有匹配的题目，试试换个关键词。';
    }

    function search() {
      const full = normalize(query.value).trim();
      const terms = full.split(/\s+/).filter(Boolean);
      status.hidden = !terms.length && !chapter.value;
      results.replaceChildren();
      shown = 0;
      matches = status.hidden ? [] : data.filter(item => (!chapter.value || item.number === chapter.value) && terms.every(term => item.text.includes(term)));
      if (full) matches.sort((left, right) => Number(right.titleKey.includes(full)) - Number(left.titleKey.includes(full)));
      appendResults();
    }

    query.addEventListener('input', search);
    chapter.addEventListener('change', search);
    more.addEventListener('click', () => {
      const previous = shown;
      appendResults();
      results.children[previous]?.querySelector('a').focus();
    });
    search();
  }

  const contents = document.querySelector('[data-chapter-toc]');
  if (contents) {
    const compact = matchMedia('(max-width: 760px)');
    const sync = () => { contents.open = !compact.matches; };
    sync();
    compact.addEventListener('change', sync);
  }

  const map = document.querySelector('.method-map');
  if (map) {
    const openLinkedMap = () => {
      if (location.hash === `#${encodeURIComponent(map.id)}`) map.open = true;
    };
    openLinkedMap();
    window.addEventListener('hashchange', openLinkedMap);
  }

  for (const button of document.querySelectorAll('[data-answers]')) {
    button.addEventListener('click', () => {
      for (const answer of document.querySelectorAll('details.answer')) answer.open = button.dataset.answers === 'open';
    });
  }
})();
