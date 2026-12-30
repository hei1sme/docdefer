"""Accept or pass to a person: a small logistic score and one threshold, chosen on calibration pages."""

import json
import math
from pathlib import Path

import numpy as np

from .fields import FIELDS, NAMES

NAMES_X = ["p_min", "p_mean", "ocr_exact", "ocr_sim", "box_sim", "rule_agrees", "rule_differs", "adds_up", "is_name"]


def features(field: str, e: dict) -> list[float]:
    def sure(p):  # 0 when the model is unsure, 1 when it is at least 99.99% sure; log scale
        return math.log(max(1 - p, 1e-4)) / math.log(1e-4)

    return [
        sure(e["p_min"]),
        sure(e["p_mean"]),
        float(e["ocr_sim"] == 1),
        e["ocr_sim"],
        e["box_sim"],
        float(e["rule"] == 1),
        float(e["rule"] == -1),
        float(e["adds"]),
        float(field in NAMES),
    ]


def fit(x, y, l2: float = 1.0, steps: int = 50):
    """Logistic regression by Newton steps. Returns intercept and weights."""
    x = np.c_[np.ones(len(x)), np.asarray(x, float)]
    y, w = np.asarray(y, float), np.zeros(x.shape[1])
    ridge = np.diag([1e-6] + [l2] * (x.shape[1] - 1))
    for _ in range(steps):
        p = 1 / (1 + np.exp(-x @ w))
        step = np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x + ridge, x.T @ (y - p) - ridge @ w)
        w += step
        if np.abs(step).max() < 1e-8:
            break
    return [round(float(v), 6) for v in w]


def score(field: str, e: dict, weights) -> float:
    """0 to 1. It orders the fields; it is not a promise about the error rate."""
    if e["blocks"]:
        return 0.0
    z = weights[0] + sum(a * b for a, b in zip(weights[1:], features(field, e), strict=True))
    return 1 / (1 + math.exp(-z))


def _beta_upper(k: int, n: int, conf: float) -> float:
    """One-sided Clopper-Pearson upper bound, by bisection on the binomial tail."""
    if n == 0 or k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    logs = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in range(k + 1)]
    for _ in range(60):
        p = (lo + hi) / 2
        tail = sum(math.exp(c + i * math.log(p) + (n - i) * math.log1p(-p)) for i, c in enumerate(logs))
        lo, hi = (p, hi) if tail > 1 - conf else (lo, p)
    return hi


T90 = {
    1: 3.078,
    2: 1.886,
    3: 1.638,
    4: 1.533,
    5: 1.476,
    6: 1.440,
    7: 1.415,
    8: 1.397,
    9: 1.383,
    10: 1.372,
    11: 1.363,
    12: 1.356,
    13: 1.350,
    14: 1.345,
    15: 1.341,
    20: 1.325,
    30: 1.310,
}


def choose(scores, wrong, groups, target: float, careful: bool = True) -> dict:
    """The loosest threshold that still passes, going from strict to loose.

    `wrong` marks the fields that would be an error if accepted. `groups` are the templates.
    Careful: upper bounds must pass, stop at the first failure. Plain: the error itself must pass.
    """
    s, w = np.asarray(scores, float), np.asarray(wrong, bool)
    names, g = np.unique(np.asarray(groups), return_inverse=True)
    good = {"threshold": None, "accepted": 0, "errors": 0}
    trail = []
    for cov in np.arange(0.20, 1.0001, 0.025):
        k = min(len(s), max(1, int(round(cov * len(s)))))
        t = float(np.sort(s)[::-1][k - 1])
        if t <= 0:
            break
        a = s >= t
        n, e = int(a.sum()), int((a & w).sum())
        loss = np.bincount(g, weights=a * (w - target), minlength=len(names))
        m = len(names)
        tq = T90.get(m - 1) or T90[max(d for d in T90 if d <= m - 1)]
        upper = float(loss.mean() + tq * loss.std(ddof=1) / math.sqrt(m))
        bound = _beta_upper(e, n, 0.90)
        ok = (bound <= target and upper <= 0) if careful else e / n <= target
        trail.append(
            {
                "threshold": t,
                "accepted": n,
                "errors": e,
                "upper": round(bound, 5),
                "template_upper": round(upper, 4),
                "ok": bool(ok),
            }
        )
        if ok:
            good = {"threshold": t, "accepted": n, "errors": e}
        elif careful:
            break
    return {**good, "trail": trail}


def load(path=None) -> dict:
    return json.loads(Path(path or Path(__file__).with_name("policy.json")).read_text("utf-8"))


def decide(evidence: dict, policy: dict) -> dict:
    """field -> evidence plus score, decision and reasons."""
    out, t = {}, policy["threshold"]
    for f in FIELDS:
        e = evidence[f]
        s = score(f, e, policy["weights"])
        why = list(e["blocks"])
        if not why and (t is None or s < t):
            if e["ocr_sim"] < 1:
                why.append("ocr_differs")
            if e["rule"] == -1:
                why.append("rule_differs")
            if e["p_min"] < 0.9:
                why.append("model_unsure")
            why = why or ["low_score"]
        out[f] = {**e, "score": round(s, 5), "decision": "review" if why else "accept", "reasons": why}
    return out
