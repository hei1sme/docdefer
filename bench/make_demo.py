"""Copy a few pages with their saved answers into the package, for `docdefer demo`."""

import argparse
import json
import shutil

from common import RES, ROOT, rows, truth
from split import SPLIT

from docdefer import ocr, vlm
from docdefer.evidence import collect
from docdefer.policy import decide, load


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    a = ap.parse_args()
    pol = load()
    out = ROOT / "docdefer" / "demo"
    out.mkdir(exist_ok=True)
    for old in out.iterdir():
        old.unlink()
    T = {t["id"]: t for t in truth(SPLIT["test"])}
    V = {r["id"]: r for r in rows(RES / "vlm" / pol["model"] / "test.jsonl")}
    for n, pid in enumerate(a.ids, 1):
        t = T[pid]
        W = {r["id"]: r for r in rows(RES / "ocr" / f"{t['family']}.jsonl.gz")}[pid]
        fields = decide(collect(vlm.parse(V[pid], t["size"]), ocr.load(W["words"])), pol)
        name = f"{n}-{t['family'].replace('_', '-')}"
        shutil.copy(ROOT / "pages" / f"{pid}.jpg", out / f"{name}.jpg")
        page = {"source": pid, "size": t["size"], "fields": fields}
        (out / f"{name}.json").write_text(json.dumps(page, ensure_ascii=False, indent=1), "utf-8")
        print(name, sum(f["decision"] == "review" for f in fields.values()), "to check")


if __name__ == "__main__":
    main()
