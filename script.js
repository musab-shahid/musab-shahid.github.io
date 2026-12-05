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

const colors = { Lower: '#287c70', Middle: '#e3c568', Higher: '#ae4147' };
const atlas = document.getElementById('atlas');
const atlasMap = document.getElementById('atlasMap');
const year = document.getElementById('year');
const area = document.getElementById('area');
const inspection = document.getElementById('inspection');

async function loadAtlas() {
  try {
    const response = await fetch('assets/atlas-observations.json');
    if (!response.ok) throw new Error('Map data unavailable');
    const data = await response.json();
    const records = data.records.slice().sort((a, b) => a.label.localeCompare(b.label));
    if (records.length !== 88 || new Set(records.map(r => r.id)).size !== 88) {
      throw new Error('Unexpected atlas data');
    }
    const paths = new Map();
    const lookup = new Map(records.map(record => [record.id, record]));
    for (const record of records) {
      area.add(new Option(record.label, record.id));
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      path.setAttribute('d', record.path);
      path.setAttribute('fill-rule', 'evenodd');
      path.append(title);
      path.addEventListener('click', () => {
        area.value = record.id;
        inspectArea();
      });
      paths.set(record.id, { path, title });
      atlasMap.append(path);
    }

    let selectedPath;
    function inspectArea() {
      selectedPath?.classList.remove('selected-area');
      const record = lookup.get(area.value);
      if (!record) {
        selectedPath = undefined;
        inspection.textContent = 'Choose an area from the list or select it on the map.';
        return;
      }
      const row = record.observations[year.value];
      selectedPath = paths.get(record.id).path;
      selectedPath.classList.add('selected-area');
      atlasMap.append(selectedPath);
      const label = document.createElement('strong');
      label.textContent = record.label;
      inspection.replaceChildren(label, document.createTextNode(
        year.value + ' · ' + row.category + ' relative score · Surface temperature ' +
        row.lst.toFixed(1) + ' °C · Score ' + row.score.toFixed(3)
      ));
    }

    function drawYear() {
      for (const [id, { path, title }] of paths) {
        const record = lookup.get(id), row = record.observations[year.value];
        path.setAttribute('fill', colors[row.category]);
        title.textContent = record.label + ' · ' + row.category;
      }
      inspectArea();
    }

    year.addEventListener('change', drawYear);
    area.addEventListener('change', inspectArea);
    drawYear();
    year.disabled = false;
    area.disabled = false;
  } catch {
    inspection.textContent = 'The atlas could not load. The map layers are available below.';
  }
}

if (atlas && atlasMap && year && area && inspection) {
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) {
      observer.disconnect();
      loadAtlas();
    }
  }, { rootMargin: '400px' });
  observer.observe(atlas);
} else {
  loadAtlas();
}

}
