"""Run the vision model over pages in short chunks. Each chunk takes the GPU lock, so others can work
between chunks. Finished pages are kept: start it again and it goes on where it stopped.
"""

import argparse
import fcntl
import json
import subprocess
import time

from common import RES, ROOT, rows, truth
from PIL import Image
from split import SPLIT

from docdefer.vlm import Server, ask

M = ROOT / "models"
MODELS = {
    "4b-q4": ("Qwen3VL-4B-Instruct-Q4_K_M.gguf", "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf"),
    "2b-q8": ("Qwen3VL-2B-Instruct-Q8_0.gguf", "mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf"),
}


def vram():
    q = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
    return int(subprocess.run(q, capture_output=True, text=True).stdout.split()[0])


def rss(pid):
    with open(f"/proc/{pid}/status") as f:
        return next(int(x.split()[1]) // 1024 for x in f if x.startswith("VmRSS"))


def pages(part):
    if part == "cord":
        ids = [r["id"] for r in rows(ROOT / "data" / "cord.jsonl")]
        return [(i, ROOT / "pages" / "cord" / f"{i}.jpg") for i in ids]
    return [(r["id"], ROOT / "pages" / f"{r['id']}.jpg") for r in truth(SPLIT[part])]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True)
    ap.add_argument("--model", choices=MODELS, required=True)
    ap.add_argument("--minutes", type=float, default=6, help="longest time to hold the GPU at once")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    out = RES / "vlm" / a.model / f"{a.part}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in rows(out)} if out.exists() else set()
    todo = [p for p in pages(a.part)[: a.limit] if p[0] not in done]
    model, mmproj = (M / x for x in MODELS[a.model])
    while todo:
        with open("/tmp/hei-gpu.lock", "a") as lock:
            print("waiting for the GPU", flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
            start, before, n = time.time(), vram(), 0
            binary = next(M.glob("llama/**/llama-server"))
            with (
                Server(binary, model, mmproj, log=ROOT / "server.log") as s,
                open(out, "a", encoding="utf-8") as f,
            ):
                while todo and time.time() - start < a.minutes * 60:
                    pid, path = todo.pop(0)
                    r = {"id": pid, **ask(Image.open(path), s.url)}
                    r |= {"vram_before": before, "vram_now": vram(), "server_rss_mb": rss(s.proc.pid)}
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    f.flush()
                    n += 1
            print(f"{n} pages in {time.time() - start:.0f} s, {len(todo)} left", flush=True)
        time.sleep(3)
