"""Build the small homepage study thumbnails from the unchanged original figures.

Each thumbnail is a downscaled WebP of a figure that already appears on the
matching study page. Originals are never modified or cropped; thumbnails are
contained (not cropped) by the page layout so scientific figures stay intact.

Run from the repository root with Pillow installed: python scripts/build_thumbnails.py
Pass --check to verify the thumbnails exist and are smaller than their sources.
"""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "home"
WIDTH = 960
SOURCES = {
    "heat-screening": "assets/relative_screening_maps.png",
    "drought": "assets/drought-events.png",
    "monsoon": "assets/monsoon-rainfall_by_year.png",
    "uhi": "assets/uhi-seasonal_surface_temperature.png",
}

parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()

manifest = {}
if not args.check:
    from PIL import Image
for name, source in SOURCES.items():
    src = ROOT / source
    target = OUT / f"{name}.webp"
    if args.check:
        assert target.is_file(), f"Missing thumbnail: {target.name}"
        assert target.stat().st_size < src.stat().st_size, f"Thumbnail not smaller: {target.name}"
        continue
    OUT.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as image:
        image = image.convert("RGB")
        height = round(image.height * WIDTH / image.width)
        image = image.resize((WIDTH, height), Image.LANCZOS)
        image.save(target, "WEBP", quality=88, method=6)
    data = target.read_bytes()
    manifest[name] = {
        "source": source,
        "file": f"assets/home/{name}.webp",
        "width": WIDTH,
        "height": height,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "sourceBytes": src.stat().st_size,
    }

if args.check:
    print("Homepage thumbnails present.")
else:
    (OUT / "thumbnails.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for name, item in manifest.items():
        print(f"{name}: {item['width']}x{item['height']}, {item['bytes']} bytes (source {item['sourceBytes']})")
