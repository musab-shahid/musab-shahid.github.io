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

## Design system and homepage assets

`style.css` is organised in six commented sections: self-hosted fonts, design tokens, base and research-page components, header and navigation, homepage, and motion. All colours are defined once in `:root`; `scripts/check_site.py` reads those tokens for the contrast checks, including the light-on-dark contact band. Do not add new hard-coded text colours without adding the pair to that check.

- **Fonts.** DM Sans (400, 500, 600, 700) and Libre Caslon Display (400) are self-hosted Latin-subset WOFF2 files in `assets/fonts/`, from the Fontsource packages, both under the SIL Open Font License (licence texts alongside). The site makes no third-party font requests, so browser tests see the same fonts as visitors.
- **Study thumbnails.** `assets/home/{heat-screening,drought,monsoon,uhi}.webp` are 960 px wide WebP derivatives of figures that already appear on each study page, generated by `python scripts/build_thumbnails.py` (Pillow). Originals are unchanged and layouts contain, not crop, them. Sizes and SHA-256 hashes are recorded in `assets/home/thumbnails.json`.
- **Tool captures.** `assets/home/thermal-lab.webp` and `assets/home/heat-atlas.webp` are real, unedited captures of the default state of the Thermal Resolution Lab and the Heat Atlas, taken in a fresh local Chromium context with external requests blocked by `python scripts/capture_tool_previews.py` (hashes in `assets/home/tool-previews.json`). Regenerate them, and the thumbnails, if those pages change visibly. They are local captures, not production measurements.
- **Software screenshots.** The homepage reuses the reviewed desktop captures in `assets/software/`.
- **Navigation state.** On the homepage `script.js` sets `aria-current="location"` on the navigation link for the section in view. Inner pages keep `aria-current="page"` from `templates/header.txt`.
- **Motion.** The only automatic animation is a single reveal of the hero map on load, disabled under `prefers-reduced-motion`. Hover transitions answer user actions only.

The smoke suite also guards the sticky header and homepage motion: the skip link must be visible and unobscured on desktop and mobile, navigation anchors must land below the sticky header, the open mobile menu must fit and scroll within short landscape screens (667 x 375 and 568 x 320), the method tags must stay plain text with a single capability-matrix link, and the hero reveal and smooth scrolling must be off under `prefers-reduced-motion`.

## Inner pages

Case studies, the profile, the library, the atlas and the lab share the homepage system. Section labels (`.eyebrow`) are sentence case with no index numerals, and `scripts/check_site.py` fails on all-caps labels, numeral prefixes or a trailing arrow in link text. Scientific arrows in running text (for example 270 → 90 m) are content and must stay.

Pages whose `main.case-main` has five or more section headings (six case studies and the profile) get an "On this page" list built in the browser by `script.js`. The headings carry permanent IDs written in the HTML, so each section can be cited and bookmarked (for example `projects/multan-thermal-sharpening.html#the-best-method-changed-with-scale`); `scripts/check_site.py` fails if one is missing, and the script only generates an ID when a page lacks it. The list is a sticky column from 75 rem wide, limited to the window height and scrolling inside itself, with an inert heading; below that it is a collapsible block. The highlighted entry is the last section whose heading has reached a line just under the sticky header, or the final section once the page is scrolled to the bottom. Short pages such as the atlas and lab get no list. Without JavaScript the pages read normally.

Printing uses A4 with 16 mm by 15 mm margins. Navigation, the contents list and the library's filter controls are hidden; tables are fitted to the text column; figures, result panels, table rows and library cards are kept whole across page breaks; chart bars keep their fill even when the browser omits background graphics; and external link addresses are printed after the link text. `scripts/browser_smoke.py` checks the print layout at an A4 text-column width on the thermal case study, the profile and the library, and that PDF export works.
