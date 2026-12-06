"""Generate common static navigation/footer from two small templates.
Run with --check to verify the checked-in pages, without writing."""
from pathlib import Path
import argparse
import re
ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
header = (ROOT / "templates/header.txt").read_text(encoding="utf-8").strip()
footer = (ROOT / "templates/footer.txt").read_text(encoding="utf-8").strip()
drift = []
for path in sorted(ROOT.rglob("*.html")):
    if path.name == "404.html":
        continue
    rel = path.relative_to(ROOT)
    prefix = "../" * (len(rel.parts) - 1)
    values = {"prefix":prefix,"brand":"#main" if rel.as_posix()=="index.html" else prefix+"index.html","library_current":' aria-current="page"' if rel.as_posix()=="materials.html" else "","profile_current":' aria-current="page"' if rel.as_posix()=="profile.html" else ""}
    def render(template):
        for key,value in values.items():
            template=template.replace("{{"+key+"}}",value)
        return template
    source = path.read_text(encoding="utf-8")
    result, nh = re.subn(r"<header\b[^>]*>.*?</header>", lambda _:render(header), source, count=1, flags=re.S)
    result, nf = re.subn(r"<footer\b[^>]*>.*?</footer>", lambda _:render(footer), result, count=1, flags=re.S)
    if nh != 1 or nf != 1:
        raise SystemExit(f"Missing common layout: {rel}")
    if result != source:
        drift.append(rel.as_posix())
        if not args.check:
            path.write_text(result,encoding="utf-8")
if args.check and drift:
    raise SystemExit("Template drift: "+", ".join(drift)+"; run python scripts/sync_layout.py")
print("Shared layout "+("checked" if args.check else "synchronized")+f"; changed pages: {len(drift)}")
