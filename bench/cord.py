"""Prepare the public reference point: CORD-v2 test receipts (CC BY 4.0, naver-clova-ix), three amounts.

Only the ids and the three amounts are kept in this repository; the photos are not.
"""

import io
import json

import pyarrow.parquet as pq
from common import ROOT
from PIL import Image, ImageOps

KEYS = {"subtotal": ("sub_total", "subtotal_price"), "vat_amount": ("sub_total", "tax_price"),
        "total": ("total", "total_price")}  # fmt: skip


def get(d, k):
    return d.get(k) if isinstance(d, dict) else None


if __name__ == "__main__":
    out = []
    (ROOT / "pages" / "cord").mkdir(parents=True, exist_ok=True)
    for i, r in enumerate(pq.read_table(ROOT / "models" / "cord" / "test.parquet").to_pylist()):
        gt = json.loads(r["ground_truth"])["gt_parse"]
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(r["image"]["bytes"]))).convert("RGB")
        img.thumbnail((1240, 1754))
        img.save(ROOT / "pages" / "cord" / f"cord-test-{i:03d}.jpg", quality=92)
        values = {f: get(gt.get(a), b) for f, (a, b) in KEYS.items()}
        out.append({"id": f"cord-test-{i:03d}", "size": list(img.size), "values": values})
    text = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out)
    (ROOT / "data" / "cord.jsonl").write_text(text, "utf-8")
    print(len(out), "receipts;", {f: sum(isinstance(x["values"][f], str) for x in out) for f in KEYS})
