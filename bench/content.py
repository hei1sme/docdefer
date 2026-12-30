"""Invented invoice content. Nobody here exists: names are jokes, tax codes fail their own check digit."""

import random

from docdefer.vnum import to_words

ANIMALS = "Mèo Rùa Cá Kiến Vịt Ốc Cú Gấu Thỏ Nhím Cua Dế Sóc Voi Chuồn Bướm Ếch Cừu".split()
ACTIONS = [
    "Ngủ Trưa",
    "Đọc Sách",
    "Biết Bay",
    "Đi Bộ",
    "Uống Trà",
    "Vội Vàng",
    "Chạy Bền",
    "Thổi Sáo",
    "Nghĩ Ngợi",
    "Tập Yoga",
    "Quên Chìa Khóa",
    "Đếm Sao",
    "Trượt Tuyết",
    "Hát Rong",
    "Mơ Mộng",
    "Nhặt Nắng",
    "Đội Nón",
    "Gõ Phím",
]
SELLER_KIND = [
    "Công ty TNHH",
    "Công ty Cổ phần",
    "Công ty TNHH MTV",
    "Công ty TNHH Thương mại Dịch vụ",
    "Công ty CP Sản xuất",
    "Hợp tác xã",
    "Doanh nghiệp tư nhân",
]
BUYER_KIND = SELLER_KIND + ["Trường Tiểu học", "Câu lạc bộ", "Thư viện", "Văn phòng", "Quán cà phê"]
PEOPLE_A = ["Nguyễn Văn", "Trần Thị", "Lê Hữu", "Phạm Ngọc", "Đỗ Minh", "Vũ Thị", "Hoàng Đức"]
PEOPLE_B = ["Ví Dụ", "Mẫu", "Thử", "Giả Định", "Tưởng Tượng", "Nháp", "Minh Họa"]
STREETS = ["Ví Dụ", "Tưởng Tượng", "Mây Trắng", "Giả Lập", "Không Có Thật", "Cầu Vồng", "Lá Phong"]
WARDS = ["phường Mơ", "phường Mộng", "xã Thử Nghiệm", "phường Bản Mẫu", "xã Đầu Mây"]
GOODS = {
    "goods": [
        "Giấy in A4 70gsm",
        "Bút bi xanh",
        "Bìa hồ sơ",
        "Mực in đen",
        "Ghế xoay lưới",
        "Bàn gỗ ép",
        "Đèn bàn LED",
        "Bảng trắng 1,2m",
        "Kẹp giấy",
        "Ổ cắm 6 lỗ",
        "Chuột không dây",
        "Sổ tay bìa da",
    ],
    "food": [
        "Phở bò tái",
        "Bún chả",
        "Cơm gà xối mỡ",
        "Gỏi cuốn",
        "Trà đá",
        "Nước chanh",
        "Cà phê sữa",
        "Lẩu nấm",
        "Rau muống xào tỏi",
        "Chè đậu xanh",
        "Nem rán",
        "Bánh xèo",
    ],
    "service": [
        "Thiết kế nhận diện",
        "Viết nội dung trang web",
        "Dựng phim ngắn",
        "Chụp ảnh sản phẩm",
        "Bảo trì phần mềm",
        "Tư vấn thiết kế",
        "Dịch tài liệu",
        "Kiểm thử ứng dụng",
    ],
    "hotel": [
        "Tiền phòng đôi",
        "Tiền phòng đơn",
        "Giặt là",
        "Ăn sáng",
        "Đưa đón sân bay",
        "Nước suối minibar",
        "Thuê xe đạp",
    ],
    "pharmacy": [
        "Vitamin C 500mg",
        "Khẩu trang y tế",
        "Nước muối sinh lý",
        "Băng cá nhân",
        "Dầu gió",
        "Siro ho thảo dược",
        "Nhiệt kế điện tử",
        "Bông gòn",
    ],
    "transport": [
        "Cước vận chuyển nội tỉnh",
        "Phí bốc xếp",
        "Phí cầu đường",
        "Cước đường dài",
        "Phí lưu kho",
        "Đóng gói hàng dễ vỡ",
    ],
    "utility": ["Bậc 1", "Bậc 2", "Bậc 3", "Bậc 4"],
}
UNIT = ["cái", "hộp", "chiếc", "bộ", "gói", "lần"]
WEIGHTS = (31, 29, 23, 19, 17, 13, 7, 5, 3)
FIELDS = ["seller_name", "seller_tax_id", "invoice_no", "invoice_date", "buyer_name", "subtotal", "vat_amount", "total"]


def check_digit(nine: str) -> int:
    """The public check digit rule of Vietnamese tax codes."""
    return 10 - sum(int(a) * w for a, w in zip(nine, WEIGHTS, strict=True)) % 11


def fake_tax_id(r: random.Random) -> str:
    """Ten digits that break the check digit rule on purpose, so no real company can have them."""
    nine = "0" + str(r.randint(1, 3)) + "".join(str(r.randint(0, 9)) for _ in range(7))
    good = check_digit(nine)
    return nine + str(r.choice([x for x in range(10) if x != good]))


def company(r, kinds):
    return f"{r.choice(kinds)} {r.choice(ANIMALS)} {r.choice(ACTIONS)}"


def address(r):
    return f"Số {r.randint(1, 299)} đường {r.choice(STREETS)}, {r.choice(WARDS)}, tỉnh Giả Định"


def make(r: random.Random, goods: str, person_rate: float) -> dict:
    items = []
    names = r.sample(GOODS[goods], k=min(len(GOODS[goods]), r.randint(3, 7)))
    for n in names:
        qty = r.choice([1, 1, 2, 3, 4, 5, 10, 12, 20])
        price = r.choice([1000, 500, 5000]) * r.randint(5, 900)
        items.append([n, r.choice(UNIT), qty, price, qty * price])
    gross = sum(i[4] for i in items)
    discount = r.choice([0, 0, 0, round(gross * r.choice([5, 10]) / 100)])
    subtotal = gross - discount
    rate = r.choice([8, 8, 10, 5])
    vat = round(subtotal * rate / 100)
    total = subtotal + vat
    person = r.random() < person_rate
    d = {
        "seller_name": company(r, SELLER_KIND),
        "seller_tax_id": fake_tax_id(r),
        "seller_addr": address(r),
        "seller_phone": f"0900 000 {r.randint(0, 999):03d}",
        "bank": "".join(str(r.randint(0, 9)) for _ in range(12)),
        "buyer_name": f"{r.choice(PEOPLE_A)} {r.choice(PEOPLE_B)}" if person else company(r, BUYER_KIND),
        "buyer_tax_id": None if person else fake_tax_id(r),
        "buyer_addr": address(r),
        "invoice_no": str(r.randint(1, 99999)).zfill(r.choice([6, 7, 8])),
        "symbol": f"{r.choice('12')}C26T{r.choice('ABDEGHK')}{r.choice('ABDEGHK')}",
        "invoice_date": f"2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}",
        "due": f"2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}",
        "items": items,
        "gross": gross,
        "discount": discount,
        "subtotal": subtotal,
        "rate": rate,
        "vat_amount": vat,
        "total": total,
        "deposit": r.choice([0, 0, 0, round(total * 0.3, -3)]),
        "second_no": None,
        "words_value": total,
        "missing": [],
        "conflict": None,
        "kind": "normal",
    }
    d["deposit"] = int(d["deposit"])
    u = r.random()
    if u < 0.15:
        d["kind"] = "missing"
        options = ["seller_tax_id", "invoice_no", "invoice_date", "buyer_name", "subtotal", "vat_amount"]
        d["missing"] = r.sample(options, k=r.choice([1, 1, 2]))
    elif u < 0.30:
        d["kind"] = "conflict"
        d["conflict"] = r.choice(["sum", "words", "twice"])
        if d["conflict"] == "sum":
            step = r.choice([1000, 10000, 100000, 900])
            d["total"] += step * r.randint(1, 9)
            d["words_value"] = d["total"]
        elif d["conflict"] == "words":
            d["words_value"] = d["total"] + r.choice([-1, 1]) * r.choice([1000, 10000]) * r.randint(1, 4)
        else:
            n = d["invoice_no"]
            i = r.randrange(len(n) - 3, len(n))
            d["second_no"] = n[:i] + str((int(n[i]) + r.randint(1, 9)) % 10) + n[i + 1 :]
    w = to_words(abs(d["words_value"]))
    d["words"] = w[0].upper() + w[1:] + " đồng"
    return d


AFFECTED = {"sum": ["subtotal", "vat_amount", "total"], "words": ["total"], "twice": ["invoice_no"]}


def truth(d: dict) -> dict:
    """What a careful person would write down. Fields in `conflict_fields` have no right value."""
    return {
        "values": {f: None if f in d["missing"] else d[f] for f in FIELDS},
        "conflict_fields": AFFECTED.get(d["conflict"], []),
        "kind": d["kind"],
        "conflict": d["conflict"],
    }
