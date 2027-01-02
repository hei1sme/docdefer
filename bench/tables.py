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
from docdefer.rules import plain

NAMES = {
    "rules|all": "OCR and rules, accept everything found",
    "rules|0.02|careful": "OCR and rules, threshold on OCR confidence",
    "model|all": "Vision model, accept everything found",
    "probability|0.02|careful": "Vision model, threshold on its own probability",
    "docdefer|0.02|careful": "**docdefer**",
    "docdefer|0.02|plain": "docdefer, plain threshold (2.5% coverage steps)",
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
    names = NAMES
    if t["part"] == "test":
        names = {**NAMES, "docdefer|0.02|plain_all": "docdefer, plain threshold (all calibration cutoffs)"}
    for k, name in names.items():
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


def facts(t, model):
    """Sentences with numbers, so that prose cannot drift away from the results."""
    m, every = t["methods"]["docdefer|0.02|careful"], t["methods"]["model|all"]
    lo, hi = m["error_ci"]
    met = m["error"] <= 0.02
    verdict = "The target of 2% was met" if met else "**The target of 2% was missed**"
    if met and hi > 0.02:
        verdict += ", but only just: the interval reaches above it"
    out = {}
    out["headline"] = (
        f"**On five layout families it had never seen, docdefer accepted {pct(m['coverage'])} of the fields by itself, "
        f"and {pct(m['error'])} of those were wrong** ({m['errors']} of {m['accepted']}, 95% interval {ci(m['error_ci'])}). "
        f"Accepting every answer of the same model would give {pct(every['error'])} wrong. {verdict}."
    )
    sure = t["sure_but_wrong"]
    out["sure"] = (
        f"Of {sure['fields']} values that the model gave with a probability of at least 99%, {sure['wrong']} were wrong or "
        f"contradicted ({pct(sure['wrong'] / sure['fields'])}). It was sure about the characters, not about the field."
    )
    cal = load(f"calibration-{model}.json")["thresholds"]["probability|0.02|careful"]["trail"][0]
    R = rows(RES / "fields" / model / "test.jsonl")
    wrong_ids = t["accepted_errors"]
    gone = [e for e in wrong_ids if e["kind"] == "missing"]
    spelled = [r for r in R if r["kind"] == "words" and r["field"] == "total"]
    missed = sum(e["kind"] == "words" and e["field"] == "total" for e in wrong_ids)
    names = [t["methods"]["docdefer|0.02|careful"]["by_field"][f] for f in NAME_FIELDS]
    bad = [r for r in R if r["field"] in NAME_FIELDS and r["want"] and r["evidence"]["value"] and not r["model_right"]]
    marks = sum(plain(r["want"]) == plain(r["evidence"]["value"]) for r in bad)
    exact_names = st.mean(t["exact_match"]["model"][f] for f in NAME_FIELDS)
    twice = [r for r in rows(RES / "fields" / model / "calib.jsonl") if "twice" in r["evidence"]["blocks"]]
    illegal = [r for r in R if "format" in r["evidence"]["blocks"]]
    label = sum(bool(re.match(r"\s*[^\W\d].*\d{4}", r["evidence"]["text"])) for r in illegal)
    one = t["methods"]["docdefer|0.01|careful"]
    out["failed"] = "\n".join(
        [
            f"- **Missing fields.** {len(gone)} of the {len(wrong_ids)} accepted errors are on pages where a field is missing. The "
            "model then takes a neighbour, such as a waybill or contract number. OCR reads the same number and agrees, "
            "because the number is really there.",
            f"- **The model's own probability.** On the calibration pages even the strictest step accepted {cal['accepted']} fields "
            f"with {cal['errors']} errors ({pct(cal['errors'] / cal['accepted'])}), so no threshold on it reached 2%.",
            f"- **Names.** The model copied only {pct(exact_names)} of the names exactly. {marks} of {len(bad)} wrong names differ only in Vietnamese marks. "
            f"docdefer sends {pct(1 - sum(n['accepted'] for n in names) / sum(n['fields'] for n in names))} of the names to a person.",
            f"- **Amounts in words.** {missed} of {len(spelled)} pages where the words and the figures differ were not noticed, "
            "because OCR could not read the words well enough.",
            f"- **A 1% target.** The threshold for 1% gave {pct(one['error'])} on the new families.",
            f"- **Two invoice numbers.** On the calibration pages {sum(not r['conflict'] for r in twice)} of {len(twice)} such alarms "
            "were false. They cost time, not correctness.",
            f"- **Labels copied with the value.** {label} of {len(illegal)} illegal values were a label and the value together, such as "
            '"MST: 0312…". They go to a person although the digits may be right.',
        ]
    )
    C = rows(RES / "fields" / model / "cord.jsonl")
    photos = len(rows(ROOT / "data" / "cord.jsonl"))
    scored = len({r["id"] for r in C})
    skipped = photos * len(MONEY) - len(C)
    c = load(f"cord-{model}.json")["methods"]["docdefer|0.02|careful"]
    taken = load(f"cord-{model}.json")["accepted_errors"]
    absent = sum(e["want"] is None for e in taken)
    lost = [r for r in C if r["want"] is not None]
    out["cordtext"] = (
        f"The set has {photos} real photos of Indonesian receipts. "
        f"After leaving out {skipped} labels, we scored {len(C)} amount slots on {scored} photos. "
        f"With nothing changed, docdefer accepted {pct(c['coverage'])} of the scored slots "
        f"and {pct(c['error'])} of those were wrong ({c['errors']} of {c['accepted']}). In {'all' if absent == c['errors'] else absent} of these errors the "
        "receipt has no such field and the tool returned another amount, usually the total as the amount before tax; "
        f"{'no accepted value was wrong when the field exists' if absent == c['errors'] else 'the rest were misread'}. The model "
        f"also returned nothing for {sum(not r['evidence']['text'] for r in lost)} of {len(lost)} labelled amounts. "
        "**The threshold does not travel to another country and a real camera.**"
    )
    return out


def precise():
    d = load("precise-dev.json")
    cell = lambda v: f"{v['errors']} of {v['accepted']} ({pct(v['errors'] / v['accepted'])})"  # noqa: E731
    body = [
        [f"surest {float(s):.0%}", cell(d["rounded"]["surest"][s]), cell(d["exact"]["surest"][s])]
        for s in d["exact"]["surest"]
    ]
    body.append(["fields at exactly 100%", d["rounded"]["at_100"], d["exact"]["at_100"]])
    return table(["Wrong among", "Four decimals, as stored", "Every digit"], body)


def precise_text():
    d = load("precise-dev.json")
    e, o = d["exact"]["surest"], d["rounded"]["surest"]["0.1"]
    a, b = e["0.1"], e["0.2"]
    rate = lambda v: pct(v["errors"] / v["accepted"])  # noqa: E731
    return (
        f"The stored probabilities are rounded, which ties many fields at 100% and hurts this baseline. On {d['pages']} "
        f"development pages we asked again and kept every digit. The surest {a['accepted']} of {d['exact']['fields']} values then "
        f"had {rate(a)} errors instead of {rate(o)} among the {o['accepted']} tied ones, but the surest {b['accepted']} already "
        f"had {rate(b)}. So exact probabilities might let this baseline accept a small share of the fields, not nothing."
    )


def figure(t):
    import matplotlib

    matplotlib.use("svg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"svg.hashsalt": "docdefer", "font.family": ["Manrope", "DejaVu Sans"], "font.size": 12,
                         "text.color": "#152344", "axes.labelcolor": "#152344", "axes.edgecolor": "#152344",
                         "xtick.color": "#152344", "ytick.color": "#152344", "figure.facecolor": "#EDF1F5", "axes.facecolor": "#EDF1F5"})
    fig, ax = plt.subplots(figsize=(8, 4.4))
    style = {"probability": ("#FF6B5B", "Model's own probability"), "docdefer": ("#214CE8", "docdefer")}
    for c in t["curve"]:
        color, label = style[c["method"]]
        x, y = [100 * v for v in c["coverage"]], [100 * v for v in c["error"]]
        ax.plot(x, y, color=color, lw=2.4)
        ax.annotate(label, (x[-1], y[-1]), xytext=(6, 0), textcoords="offset points", va="center", weight="bold")
    m = t["methods"]["docdefer|0.02|careful"]
    if m["accepted"]:
        ax.plot(100 * m["coverage"], 100 * m["error"], "o", color="#214CE8", ms=9)
        ax.annotate(
            "threshold in use",
            (100 * m["coverage"], 100 * m["error"]),
            xytext=(10, -13),
            textcoords="offset points",
        )
    ax.axhline(2, color="#152344", lw=1, ls="--")
    ax.text(1, 2.15, "target 2%", color="#152344")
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
    if (RES / "precise-dev.json").exists():
        parts["precise"] = precise()
        parts["precisetext"] = precise_text()
    parts |= facts(t, a.model)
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
                    rf"(<!-- {k} -->\n).*?(<!-- /{k} -->)", lambda m, v=v: m[1] + v + "\n" + m[2], text, flags=re.S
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
