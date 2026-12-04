document.querySelectorAll('.math').forEach((element) => {
  if (!window.katex) return;
  katex.render(element.textContent.replace(/\n\s*/g, ' '), element, {
    displayMode: element.classList.contains('display'),
    throwOnError: false,
    strict: 'ignore',
    macros: { '\\frac': '\\dfrac' },
  });
});

function markActiveQuestion() {
  document.querySelectorAll('.question-nav a').forEach((link) => {
    if (link.hash === location.hash) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
}

window.addEventListener('hashchange', markActiveQuestion);
markActiveQuestion();
