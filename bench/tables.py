"""Write results/TABLES.md, the figure and the marked blocks of the README and the report from the saved result files.

No number in those tables is typed by hand; `--check` fails when a file is out of date.
"""

import argparse
import json
import re
import statistics as st
import sys

from common import RES, ROOT, rows

from docdefer.fields import FIELDS, MONEY
from docdefer.fields import NAMES as NAME_FIELDS

NAMES = {
    "rules|all": "OCR and rules, accept everything found",
    "rules|0.02|careful": "OCR and rules, threshold on OCR confidence",
    "model|all": "Vision model, accept everything found",
    "probability|0.02|careful": "Vision model, threshold on its own probability",
    "docdefer|0.02|careful": "**docdefer**",
    "docdefer|0.02|plain": "docdefer, plain threshold",
}


def pct(x, d=1):
    return "–" if x is None else f"{100 * x:.{d}f}%"


def ci(v, d=1):
    return f"{100 * v[0]:.{d}f} to {100 * v[1]:.{d}f}"


def load(name):
    return json.loads((RES / name).read_text("utf-8"))


def table(head, body):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|"]
    return "\n".join(out + ["| " + " | ".join(map(str, r)) + " |" for r in body])


def methods(t):
    body = []
    for k, name in NAMES.items():
        m = t["methods"][k]
        if m["accepted"]:
            row = [name, pct(m["coverage"]), pct(m["error"]), ci(m["error_ci"]), f"{m['errors']} of {m['accepted']}"]
        else:
            row = [name, "0%", "–", "–", "accepts nothing"]
        body.append(row)
    head = ["Method", "Fields accepted", "Error among accepted", "95% interval", "Wrong"]
    return table(head, body)


def targets(t):
    body = []
    for x in ("0.01", "0.02", "0.05"):
        for how in ("careful", "plain"):
            m = t["methods"][f"docdefer|{x}|{how}"]
            body.append(
                [
                    f"{pct(float(x), 0)}, {how}",
                    pct(m["coverage"]),
                    pct(m["error"]),
                    ci(m["error_ci"]) if m["accepted"] else "–",
                    f"{m['errors']} of {m['accepted']}",
                ]
            )
    return table(["Target and rule", "Fields accepted", "Error among accepted", "95% interval", "Wrong"], body)


def split(t, key, first):
    d, a = t["methods"]["docdefer|0.02|careful"]["by_" + key], t["methods"]["model|all"]["by_" + key]
    body = [
        [
            k,
            d[k]["fields"],
            pct(a[k]["error"]),
            pct(d[k]["coverage"]),
            pct(d[k]["error"]),
            f"{d[k]['errors']} of {d[k]['accepted']}",
        ]
        for k in d
    ]
    head = [first, "Fields", "Error, accept everything", "docdefer accepts", "Error among accepted", "Wrong"]
    return table(head, body)


def exact(t):
    e = t["exact_match"]
    return table(
        ["Field", "OCR and rules", "Vision model"],
        [[f if f == "all" else f"`{f}`", pct(e["rules"][f]), pct(e["model"][f])] for f in e["model"]],
    )


def region(t):
    return table(
        ["Box", "Values", "Right region", "IoU at least 0.5"],
        [[k, v["fields"], pct(v["right"]), pct(v["iou50"])] for k, v in t["region"].items()],
    )


def blocks(t):
    say = {
        "not_found": "the model found nothing",
        "format": "illegal format",
        "sum": "amounts do not add up",
        "words": "amount in words differs",
        "twice": "two invoice numbers",
        "other_party": "tax code closer to the buyer",
    }
    return table(
        ["Hard reason", "Fields sent to a person", "Really wrong or contradictory"],
        [[say[k], v["fields"], v["were_wrong"]] for k, v in t["blocks"].items()],
    )


def cost(model):
    V = [r for p in ("dev", "calib", "test") for r in rows(RES / "vlm" / model / f"{p}.jsonl")]
    s = sorted(r["seconds"] for r in V)
    o = sorted(r["seconds"] for f in (RES / "ocr").glob("*.jsonl.gz") if "cord" not in f.name for r in rows(f))
    use = [r["vram_now"] - r["vram_before"] for r in V]
    return table(
        ["Step", "Median", "95th percentile"],
        [
            ["Vision model, seconds per page", f"{st.median(s):.1f}", f"{s[int(0.95 * len(s))]:.1f}"],
            [
                "OCR on one CPU core, seconds per page (8 at a time)",
                f"{st.median(o):.1f}",
                f"{o[int(0.95 * len(o))]:.1f}",
            ],
            ["GPU memory used by the model, MB", f"{st.median(use):.0f}", f"{max(use):.0f} (highest)"],
        ],
    )


def errors(t):
    if not t["accepted_errors"]:
        return "No accepted field was wrong."
    say = {"sum": "contradiction: sum", "words": "contradiction: words", "twice": "contradiction: two numbers"}
    return table(
        ["Page", "Field", "Accepted", "Right", "Page kind", "Quality"],
        [
            [
                e["id"],
                f"`{e['field']}`",
                e["text"],
                "none is right"
                if e["kind"] in say
                and e["field"]
                in {"sum": ("subtotal", "vat_amount", "total"), "words": ("total",), "twice": ("invoice_no",)}[
                    e["kind"]
                ]
                else e["want"],
                say.get(e["kind"], e["kind"]),
                e["quality"],
            ]
            for e in t["accepted_errors"]
        ],
    )


def models(names):
    body = []
    for m in names:
        R = rows(RES / "fields" / m / "dev.jsonl")
        share = lambda fs, R=R: st.mean(r["model_right"] for r in R if r["field"] in fs)  # noqa: E731
        V = rows(RES / "vlm" / m / "dev.jsonl")
        body.append(
            [
                m,
                pct(share(FIELDS)),
                pct(share(NAME_FIELDS)),
                pct(share(MONEY)),
                f"{st.median(r['seconds'] for r in V):.1f}",
            ]
        )
    return table(["Model", "Exact match", "Names", "Amounts", "Seconds per page"], body)


def figure(t):
    import matplotlib

    matplotlib.use("svg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"svg.hashsalt": "docdefer", "font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(8, 4.4))
    style = {"probability": ("#b3530a", "Model's own probability"), "docdefer": ("#234e5c", "docdefer")}
    for c in t["curve"]:
        color, label = style[c["method"]]
        x, y = [100 * v for v in c["coverage"]], [100 * v for v in c["error"]]
        ax.plot(x, y, color=color, lw=2.4)
        ax.annotate(label, (x[-1], y[-1]), xytext=(6, 0), textcoords="offset points", color=color, va="center")
    m = t["methods"]["docdefer|0.02|careful"]
    if m["accepted"]:
        ax.plot(100 * m["coverage"], 100 * m["error"], "o", color="#234e5c", ms=9)
        ax.annotate(
            "threshold in use",
            (100 * m["coverage"], 100 * m["error"]),
            xytext=(-8, 14),
            textcoords="offset points",
            ha="right",
        )
    ax.axhline(2, color="#566469", lw=1, ls="--")
    ax.text(1, 2.15, "target 2%", color="#566469")
    ax.set(xlabel="Fields accepted without a person (%)", ylabel="Error among accepted fields (%)", xlim=(0, 118))
    ax.set_ylim(0)
    ax.set_xticks(range(0, 101, 20))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "curve.svg", metadata={"Date": None})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--model", default=json.loads((ROOT / "docdefer" / "policy.json").read_text())["model"])
    a = ap.parse_args()
    t = load(f"test-{a.model}.json")
    parts = {
        "methods": methods(t),
        "targets": targets(t),
        "exact": exact(t),
        "region": region(t),
        "blocks": blocks(t),
        "cost": cost(a.model),
        "errors": errors(t),
        "family": split(t, "family", "Test family"),
        "quality": split(t, "quality", "Image"),
        "kind": split(t, "kind", "Page content"),
        "field": split(t, "field", "Field"),
        "models": models(sorted(p.parent.name for p in RES.glob("fields/*/dev.jsonl"))),
    }
    if (RES / f"cord-{a.model}.json").exists():
        parts["cord"] = methods(load(f"cord-{a.model}.json"))
    stale = []
    everything = "# All tables\n\nMade by `bench/tables.py` from the files in this folder.\n\n"
    everything += "\n\n".join(f"## {k}\n\n{v}" for k, v in parts.items()) + "\n"
    files = {RES / "TABLES.md": everything}
    for name in ("README.md", "docs/REPORT.md"):
        path = ROOT / name
        if path.exists():
            text = path.read_text("utf-8")
            for k, v in parts.items():
                text = re.sub(
                    rf"(<!-- {k} -->\n).*?(\n<!-- /{k} -->)", lambda m, v=v: m[1] + v + m[2], text, flags=re.S
                )
            files[path] = text
    for path, text in files.items():
        if not path.exists() or path.read_text("utf-8") != text:
            stale.append(path.name)
            if not a.check:
                path.write_text(text, "utf-8")
    if a.check:
        print("out of date: " + ", ".join(stale) if stale else "all tables match the result files")
        sys.exit(bool(stale))
    figure(t)
    print("updated:", stale)


if __name__ == "__main__":
    main()
