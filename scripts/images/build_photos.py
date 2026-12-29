"""Crop and grade the photos named in src/content/photos.json. usage: build_photos.py WORKDIR   (WORKDIR/full/<NASA id>.jpg and WORKDIR/w19/<src>.jpg)"""
import json, sys
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps
Image.MAX_IMAGE_PIXELS = None; work = Path(sys.argv[1]); root = Path(__file__).resolve().parents[2]; out = root / "public/images/photos"; P = json.loads((root / "src/content/photos.json").read_text())
def save(im, f, kb):
    for q in (90, 82, 74, 66, 58, 50):  # best quality that stays under the size limit
        im.save(f, quality=q, method=6)
        if f.stat().st_size < kb * 1024: return


for slug, p in P.items():
    f = work / ("full/" + p["id"] + ".jpg" if "id" in p else "w19/" + p["src"] + ".jpg")
    if not f.exists(): print("MISSING", slug); continue
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    if "grade" in p: im = ImageEnhance.Color(ImageEnhance.Contrast(ImageOps.autocontrast(im, cutoff=.6)).enhance(p["grade"] - .15)).enhance(p["grade"])
    fx, fy = p.get("fx", .5), p.get("fy", .5); big = 2400 if im.width >= 2400 else im.width
    for name, w, h in ((slug, big, round(big * 9 / 16)), (slug + "-m", 1300, 731), (slug + "-p", 1300, 1950)):
        if name.endswith("-p") and im.height < 1950: w, h = round(im.height / 1.5), im.height
        c = ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(fx if name.endswith("-p") else .5, fy)); save(c, out / f"{name}.webp", 400 if name == slug else 290 if name.endswith("-p") else 150)
    print(slug, im.size, [(out / f"{slug}{s}.webp").stat().st_size // 1024 for s in ("", "-m", "-p")])
