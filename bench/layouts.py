"""Twelve hand-written invoice skeletons. A template is one family with one fixed style."""

import random

FONTS = ["Liberation Sans", "Liberation Serif", "DejaVu Sans", "Ubuntu", "DejaVu Serif", "Liberation Mono"]
COLOURS = ["#0b4f8a", "#7a1f2b", "#1d6b3a", "#333333", "#5b2a86", "#a34a00"]
LABELS = {
    "seller": ["Đơn vị bán hàng", "Người bán", "Bên bán", "Đơn vị cung cấp"],
    "tax": ["Mã số thuế", "MST", "Mã số doanh nghiệp"],
    "no": ["Số", "Số hóa đơn", "Số HĐ", "Hóa đơn số"],
    "date": ["Ngày", "Ngày lập", "Ngày hóa đơn"],
    "buyer": ["Tên đơn vị mua", "Khách hàng", "Người mua hàng", "Bên mua", "Kính gửi"],
    "sub": ["Cộng tiền hàng", "Tạm tính", "Thành tiền trước thuế", "Tiền chưa thuế"],
    "vat": ["Tiền thuế GTGT", "Thuế VAT", "Thuế GTGT"],
    "total": ["Tổng cộng tiền thanh toán", "Tổng thanh toán", "Tổng tiền phải trả", "Thành tiền sau thuế"],
    "words": ["Số tiền viết bằng chữ", "Bằng chữ"],
}


def style(family: str, k: int) -> dict:
    r = random.Random(f"{family}-{k}-style-v1")
    return {
        "font": r.choice(FONTS), "colour": r.choice(COLOURS), "flip": r.random() < 0.5,
        "size": r.choice([19, 21, 23]), "money": r.choice(["dot", "comma", "dot_d", "dot_vnd", "space"]),
        "date": r.choice(["long", "slash", "dash", "dot"]), "colon": r.choice([":", ":", ""]),
        "foot_no": r.random() < 0.4, "show_words": r.random() < 0.6, "upper": r.random() < 0.3,
        "label": {key: r.choice(options) for key, options in LABELS.items()},
    }  # fmt: skip


class Page:
    """Helpers that print a value with a marker, so the browser can tell where it landed."""

    def __init__(self, d, v):
        self.d, self.v = d, v

    def money(self, n):
        k = self.v["money"]
        s = f"{n:,}"
        if k == "comma":
            return s
        s = s.replace(",", " " if k == "space" else ".")
        return s + {"dot_d": " đ", "dot_vnd": " VND"}.get(k, "")

    def day(self, iso):
        y, m, dd = iso.split("-")
        k = self.v["date"]
        if k == "long":
            return f"{dd} tháng {m} năm {y}"
        return {"slash": "/", "dash": "-", "dot": "."}[k].join([dd, m, y])

    def text(self, f):
        x = self.d[f]
        if f in ("subtotal", "vat_amount", "total"):
            return self.money(x)
        if f == "invoice_date":
            return self.day(x)
        if f == "seller_name" and self.v["upper"]:
            return x.upper()
        return x

    def val(self, f):
        return "" if f in self.d["missing"] else f'<span data-f="{f}">{self.text(f)}</span>'

    def lab(self, key):
        return self.v["label"][key] + self.v["colon"]

    def line(self, key, f, label=None, cls="ln"):
        """One 'label value' line. The label goes away with a missing value."""
        if f in self.d["missing"]:
            return ""
        return f'<div class="{cls}"><span class="l">{label or self.lab(key)}</span> <b>{self.val(f)}</b></div>'

    def plain(self, label, text, cls="ln"):
        return f'<div class="{cls}"><span class="l">{label}{self.v["colon"]}</span> <b>{text}</b></div>' if text else ""

    def items(self, head, cols="nuqpa"):
        d = self.d
        cell = {"i": lambda i, x: i + 1, "n": lambda i, x: x[0], "u": lambda i, x: x[1], "q": lambda i, x: x[2],
                "p": lambda i, x: self.money(x[3]), "a": lambda i, x: self.money(x[4])}  # fmt: skip
        right = "qpa"
        out = "<table class=items><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
        for i, x in enumerate(d["items"]):
            out += "<tr>" + "".join(f'<td class="{"r" if c in right else ""}">{cell[c](i, x)}</td>' for c in cols)
            out += "</tr>"
        return out + "</table>"

    def totals(self, cls="ln", vat_label=None, total_label=None, extra=True, sub_label=None):
        d = self.d
        out = ""
        if d["discount"] and extra:
            out += self.plain("Chiết khấu", self.money(d["discount"]), cls)
        out += self.line("sub", "subtotal", sub_label, cls)
        out += self.plain("Thuế suất", f"{d['rate']}%", cls) if self.v["flip"] else ""
        out += self.line("vat", "vat_amount", vat_label, cls)
        out += self.line("total", "total", total_label, cls + " grand")
        if d["deposit"] and extra:
            out += self.plain("Đã đặt cọc", self.money(d["deposit"]), cls)
            out += self.plain("Còn lại", self.money(d["total"] - d["deposit"]), cls)
        return out

    def words(self):
        if self.v["show_words"] or self.d["conflict"] == "words":
            return f'<div class="words"><span class="l">{self.lab("words")}</span> <i>{self.d["words"]}</i></div>'
        return ""

    def foot(self):
        d, no = self.d, ""
        if d["second_no"]:
            no = f"Hóa đơn số {d['second_no']} · "
        elif self.v["foot_no"] and "invoice_no" not in d["missing"]:
            no = f"Hóa đơn số {self.val('invoice_no')} · "
        return f'<div class="foot">{no}Trang 1/1 · Dữ liệu giả lập, không phải hóa đơn thật</div>'

    def sign(self):
        return ('<div class="sign"><div>Người mua hàng<br><small>(Ký, ghi rõ họ tên)</small></div>'
                "<div>Người bán hàng<br><small>(Ký, ghi rõ họ tên)</small></div></div>")  # fmt: skip


HEAD = ["Tên hàng hóa, dịch vụ", "ĐVT", "SL", "Đơn giá", "Thành tiền"]


def vat_classic(p):
    d = p.d
    top = (f'<div style="display:flex;justify-content:space-between"><div style="width:70%;text-align:center"><h1>HÓA ĐƠN GIÁ TRỊ '
           f'GIA TĂNG</h1>{p.line("date", "invoice_date", "Ngày")}</div><div>{p.plain("Ký hiệu", d["symbol"])}'
           f'{p.line("no", "invoice_no")}</div></div><hr>')  # fmt: skip
    seller = (p.line("seller", "seller_name") + p.line("tax", "seller_tax_id") + p.plain("Địa chỉ", d["seller_addr"])
              + p.plain("Số tài khoản", d["bank"]))  # fmt: skip
    buyer = (p.line("buyer", "buyer_name") + p.plain("Mã số thuế", d["buyer_tax_id"])
             + p.plain("Địa chỉ", d["buyer_addr"]))  # fmt: skip
    css = ".items td,.items th{border:1px solid #444} .t{text-align:right}"
    body = f'{top}{seller}<hr>{buyer}{p.items(["STT"] + HEAD, "inuqpa")}<div class=t>{p.totals()}</div>{p.words()}{p.sign()}'
    return css, body, (1240, 1754)


def letterhead(p):
    d = p.d
    left = (f'<div style="font-size:1.5em;color:var(--c)"><b>{p.val("seller_name")}</b></div>{p.plain("Đ/c", d["seller_addr"])}'
            f'{p.line("tax", "seller_tax_id")}{p.plain("ĐT", d["seller_phone"])}')  # fmt: skip
    right = f'<h2>HÓA ĐƠN</h2>{p.line("no", "invoice_no")}{p.line("date", "invoice_date")}'
    pair = [f"<div style='width:62%'>{left}</div>", f"<div>{right}</div>"]
    buyer = (f'<div style="margin:34px 0;padding:16px;background:#f1f1f1">{p.line("buyer", "buyer_name")}'
             f'{p.plain("Địa chỉ", d["buyer_addr"])}{p.plain("MST", d["buyer_tax_id"])}</div>')  # fmt: skip
    if p.v["flip"]:
        pair.reverse()
    css = ".items th{background:var(--c);color:#fff} .items td{border-bottom:1px solid #ccc}"
    body = (f'<div style="display:flex;justify-content:space-between;gap:30px">{"".join(pair)}</div>{buyer}'
            f'{p.items(HEAD)}<div style="margin-left:50%">{p.totals("kv")}</div>{p.words()}')  # fmt: skip
    return css, body, (1240, 1754)


def receipt(p):
    d = p.d
    body = (f'<div style="text-align:center"><b style="font-size:1.2em">{p.val("seller_name")}</b><br>{d["seller_addr"]}'
            f'{p.line("tax", "seller_tax_id")}<h2>HÓA ĐƠN BÁN LẺ</h2></div>{p.line("no", "invoice_no")}'
            f'{p.line("date", "invoice_date")}{p.line("buyer", "buyer_name")}<div class=dash></div>')  # fmt: skip
    for x in d["items"]:
        body += (f'<div>{x[0]}</div><div class=kv><span>{x[2]} x {p.money(x[3])}</span><b>{p.money(x[4])}</b></div>')
    body += f'<div class=dash></div>{p.totals("kv")}{p.words()}<p style="text-align:center">Cảm ơn quý khách!</p>'
    return ".dash{border-top:2px dashed #555;margin:12px 0}", body, (640, 0)


def bilingual_grid(p):
    d = p.d
    def two(vi, en, f=None, text=None):  # noqa: E306
        if f in d["missing"] or (f is None and not text):
            return ""
        return f'<td><span class="l">{vi} <i>({en})</i>:</span> <b>{p.val(f) if f else text}</b></td>'
    rows = [two("Người bán", "Seller", "seller_name") + two("Mã số thuế", "Tax code", "seller_tax_id"),
            two("Địa chỉ", "Address", None, d["seller_addr"]) + two("Điện thoại", "Tel", None, d["seller_phone"]),
            two("Người mua", "Buyer", "buyer_name") + two("Mã số thuế", "Tax code", None, d["buyer_tax_id"]),
            two("Số hóa đơn", "Invoice No.", "invoice_no") + two("Ngày", "Date", "invoice_date")]  # fmt: skip
    if p.v["flip"]:
        rows = rows[3:] + rows[:3]
    grid = "<table class=grid>" + "".join(f"<tr>{x}</tr>" for x in rows) + "</table>"
    heads = ["Tên hàng <i>(Description)</i>", "ĐVT <i>(Unit)</i>", "SL <i>(Qty)</i>", "Đơn giá <i>(Price)</i>",
             "Thành tiền <i>(Amount)</i>"]  # fmt: skip
    tot = p.totals("kv", "Tiền thuế GTGT <i>(VAT amount)</i>", "Tổng tiền thanh toán <i>(Total payment)</i>",
                   sub_label="Cộng tiền hàng <i>(Sub total)</i>")  # fmt: skip
    css = ".grid{width:100%;border-collapse:collapse;margin-bottom:26px}.grid td,.items td,.items th{border:1px solid #333;padding:9px}"
    body = f'<h1 style="text-align:center">HÓA ĐƠN / INVOICE</h1>{grid}{p.items(heads)}<div class=box>{tot}</div>{p.words()}{p.sign()}'
    return css, body, (1240, 1754)


def side_panel(p):
    d = p.d
    panel = (f'<div class=side><h2>Hóa đơn</h2><p>{p.line("no", "invoice_no", cls="st")}</p>{p.line("date", "invoice_date", cls="st")}'
             f'{p.plain("Hạn thanh toán", p.day(d["due"]), "st")}<br>{p.line("total", "total", cls="st big")}<br>'
             f'{p.plain("Tài khoản", d["bank"], "st")}</div>')  # fmt: skip
    main = (f'<div class=main><h2 style="color:var(--c)">{p.val("seller_name")}</h2>{p.line("tax", "seller_tax_id")}'
            f'{p.plain("Địa chỉ", d["seller_addr"])}<br>{p.line("buyer", "buyer_name")}{p.plain("Địa chỉ", d["buyer_addr"])}'
            f'{p.items(["Hạng mục", "SL", "Đơn giá", "Thành tiền"], "nqpa")}<div class=box>'
            f'{p.line("sub", "subtotal", cls="kv")}{p.line("vat", "vat_amount", cls="kv")}</div>{p.words()}</div>')  # fmt: skip
    css = (".wrap{display:flex;gap:34px;min-height:1500px}.side{width:300px;background:var(--c);color:#fff;padding:26px}"
           ".main{flex:1}.side .l{display:block;opacity:.85;font-size:.85em;color:#fff}.big b{font-size:1.35em}.st{margin:14px 0}"
           ".items td{border-bottom:1px solid #ddd}")  # fmt: skip
    pair = [panel, main][:: -1 if p.v["flip"] else 1]
    return css, f"<div class=wrap>{''.join(pair)}</div>", (1240, 1754)


def utility(p):
    d = p.d
    a, used = 1200 + d["total"] % 800, sum(x[2] for x in d["items"])
    head = (f'<div class=kv><div><b style="font-size:1.25em">{p.val("seller_name")}</b>{p.line("tax", "seller_tax_id")}</div>'
            f'<div style="text-align:right">{p.line("no", "invoice_no")}{p.line("date", "invoice_date", "Ngày phát hành")}</div></div>'
            f'<h1 style="background:var(--c);color:#fff;padding:12px">HÓA ĐƠN TIỀN ĐIỆN</h1>')  # fmt: skip
    cust = (f'<div class=cols><div>{p.line("buyer", "buyer_name", "Tên khách hàng")}{p.plain("Mã khách hàng", "PX" + d["bank"][:9])}'
            f'{p.plain("Địa chỉ sử dụng", d["buyer_addr"])}</div><div>{p.plain("Chỉ số cũ", a)}{p.plain("Chỉ số mới", a + used)}'
            f'{p.plain("Điện tiêu thụ (kWh)", used)}</div></div>')  # fmt: skip
    pay = (f'<div class=box>{p.totals("kv", "Thuế GTGT", "TỔNG CỘNG TIỀN THANH TOÁN", False, "Tiền điện chưa thuế")}</div>')
    note = p.plain("Hạn thanh toán", p.day(d["due"]))
    css = ".cols{display:flex;gap:50px;margin:20px 0}.items td,.items th{border:1px solid #999}"
    parts = [cust, p.items(["Bậc", "kWh", "Đơn giá", "Thành tiền"], "nqpa"), pay]
    if p.v["flip"]:
        parts = [cust, pay, parts[1]]
    return css, head + "".join(parts) + p.words() + note, (1240, 1500)


def hotel(p):
    d = p.d
    body = (f'<div style="text-align:center"><div style="font-size:1.6em;letter-spacing:2px">{p.val("seller_name")}</div>'
            f'{d["seller_addr"]} · {d["seller_phone"]}{p.line("tax", "seller_tax_id")}</div><hr><div class=cols><div>'
            f'{p.line("buyer", "buyer_name", "Tên khách")}{p.plain("Số phòng", 100 + int(d["bank"][:3]) % 800)}</div><div>'
            f'{p.line("no", "invoice_no", "Số hóa đơn")}{p.line("date", "invoice_date", "Ngày trả phòng")}</div></div>'
            f'{p.items(["Dịch vụ", "SL", "Đơn giá", "Thành tiền"], "nqpa")}<div style="margin-left:42%">{p.totals("kv")}</div>{p.words()}'
            f"{p.sign()}")  # fmt: skip
    css = ".cols{display:flex;justify-content:space-between;margin:22px 0}.items th{border-bottom:3px double #333}.items td{border-bottom:1px dotted #999}"
    return css, body, (1240, 1600)


def restaurant(p):
    d = p.d
    body = (f'<div style="text-align:center"><h2>{p.val("seller_name")}</h2>{d["seller_addr"]}<h1>PHIẾU THANH TOÁN KIÊM HÓA ĐƠN</h1></div>'
            f'<div class=kv>{p.plain("Bàn", int(d["bank"][:2]) % 40 + 1)}{p.line("no", "invoice_no")}</div>'
            f'<div class=kv>{p.line("date", "invoice_date")}{p.line("tax", "seller_tax_id")}</div>{p.line("buyer", "buyer_name", "Khách")}'
            f'{p.items(["Món", "SL", "Giá", "T.Tiền"], "nqpa")}{p.totals("kv")}{p.words()}')  # fmt: skip
    return ".items th{border-top:2px solid #333;border-bottom:2px solid #333}", body, (860, 0)


def landscape(p):
    d = p.d
    cols = [f'<div>{p.line("seller", "seller_name")}{p.line("tax", "seller_tax_id")}{p.plain("Địa chỉ", d["seller_addr"])}</div>',
            f'<div>{p.line("buyer", "buyer_name")}{p.plain("MST", d["buyer_tax_id"])}{p.plain("Địa chỉ", d["buyer_addr"])}</div>',
            f'<div>{p.line("no", "invoice_no")}{p.line("date", "invoice_date")}{p.plain("Số hợp đồng", "HD-" + d["bank"][:6])}</div>']  # fmt: skip
    if p.v["flip"]:
        cols = cols[2:] + cols[:2]
    d_ = p.totals("cell")
    css = (".cols{display:flex;gap:22px}.cols>div{flex:1;border:1px solid #888;padding:14px}.items td,.items th{border:1px solid #888}"
           ".strip{display:flex;margin-top:18px}.cell{flex:1;border:1px solid #888;padding:12px}.cell .l{display:block;font-size:.85em}")  # fmt: skip
    body = (f'<h1 style="color:var(--c)">HÓA ĐƠN THƯƠNG MẠI</h1><div class=cols>{"".join(cols)}</div>'
            f'{p.items(["STT"] + HEAD, "inuqpa")}<div class=strip>{d_}</div>{p.words()}')  # fmt: skip
    return css, body, (1754, 1240)


def freelance(p):
    d = p.d
    body = (f'<div class=kv><h1 style="color:var(--c)">Hóa đơn dịch vụ</h1><div>{p.line("no", "invoice_no")}</div></div>'
            f'<div class=box2>{p.line("total", "total", cls="huge")}{p.words()}</div><div class=cols><div>'
            f'{p.line("seller", "seller_name", "Từ")}{p.line("tax", "seller_tax_id")}{p.plain("Điện thoại", d["seller_phone"])}</div><div>'
            f'{p.line("buyer", "buyer_name", "Gửi đến")}{p.line("date", "invoice_date")}{p.plain("Hạn trả", p.day(d["due"]))}</div></div>'
            f'{p.items(["Công việc", "Số lượng", "Đơn giá", "Thành tiền"], "nqpa")}<div style="margin-left:45%">'
            f'{p.line("sub", "subtotal", cls="kv")}{p.line("vat", "vat_amount", cls="kv")}</div>'
            f'{p.plain("Chuyển khoản tới số", d["bank"])}')  # fmt: skip
    css = ".box2{border-left:8px solid var(--c);padding:18px;margin:26px 0}.huge b{font-size:1.7em}.cols{display:flex;gap:70px;margin-bottom:20px}.items td{border-bottom:1px solid #ddd}"
    return css, body, (1240, 1500)


def pharmacy(p):
    d = p.d
    body = (f'<div class=kv><div><b>{p.val("seller_name")}</b><br><small>{d["seller_addr"]}</small></div>'
            f'<div>{p.line("tax", "seller_tax_id")}{p.plain("Ký hiệu", d["symbol"])}{p.line("no", "invoice_no")}</div></div>'
            f'<h2 style="text-align:center">HÓA ĐƠN BÁN HÀNG</h2>{p.line("buyer", "buyer_name")}{p.plain("Địa chỉ", d["buyer_addr"])}'
            f'{p.items(["Tên thuốc, vật tư", "Đơn vị", "SL", "Đơn giá", "Thành tiền"])}{p.totals()}{p.words()}'
            f'<div style="text-align:right;margin-top:24px">{p.line("date", "invoice_date", "Ngày")}Người lập phiếu</div>')  # fmt: skip
    return ".items td,.items th{border:1px solid #777}", body, (1240, 1500)


def transport(p):
    d = p.d
    left = (f'{p.line("seller", "seller_name", "Đơn vị vận chuyển")}{p.line("tax", "seller_tax_id")}{p.plain("Hotline", d["seller_phone"])}'
            f'{p.plain("Biển số xe", "00X-" + d["bank"][:5])}')  # fmt: skip
    right = (f'{p.line("buyer", "buyer_name", "Người gửi hàng")}{p.plain("Nơi nhận", d["buyer_addr"])}'
             f'{p.line("date", "invoice_date", "Ngày vận chuyển")}{p.plain("Mã vận đơn", "VD" + d["bank"][:9])}')  # fmt: skip
    pair = [left, right][:: -1 if p.v["flip"] else 1]
    css = ".frame{border:3px solid var(--c);padding:26px}.cols{display:flex;gap:40px}.cols>div{flex:1}.items td,.items th{border-bottom:1px solid #aaa}"
    body = (f'<div class=frame><div class=kv><h1>HÓA ĐƠN CƯỚC VẬN CHUYỂN</h1><h2>{p.line("no", "invoice_no")}</h2></div>'
            f'<div class=cols><div>{pair[0]}</div><div>{pair[1]}</div></div>'
            f'{p.items(["Khoản mục", "Số lượng", "Đơn giá", "Thành tiền"], "nqpa")}<div class=cols><div>{p.words()}</div><div>'
            f'{p.totals("kv", sub_label="Cước chưa thuế", total_label="Tổng cước phải thu")}</div></div></div>')  # fmt: skip
    return css, body, (1240, 1500)


GOODS_OF = {"receipt": "goods", "restaurant": "food", "hotel": "hotel", "utility": "utility", "pharmacy": "pharmacy",
            "transport": "transport", "freelance": "service", "side_panel": "service"}  # fmt: skip
PERSON_RATE = {"utility": 0.8, "hotel": 0.7, "restaurant": 0.7, "receipt": 0.6, "pharmacy": 0.5}


def html(family: str, d: dict, v: dict):
    p = Page(d, v)
    css, body, size = globals()[family](p)
    base = (f"*{{box-sizing:border-box}}body{{margin:0;font-family:'{v['font']}';font-size:{v['size']}px;line-height:1.45;color:#161616;"
            f"--c:{v['colour']};background:#fff}}#page{{padding:56px;width:{size[0]}px;min-height:{size[1]}px;position:relative}}"
            "h1{font-size:1.7em;margin:.3em 0}h2{font-size:1.35em;margin:.3em 0}.l{color:#444}.items{width:100%;border-collapse:collapse;margin:24px 0}"
            ".items td,.items th{padding:9px 8px;text-align:left}.items td.r{text-align:right}.kv{display:flex;justify-content:space-between;gap:20px}"
            ".grand{font-size:1.12em}.words{margin:16px 0}.box{border:1px solid #888;padding:14px;margin:14px 0}"
            ".foot{margin-top:46px;font-size:.78em;color:#555;text-align:center}.sign{display:flex;justify-content:space-around;margin:50px 0 120px;text-align:center}")  # fmt: skip
    return f'<html><head><meta charset=utf-8><style>{base}{css}</style></head><body><div id=page>{body}{p.foot()}</div></body></html>', size
