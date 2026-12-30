import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from docdefer import evidence, policy, rules, vlm
from docdefer.fields import FIELDS, normalize
from docdefer.ocr import Word, dump, load, skew
from docdefer.vnum import to_words


@pytest.mark.parametrize(
    "field,text,want",
    [
        ("total", "1.234.567 đ", 1234567),
        ("total", "1,234,567 VND", 1234567),
        ("total", "71 251 950", 71251950),
        ("total", "8%", None),
        ("total", "12a", None),
        ("invoice_date", "05 tháng 03 năm 2026", "2026-03-05"),
        ("invoice_date", "5/3/2026", "2026-03-05"),
        ("invoice_date", "35/03/2026", None),
        ("seller_tax_id", "0312 345 678", "0312345678"),
        ("seller_tax_id", "031234567", None),
        ("invoice_no", "0001234", "0001234"),
        ("invoice_no", "abc", None),
        ("seller_name", " CÔNG TY  Mèo Ngủ. ", "công ty mèo ngủ"),
        ("buyer_name", None, None),
    ],
)
def test_normalize(field, text, want):
    assert normalize(field, text) == want


def test_marks_matter_in_names():
    assert normalize("buyer_name", "Mèo Ngủ") != normalize("buyer_name", "Mèo Ngũ")


def test_number_words_go_both_ways():
    assert to_words(1_250_015) == "một triệu hai trăm năm mươi nghìn không trăm mười lăm"
    for n in [21, 105, 1_000_000, 48_147_540, 999_999_999, 2_000_005]:
        assert evidence.words_to_number(to_words(n) + " đồng") == n
    assert evidence.words_to_number("xyz đồng") is None


def line(texts, y, line_no, x=50):
    out = []
    for t in texts.split():
        w = 12 * len(t)
        out.append(Word(t, (x, y, x + w, y + 20), 95.0, line_no))
        x += w + 10
    return out


def words_of(total="1.100.000", spelled="Một triệu một trăm nghìn đồng", second=None):
    rows = [
        "Người bán: Công ty TNHH Mèo Ngủ Trưa",
        "Mã số thuế: 0312345678",
        "Số hóa đơn: 0001234",
        "Ngày: 05/03/2026",
        "Khách hàng: Trần Thị Ví Dụ",
        "Cộng tiền hàng: 1.000.000",
        "Thuế GTGT: 100.000",
        f"Tổng thanh toán: {total}",
        f"Bằng chữ: {spelled}",
    ]
    if second:
        rows.append(f"Hóa đơn số {second}")
    return [w for i, r in enumerate(rows) for w in line(r, 40 + 40 * i, i)]


def model_of(**change):
    v = {
        "seller_name": "Công ty TNHH Mèo Ngủ Trưa",
        "seller_tax_id": "0312345678",
        "invoice_no": "0001234",
        "invoice_date": "05/03/2026",
        "buyer_name": "Trần Thị Ví Dụ",
        "subtotal": "1.000.000",
        "vat_amount": "100.000",
        "total": "1.100.000",
    } | change
    return {f: v[f] and {"text": v[f], "box": (50, 50, 300, 70), "p_min": 0.99995, "p_mean": 0.99995} for f in FIELDS}


def test_rules_read_a_plain_page():
    got = rules.extract(words_of())
    for f, m in model_of().items():
        assert got[f]["value"] == normalize(f, m["text"]), f


def test_agreeing_page_has_no_blocks_and_ocr_boxes():
    ev = evidence.collect(model_of(), words_of())
    assert all(not e["blocks"] and e["box_from"] == "ocr" and e["ocr_sim"] == 1 for e in ev.values())
    assert ev["invoice_date"]["box"][0] > 100  # the box starts at the value, not at its label
    assert ev["total"]["words"] == 1 and ev["total"]["adds"] == 1


def test_contradictions_are_blocked():
    ev = evidence.collect(model_of(total="1.200.000"), words_of(total="1.200.000"))
    assert {"sum", "words"} <= set(ev["total"]["blocks"]) and ev["subtotal"]["blocks"] == ["sum"]
    ev = evidence.collect(model_of(), words_of(second="0001239"))
    assert ev["invoice_no"]["blocks"] == ["twice"]
    ev = evidence.collect(model_of(buyer_name=None, seller_tax_id="031234"), words_of())
    assert ev["buyer_name"]["blocks"] == ["not_found"] and "format" in ev["seller_tax_id"]["blocks"]


def test_tax_code_of_the_buyer_is_noticed():
    rows = [
        "Người bán: Công ty TNHH Mèo Ngủ Trưa",
        "Số hóa đơn: 0001234",
        "Khách hàng: Trần Thị Ví Dụ",
        "MST: 0312345678",
    ]
    ws = [w for i, r in enumerate(rows) for w in line(r, 40 + 60 * i, i)]
    ev = evidence.collect(model_of(), ws)
    assert ev["seller_tax_id"]["blocks"] == ["other_party"]


def test_blocked_fields_are_never_accepted():
    ev = evidence.collect(model_of(total="1.200.000", buyer_name=None), words_of(total="1.200.000"))
    pol = {"weights": [100.0] + [0.0] * len(policy.NAMES_X), "threshold": 1e-9}
    got = policy.decide(ev, pol)
    assert {f for f in FIELDS if got[f]["decision"] == "review"} == {"subtotal", "vat_amount", "total", "buyer_name"}
    assert all(e["decision"] == "review" for e in policy.decide(ev, pol | {"threshold": None}).values())


def test_clopper_pearson():
    assert policy._beta_upper(0, 100, 0.9) == pytest.approx(1 - 0.1 ** (1 / 100), abs=1e-6)
    assert policy._beta_upper(5, 100, 0.95) == pytest.approx(0.10225, abs=1e-4)


def test_threshold_is_careful():
    r = np.random.default_rng(0)
    s = np.linspace(0.999, 0.001, 1200)
    wrong = np.r_[np.zeros(700, bool), r.random(500) < 0.4]
    groups = np.arange(1200) % 12
    got = policy.choose(s, wrong, groups, 0.02)
    a = s >= got["threshold"]
    assert (a & wrong).sum() / a.sum() < 0.02 and 600 <= a.sum() <= 760
    plain = policy.choose(s, wrong, groups, 0.02, careful=False)
    assert plain["threshold"] <= got["threshold"]
    assert policy.choose(s, np.ones(1200, bool), groups, 0.02)["threshold"] is None


def test_fit_learns_a_direction():
    x = np.random.default_rng(1).normal(size=(500, 2))
    w = policy.fit(x, x[:, 0] > 0)
    assert w[1] > 1 and abs(w[2]) < 0.5


def test_parse_links_probabilities_to_the_right_value():
    toks = [['{"seller_name":', 0.0], ["null", 0.0]]
    for f in FIELDS[1:-1]:
        toks.append([f',"{f}":null', 0.0])
    toks += [[',"total":{"text":"', 0.0], ["1.", -0.1], ["100", -2.0], ['","', 0.0], ['box":[100,200,300,250]}}', -9.0]]
    raw = {"text": "".join(t for t, _ in toks), "tokens": toks}
    got = vlm.parse(raw, (1000, 2000))
    assert got["seller_name"] is None and got["total"]["text"] == "1.100"
    assert got["total"]["box"] == (100, 400, 300, 500)
    assert got["total"]["p_min"] == pytest.approx(np.exp(-2.0), abs=1e-4)
    word = '{"total": {"text": "null", "box": [1, 1, 1, 1]}}'
    assert vlm.parse({"text": word, "tokens": [[word, 0.0]]}, (10, 10))["total"] is None
    assert vlm.parse({"text": "{broken", "tokens": []}, (10, 10)) == dict.fromkeys(FIELDS)


def test_skew_and_saved_words():
    img = Image.new("L", (900, 1200), 255)
    d = ImageDraw.Draw(img)
    for y in range(100, 1100, 40):
        d.rectangle((80, y, 800, y + 12), fill=0)
    assert skew(img) == 0
    assert skew(img.rotate(3, fillcolor=255)) == pytest.approx(-3, abs=0.4)
    w = [Word("a", (1, 2, 3, 4), 90.0, 0), Word("b", (1, 2, 3, 4), 90.0, 1, (5, 6, 7, 8))]
    assert load(json.loads(json.dumps(dump(w)))) == w


def test_shipped_policy_matches_the_code():
    p = policy.load()
    assert p["features"] == policy.NAMES_X and len(p["weights"]) == len(policy.NAMES_X) + 1
    assert Path(policy.__file__).with_name("static").joinpath("index.html").exists()
