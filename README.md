# Musab Shahid — research portfolio

Static GitHub Pages site. No framework or build step required.

## Local preview
Run from the repository root:
```sh
python -m http.server 8000
```
Open http://localhost:8000/ in a browser. HTTP is needed for JSON fetches.

## Offline checks
```sh
python scripts/check_site.py
node --check script.js
node --check thermal-lab.js
node --check heat-atlas.js
node --check library.js
```
The checks validate local links, fragments, page IDs, formal research titles, atlas values, paired thermal sample integrity and JavaScript syntax. They do not verify external URLs, visual layout, browser behavior or the full scientific experiments. Inspect actual workflow results before claiming CI passes.

## Browser review checklist
Test desktop and mobile navigation, area selection, year/layer changes, CSV downloads, raster split controls, keyboard cell inspection, library filters/reset, console and network errors. Verify the deployed Pages URL.

## Maintenance
- Keep formal research titles and slugs stable; update the library and sitemap when adding work.
- Preserve original reports, figures and scientific inputs. Atlas site-local IDs are not official administrative codes.
- Preserve thermal float32 data and source commit; do not imply independently validated 10 m accuracy.
- The hotspot SVG is a coordinate plot of stored observations, not a screenshot or live fire map.
- Use actual screenshots only when captured and checked; distinguish planned functionality, configured tests and verified outcomes.
- Publish only privacy-safe contact and CV information.
