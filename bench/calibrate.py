"""Weights from development pages, thresholds from calibration pages. Never opens the test part."""

import argparse
import json

import numpy as np
from common import RES, ROOT, rows

from docdefer import policy as P

TARGETS = [0.01, 0.02, 0.05]


def scores(R, method, weights):
    """The number each method uses to order fields. 0 means 'always to a person'."""
    if method == "rules":
        return [r["rules"]["conf"] if r["rules"] else 0.0 for r in R]
    if method == "probability":
        return [r["evidence"]["p_min"] if r["evidence"]["text"] else 0.0 for r in R]
    return [P.score(r["field"], r["evidence"], weights) for r in R]


def wrong(R, method):
    return [not r["rules_right" if method == "rules" else "model_right"] for r in R]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    a = ap.parse_args()
    dev, cal = (rows(RES / "fields" / a.model / f"{p}.jsonl") for p in ("dev", "calib"))
    use = [r for r in dev if not r["evidence"]["blocks"]]
    w = P.fit([P.features(r["field"], r["evidence"]) for r in use], [r["model_right"] for r in use])
    G = [r["template"] for r in cal]
    out = {"model": a.model, "weights": w, "features": P.NAMES_X, "thresholds": {}}
    for m in ("rules", "probability", "docdefer"):
        s, bad = scores(cal, m, w), wrong(cal, m)
        for t in TARGETS:
            for careful in (True, False):
                got = P.choose(s, bad, G, t, careful)
                key = f"{m}|{t}|{'careful' if careful else 'plain'}"
                out["thresholds"][key] = {**got, "fields": len(cal)}
                if got["threshold"] is None:
                    print(key, "accept nothing;", got["trail"][:1])
                else:
                    print(key, round(got["threshold"], 4), f"{got['accepted']}/{len(cal)}", got["errors"], "errors")
    (RES / f"calibration-{a.model}.json").write_text(json.dumps(out, indent=1), "utf-8")
    main = out["thresholds"]["docdefer|0.02|careful"]
    pol = {
        "model": a.model,
        "target": 0.02,
        "threshold": main["threshold"],
        "weights": w,
        "features": P.NAMES_X,
        "calibrated_on": sorted({r["family"] for r in cal}),
    }
    (ROOT / "docdefer" / "policy.json").write_text(json.dumps(pol, indent=1) + "\n", "utf-8")
    print("weights", dict(zip(["intercept", *P.NAMES_X], np.round(w, 2), strict=True)))
