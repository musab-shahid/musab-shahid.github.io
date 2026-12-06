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

/* Case studies: build an "On this page" list from the section headings. */
(function () {
  const main = document.querySelector('main.case-main');
  if (!main) return;
  const headings = [...main.querySelectorAll(':scope > section > h2')];
  if (headings.length < 5) return;
  // Headings carry permanent IDs in the HTML; generate one only if a page lacks it.
  const used = new Set([...document.querySelectorAll('[id]')].map(el => el.id));
  headings.forEach(h => {
    if (h.id) return;
    const base = h.textContent.trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'section';
    let id = base;
    let n = 2;
    while (used.has(id)) id = base + '-' + n++;
    h.id = id;
    used.add(id);
  });
  const nav = document.createElement('nav');
  nav.className = 'page-toc';
  nav.setAttribute('aria-label', 'On this page');
  const details = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = 'On this page';
  const list = document.createElement('ol');
  headings.forEach(h => {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = '#' + h.id;
    link.textContent = h.textContent.trim();
    item.appendChild(link);
    list.appendChild(item);
  });
  details.append(summary, list);
  nav.appendChild(details);
  main.insertBefore(nav, headings[0].closest('section'));
  main.classList.add('has-toc');

  // Wide screens: always open, and the heading is inert so mouse and keyboard behave the same.
  const wide = window.matchMedia('(min-width: 75rem)');
  const syncLayout = () => {
    details.open = wide.matches;
    summary.inert = wide.matches;
  };
  syncLayout();
  wide.addEventListener('change', syncLayout);

  // The current section is the last heading at or above a line just under the sticky header;
  // at the very bottom of the page, where later sections cannot reach that line, it is the last one.
  const links = headings.map((h, i) => list.children[i].firstChild);
  let frame = 0;
  function update() {
    frame = 0;
    const line = (parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 90) + 30;
    let current = -1;
    headings.forEach((h, i) => {
      if (h.getBoundingClientRect().top <= line) current = i;
    });
    const doc = document.documentElement;
    if (window.innerHeight + window.scrollY >= doc.scrollHeight - 2) current = headings.length - 1;
    links.forEach((link, i) => {
      if (i === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  const schedule = () => { if (!frame) frame = requestAnimationFrame(update); };
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  window.addEventListener('load', schedule);
  update();
})();
