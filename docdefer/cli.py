"""docdefer demo | setup | read | serve"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

from .fields import FIELDS

HF = "https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/1cd86afb9a95c410a6038ab3b40d8b578c892266/"
DOWNLOADS = [  # name, address, sha256
    (
        "Qwen3VL-4B-Instruct-Q4_K_M.gguf",
        HF + "Qwen3VL-4B-Instruct-Q4_K_M.gguf",
        "66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a",
    ),
    (
        "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",
        HF + "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",
        "30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d",
    ),
    (
        "tessdata/vie.traineddata",
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/vie.traineddata",
        "b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45",
    ),
]


def sha(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def setup(folder: Path) -> int:
    for name, url, want in DOWNLOADS:
        path = folder / name
        if path.exists() and sha(path) == want:
            print(f"ok        {path}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        with urllib.request.urlopen(url) as r, open(part, "wb") as f:
            size, got = int(r.headers.get("Content-Length") or 0), 0
            while chunk := r.read(1 << 20):
                f.write(chunk)
                got += len(chunk)
                print(f"\rloading   {name} {got >> 20} of {size >> 20} MB", end="", flush=True)
        print()
        if sha(part) != want:
            part.unlink()
            print(f"The file {name} does not have the expected hash, so it was not kept.", file=sys.stderr)
            return 1
        part.replace(path)
    print(
        "\nThe llama.cpp server is not downloaded for you. Get a build for your system from\n"
        "https://github.com/ggml-org/llama.cpp/releases (tested: b13815) and unpack it into\n"
        f"{folder / 'llama'}, or set DOCDEFER_LLAMA_SERVER to its llama-server file."
    )
    return 0


def show(name: str, result: dict):
    print(f"\n{name}")
    for f in FIELDS:
        e = result["fields"][f]
        mark = "accept" if e["decision"] == "accept" else "CHECK "
        box = "" if not e["box"] else " @ " + ",".join(str(round(v)) for v in e["box"])
        why = "" if not e["reasons"] else "  <- " + ", ".join(e["reasons"])
        print(f"  {mark} {f:14} {e['text'] if e['text'] else '(nothing found)'}{box}{why}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="docdefer", description="Read Vietnamese invoices, pass doubt to a person.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="open the review page with saved results; no GPU and no model needed")
    s = sub.add_parser("serve", help="open the review page and read new images")
    r = sub.add_parser("read", help="read images and print the fields")
    sub.add_parser("setup", help="download the model and the OCR data (about 3 GB)")
    r.add_argument("images", nargs="+", type=Path)
    r.add_argument("--json", type=Path, help="also write all results to this file")
    for p in (d, s):
        p.add_argument("--port", type=int, default=8430)
        p.add_argument("--data", type=Path, default=Path("reviews"), help="folder for corrections and pages")
    for p in (s, r):
        p.add_argument("--url", help="use a llama.cpp server that is already running")
    a = ap.parse_args(argv)

    from .ocr import home

    if a.cmd == "setup":
        return setup(home())
    if a.cmd == "demo":
        import uvicorn

        from .web import DEMO, Store, create_app

        print(f"Saved results, no model is running. Open http://127.0.0.1:{a.port}", flush=True)
        uvicorn.run(create_app(Store(a.data / "demo", DEMO)), host="127.0.0.1", port=a.port, log_level="warning")
        return 0

    from contextlib import nullcontext

    from .pipeline import extract, open_page
    from .vlm import Server

    try:
        with nullcontext() if a.url else Server() as server:
            url = a.url or server.url
            if a.cmd == "serve":
                import uvicorn

                from .web import Store, create_app

                print(f"Open http://127.0.0.1:{a.port}", flush=True)
                app = create_app(Store(a.data), lambda img: extract(img, url))
                uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")
                return 0
            out = {}
            for path in a.images:
                out[str(path)] = extract(open_page(path), url)
                show(str(path), out[str(path)])
            if a.json:
                a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    except (FileNotFoundError, RuntimeError) as err:
        print(err, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
