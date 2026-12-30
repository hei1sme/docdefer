"""Side check on development pages: would unrounded probabilities separate right from wrong better?

The stored answers keep four decimals of each log probability, so many fields tie at 100%. This asks the same model
again and keeps every digit. It uses development pages only and changes no weight and no threshold.

    python bench/precise.py run       # GPU, about 15 minutes, can be stopped and started again
    python bench/precise.py report
"""

import builtins
import json
import sys

from common import RES, ROOT, rows, truth
from split import SPLIT

from docdefer import vlm
from docdefer.fields import FIELDS, normalize

RAW, OUT = RES / "precise-dev.jsonl", RES / "precise-dev.json"
SHARES = (0.1, 0.2, 0.3, 0.4, 0.5)
vlm.round = lambda v, n=0: v if n >= 4 else builtins.round(v, n)  # keep every digit of the probabilities


def run():
    import fcntl
    import time

    from PIL import Image
    from run_vlm import MODELS, M

    done = {r["id"] for r in rows(RAW)} if RAW.exists() else set()
    todo = [t for t in truth(SPLIT["dev"]) if t["id"] not in done]
    model, mmproj = (M / x for x in MODELS["4b-q4"])
    while todo:
        with open("/tmp/hei-gpu.lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            start = time.time()
            with vlm.Server(next(M.glob("llama/**/llama-server")), model, mmproj, port=8434) as s, RAW.open("a") as f:
                while todo and time.time() - start < 540:
                    t = todo.pop(0)
                    r = vlm.ask(Image.open(ROOT / f"pages/{t['id']}.jpg"), s.url)
                    f.write(
                        json.dumps({"id": t["id"], "text": r["text"], "tokens": r["tokens"]}, ensure_ascii=False) + "\n"
                    )
                    f.flush()
        time.sleep(3)


def surest(items, share):
    """Errors among the surest share. Fields that tie with the last one are all taken, as a threshold would."""
    items = sorted(items, reverse=True, key=lambda x: x[0])
    cut = items[max(0, round(share * len(items)) - 1)][0]
    taken = [bad for p, bad in items if p >= cut]
    return {"accepted": len(taken), "errors": sum(taken)}


def report():
    T = {t["id"]: t for t in truth(SPLIT["dev"])}
    old = {r["id"]: r for r in rows(RES / "vlm/4b-q4/dev.jsonl")}
    raw = rows(RAW)
    sets = {"rounded": [], "exact": []}
    same = 0
    for r in raw:
        t = T[r["id"]]
        same += r["text"] == old[r["id"]]["text"]
        for name, answer in (("rounded", old[r["id"]]), ("exact", r)):
            got = vlm.parse(answer, t["size"])
            for f in FIELDS:
                if got[f]:
                    bad = f in t["conflict_fields"] or normalize(f, got[f]["text"]) != normalize(f, t["values"][f])
                    sets[name].append((got[f]["p_min"], bad))
    out = {"pages": len(raw), "same_text": same}
    for name, items in sets.items():
        out[name] = {
            "fields": len(items),
            "at_100": sum(p == 1 for p, _ in items),
            "surest": {str(s): surest(items, s) for s in SHARES},
        }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
