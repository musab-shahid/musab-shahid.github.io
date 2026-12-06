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

## Browser smoke tests

Run `pip install playwright==1.51.0`, `python -m playwright install chromium`, then `python scripts/browser_smoke.py`. The browser suite starts a local server, blocks external network requests, checks all HTML pages at 1280, 768, 390 and 320 pixel viewport widths, and exercises navigation, atlas selection and export, thermal controls, library filters and a missing-data fallback. The workflow uploads real portfolio-page previews. These checks are not a full accessibility or performance certification; external links and live application deployments still require separate verification.

The homepage links to the dedicated atlas, which uses `assets/atlas-observations.json`. The original `assets/maps.json` remains the integrity reference. Keep the static header/footer consistent across pages; the 404 page is intentionally minimal.

On CI, use the runner's installed Chrome/Chromium when available. For a local system browser, set `PORTFOLIO_CHROME` to its executable path instead of downloading Playwright Chromium.

## Editorial structure and authentic software screenshots

The homepage is a five-section introduction. Legacy `#atlas`, `#methods`, and `#reports` anchors link to their dedicated resources. The library includes a downloadable resource catalogue with reviewed source commits, format and provenance information. Full atlas and thermal lab retain the original data. The `Capture software previews` workflow runs three pinned public repositories in fresh, signed-out local browser contexts. Review the screenshot artifacts before publishing them; cloud and private accounts are excluded. Captures do not verify production deployments.

## Shared layout maintenance

Edit `templates/header.txt` and `templates/footer.txt`, then run `python scripts/sync_layout.py` to regenerate the common sections of the checked-in static pages. `python scripts/sync_layout.py --check` detects drift. The site still deploys as static HTML with no browser-side template loading. The 404 page is deliberately excluded. Homepage smoke tests report actual browser geometry, local resource bytes and screenshot height; these are local laboratory observations, not production network or Lighthouse measurements.

Palette checks verify the selected body, muted, accent-text and primary-button colour pairs against the 4.5:1 ordinary-text threshold. This is not complete WCAG conformance. The original teal remains the lower-class map swatch.

The homepage uses `assets/thermal-hero-preview.webp`, a 1280 × 437 WebP derivative of the unchanged `assets/thermal-may-multan.png` (1920 × 656). It was generated with Pillow 11.1.0, RGB, quality 91, method 6; original 551,598 bytes, preview 109,380 bytes. The original full-resolution figure remains on the thermal research page. Source: [preview generation run](https://github.com/musab-shahid/musab-shahid.github.io/actions/runs/47507777015). To regenerate, use `python scripts/build_preview.py` with Pillow 11.1.0 and update the recorded checksum if needed. The temporary artifact-export workflow has been retired; the capture workflow and source-run records remain.

## Archived thermal research release

The annotated GitHub tag `v1.0.0` resolves to `52a7bf74959b518b4abc80508b9efcfb59e1b608`; the current upstream citation metadata at `3bfa96d998ea5707fadf6c9733772dae863dd9cd` records DOI [10.5281/zenodo.24854233](https://doi.org/10.5281/zenodo.24854233). The homepage, case study, profile, library, lab and scientific software page expose the same DOI. The release is archived software and research materials, not a peer-reviewed journal article. Drive folders remain restricted; no sharing permissions are changed.
