'use strict';

const menu = document.getElementById('main-navigation');
const menuToggle = document.querySelector('.menu-toggle');
const compactNavigation = window.matchMedia('(max-width: 48rem)');

function toggleNavigation(open) {
  menu.hidden = !open;
  menuToggle.setAttribute('aria-expanded', String(open));
}

function fitNavigation() {
  menuToggle.hidden = !compactNavigation.matches;
  toggleNavigation(!compactNavigation.matches);
}

if (menu && menuToggle) {
menuToggle.addEventListener('click', () => toggleNavigation(menu.hidden));
menu.addEventListener('click', event => {
  if (compactNavigation.matches && event.target.closest('a')) {
    toggleNavigation(false);
  }
});
menu.parentElement.addEventListener('keydown', event => {
  if (event.key === 'Escape' && compactNavigation.matches && !menu.hidden) {
    toggleNavigation(false);
    menuToggle.focus();
  }
});
compactNavigation.addEventListener('change', fitNavigation);
fitNavigation();
}

/* Mark the homepage section in view in the main navigation. */
(function () {
  const links = new Map();
  document.querySelectorAll('#main-navigation a[href*="index.html#"]').forEach(link => {
    links.set(link.getAttribute('href').split('#')[1], link);
  });
  const onHome = /(^|\/)(index\.html)?$/.test(location.pathname);
  if (!onHome || !links.size || !('IntersectionObserver' in window)) return;
  const sections = { research: 'research', explore: 'explore', tools: 'tools', about: 'contact' };
  const visible = new Map();
  function mark() {
    let current = null;
    for (const id of Object.keys(sections)) {
      if (visible.get(id)) current = sections[id];
    }
    links.forEach((link, key) => {
      if (key === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => visible.set(entry.target.id, entry.isIntersecting));
    mark();
  }, { rootMargin: '-45% 0px -50% 0px' });
  Object.keys(sections).forEach(id => {
    const el = document.getElementById(id);
    if (el) observer.observe(el);
  });
})();
