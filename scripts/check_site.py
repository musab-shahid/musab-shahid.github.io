"""Offline site structure and scientific-data integrity checks."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import base64
import hashlib
import json
import math
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
errors = []
def require(condition, message):
    if not condition:
        errors.append(message)

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.ids = set()
        self.links = []
        self.title = ""
        self.in_title = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            require(a["id"] not in self.ids, f"{self.path}: duplicate id {a['id']}")
            self.ids.add(a["id"])
        for key in ("href", "src"):
            if a.get(key):
                self.links.append(a[key])
        if tag == "title":
            self.in_title = True
        if tag == "img":
            require("alt" in a, f"{self.path}: image without alt")
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
    def handle_data(self, data):
        if self.in_title:
            self.title += data
    handle_startendtag = handle_starttag

pages = {}
for path in sorted(ROOT.rglob("*.html")):
    page = Page(path)
    page.feed(path.read_text(encoding="utf-8"))
    pages[path.resolve()] = page
    require(bool(page.title.strip()), f"{path}: missing title")
    require("main" in page.ids, f"{path}: missing main target")
    if path.name != "404.html":
        require("main-navigation" in page.ids, f"{path}: missing shared navigation")
for path, page in pages.items():
    for link in page.links:
        parsed = urlsplit(link)
        if parsed.scheme or parsed.netloc:
            continue
        local = unquote(parsed.path)
        dest = ((ROOT / local.lstrip("/")) if local.startswith("/") else (path.parent / local if local else path)).resolve()
        if dest.is_dir():
            dest = dest / "index.html"
        require(dest.is_file(), f"{path}: missing {link}")
        if parsed.fragment and dest in pages:
            require(unquote(parsed.fragment) in pages[dest].ids, f"{path}: missing anchor {link}")
titles = json.loads((ROOT / "project-titles.json").read_text())
for item in titles["research"] + titles["software"]:
    page = pages.get((ROOT / "projects" / (item["slug"] + ".html")).resolve())
    require(page is not None and item["title"] in page.title, f"Formal title changed: {item['slug']}")

raw = json.loads((ROOT / "assets/maps.json").read_text())
atlas = json.loads((ROOT / "assets/atlas-observations.json").read_text())
require(len(atlas["records"]) == 88, "Expected 88 areas")
require(len({r["id"] for r in atlas["records"]}) == 88, "Duplicate atlas IDs")
require(len(atlas["years"]) == 5, "Expected 5 years")
for year in atlas["years"]:
    original = {r["path"]: r for r in raw[year]}
    require(len(original) == 88, f"Expected 88 geometries in {year}")
    for record in atlas["records"]:
        source = original.get(record["path"])
        observation = record["observations"][year]
        require(source is not None and all(observation[k] == source[k] for k in ("lst", "score", "category")), f"Atlas mismatch {record['id']} {year}")

sample = json.loads((ROOT / "assets/thermal-sample.json").read_text())
def unpack(record):
    data = base64.b64decode(record["data"], validate=True)
    require(len(data) == 4 * record["width"] * record["height"], "Unexpected raster length")
    return struct.unpack("<" + "f" * (len(data) // 4), data)
coarse = unpack(sample["coarse"])
fine = unpack(sample["fine"])
require(len(coarse) == 441 and len(fine) == 35721, "Unexpected thermal sample geometry")
require(sample["coarse"]["tie"] == sample["fine"]["tie"], "Raster tie point mismatch")
if len(coarse) == 441 and len(fine) == 35721:
    maximum = 0.0
    for row in range(21):
        for col in range(21):
            values = [fine[(row*9+y)*189+col*9+x] for y in range(9) for x in range(9)]
            require(all(math.isfinite(v) and v != -9999 for v in values), "Invalid fine cell")
            maximum = max(maximum, abs(sum(values)/81 - coarse[row*21+col]))
    require(maximum < 0.00002, "Thermal parent-mean discrepancy")
    require(abs(maximum - sample["sample"]["maxMeanDifferenceK"]) < 1e-10, "Sample diagnostics mismatch")

# Verify reviewed screenshot derivatives and catalogue invariants.
import hashlib
preview_dir = ROOT / "assets/software"
manifest = json.loads((preview_dir / "previews.json").read_text(encoding="utf-8"))
require(len(manifest["files"]) == 6, "Expected six application previews")
for item in manifest["files"]:
    raw = (preview_dir / item["file"]).read_bytes()
    require(len(raw) == item["bytes"] and hashlib.sha256(raw).hexdigest() == item["sha256"], f"Screenshot mismatch: {item['file']}")
catalogue = json.loads((ROOT / "assets/research-catalogue.json").read_text(encoding="utf-8"))
require(len(catalogue["projects"]) == 5, "Expected five catalogue studies")
require(sum(len(p["resources"]) for p in catalogue["projects"]) == 27, "Expected 27 catalogue resources")
for project in catalogue["projects"]:
    require(len(project["sourceCommit"]) == 40, "Missing source snapshot")
    for item in project["resources"]:
        if not urlsplit(item["url"]).scheme:
            require((ROOT / item["url"]).is_file(), f"Missing catalogue resource {item['url']}")

# Verify homepage thumbnails and real tool captures against their recorded hashes.
for manifest_name in ("thumbnails.json", "tool-previews.json"):
    home_manifest = json.loads((ROOT / "assets/home" / manifest_name).read_text(encoding="utf-8"))
    for key, item in home_manifest.items():
        target = ROOT / "assets/home" / (key + ".webp")
        require(target.is_file(), f"Missing homepage asset: {target.name}")
        if target.is_file():
            data = target.read_bytes()
            require(len(data) == item["bytes"] and hashlib.sha256(data).hexdigest() == item["sha256"], f"Homepage asset changed without regenerating: {target.name}")
        if "source" in item:
            require((ROOT / item["source"]).is_file(), f"Thumbnail source missing: {item['source']}")
for font in ("dm-sans-latin-400-normal", "dm-sans-latin-500-normal", "dm-sans-latin-600-normal", "dm-sans-latin-700-normal", "libre-caslon-display-latin-400-normal"):
    require((ROOT / "assets/fonts" / (font + ".woff2")).is_file(), f"Missing self-hosted font: {font}")
require("fonts.googleapis.com" not in (ROOT / "style.css").read_text(encoding="utf-8"), "Stylesheet should not load fonts from a third party")

# Labels use sentence case without index numerals; internal link text has no trailing arrow.
import re as _re
for path, page in pages.items():
    text = path.read_text(encoding="utf-8")
    for label in _re.findall(r'<p class="eyebrow"[^>]*>([^<]*)</p>', text):
        require(not (label == label.upper() and any(ch.isalpha() for ch in label)), f"{path.name}: all-caps label '{label}'")
        require(not _re.match(r"\d\d / ", label), f"{path.name}: index numeral in label '{label}'")
    require(not _re.search(r"<a\b[^>]*>[^<]*? \u2192</a>", text), f"{path.name}: trailing arrow in link text")

# Case studies with a contents list keep permanent section IDs in the HTML, not only in script.
class SectionHeadings(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.case_main, self.headings = [], False, []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main" and "case-main" in (a.get("class") or "").split():
            self.case_main = True
        if tag == "h2" and self.case_main and self.stack[-2:] == ["main", "section"]:
            self.headings.append(a.get("id"))
        if tag not in self.VOID:
            self.stack.append(tag)
    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
contents_pages = 0
for path in sorted(ROOT.rglob("*.html")):
    parser = SectionHeadings()
    parser.feed(path.read_text(encoding="utf-8"))
    if len(parser.headings) >= 5:
        contents_pages += 1
        missing = parser.headings.count(None)
        require(missing == 0, f"{path.relative_to(ROOT)}: {missing} contents heading(s) without a permanent id")
require(contents_pages >= 7, f"Expected at least seven pages with a contents list, found {contents_pages}")

# Focused WCAG 2.x text-contrast checks, not a whole-site accessibility audit.
import re
css = (ROOT / "style.css").read_text(encoding="utf-8")
tokens = dict(re.findall(r"--([a-z-]+)\s*:\s*(#[0-9a-fA-F]{6})\b", css))
def luminance(hexcolor):
    srgb = [int(hexcolor[i:i+2], 16)/255 for i in (1,3,5)]
    lin = [v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in srgb]
    return sum(w*v for w,v in zip((0.2126,0.7152,0.0722), lin))
def contrast(a,b):
    l1,l2=sorted((luminance(a),luminance(b)))
    return (l2+0.05)/(l1+0.05)
for fg,bg in [(tokens["ink"],tokens["paper"]),(tokens["muted"],tokens["paper"]),(tokens["muted"],"#e8ebe2"),(tokens["teal-text"],tokens["paper"]),(tokens["teal-text"],"#e8ebe2"),("#ffffff",tokens["ink"]),(tokens["paper"],tokens["ink"]),("#d9ddd2",tokens["ink"]),(tokens["ink"],tokens["surface"])]:
    result=contrast(fg,bg)
    require(result >= 4.5, f"Text contrast {fg} on {bg}: {result:.2f}:1")
    print(f"Palette contrast {fg} on {bg}: {result:.2f}:1")

# The homepage uses a verified smaller derivative; retain the original scientific figure.
preview=(ROOT / "assets/thermal-hero-preview.webp").read_bytes()
require(len(preview)==109380 and hashlib.sha256(preview).hexdigest()=="2552e8f92f2efffd24d35e0abb9e4fedbf0bbb65e23ea3d6bb6e011abccd2ac2", "Homepage figure preview changed; regenerate and update its provenance")
require(len(preview) < (ROOT / "assets/thermal-may-multan.png").stat().st_size, "Homepage preview should be smaller than source")

# Keep the archived release citation consistent across the public research entry points.
thermal_release = next(p["release"] for p in catalogue["projects"] if p["project"] == "multan-thermal-sharpening")
require(thermal_release["version"] == "1.0.0" and thermal_release["sourceCommit"] == "52a7bf74959b518b4abc80508b9efcfb59e1b608", "Thermal release identity mismatch")
require(thermal_release["doiUrl"] == "https://doi.org/" + thermal_release["doi"], "DOI URL mismatch")
for path in ("index.html","profile.html","materials.html","projects/multan-thermal-sharpening.html","thermal-resolution-lab.html","research-software.html"):
    require(thermal_release["doiUrl"] in pages[(ROOT/path).resolve()].links, f"Missing archived release link: {path}")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"Passed structural checks for {len(pages)} pages, 440 atlas observations and 441 thermal footprints.")
