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
        # Case-study navigation: built from the headings, sticky on wide screens, collapsible on small ones.
        case_page = "projects/multan-thermal-sharpening.html"
        for label, vp in [("desktop", desktop_vp), ("mobile", mobile_vp)]:
            ctx, pg = fresh(vp)
            pg.goto(base + case_page, wait_until="load")
            toc = pg.locator(".page-toc")
            expect(toc).to_be_visible()
            links = pg.locator(".page-toc a")
            assert links.count() >= 5, f"Too few contents links at {label}"
            assert pg.evaluate("[...document.querySelectorAll('.page-toc a')].every(a => document.getElementById(a.hash.slice(1)))"), "Contents link without a target heading"
            if label == "mobile":
                assert not pg.evaluate("document.querySelector('.page-toc details').open"), "Contents should start collapsed on small screens"
                pg.locator(".page-toc summary").click()
                expect(links.first).to_be_visible()
            else:
                assert pg.evaluate("document.querySelector('.page-toc details').open"), "Contents should be open on wide screens"
                pg.evaluate("window.scrollTo(0, 2500)")
                pg.wait_for_timeout(200)
                expect(toc).to_be_in_viewport()
            links.nth(2).click()
            pg.wait_for_timeout(300)
            header_bottom = pg.evaluate("document.querySelector('.site-header').getBoundingClientRect().bottom")
            target_top = pg.evaluate("document.getElementById(document.querySelectorAll('.page-toc a')[2].hash.slice(1)).getBoundingClientRect().top")
            assert target_top >= header_bottom - 1, f"Contents target hidden under the header at {label}"
            if label == "desktop":
                pg.wait_for_function("document.querySelectorAll('.page-toc a[aria-current]').length === 1", timeout=5000)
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
