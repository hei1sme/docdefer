"""The simple baseline: find a label in the OCR text, take the value next to it.

It is also one of the witnesses that docdefer asks before it accepts a value from the model.
"""

import re
import unicodedata

from .fields import MONEY, NAMES, normalize

LABELS = {
    "seller_name": r"(don vi ban( hang)?|nguoi ban( hang)?|ben ban|don vi cung cap|nha cung cap)",
    "seller_tax_id": r"(ma so thue|mst|ma so doanh nghiep|ma so dn)",
    "invoice_no": r"(so hoa don|hoa don so|so hd|invoice no\.?|^so|\bso(?=\s*[:.]?\s*\d{5}))",
    "invoice_date": r"(ngay( [a-z]+){0,2}?)(?=\W*(\(date\))?\W*\d)",
    "buyer_name": r"(ten don vi mua|nguoi mua( hang)?|ben mua|khach hang|kinh gui|ten khach( hang)?|^khach)",
    "subtotal": r"(cong tien hang|tam tinh|truoc thue|chua thue)",
    "vat_amount": r"(tien thue( gtgt)?|thue vat|thue gtgt)",
    "total": r"(tong cong( tien thanh toan)?|tong( so)? tien( thanh toan| phai tra)?|tong thanh toan|sau thue)",
}
RX = {f: re.compile(p) for f, p in LABELS.items()}
STOP = re.compile(r"^(mst|ma so|dia chi|dien thoai|sdt|so tai khoan|ngay|so hoa don|ky hieu|so phong)")
COMPANY = re.compile(r"^(cong ty|hop tac xa|doanh nghiep|ho kinh doanh|cua hang)")


def plain(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def lines_of(words):
    out = {}
    for w in words:
        out.setdefault(w.line, []).append(w)
    return list(out.values())


def box_of(words):
    return (
        min(w.box[0] for w in words),
        min(w.box[1] for w in words),
        max(w.box[2] for w in words),
        max(w.box[3] for w in words),
    )


def _height(w):
    return max(8, w.flat[3] - w.flat[1])


def right_of(words, last, gap):
    """Words on the same visual row, to the right of `last`, until a wide gap."""
    h, mid = _height(last), (last.flat[1] + last.flat[3]) / 2
    row = [
        w for w in words if w.flat[0] >= last.flat[2] - 2 and abs((w.flat[1] + w.flat[3]) / 2 - mid) < 0.7 * max(h, 16)
    ]
    row.sort(key=lambda w: w.flat[0])
    out, x, gloss = [], last.flat[2], bool(row) and row[0].text.startswith("(")
    for w in row:
        if w.flat[0] - x > gap * max(h, 16):
            break
        out.append(w)
        x = w.flat[2]
        if gloss:  # the gap after an English gloss such as "(Sub total)" may be wide too
            gloss = not re.search(r"\)\W*$", w.text)
            continue
        gap = min(gap, 2.5)
    return out


def _legal_prefix(field, words):
    """Longest run of words, from the left, that is legal for the field."""
    while words and not re.search(r"\w", words[0].text):
        words = words[1:]
    if words and words[0].text.startswith("("):  # an English gloss such as (Seller)
        while words and not re.search(r"\)\W*$", words[0].text):
            words = words[1:]
        words = words[1:]
        while words and not re.search(r"\w", words[0].text):
            words = words[1:]
    if field in NAMES:
        for i in range(1, len(words)):
            if STOP.match(plain(" ".join(w.text for w in words[i : i + 3]))):
                words = words[:i]
                break
        text = " ".join(w.text for w in words)
        return words if words and normalize(field, text) and not text.startswith("(") else []
    for n in range(min(len(words), 7), 0, -1):
        text = " ".join(w.text for w in words[:n]).strip(" :.,;|")
        v = normalize(field, text)
        if v is not None and not (field in MONEY and v < 1000):
            if field == "invoice_no" and (n > 1 or sum(c.isdigit() for c in text) < 4):
                continue
            return words[:n]
    return []


def label_hits(words, field):
    """Every place where a label of the field is printed, with the value found next to it."""
    hits = []
    for line in lines_of(words):
        text, start = "", []
        for w in line:
            start.append(len(text))
            text += plain(w.text) + " "
        for m in RX[field].finditer(text):
            i = max(k for k, s in enumerate(start) if s < m.end())
            last = line[i]
            value = _legal_prefix(field, right_of(words, last, 60 if field in MONEY else 8))
            if not value:
                below = [
                    w
                    for w in words
                    if last.flat[3] - 4 <= w.flat[1] <= last.flat[3] + 2.2 * _height(last)
                    and w.flat[2] > line[0].flat[0]
                    and w.flat[0] < last.flat[2] + 6 * _height(last)
                ]
                value = _legal_prefix(field, sorted(below, key=lambda w: w.flat[0]))
            if value:
                hits.append((last, value))
    return hits


def extract(words) -> dict:
    """field -> {text, value, box, conf} or None."""
    out = {}
    for f in LABELS:
        hits = label_hits(words, f)
        if f == "total" and hits:
            hits.sort(key=lambda h: -normalize(f, " ".join(w.text for w in h[1]).strip(" :.,;|")))
        if f == "seller_name" and not hits:
            for line in sorted(lines_of(words), key=lambda ln: ln[0].flat[1]):
                if COMPANY.match(plain(" ".join(w.text for w in line))):
                    hits = [(line[0], line)]
                    break
        if not hits:
            out[f] = None
            continue
        value = hits[0][1]
        text = " ".join(w.text for w in value).strip(" :.,;|")
        out[f] = {
            "text": text,
            "value": normalize(f, text),
            "box": box_of(value),
            "conf": min(w.conf for w in value) / 100,
        }
    return out
