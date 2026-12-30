"""Paths and small readers shared by the bench scripts."""

import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def rows(path):
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def truth(families):
    return [r for f in families for r in rows(ROOT / "data" / f"{f}.jsonl")]
