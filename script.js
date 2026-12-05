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
