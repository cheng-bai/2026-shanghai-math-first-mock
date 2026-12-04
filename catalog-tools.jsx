import { useLayoutEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { SearchField, Toolbar } from 'glisse';

const mount = document.querySelector('#catalog-tools');
const fallbackSearch = document.querySelector('#search-tools');
const input = fallbackSearch.querySelector('input');
const fallbackNav = document.querySelector('.jumps');
const links = Array.from(fallbackNav.querySelectorAll('a'));

function CatalogTools() {
  const [query, setQuery] = useState(input.value);
  const [items, setItems] = useState(readLinks);

  function readLinks() {
    return links.filter(link => !link.hidden).map(link => ({
      label: link.textContent,
      href: link.getAttribute('href'),
    }));
  }

  function syncTools() {
    setQuery(input.value);
    setItems(readLinks());
  }

  useLayoutEffect(() => {
    input.addEventListener('catalog:rendered', syncTools);
    syncTools();
    mount.hidden = false;
    fallbackSearch.hidden = fallbackNav.hidden = true;
    return () => {
      input.removeEventListener('catalog:rendered', syncTools);
      mount.hidden = true;
      fallbackSearch.hidden = fallbackNav.hidden = false;
    };
  }, []);

  return <>
    <div className="search">
      <SearchField size="lg" aria-label="搜区名、届次或专题" placeholder={input.placeholder}
        autoComplete="off" value={query} onValueChange={value => {
          input.value = value;
          input.dispatchEvent(new Event('input'));
        }} />
    </div>
    <nav aria-label="首页定位"><Toolbar items={[items]} /></nav>
  </>;
}

createRoot(mount).render(<CatalogTools />);
