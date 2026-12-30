"""Ask Qwen3-VL, through a local llama.cpp server, for every field and its place on the page."""

import base64
import ctypes
import io
import json
import math
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from .fields import FIELDS
from .ocr import home

MODEL = "Qwen3VL-4B-Instruct-Q4_K_M.gguf"
MMPROJ = "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf"

PROMPT = """This is one Vietnamese invoice. Copy these fields exactly as they are printed, \
with all Vietnamese marks:
- seller_name: name of the company that sells (người bán, đơn vị bán hàng, or the name in the page head)
- seller_tax_id: tax code of the seller (mã số thuế, MST), not the one of the buyer
- invoice_no: invoice number (số hóa đơn), not the symbol (ký hiệu), contract, room or table number
- invoice_date: date of the invoice, not a payment deadline
- buyer_name: name of the customer (người mua, khách hàng)
- subtotal: amount before VAT, after any discount
- vat_amount: amount of VAT in dong, not the percentage
- total: amount to pay including VAT, before any deposit is taken off
For each field give "text" and "box" as [left, top, right, bottom] of the value, in thousandths of the page.
If a field is not printed on the page, write null. Do not calculate and do not guess. Answer in JSON on one line."""

# A grammar instead of a JSON schema: one line, so about a quarter fewer tokens per page. The spaces matter: with
# '"total":' and no space after it, the model answered null for every field.
GRAMMAR = (
    'root ::= "{" '
    + ' ", " '.join(f'"\\"{f}\\": " v' for f in FIELDS)
    + ' "}"\n'
    + r"""v ::= "null" | "{\"text\": " s ", \"box\": [" n ", " n ", " n ", " n "]}"
s ::= "\"" c* "\""
c ::= [^"\\\x7F\x00-\x1F] | "\\" ["\\/bfnrt]
n ::= [0-9] [0-9]? [0-9]? [0-9]?
"""
)


def encode(image) -> str:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def ask(image, url: str, timeout: float = 300) -> dict:
    """The raw answer: text, tokens with log probabilities, and timings."""
    content = [
        {"type": "image_url", "image_url": {"url": encode(image)}},
        {"type": "text", "text": PROMPT},
    ]
    body = {
        "messages": [{"role": "user", "content": content}],
        "temperature": 0,
        "seed": 1,
        "max_tokens": 900,
        "logprobs": True,
        "top_logprobs": 1,
        "cache_prompt": False,
        "grammar": GRAMMAR,
    }
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.load(r)
    choice = out["choices"][0]
    toks = (choice.get("logprobs") or {}).get("content") or []
    return {
        "text": choice["message"]["content"],
        "tokens": [[t["token"], round(t["logprob"], 4)] for t in toks],
        "finish": choice["finish_reason"],
        "seconds": round(time.perf_counter() - start, 3),
        "usage": out.get("usage"),
    }


def parse(raw: dict, size) -> dict:
    """field -> {text, box in pixels, p_min, p_mean} or None. A broken answer gives None everywhere."""
    try:
        data = json.loads(raw["text"])
    except json.JSONDecodeError:
        return dict.fromkeys(FIELDS)
    spans, joined = [], ""
    for tok, lp in raw["tokens"]:
        spans.append((len(joined), len(joined) + len(tok), lp))
        joined += tok
    out, at = {}, 0
    for f in FIELDS:
        got = data.get(f)
        if not got or got["text"].strip().lower() in ("", "null", "none"):  # it sometimes writes "null" as text
            out[f] = None
            continue
        key = joined.find(f'"{f}"', at)
        start = joined.find('"', joined.find(":", joined.find('"text"', key)) + 1) + 1
        end = start + 1
        while end < len(joined) and (joined[end] != '"' or joined[end - 1] == "\\"):
            end += 1
        lps = [lp for a, b, lp in spans if a < end and b > start] if key >= 0 else []
        at = max(at, end) if key >= 0 else at
        x0, y0, x1, y1 = (max(0, min(1000, v)) for v in got["box"])
        w, h = size[0] / 1000, size[1] / 1000
        out[f] = {
            "text": got["text"],
            "box": tuple(round(v, 1) for v in (x0 * w, y0 * h, x1 * w, y1 * h)),
            "p_min": round(math.exp(min(lps)), 5) if lps else 0.0,
            "p_mean": round(math.exp(sum(lps) / len(lps)), 5) if lps else 0.0,
        }
    return out


def _die_with_parent():
    """Linux only: when docdefer is killed, the server must not stay behind and keep the GPU."""
    try:
        ctypes.CDLL(None).prctl(1, signal.SIGTERM)
    except (OSError, AttributeError):
        pass


class Server:
    """Starts llama-server for the time of a `with` block."""

    def __init__(self, binary=None, model=None, mmproj=None, port=8431, log=None):
        root = home()
        found = os.environ.get("DOCDEFER_LLAMA_SERVER") or next(
            root.glob("llama/**/llama-server"), root / "llama" / "llama-server"
        )
        self.binary = Path(binary or found)
        self.model, self.mmproj = Path(model or root / MODEL), Path(mmproj or root / MMPROJ)
        self.port, self.log, self.proc = port, log, None
        self.url = f"http://127.0.0.1:{port}"

    def __enter__(self):
        for p in (self.binary, self.model, self.mmproj):
            if not p.exists():
                raise FileNotFoundError(f"{p} is missing. Run `docdefer setup`, or see the README.")
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", self.port)) == 0:
                raise RuntimeError(f"port {self.port} is in use, maybe by an older llama-server")
        env = dict(os.environ)
        top = self.binary.resolve().parent.parent
        libs = sorted({str(p.parent) for p in top.glob("**/lib*.so*")})
        env["LD_LIBRARY_PATH"] = ":".join([*libs, env.get("LD_LIBRARY_PATH", "")])
        cmd = [str(self.binary), "-m", str(self.model), "--mmproj", str(self.mmproj)]
        cmd += ["-ngl", "99", "-c", "6144", "-np", "1", "--image-min-tokens", "1024"]
        cmd += ["--cache-ram", "0"]  # pages share no prompt; the default cache takes 8 GB of RAM
        cmd += ["--host", "127.0.0.1", "--port", str(self.port)]
        out = open(self.log, "ab") if self.log else subprocess.DEVNULL
        self.proc = subprocess.Popen(
            cmd,
            env=env,
            stdout=out,
            stderr=subprocess.STDOUT,
            preexec_fn=_die_with_parent if sys.platform == "linux" else None,
        )
        for _ in range(240):
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server stopped while starting; log: {self.log}")
            try:
                with urllib.request.urlopen(self.url + "/health", timeout=2) as r:
                    if r.status == 200:
                        return self
            except OSError:
                time.sleep(0.5)
        self.__exit__()
        raise RuntimeError("llama-server did not become ready in two minutes")

    def __exit__(self, *_):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(20)
            except subprocess.TimeoutExpired:
                self.proc.kill()
