"""Tesseract as a second, independent reader. Runs on the CPU."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Word:
    text: str
    box: tuple  # left, top, right, bottom in pixels
    conf: float  # 0 to 100
    line: int


def home() -> Path:
    return Path(os.environ.get("DOCDEFER_HOME", Path.home() / ".cache" / "docdefer"))


def read(image, tessdata: Path | None = None, api=None) -> list[Word]:
    from tesserocr import PSM, RIL, PyTessBaseAPI

    own = api is None
    if own:
        api = PyTessBaseAPI(path=str(tessdata or home() / "tessdata"), lang="vie", psm=PSM.AUTO)
    try:
        api.SetImage(image)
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
                out.append(Word(text.strip(), tuple(box), it.Confidence(RIL.WORD), line))
            if not it.Next(RIL.WORD):
                return out
    finally:
        if own:
            api.End()


def dump(words):
    return [[w.text, *w.box, round(w.conf, 1), w.line] for w in words]


def load(rows):
    return [Word(r[0], tuple(r[1:5]), r[5], r[6]) for r in rows]
