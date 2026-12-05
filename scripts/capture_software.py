"""Capture an actual public app in a fresh, unsigned-in browser context."""
import json
import os
from pathlib import Path
import sys
import time
from playwright.sync_api import sync_playwright
name, ref, url = sys.argv[1:4]
out = Path(os.environ.get("APP_PREVIEW_OUTPUT", "/tmp/app-previews"))
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("PORTFOLIO_CHROME") or None)
    for label, viewport in [("desktop", {"width":1280,"height":900}),("mobile", {"width":390,"height":844})]:
        ctx = browser.new_context(viewport=viewport, reduced_motion="reduce")
        # Only local app assets and required public map dependencies; block cloud APIs.
        def route(req):
            u=req.request.url
            if u.startswith(url) or (name=="multan-hotspot-dashboard" and any(u.startswith(prefix) for prefix in ("https://unpkg.com/leaflet@", "https://cdn.jsdelivr.net/npm/leaflet@", "https://server.arcgisonline.com/","https://services.arcgisonline.com/","https://tile.openstreetmap.org/","https://a.tile.openstreetmap.org/","https://b.tile.openstreetmap.org/","https://c.tile.openstreetmap.org/"))):
                req.continue_()
            else:
                req.abort()
        ctx.route("**/*",route)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        for attempt in range(30):
            try:
                page.goto(url,wait_until="domcontentloaded",timeout=15000)
                break
            except Exception:
                if attempt == 29:
                    raise
                time.sleep(1)
        if name=="multan-hotspot-dashboard":
            page.locator(".leaflet-container").wait_for(state="visible",timeout=30000)
            page.locator(".leaflet-overlay-pane svg path, .leaflet-marker-icon, .leaflet-overlay-pane canvas").first.wait_for(state="attached",timeout=30000)
        else:
            page.locator("#root").wait_for(state="visible",timeout=30000)
            page.wait_for_function("document.querySelector('#root')?.innerText.trim().length > 100",timeout=30000)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1200)
        body=page.locator("body").inner_text()
        assert len(body.strip())>100 and not errors, (name, errors, body[:300])
        page.screenshot(path=str(out / f"{name}-{label}.png"))
        (out / f"{name}-{label}.json").write_text(json.dumps({"source":name,"commit":ref,"viewport":viewport,"session":"fresh local unsigned-in browser","pageTitle":page.title(),"bodyExcerpt":body[:1000],"note":"Local preview, not verified production deployment. Cloud requests blocked; map base layer depends on public tile availability."},indent=2))
        ctx.close()
    browser.close()
