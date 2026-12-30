"""Read pages with Tesseract and save the words. Skips families that are already saved."""

import argparse
import gzip
import json
import time
from multiprocessing import Pool

from common import RES, ROOT, truth
from PIL import Image
from split import SPLIT

from docdefer.ocr import dump, read


def one(pid):
    t = time.perf_counter()
    words = read(Image.open(ROOT / "pages" / f"{pid}.jpg"), ROOT / "models" / "tessdata")
    return {"id": pid, "seconds": round(time.perf_counter() - t, 2), "words": dump(words)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    (RES / "ocr").mkdir(parents=True, exist_ok=True)
    for fam in SPLIT[a.part]:
        out = RES / "ocr" / f"{fam}.jsonl.gz"
        if out.exists():
            continue
        with Pool(a.procs) as p:
            res = p.map(one, [r["id"] for r in truth([fam])], chunksize=1)
        with gzip.GzipFile(out, "wb", mtime=0) as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in res).encode())
        print(fam, len(res), sum(r["seconds"] for r in res) / len(res), flush=True)
