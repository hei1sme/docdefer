"""Independent evidence for each value that the model gave: does anything else on the page agree?"""

import re
from difflib import SequenceMatcher

from . import rules
from .fields import FIELDS, MONEY, NAMES, normalize

_NUM = {
    "khong": 0,
    "mot": 1,
    "hai": 2,
    "ba": 3,
    "bon": 4,
    "tu": 4,
    "nam": 5,
    "lam": 5,
    "sau": 6,
    "bay": 7,
    "tam": 8,
    "chin": 9,
}
_SCALE = {"nghin": 10**3, "ngan": 10**3, "trieu": 10**6, "ty": 10**9, "ti": 10**9}
_VOCAB = [*_NUM, *_SCALE, "tram", "muoi", "le", "linh"]


def words_to_number(text: str) -> int | None:
    """'Hai triệu ba trăm nghìn đồng' -> 2300000. None when a word is not understood."""
    toks = re.findall(r"[a-z]+", rules.plain(text))
    if "dong" in toks:
        toks = toks[: toks.index("dong")]
    total = part = 0
    digit = None
    for t in toks:
        if t not in _VOCAB:
            near = [v for v in _VOCAB if len(t) > 2 and SequenceMatcher(None, t, v).ratio() >= 0.75]
            if len(near) != 1:
                return None
            t = near[0]
        if t in _NUM:
            if digit is not None:
                return None
            digit = _NUM[t]
        elif t == "tram":
            part, digit = part + (digit or 0) * 100, None
        elif t == "muoi":
            part, digit = part + (1 if digit is None else digit) * 10, None
        elif t in _SCALE:
            total, part, digit = total + (part + (digit or 0)) * _SCALE[t], 0, None
    return total + part + (digit or 0) if toks else None


def amount_in_words(words) -> int | None:
    """The amount written in words on the page, if OCR can read it."""
    lines = rules.lines_of(words)
    for i, line in enumerate(lines):
        text = " ".join(w.text for w in line)
        p = rules.plain(text)
        k = p.find("bang chu")
        if k < 0:
            continue
        tail = p[k + 8 :]
        for nxt in lines[i + 1 : i + 3]:
            if re.search(r"\bdong\b", tail):
                break
            tail += " " + rules.plain(" ".join(w.text for w in nxt))
        if re.search(r"\bdong\b", tail):
            return words_to_number(tail)
    return None


def _key(field, text):
    if field in NAMES:
        return normalize(field, text) or ""
    if field == "invoice_no":
        return re.sub(r"[^A-Z0-9]", "", text.upper())
    return re.sub(r"\D", "", text)


def _near(a, b):
    ax, ay, bx, by = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5


def _gap(a, b):
    """Empty space between two boxes. Rows count much more than columns."""
    dx, dy = max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0)
    return ((0.05 * dx) ** 2 + dy * dy) ** 0.5


def find(words, field, text, near_box):
    """The run of OCR words most like `text`: (similarity 0 to 1, box, lowest OCR confidence, OCR text).

    Between equal runs, the one closest to the model's own box wins.
    """
    want, n = _key(field, text), len(text.split())
    best = (0.0, None, 0.0, "")
    if not want:
        return best
    order = sorted(words, key=lambda w: (w.line, w.flat[0]))
    dist = float("inf")
    for i in range(len(order)):
        for m in range(max(1, n - 1), n + 3):
            run = order[i : i + m]
            if len(run) < m or run[-1].line - run[0].line > 1:
                break
            if not _key(field, run[0].text) or not _key(field, run[-1].text):
                continue  # a label or a currency sign at the end is not part of the value
            have = _key(field, " ".join(w.text for w in run))
            if not have or abs(len(have) - len(want)) > max(2, len(want) // 3):
                continue
            sm = SequenceMatcher(None, want, have, autojunk=False)
            if sm.quick_ratio() < best[0]:
                continue
            s = 1.0 if have == want else min(sm.ratio(), 0.99)
            box = rules.box_of(run)
            d = _near(box, near_box)
            if s > best[0] + 1e-9 or (abs(s - best[0]) < 1e-9 and d < dist):
                best, dist = (s, box, min(w.conf for w in run) / 100, " ".join(w.text for w in run)), d
    return best


def at_box(words, field, text, box):
    """How much the OCR text inside the model's own box looks like the value."""
    pad = max(6, 0.3 * (box[3] - box[1]))
    inside = [
        w
        for w in words
        if box[0] - pad <= (w.box[0] + w.box[2]) / 2 <= box[2] + pad
        and box[1] - pad <= (w.box[1] + w.box[3]) / 2 <= box[3] + pad
    ]
    want, have = _key(field, text), _key(field, " ".join(w.text for w in inside))
    return SequenceMatcher(None, want, have, autojunk=False).ratio() if want and have else 0.0


def collect(model: dict, words) -> dict:
    """field -> all evidence. `blocks` names the reasons that always send a field to a person."""
    ruled = rules.extract(words)
    val = {f: normalize(f, model[f]["text"]) if model[f] else None for f in FIELDS}
    sub, vat, tot = (val[f] for f in MONEY)
    adds = None if None in (sub, vat, tot) else abs(sub + vat - tot) <= 1
    spelled = amount_in_words(words)
    numbers = {
        normalize("invoice_no", " ".join(w.text for w in h[1]).strip(" :.,;|"))
        for h in rules.label_hits(words, "invoice_no")
    }
    out = {}
    for f in FIELDS:
        if model[f] is None:
            out[f] = {"text": None, "value": None, "box": None, "blocks": ["not_found"]}
            continue
        g = model[f]
        sim, box, conf, read = find(words, f, g["text"], g["box"])
        r = ruled[f] and ruled[f]["value"]
        blocks = []
        if val[f] is None:
            blocks.append("format")
        if f in MONEY and adds is False:
            blocks.append("sum")
        if f == "total" and spelled is not None and tot is not None and spelled != tot:
            blocks.append("words")
        if f == "invoice_no" and len(numbers - {None}) > 1:
            blocks.append("twice")
        out[f] = {
            "text": g["text"],
            "value": val[f],
            "model_box": g["box"],
            "box": tuple(box) if sim >= 0.8 else g["box"],
            "box_from": "ocr" if sim >= 0.8 else "model",
            "p_min": g["p_min"],
            "p_mean": g["p_mean"],
            "ocr_sim": round(sim, 4),
            "ocr_conf": round(conf, 3),
            "ocr_text": read.strip(" :.,;|"),
            "box_sim": round(at_box(words, f, g["text"], g["box"]), 4),
            "rule": 0 if r is None else (1 if r == val[f] else -1),
            "adds": int(f in MONEY and adds is True),
            "words": int(f == "total" and spelled == tot),
            "blocks": blocks,
        }
    tax, seller, buyer = (out[f]["box"] for f in ("seller_tax_id", "seller_name", "buyer_name"))
    if tax and seller and buyer and _gap(tax, buyer) < _gap(tax, seller):
        out["seller_tax_id"]["blocks"].append("other_party")
    return out
