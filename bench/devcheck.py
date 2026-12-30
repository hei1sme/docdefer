"""Quick look at the baseline on the development part only."""

from collections import Counter

from common import RES, rows, truth
from split import SPLIT

from docdefer import ocr, rules
from docdefer.fields import FIELDS, normalize

right, found, miss = Counter(), Counter(), []
T = truth(SPLIT["dev"])
W = {r["id"]: r for f in SPLIT["dev"] for r in rows(RES / "ocr" / f"{f}.jsonl.gz")}
for t in T:
    got = rules.extract(ocr.load(W[t["id"]]["words"]))
    for f in FIELDS:
        want = normalize(f, t["values"][f])
        have = got[f] and got[f]["value"]
        found[f] += have is not None
        right[f] += have == want
        if have != want and t["quality"] == "clean":
            miss.append((t["id"], f, want, have))
for f in FIELDS:
    print(f"{f:15} found {found[f]:4} right {right[f] / len(T):.3f}")
print("all", sum(right.values()) / len(T) / len(FIELDS))
for m in miss[::6]:
    print(m)
