"""Capture homepage previews of the two interactive research tools.

Each preview is a real, unedited capture of the rendered tool in a fresh,
signed-out local Chromium context with external network requests blocked. It
shows the default published state only; it is not a production measurement.

Requirements: pip install playwright==1.51.0 pillow, plus a Chromium browser
(set PORTFOLIO_CHROME to a system Chrome/Chromium executable if preferred).
Run from the repository root: python scripts/capture_tool_previews.py
"""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from io import BytesIO
from pathlib import Path
from threading import Thread
import hashlib
import json
import os

from PIL import Image
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "home"
OUT.mkdir(parents=True, exist_ok=True)

TARGETS = {
    "thermal-lab": {
        "page": "thermal-resolution-lab.html",
        "ready": ("#raster-status", "Published sample loaded"),
        "selector": ".raster-stage",
    },
    "heat-atlas": {
        "page": "heat-atlas.html",
        "ready": ("#atlas-status", "440 observations"),
        "selector": ".atlas-comparison",
    },
}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
manifest = {}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PORTFOLIO_CHROME") or None)
        context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
        page = context.new_page()
        for name, target in TARGETS.items():
            page.goto(base + target["page"], wait_until="load")
            expect(page.locator(target["ready"][0])).to_contain_text(target["ready"][1], timeout=10000)
            png = page.locator(target["selector"]).first.screenshot()
            with Image.open(BytesIO(png)) as image:
                image = image.convert("RGB")
                width, height = image.size
                path = OUT / f"{name}.webp"
                image.save(path, "WEBP", quality=90, method=6)
            data = path.read_bytes()
            manifest[name] = {
                "page": target["page"],
                "selector": target["selector"],
                "width": width,
                "height": height,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            print(f"{name}: {width}x{height}, {len(data)} bytes")
        context.close()
        browser.close()
finally:
    server.shutdown()

(OUT / "tool-previews.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
