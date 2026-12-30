"""Join model answers, OCR words and truth into one row per field: results/fields/<model>/<part>.jsonl"""

import argparse
import json
from multiprocessing import Pool

from common import RES, ROOT, rows, truth
from split import SPLIT

from docdefer import ocr, rules, vlm
from docdefer.evidence import collect
from docdefer.fields import FIELDS, normalize


def iou(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
    return w * h / (area - w * h)


def region(box, places):
    """Best overlap with a true box, and whether the centre falls inside a true box."""
    if not box or not places:
        return None
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    inside = any(p[0] <= x <= p[2] and p[1] <= y <= p[3] for p in places)
    return [round(max(iou(box, p) for p in places), 3), inside]


def one(job):
    t, raw, words = job
    words = ocr.load(words)
    ev = collect(vlm.parse(raw, t["size"]), words)
    ruled = rules.extract(words)
    out = []
    for f in FIELDS:
        if f not in t["values"]:
            continue
        want = normalize(f, t["values"][f])
        bad = f in t["conflict_fields"]
        r, e = ruled[f], ev[f]
        out.append(
            {
                "id": t["id"],
                "family": t["family"],
                "template": t["template"],
                "quality": t["quality"],
                "kind": t["conflict"] or t["kind"],
                "field": f,
                "want": want,
                "conflict": bad,
                "evidence": e,
                "model_right": not bad and e["value"] == want,
                "region": region(e["box"], t["boxes"].get(f)),
                "model_region": region(e.get("model_box"), t["boxes"].get(f)),
                "rules": r and {"value": r["value"], "conf": round(r["conf"], 3)},
                "rules_right": not bad and (r and r["value"]) == want,
                "rules_region": region(r and r["box"], t["boxes"].get(f)),
            }
        )
    return out


def run(part, model):
    T = truth(SPLIT[part])
    W = {r["id"]: r["words"] for f in SPLIT[part] for r in rows(RES / "ocr" / f"{f}.jsonl.gz")}
    V = {r["id"]: r for r in rows(RES / "vlm" / model / f"{part}.jsonl")}
    T = [t for t in T if t["id"] in V]
    with Pool(8) as p:
        res = p.map(one, [(t, V[t["id"]], W[t["id"]]) for t in T], chunksize=4)
    out = RES / "fields" / model / f"{part}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for x in res for r in x), "utf-8")
    print(part, model, len(T), "pages ->", out.relative_to(ROOT))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True)
    ap.add_argument("--model", required=True)
    a = ap.parse_args()
    run(a.part, a.model)
