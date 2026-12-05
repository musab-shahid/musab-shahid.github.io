"""Regenerate the homepage-only preview from the original scientific figure."""
from pathlib import Path
import hashlib
from PIL import Image
root=Path(__file__).resolve().parents[1]
source=root/"assets/thermal-may-multan.png"
target=root/"assets/thermal-hero-preview.webp"
with Image.open(source) as im:
    im.thumbnail((1280,600))
    im.convert("RGB").save(target,format="WEBP",quality=91,method=6)
print(f"{source.stat().st_size} -> {target.stat().st_size} bytes")
print("SHA-256:",hashlib.sha256(target.read_bytes()).hexdigest())
