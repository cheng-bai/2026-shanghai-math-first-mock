function openPracticeDestination() {
  const id = location.hash.slice(1);
  if (id !== 'practice-topics' && !/^practice-q\d+$/.test(id)) return;

  const panel = document.getElementById(id);
  if (!panel) return;
  panel.open = true;
  panel.scrollIntoView({ block: 'start' });
  panel.querySelector('summary').focus({ preventScroll: true });

  const question = panel.closest('article.question');
  const link = question && document.querySelector(`.question-nav a[href="#${question.id}"]`);
  link?.setAttribute('aria-current', 'location');
}

window.addEventListener('hashchange', openPracticeDestination);
openPracticeDestination();

const shortcuts = document.querySelectorAll('a[href="#practice-topics"], a[href^="#practice-q"]');
shortcuts.forEach((link) => {
  link.addEventListener('click', () => {
    if (link.hash === location.hash) openPracticeDestination();
  });
});
