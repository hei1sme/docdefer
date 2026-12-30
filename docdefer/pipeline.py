"""One page in, eight decided fields out."""

import time
from pathlib import Path

from PIL import Image, ImageOps

from . import ocr, vlm
from .evidence import collect
from .policy import decide, load

MAX_SIDE = 1754  # an A4 page at 150 dots per inch, the size used in the tests


def open_page(source) -> Image.Image:
    img = ImageOps.exif_transpose(Image.open(source)).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return img


def extract(image: Image.Image, url: str, policy: dict | None = None, tessdata: Path | None = None) -> dict:
    t0 = time.perf_counter()
    words = ocr.read(image, tessdata)
    t1 = time.perf_counter()
    raw = vlm.ask(image, url)
    t2 = time.perf_counter()
    fields = decide(collect(vlm.parse(raw, image.size), words), policy or load())
    return {
        "size": list(image.size),
        "fields": fields,
        "seconds": {"ocr": round(t1 - t0, 2), "model": round(t2 - t1, 2),
                    "rest": round(time.perf_counter() - t2, 2)},
    }  # fmt: skip
