"""Tesseract as a second, independent reader. Runs on the CPU."""

import math
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


@dataclass
class Word:
    text: str
    box: tuple  # left, top, right, bottom in pixels
    conf: float  # 0 to 100
    line: int
    flat: tuple = None  # the same box on the straightened page, where rows are level

    def __post_init__(self):
        self.flat = self.flat or self.box


def home() -> Path:
    return Path(os.environ.get("DOCDEFER_HOME", Path.home() / ".cache" / "docdefer"))


def flatten(image: Image.Image) -> Image.Image:
    """Divide by the paper colour around each point: removes shadows and grey paper."""
    g = image.convert("L")
    small = g.resize((max(1, g.width // 8), max(1, g.height // 8)))
    paper = small.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(6)).resize(g.size)
    a = np.asarray(g, np.float32) / np.maximum(np.asarray(paper, np.float32), 1)
    low = np.percentile(a, 0.5)
    a = (a - low) / max(1 - low, 0.05)
    return Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))


def skew(gray: Image.Image, limit: float = 8.0) -> float:
    """Degrees to turn the page so that text rows are level. Sharp rows give uneven row sums."""
    ink = Image.fromarray(255 - np.asarray(gray))
    ink.thumbnail((700, 700))

    def sharp(deg):
        rows = np.asarray(ink.rotate(deg, resample=Image.BILINEAR), np.float32).sum(1)
        return float(((rows[1:] - rows[:-1]) ** 2).sum())

    best = max(np.arange(-limit, limit + 0.1, 1.0), key=sharp)
    best = max(np.arange(best - 0.8, best + 0.9, 0.2), key=sharp)
    return float(best) if abs(best) >= 0.5 and sharp(best) > 1.1 * sharp(0) else 0.0


def _back(box, deg, size, turned):
    """A box on the turned page, moved back to the original page."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    pts = [(x - turned[0] / 2, y - turned[1] / 2) for x in (box[0], box[2]) for y in (box[1], box[3])]
    xs = [x * c - y * s + size[0] / 2 for x, y in pts]
    ys = [x * s + y * c + size[1] / 2 for x, y in pts]
    return tuple(round(v) for v in (min(xs), min(ys), max(xs), max(ys)))


def read(image, tessdata: Path | None = None, api=None) -> list[Word]:
    from tesserocr import PSM, RIL, PyTessBaseAPI

    own = api is None
    if own:
        api = PyTessBaseAPI(path=str(tessdata or home() / "tessdata"), lang="vie", psm=PSM.AUTO)
    try:
        page = flatten(image)
        deg = skew(page)
        if deg:
            page = page.rotate(deg, resample=Image.BICUBIC, expand=True, fillcolor=255)
        api.SetImage(page)
        api.SetSourceResolution(150)
        api.Recognize()
        out, line = [], -1
        it = api.GetIterator()
        if it is None:
            return []
        while True:
            if it.IsAtBeginningOf(RIL.TEXTLINE):
                line += 1
            try:
                text, box = it.GetUTF8Text(RIL.WORD), it.BoundingBox(RIL.WORD)
            except RuntimeError:  # an empty region has no text
                text, box = None, None
            if text and text.strip() and box:
                flat = tuple(box)
                box = _back(flat, deg, image.size, page.size) if deg else flat
                out.append(Word(text.strip(), box, it.Confidence(RIL.WORD), line, flat))
            if not it.Next(RIL.WORD):
                return out
    finally:
        if own:
            api.End()


def dump(words):
    return [[w.text, *w.box, round(w.conf, 1), w.line, *(w.flat if w.flat != w.box else ())] for w in words]


def load(rows):
    return [Word(r[0], tuple(r[1:5]), r[5], r[6], tuple(r[7:]) or None) for r in rows]
