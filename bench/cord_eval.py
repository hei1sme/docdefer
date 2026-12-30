"""Public reference point: join answers, OCR and truth for the three amounts of CORD-v2 test receipts.

Nothing is tuned here. The result has the same shape as the other parts, so `evaluate.py --part cord` reads it.
"""

import argparse
import gzip
import json
import re
import time
from multiprocessing import Pool

from common import RES, ROOT, rows
from PIL import Image

from docdefer import ocr, rules, vlm
from docdefer.evidence import collect
from docdefer.fields import MONEY, normalize


def read(pid):
    t = time.perf_counter()
    words = ocr.read(Image.open(ROOT / "pages" / "cord" / f"{pid}.jpg"), ROOT / "models" / "tessdata")
    return {"id": pid, "seconds": round(time.perf_counter() - t, 2), "words": ocr.dump(words)}


def want(field, text):
    """The label as a number. Labels sometimes start with the currency."""
    return normalize(field, re.sub(r"^\s*(rp|idr)\.?\s*", "", text, flags=re.I)) if isinstance(text, str) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--ocr-only", action="store_true")
    a = ap.parse_args()
    truth = rows(ROOT / "data" / "cord.jsonl")
    saved = RES / "ocr" / "cord.jsonl.gz"
    if not saved.exists():
        with Pool(8) as p:
            res = p.map(read, [t["id"] for t in truth], chunksize=1)
        with gzip.GzipFile(saved, "wb", mtime=0) as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in res).encode())
    if a.ocr_only:
        return
    W = {r["id"]: ocr.load(r["words"]) for r in rows(saved)}
    V = {r["id"]: r for r in rows(RES / "vlm" / a.model / "cord.jsonl")}
    out, skipped = [], 0
    for t in truth:
        ev, ruled = collect(vlm.parse(V[t["id"]], t["size"]), W[t["id"]]), rules.extract(W[t["id"]])
        for f in MONEY:
            if t["values"][f] is not None and want(f, t["values"][f]) is None:
                skipped += 1  # the label itself is a list or not a whole amount
                continue
            w, r = want(f, t["values"][f]), ruled[f]
            out.append(
                {
                    "id": t["id"],
                    "family": "cord",
                    "template": t["id"],
                    "quality": "photo",
                    "field": f,
                    "want": w,
                    "kind": "missing" if w is None else "normal",
                    "conflict": False,
                    "evidence": ev[f],
                    "model_right": ev[f]["value"] == w,
                    "region": None,
                    "model_region": None,
                    "rules_region": None,
                    "rules": r and {"value": r["value"], "conf": round(r["conf"], 3)},
                    "rules_right": (r and r["value"]) == w,
                }
            )
    path = RES / "fields" / a.model / "cord.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), "utf-8")
    print(len(out), "fields,", skipped, "labels skipped")


if __name__ == "__main__":
    main()
