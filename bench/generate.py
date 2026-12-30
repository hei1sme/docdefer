"""Make the synthetic pages and the truth file. Same seed, same pages (given the same fonts and browser)."""

import argparse
import hashlib
import io
import json
import math
import random
from pathlib import Path

import numpy as np
from content import make, truth
from layouts import GOODS_OF, PERSON_RATE, html, style
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright
from split import FAMILIES, PART_OF

ROOT = Path(__file__).resolve().parents[1]
QUALITY = [("clean", 0.4), ("blur", 0.125), ("tilt", 0.125), ("shadow", 0.125), ("contrast", 0.125), ("mix", 0.1)]
JS = """() => { const o = {}; for (const e of document.querySelectorAll('[data-f]')) {
  const b = e.getBoundingClientRect(); (o[e.dataset.f] ??= []).push([b.left, b.top, b.right, b.bottom]); }
  return o; }"""


def degrade(img: Image.Image, boxes: dict, quality: str, r: random.Random):
    """Returns the damaged picture and the boxes moved with it."""
    w, h = img.size
    if quality in ("tilt", "mix"):
        deg = r.choice([-1, 1]) * (r.uniform(2, 6) if quality == "tilt" else r.uniform(1, 3))
        img = img.rotate(deg, resample=Image.BICUBIC, expand=True, fillcolor=(196, 192, 186))
        nw, nh = img.size
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))

        def turn(b):
            pts = [(x - w / 2, y - h / 2) for x in (b[0], b[2]) for y in (b[1], b[3])]
            xs = [x * c + y * s + nw / 2 for x, y in pts]
            ys = [-x * s + y * c + nh / 2 for x, y in pts]
            return [min(xs), min(ys), max(xs), max(ys)]

        boxes = {f: [turn(b) for b in bs] for f, bs in boxes.items()}
        w, h = nw, nh
    a = np.asarray(img).astype(np.float32)
    if quality in ("shadow", "mix"):
        x, y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
        t = r.uniform(0, 2 * math.pi)
        edge = (x - 0.5) * math.cos(t) + (y - 0.5) * math.sin(t) + r.uniform(-0.2, 0.2)
        dark = r.uniform(0.35, 0.6) if quality == "shadow" else r.uniform(0.2, 0.4)
        a *= (1 - dark / (1 + np.exp(-edge * r.uniform(8, 25))))[..., None]
    if quality in ("contrast", "mix"):
        k = r.uniform(0.15, 0.3) if quality == "contrast" else r.uniform(0.5, 0.7)
        a = a * k + 200 * (1 - k)
    if quality == "mix":
        a += np.random.default_rng(r.randrange(2**31)).normal(0, 9, a.shape)
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    if quality in ("blur", "mix"):
        img = img.filter(ImageFilter.GaussianBlur(r.uniform(1.6, 2.6) if quality == "blur" else r.uniform(0.6, 1.2)))
    return img, boxes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="*", default=FAMILIES)
    ap.add_argument("--per-template", type=int, default=14)
    ap.add_argument("--out", type=Path, default=ROOT / "pages")
    a = ap.parse_args()
    a.out.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        tab = browser.new_page(viewport={"width": 1800, "height": 1800})
        for fam in a.families:
            rows = []
            for k in range(3):
                v = style(fam, k)
                for n in range(a.per_template):
                    pid = f"{fam}-{k}-{n:02d}"
                    r = random.Random(f"{pid}-v1")
                    d = make(r, GOODS_OF.get(fam, "goods"), PERSON_RATE.get(fam, 0.25))
                    page, size = html(fam, d, v)
                    tab.set_content(page)
                    raw = tab.locator("#page").screenshot()
                    img = Image.open(io.BytesIO(raw)).convert("RGB")
                    q = r.choices([x[0] for x in QUALITY], [x[1] for x in QUALITY])[0]
                    img, boxes = degrade(img, tab.evaluate(JS), q, r)
                    path = a.out / f"{pid}.jpg"
                    img.save(path, quality=60 if q == "mix" else 90)
                    rows.append(
                        {
                            "id": pid,
                            "family": fam,
                            "template": f"{fam}-{k}",
                            "part": PART_OF[fam],
                            "quality": q,
                            "size": list(img.size),
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                            **truth(d),
                            "boxes": {f: [[round(x, 1) for x in b] for b in bs] for f, bs in boxes.items()},
                        }
                    )
            out = ROOT / "data" / f"{fam}.jsonl"
            out.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), "utf-8")
            print(fam, len(rows), flush=True)
        browser.close()


if __name__ == "__main__":
    main()
