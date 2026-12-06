"""Chromium smoke tests against a local HTTP server, with no external network."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import csv
import json
import os
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("PORTFOLIO_TEST_OUTPUT", "/tmp/portfolio-browser"))
OUT.mkdir(parents=True, exist_ok=True)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
paths = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.html"))
atlas_data = json.loads((ROOT / "assets/atlas-observations.json").read_text(encoding="utf-8"))
errors = []

def visit(page, path):
    response = page.goto(base + path, wait_until="load")
    assert response and response.ok, f"HTTP failure: {path}"
    expect(page.locator("main")).to_be_visible()
    assert page.locator("h1").count() == 1, f"Expected one H1: {path}"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 4"), f"Horizontal page overflow: {path}, {page.viewport_size}"
    page.evaluate("""async () => {for (const img of document.images) img.loading = 'eager'; await Promise.all([...document.images].map(i=>i.decode()));}""")
    assert page.evaluate("[...document.images].every(i=>i.complete && i.naturalWidth>0)"), f"Missing image: {path}"

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PORTFOLIO_CHROME") or None)
        for label, viewport in [("desktop", {"width":1280,"height":900}), ("mobile", {"width":390,"height":844}), ("tablet", {"width":768,"height":1024}), ("narrow", {"width":320,"height":720})]:
            context = browser.new_context(viewport=viewport, accept_downloads=True, reduced_motion="reduce")
            context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
            page = context.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            for path in paths:
                visit(page,path)
                if path != "404.html":
                    expect(page.locator("#main-navigation")).to_have_count(1)
                    expect(page.locator(".site-footer")).to_have_count(1)
                if path == "index.html" and label in ("mobile","tablet","narrow"):
                    menu = page.locator(".menu-toggle")
                    expect(menu).to_be_visible()
                    expect(page.locator("#main-navigation")).to_be_hidden()
                    menu.click()
                    expect(menu).to_have_attribute("aria-expanded","true")
                    page.keyboard.press("Escape")
                    expect(menu).to_have_attribute("aria-expanded","false")
                    expect(menu).to_be_focused()
            visit(page,"index.html")
            expect(page.locator("h1")).to_have_text("Musab Shahid")
            assert page.locator("main > section").count() == 5
            expect(page.locator(".hero-legend")).to_be_visible()
            page.screenshot(path=str(OUT / f"home-top-{label}.png"))
            parts=[page.locator(s).bounding_box() for s in [".map-caption",".hero-map-image",".map-foot"]]
            assert all(parts), "Hero map components missing"
            print(f"Hero geometry {label}: {parts}")
            assert parts[0]["y"]+parts[0]["height"] <= parts[1]["y"]+1
            assert parts[1]["y"]+parts[1]["height"] <= parts[2]["y"]+1, f"Hero image/caption overlap {label}: {parts}"
            page.locator("#atlas a").first.scroll_into_view_if_needed()
            expect(page.locator("#atlas a").first).to_have_attribute("href","heat-atlas.html")
            page.evaluate("""async () => {for (const img of document.images) img.loading='eager'; await Promise.all([...document.images].map(i=>i.decode()));}""")
            assert page.evaluate("[...document.images].every(i=>i.complete && i.naturalWidth>0)")
            page.screenshot(path=str(OUT / f"home-{label}.png"), full_page=True)
            print(f"Home {label}: {page.evaluate('document.documentElement.scrollHeight')} CSS px")
            metrics=page.evaluate("""() => ({height:document.documentElement.scrollHeight, width:innerWidth, loadedImages:[...document.images].length, resourceBytes:performance.getEntriesByType('resource').reduce((n,r)=>n+(r.encodedBodySize||0),0), elapsedMs:Math.round(performance.now()), heading:document.querySelector('h1').innerText})""")
            (OUT / f"home-{label}-metrics.json").write_text(json.dumps(metrics,indent=2))
            print(f"Home metrics {label}: {metrics}")
            visit(page,"heat-atlas.html")
            expect(page.locator("#atlas-status")).to_contain_text("440 observations",timeout=10000)
            for selector in ["#left-map","#right-map"]:
                assert page.locator(selector+" path").count() == 88
                assert page.locator(selector+' path[tabindex="0"]').count() == 1
            first=page.locator('#left-map path[tabindex="0"]')
            first.focus()
            page.keyboard.press("ArrowRight")
            page.keyboard.press("Enter")
            expect(page.locator("#atlas-history")).to_be_visible()
            assert page.locator("#atlas-history-body tr").count() == 5
            record=atlas_data["records"][0]
            page.locator("#atlas-select").select_option(record["id"])
            page.locator("#atlas-layer").select_option("lst")
            page.locator("#atlas-left-year").select_option("2008")
            expect(page.locator("#left-caption")).to_contain_text("2008")
            expect(page.locator("#history-status")).to_contain_text(record["id"])
            with page.expect_download() as d:
                page.locator("#export-area").click()
            with open(d.value.path(),newline="",encoding="utf-8") as f:
                rows=list(csv.DictReader(f))
            assert len(rows)==5 and {r["area_id"] for r in rows}=={record["id"]}
            with page.expect_download() as d:
                page.locator("#export-all").click()
            with open(d.value.path(),newline="",encoding="utf-8") as f:
                assert len(list(csv.DictReader(f)))==440
            page.screenshot(path=str(OUT / f"atlas-{label}.png"),full_page=True)
            page.locator("#atlas-reset").click()
            expect(page.locator("#atlas-history")).to_be_hidden()
            visit(page,"thermal-resolution-lab.html")
            expect(page.locator("#raster-status")).to_contain_text("Published sample loaded",timeout=10000)
            page.locator('[data-split="0"]').click()
            expect(page.locator("#divider")).to_have_value("0")
            page.locator('[data-split="100"]').click()
            expect(page.locator("#divider")).to_have_value("100")
            page.locator("#cell-row").fill("1")
            page.locator("#cell-row").press("Tab")
            page.locator("#cell-col").fill("1")
            page.locator("#cell-col").press("Tab")
            expect(page.locator("#parent-cell")).to_have_text("1 / 1")
            page.locator("#scale-choice").select_option("2")
            expect(page.locator("#method-bars")).to_contain_text("0.973 K")
            page.screenshot(path=str(OUT / f"thermal-{label}.png"),full_page=True)
            visit(page,"materials.html")
            expect(page.locator("#library-status")).to_contain_text("5 studies")
            page.locator("#library-category").select_option("methods")
            expect(page.locator("#library-status")).to_contain_text("2 studies")
            page.locator("#library-search").fill("zzzz-no-match")
            expect(page.locator("#library-empty")).to_be_visible()
            page.locator("#library-reset").click()
            expect(page.locator("#library-status")).to_contain_text("5 studies")
            page.screenshot(path=str(OUT / f"library-{label}.png"),full_page=True)
            # Verify graceful fallback for missing interactive data.
            page.route("**/assets/thermal-sample.json",lambda route:route.abort())
            visit(page,"thermal-resolution-lab.html")
            expect(page.locator("#raster-status")).to_contain_text("could not load")
            expect(page.locator("#divider")).to_be_disabled()
            context.close()
        # Regression checks for the sticky header, mobile menu and homepage motion.
        def fresh(viewport, motion="reduce"):
            ctx = browser.new_context(viewport=viewport, reduced_motion=motion)
            ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            return ctx, pg

        desktop_vp = {"width": 1280, "height": 900}
        mobile_vp = {"width": 390, "height": 844}
        for label, vp in [("desktop", desktop_vp), ("mobile", mobile_vp)]:
            ctx, pg = fresh(vp)
            # The skip link must be visible, unobscured by the sticky header, and work from the keyboard.
            for path in ("index.html", "profile.html", "materials.html"):
                pg.goto(base + path, wait_until="load")
                pg.keyboard.press("Tab")
                skip = pg.locator(".skip-link")
                expect(skip).to_be_focused()
                box = skip.bounding_box()
                assert box and box["y"] >= 0 and box["y"] + box["height"] <= vp["height"], f"Skip link off-screen: {path} {label} {box}"
                covered = pg.evaluate("""() => {
                    const r = document.querySelector('.skip-link').getBoundingClientRect();
                    const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                    return !el || !el.closest('.skip-link');
                }""")
                assert not covered, f"Skip link is hidden behind another element: {path} {label}"
                pg.keyboard.press("Enter")
                assert pg.evaluate("location.hash") == "#main", f"Skip link did not move to main: {path} {label}"
            # Navigation anchors must land below the sticky header, not under it.
            pg.goto(base + "index.html", wait_until="load")
            for link_text, target in [("Research", "research"), ("Explore", "explore"), ("Software", "tools"), ("Contact", "contact")]:
                if label == "mobile":
                    pg.locator(".menu-toggle").click()
                pg.locator("#main-navigation").get_by_text(link_text, exact=True).click()
                pg.wait_for_timeout(250)
                header_bottom = pg.evaluate("document.querySelector('.site-header').getBoundingClientRect().bottom")
                target_top = pg.evaluate(f"document.getElementById('{target}').getBoundingClientRect().top")
                assert target_top >= header_bottom - 1, f"#{target} is hidden under the sticky header at {label}: top {target_top}, header bottom {header_bottom}"
            ctx.close()

        # Short landscape phones: the open menu must fit the viewport and scroll to its last item.
        for vp in ({"width": 667, "height": 375}, {"width": 568, "height": 320}):
            ctx, pg = fresh(vp)
            pg.goto(base + "index.html", wait_until="load")
            pg.locator(".menu-toggle").click()
            nav = pg.locator("#main-navigation")
            expect(nav).to_be_visible()
            nav_bottom = pg.evaluate("document.getElementById('main-navigation').getBoundingClientRect().bottom")
            assert nav_bottom <= vp["height"] + 1, f"Open menu extends past the viewport at {vp}: bottom {nav_bottom}"
            pg.evaluate("(() => { const n = document.getElementById('main-navigation'); n.scrollTop = n.scrollHeight; })()")
            contact = pg.evaluate("(() => { const r = document.querySelector('.nav-contact').getBoundingClientRect(); return {top: r.top, bottom: r.bottom}; })()")
            assert contact["top"] >= 0 and contact["bottom"] <= vp["height"] + 1, f"Contact is unreachable in the open menu at {vp}: {contact}"
            ctx.close()

        # Homepage content and motion.
        ctx, pg = fresh(desktop_vp)
        pg.goto(base + "index.html", wait_until="load")
        assert pg.locator(".home-hero a[href='profile.html#capability-matrix']").count() == 1, "Method tags should be plain text with one capability-matrix link"
        expect(pg.locator(".contact-primary")).to_have_text("Connect on LinkedIn ↗")
        assert pg.evaluate("getComputedStyle(document.querySelector('.hero-map-image')).animationName") == "none", "Hero animation must be off for reduced motion"
        assert pg.evaluate("getComputedStyle(document.documentElement).scrollBehavior") == "auto", "Smooth scrolling must be off for reduced motion"
        ctx.close()
        ctx, pg = fresh(desktop_vp, "no-preference")
        pg.goto(base + "index.html", wait_until="load")
        assert "map-reveal" in pg.evaluate("getComputedStyle(document.querySelector('.hero-map-image')).animationName"), "Hero reveal missing without a reduced-motion preference"
        pg.wait_for_function("getComputedStyle(document.querySelector('.hero-map-image')).clipPath.startsWith('inset(0px')", timeout=5000)
        expect(pg.locator(".hero-map-image")).to_be_visible()
        ctx.close()
        # Contents navigation: every qualifying page, every section, correct highlight.
        case_page = "projects/multan-thermal-sharpening.html"
        ctx, pg = fresh(desktop_vp)
        qualifying = []
        for path in [p_ for p_ in paths if p_ != "404.html"]:
            pg.goto(base + path, wait_until="load")
            headings = pg.evaluate("document.querySelectorAll('main.case-main > section > h2').length")
            lists = pg.locator(".page-toc").count()
            assert (lists == 1) == (headings >= 5), f"Contents list mismatch on {path}: {headings} headings, {lists} lists"
            if headings >= 5:
                qualifying.append(path)
        assert "profile.html" in qualifying and case_page in qualifying and len(qualifying) >= 7, f"Unexpected qualifying pages: {qualifying}"
        for path in qualifying:
            pg.goto(base + path, wait_until="load")
            ids = pg.evaluate("[...document.querySelectorAll('.page-toc a')].map(a => a.hash.slice(1))")
            assert len(ids) == len(set(ids)) >= 5, f"Contents ids on {path}: {ids}"
            for index, section_id in enumerate(ids):
                # Direct navigation to the section URL, as a reader following a shared link would.
                pg.goto(base + path + "#" + section_id, wait_until="load")
                pg.wait_for_timeout(120)
                geometry = pg.evaluate("""(id) => {
                    const doc = document.documentElement;
                    const h = document.getElementById(id);
                    const pad = parseFloat(getComputedStyle(doc).scrollPaddingTop) || 90;
                    return {top: h.getBoundingClientRect().top, absTop: h.getBoundingClientRect().top + scrollY, maxScroll: doc.scrollHeight - innerHeight, pad,
                            headerBottom: document.querySelector('.site-header').getBoundingClientRect().bottom};
                }""", section_id)
                assert geometry["top"] >= geometry["headerBottom"] - 1, f"{path}#{section_id} is hidden under the header: {geometry}"
                reachable = geometry["absTop"] - geometry["pad"] < geometry["maxScroll"] - 2
                expected = index if reachable else len(ids) - 1
                pg.wait_for_function("(i) => document.querySelectorAll('.page-toc a')[i].getAttribute('aria-current') === 'location'", arg=expected, timeout=5000)
                assert pg.locator(".page-toc a[aria-current]").count() == 1, f"More than one current link on {path}#{section_id}"
        # Scrolling through a section highlights that section.
        pg.goto(base + case_page, wait_until="load")
        ids = pg.evaluate("[...document.querySelectorAll('.page-toc a')].map(a => a.hash.slice(1))")
        for index in (1, 3):
            pg.evaluate("(id) => window.scrollTo(0, document.getElementById(id).getBoundingClientRect().top + scrollY + 160)", ids[index])
            pg.wait_for_function("(i) => document.querySelectorAll('.page-toc a')[i].getAttribute('aria-current') === 'location'", arg=index, timeout=5000)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_function("document.querySelectorAll('.page-toc a[aria-current]').length === 0", timeout=5000)
        # Desktop heading is inert: not focusable from the keyboard, and the list stays open.
        assert pg.evaluate("document.querySelector('.page-toc summary').inert") is True
        focused = set()
        for _ in range(45):
            pg.keyboard.press("Tab")
            focused.add(pg.evaluate("document.activeElement.tagName + (document.activeElement.closest('.page-toc') ? ':toc' : '')"))
        assert "SUMMARY:toc" not in focused and "A:toc" in focused, f"Keyboard focus in the contents list: {focused}"
        assert pg.evaluate("document.querySelector('.page-toc details').open") is True
        # The sidebar fits short windows and scrolls inside itself.
        pg.set_viewport_size({"width": 1280, "height": 320})
        pg.evaluate("window.scrollTo(0, 1200)")
        pg.wait_for_timeout(150)
        side = pg.evaluate("""() => { const t = document.querySelector('.page-toc'); const r = t.getBoundingClientRect();
            return {bottom: r.bottom, top: r.top, scrolls: t.scrollHeight > t.clientHeight, overflow: getComputedStyle(t).overflowY}; }""")
        assert side["bottom"] <= 321 and side["top"] >= 0 and side["scrolls"] and side["overflow"] == "auto", f"Sidebar does not fit a short window: {side}"
        pg.evaluate("document.querySelector('.page-toc').scrollTop = 99999")
        last_bottom = pg.evaluate("document.querySelector('.page-toc li:last-child a').getBoundingClientRect().bottom")
        assert last_bottom <= 321, f"Last contents link unreachable in a short window: {last_bottom}"
        # Resizing between layouts keeps the heading behaviour consistent.
        pg.set_viewport_size({"width": 900, "height": 800})
        pg.wait_for_timeout(150)
        assert pg.evaluate("[document.querySelector('.page-toc details').open, document.querySelector('.page-toc summary').inert]") == [False, False]
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.wait_for_timeout(150)
        assert pg.evaluate("[document.querySelector('.page-toc details').open, document.querySelector('.page-toc summary').inert]") == [True, True]
        ctx.close()
        # Small screens: collapsed by default, operable from keyboard and pointer.
        ctx, pg = fresh(mobile_vp)
        pg.goto(base + case_page, wait_until="load")
        assert pg.evaluate("[document.querySelector('.page-toc details').open, document.querySelector('.page-toc summary').inert]") == [False, False]
        pg.locator(".page-toc summary").focus()
        pg.keyboard.press("Enter")
        assert pg.evaluate("document.querySelector('.page-toc details').open") is True, "Keyboard cannot open the contents list"
        pg.keyboard.press("Enter")
        assert pg.evaluate("document.querySelector('.page-toc details').open") is False, "Keyboard cannot close the contents list"
        pg.locator(".page-toc summary").click()
        pg.locator(".page-toc a").nth(2).click()
        pg.wait_for_timeout(250)
        header_bottom = pg.evaluate("document.querySelector('.site-header').getBoundingClientRect().bottom")
        assert pg.evaluate("document.getElementById(document.querySelectorAll('.page-toc a')[2].hash.slice(1)).getBoundingClientRect().top") >= header_bottom - 1
        ctx.close()
        # Print layout on an A4 text column (210 mm less two 15 mm margins = about 680 px).
        ctx, pg = fresh({"width": 680, "height": 960})
        for path in (case_page, "profile.html", "materials.html"):
            pg.goto(base + path, wait_until="load")
            if path == "materials.html":
                expect(pg.locator("#library-status")).to_contain_text("5 studies", timeout=8000)
            pg.emulate_media(media="print")
            report = pg.evaluate("""() => {
                const w = document.documentElement.clientWidth;
                const wide = [...document.querySelectorAll('main *')].filter(el => el.getBoundingClientRect().right > w + 1)
                    .slice(0, 4).map(el => el.tagName.toLowerCase() + '.' + el.className + ' ' + Math.round(el.getBoundingClientRect().right));
                return {scroll: document.documentElement.scrollWidth, width: w, wide};
            }""")
            assert report["scroll"] <= report["width"] + 1 and not report["wide"], f"Content wider than an A4 text column in print on {path}: {report}"
            # Browsers print without background colours by default: bar charts must keep their fill.
            if path == case_page:
                assert pg.evaluate("getComputedStyle(document.querySelector('.bar-fill')).printColorAdjust") == "exact", "Result bars would disappear when printed without backgrounds"
            for selector in (".library-controls",) if path == "materials.html" else ():
                assert pg.evaluate(f"getComputedStyle(document.querySelector('{selector}')).display") == "none", f"{selector} should not print"
            pdf = pg.pdf(format="A4", prefer_css_page_size=True, print_background=False)
            assert pdf[:5] == b"%PDF-" and 1 <= pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") + pdf.count(b"/Type/Page") < 40, f"PDF export failed for {path}"
        ctx.close()
        ctx, pg = fresh(desktop_vp)
        pg.goto(base + "heat-atlas.html", wait_until="load")
        assert pg.locator(".page-toc").count() == 0, "Short interactive pages should not get a contents list"
        pg.goto(base + case_page, wait_until="load")
        pg.emulate_media(media="print")
        for selector in (".site-header", ".page-toc", ".site-footer"):
            assert pg.evaluate(f"getComputedStyle(document.querySelector('{selector}')).display") == "none", f"{selector} should be hidden when printing"
        ctx.close()
        browser.close()
    assert not errors, f"Uncaught browser errors: {errors}"
    print("Chromium desktop/mobile smoke tests passed.")
finally:
    server.shutdown()
