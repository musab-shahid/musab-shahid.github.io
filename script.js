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
    const response = await fetch('assets/maps.json');
    if (!response.ok) throw new Error('Map data unavailable');
    const data = await response.json();

    // Each area's geometry is identical in all five benchmark years.
    const areas = data[year.value];
    const nameCounts = new Map();
    const occurrences = new Map();
    for (const row of areas) {
      nameCounts.set(row.name, (nameCounts.get(row.name) ?? 0) + 1);
    }
    const labels = new Map(areas.map(row => {
      const occurrence = (occurrences.get(row.name) ?? 0) + 1;
      occurrences.set(row.name, occurrence);
      const label = nameCounts.get(row.name) > 1
        ? row.name + ' (area ' + occurrence + ')'
        : row.name;
      return [row.path, label];
    }));
    const paths = new Map();
    const records = new Map(Object.entries(data).map(([key, rows]) => [
      key, new Map(rows.map(row => [row.path, row]))
    ]));
    const ids = [...labels.keys()].sort((left, right) =>
      labels.get(left).localeCompare(labels.get(right))
    );

    for (const [index, geometry] of ids.entries()) {
      const label = labels.get(geometry);
      area.add(new Option(label, String(index)));

      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      path.setAttribute('d', geometry);
      path.setAttribute('fill-rule', 'evenodd');
      path.append(title);
      path.addEventListener('click', () => {
        area.value = String(index);
        inspectArea();
      });
      paths.set(geometry, { path, title });
      atlasMap.append(path);
    }

    let selectedPath;
    function inspectArea() {
      selectedPath?.classList.remove('selected-area');
      if (!area.value) {
        selectedPath = undefined;
        inspection.textContent = 'Choose an area from the list or select it on the map.';
        return;
      }

      const geometry = ids[Number(area.value)];
      const row = records.get(year.value).get(geometry);
      selectedPath = paths.get(geometry).path;
      selectedPath.classList.add('selected-area');
      atlasMap.append(selectedPath);

      const label = document.createElement('strong');
      label.textContent = labels.get(geometry);
      inspection.replaceChildren(label, document.createTextNode(
        year.value + ' · ' + row.category + ' relative score · Surface temperature ' +
        row.lst.toFixed(1) + ' °C · Score ' + row.score.toFixed(3)
      ));
    }

    function drawYear() {
      for (const [geometry, { path, title }] of paths) {
        const row = records.get(year.value).get(geometry);
        path.setAttribute('fill', colors[row.category]);
        title.textContent = labels.get(geometry) + ' · ' + row.category;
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
