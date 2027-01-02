"""Apply the frozen weights and thresholds to one part and save every number that the report uses."""

import argparse
import json
from collections import defaultdict

import numpy as np
from calibrate import TARGETS, scores, wrong
from common import RES, rows

from docdefer.fields import FIELDS

BOOT = 10_000


def rate(a, b):
    return round(a / b, 5) if b else None


def interval(acc, bad, groups, seed=1):
    """95% intervals for error and coverage, resampling whole templates."""
    names, g = np.unique(groups, return_inverse=True)
    m = len(names)
    n, k, e = (np.bincount(g, weights=v, minlength=m) for v in (np.ones(len(g)), acc, acc & bad))
    pick = np.random.default_rng(seed).integers(0, m, (BOOT, m))
    N, K, E = n[pick].sum(1), k[pick].sum(1), e[pick].sum(1)
    err = np.where(K > 0, E / np.maximum(K, 1), 0)
    q = lambda v: [round(float(x), 5) for x in np.percentile(v, [2.5, 97.5])]  # noqa: E731
    return q(err), q(K / N)


def summary(R, acc, bad, deep=False):
    acc, bad = np.asarray(acc, bool), np.asarray(bad, bool)
    n, e = int(acc.sum()), int((acc & bad).sum())
    out = {
        "fields": len(R),
        "accepted": n,
        "errors": e,
        "error": rate(e, n),
        "coverage": rate(n, len(R)),
        "review": rate(len(R) - n, len(R)),
    }
    if deep:
        out["error_ci"], out["coverage_ci"] = interval(acc, bad, [r["template"] for r in R])
        for key in ("family", "quality", "kind", "field"):
            groups = defaultdict(list)
            for i, r in enumerate(R):
                groups[r[key]].append(i)
            out["by_" + key] = {k: summary([R[i] for i in ix], acc[ix], bad[ix]) for k, ix in sorted(groups.items())}
    return out


def regions(R, key):
    got = [r[key] for r in R if r["want"] is not None and not r["conflict"] and r[key]]
    ok = sum(1 for g in got if g[1] and g[0] >= 0.3)
    return {"fields": len(got), "right": rate(ok, len(got)), "iou50": rate(sum(g[0] >= 0.5 for g in got), len(got))}


def plain_all_cutoffs(calib, test, weights):
    """Use the loosest positive calibration cutoff with at most 2% error."""
    s = np.array(scores(calib, "docdefer", weights))
    wrong_calib = np.array(wrong(calib, "docdefer"))
    order = np.argsort(-s)
    order = order[s[order] > 0]
    ranked = s[order]
    counts = np.arange(1, len(order) + 1)
    errors = np.cumsum(wrong_calib[order])
    cutoffs = np.diff(ranked, append=0.0) != 0
    passing = ranked[cutoffs & (errors / counts <= 0.02)]

    test_scores = np.array(scores(test, "docdefer", weights))
    acc = test_scores >= passing[-1] if passing.size else np.zeros(len(test), bool)
    bad = np.array(wrong(test, "docdefer"))
    out = summary(test, acc, bad)
    out["error_ci"], out["coverage_ci"] = interval(acc, bad, [r["template"] for r in test])
    return out


def evaluate(R, cal):
    w, out = cal["weights"], {"methods": {}}
    for m in ("rules", "probability", "docdefer"):
        s, bad = np.array(scores(R, m, w)), wrong(R, m)
        if m != "docdefer":
            found = [bool(r["rules"]) if m == "rules" else bool(r["evidence"]["text"]) for r in R]
            out["methods"][("rules" if m == "rules" else "model") + "|all"] = summary(R, found, bad, True)
        for t in TARGETS:
            for how in ("careful", "plain"):
                th = cal["thresholds"][f"{m}|{t}|{how}"]["threshold"]
                acc = np.zeros(len(R), bool) if th is None else s >= th
                out["methods"][f"{m}|{t}|{how}"] = summary(R, acc, bad, True)
    acc = {}
    for k, name in (("model_right", "model"), ("rules_right", "rules")):
        acc[name] = {f: rate(sum(r[k] for r in R if r["field"] == f), sum(r["field"] == f for r in R)) for f in FIELDS}
        acc[name]["all"] = rate(sum(r[k] for r in R), len(R))
    out["exact_match"] = acc
    main = cal["thresholds"]["docdefer|0.02|careful"]["threshold"]
    s = np.array(scores(R, "docdefer", w))
    taken = [r for r, v in zip(R, s, strict=True) if main is not None and v >= main]
    out["region"] = {
        "final box": regions(R, "region"),
        "model box": regions(R, "model_region"),
        "rules box": regions(R, "rules_region"),
        "accepted, final box": regions(taken, "region"),
    }
    blocks = defaultdict(lambda: [0, 0])
    for r in R:
        for b in r["evidence"]["blocks"]:
            blocks[b][0] += 1
            blocks[b][1] += not r["model_right"]
    out["blocks"] = {k: {"fields": v[0], "were_wrong": v[1]} for k, v in blocks.items()}
    bad = np.array(wrong(R, "docdefer"))
    out["accepted_errors"] = [
        {k: r[k] for k in ("id", "field", "kind", "quality", "want")} | {"text": r["evidence"]["text"]}
        for r, v, b in zip(R, s, bad, strict=True)
        if main is not None and v >= main and b
    ]
    sure = [r for r in R if r["evidence"]["text"] and r["evidence"]["p_min"] >= 0.99]
    out["sure_but_wrong"] = {"fields": len(sure), "wrong": sum(not r["model_right"] for r in sure)}
    curve = []
    for m in ("probability", "docdefer"):
        s, bad = np.array(scores(R, m, w)), np.array(wrong(R, m))
        o = np.argsort(-s, kind="stable")
        o = o[s[o] > 0]
        e = np.cumsum(bad[o]) / np.arange(1, len(o) + 1)
        last = np.r_[s[o][1:] != s[o][:-1], True]  # only where a threshold can cut
        ix = np.flatnonzero(last)
        ix = ix[:: max(1, len(ix) // 250)]
        curve.append(
            {
                "method": m,
                "coverage": [round((i + 1) / len(R), 4) for i in ix.tolist()],
                "error": [round(float(e[i]), 5) for i in ix],
            }
        )
    out["curve"] = curve
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--part", default="test")
    a = ap.parse_args()
    R = rows(RES / "fields" / a.model / f"{a.part}.jsonl")
    cal = json.loads((RES / f"calibration-{a.model}.json").read_text("utf-8"))
    out = {"model": a.model, "part": a.part, "pages": len({r["id"] for r in R}), **evaluate(R, cal)}
    if a.part == "test":
        calib = rows(RES / "fields" / a.model / "calib.jsonl")
        out["methods"]["docdefer|0.02|plain_all"] = plain_all_cutoffs(calib, R, cal["weights"])
    path = RES / f"{a.part}-{a.model}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    for k, v in out["methods"].items():
        print(f"{k:28} error {v['error']}  coverage {v['coverage']}  ({v['errors']}/{v['accepted']})")
    print(out["exact_match"]["model"]["all"], out["exact_match"]["rules"]["all"], out["region"])
