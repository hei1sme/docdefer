"""The eight fields, how to read them and when two values are the same."""

import re
import unicodedata

FIELDS = ["seller_name", "seller_tax_id", "invoice_no", "invoice_date", "buyer_name", "subtotal",
          "vat_amount", "total"]  # fmt: skip
MONEY = ("subtotal", "vat_amount", "total")
NAMES = ("seller_name", "buyer_name")
LABEL_VI = {
    "seller_name": "Tên người bán", "seller_tax_id": "Mã số thuế người bán", "invoice_no": "Số hóa đơn",
    "invoice_date": "Ngày hóa đơn", "buyer_name": "Tên người mua", "subtotal": "Tiền trước thuế",
    "vat_amount": "Tiền thuế GTGT", "total": "Tổng thanh toán",
}  # fmt: skip

_DATE = [
    re.compile(r"(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})", re.I),
    re.compile(r"(?<!\d)(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{4})(?!\d)"),
]


def money(text) -> int | None:
    """'1.234.567 đ' -> 1234567. Dong have no decimals, so every separator splits thousands."""
    t = re.sub(r"(vn[đd]|đồng|[đd₫])\.?\s*$", "", str(text).strip().lower()).strip()
    if not re.fullmatch(r"\d{1,3}([.,\s]\d{3})*|\d+", t):
        return None
    return int(re.sub(r"\D", "", t))


def date(text) -> str | None:
    for rx in _DATE:
        m = rx.search(str(text))
        if m:
            d, mth, y = map(int, m.groups())
            if 1 <= d <= 31 and 1 <= mth <= 12 and 2000 <= y <= 2100:
                return f"{y}-{mth:02d}-{d:02d}"
    m = re.fullmatch(r"\s*(\d{4})-(\d\d)-(\d\d)\s*", str(text))
    return m.group(0).strip() if m else None


def tax_id(text) -> str | None:
    t = re.sub(r"[\s.]", "", str(text))
    return t if re.fullmatch(r"\d{10}(-?\d{3})?", t) else None


def invoice_no(text) -> str | None:
    t = re.sub(r"\s", "", str(text)).upper()
    return t if re.fullmatch(r"[A-Z0-9/\-]*\d[A-Z0-9/\-]*", t) else None


def name(text) -> str | None:
    t = unicodedata.normalize("NFC", str(text)).casefold()
    t = re.sub(r"\s+", " ", t).strip(" .,:;-|")
    return t if re.search(r"[^\W\d_]{2}", t) else None


def normalize(field: str, text):
    """The value in a form that can be compared, or None when the text is not legal for the field."""
    if text is None or str(text).strip() == "":
        return None
    if field in MONEY:
        return money(text)
    return {"seller_tax_id": tax_id, "invoice_no": invoice_no, "invoice_date": date}.get(field, name)(text)
