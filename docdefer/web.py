"""The local review page. It listens on this computer only."""

import io
import json
import re
import threading
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from .fields import FIELDS, normalize
from .policy import load

HERE = Path(__file__).parent
DEMO = HERE / "demo"
MAX_UPLOAD = 20 * 1024 * 1024


class Review(BaseModel):
    field: str
    action: str  # confirm, correct or absent
    value: str | None = None


class Store:
    """Pages and results in memory, images on disk, every human decision in an append-only log."""

    def __init__(self, folder: Path, saved: Path | None = None):
        self.folder, self.log = folder, folder / "corrections.jsonl"
        self.pages, self.lock = {}, threading.Lock()
        folder.mkdir(parents=True, exist_ok=True)
        for src in [saved, folder / "pages"]:
            if src and src.exists():
                for f in sorted(src.glob("*.json")):
                    page = json.loads(f.read_text("utf-8"))
                    self.pages[f.stem] = {**page, "image": src / f"{f.stem}.jpg", "saved": src == saved}

    def reviews(self) -> dict:
        out = {}
        if self.log.exists():
            for line in self.log.read_text("utf-8").splitlines():
                r = json.loads(line)
                out.setdefault(r["page"], {})[r["field"]] = r
        return out

    def add(self, name: str, image, result: dict) -> str:
        base = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(name).stem).strip("-")[:60] or "page"
        with self.lock:
            pid, n = base, 1
            while pid in self.pages:
                n += 1
                pid = f"{base}-{n}"
            d = self.folder / "pages"
            d.mkdir(exist_ok=True)
            image.save(d / f"{pid}.jpg", quality=92)
            (d / f"{pid}.json").write_text(json.dumps(result, ensure_ascii=False), "utf-8")
            self.pages[pid] = {**result, "image": d / f"{pid}.jpg", "saved": False}
        return pid

    def write(self, row: dict):
        with self.lock, open(self.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def create_app(store: Store, reader=None) -> FastAPI:
    """`reader(image) -> result` runs the model. Without it only saved pages can be viewed."""
    app = FastAPI(title="docdefer", docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
    busy = threading.Lock()

    def page(pid):
        if pid not in store.pages:
            raise HTTPException(404, "unknown page")
        return store.pages[pid]

    @app.get("/")
    def index():
        return FileResponse(HERE / "static" / "index.html")

    @app.get("/api/pages")
    def pages():
        done = store.reviews()
        rows = []
        for pid, p in store.pages.items():
            todo = [f for f in FIELDS if p["fields"][f]["decision"] == "review" and f not in done.get(pid, {})]
            rows.append({"id": pid, "todo": len(todo), "saved": p["saved"]})
        return {"pages": rows, "can_read": reader is not None, "target": load()["target"]}

    @app.get("/api/pages/{pid}")
    def one(pid: str):
        p = page(pid)
        return {
            "id": pid,
            "size": p["size"],
            "fields": p["fields"],
            "seconds": p.get("seconds"),
            "saved": p["saved"],
            "reviews": store.reviews().get(pid, {}),
        }

    @app.get("/api/pages/{pid}/image")
    def image(pid: str):
        return FileResponse(page(pid)["image"], media_type="image/jpeg")

    @app.post("/api/pages/{pid}/review")
    def review(pid: str, r: Review):
        p = page(pid)
        if r.field not in FIELDS or r.action not in ("confirm", "correct", "absent"):
            raise HTTPException(422, "unknown field or action")
        e = p["fields"][r.field]
        text = {"confirm": e["text"], "absent": None}.get(r.action, r.value)
        value = normalize(r.field, text)
        if r.action != "absent" and value is None:
            raise HTTPException(422, "not a legal value for this field")
        row = {
            "time": datetime.now(UTC).isoformat(timespec="seconds"),
            "page": pid,
            "field": r.field,
            "action": r.action,
            "model_text": e["text"],
            "final_text": text,
            "final_value": value,
            "decision": e["decision"],
            "reasons": e["reasons"],
            "score": e.get("score"),
        }
        store.write(row)
        return row

    @app.get("/api/log")
    def log():
        text = store.log.read_text("utf-8") if store.log.exists() else ""
        return Response(text, media_type="application/x-ndjson")

    @app.post("/api/upload")
    async def upload(request: Request, name: str = "page"):
        if reader is None:
            raise HTTPException(409, "this is the saved demo; start `docdefer serve` to read new pages")
        # A page on another site cannot send this content type without asking first.
        if request.headers.get("content-type") != "application/octet-stream":
            raise HTTPException(415, "send the image as application/octet-stream")
        body = b""
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_UPLOAD:
                raise HTTPException(413, "the image is larger than 20 MB")
        from starlette.concurrency import run_in_threadpool

        def work():
            from .pipeline import open_page

            try:
                img = open_page(io.BytesIO(body))
            except Exception as err:  # Pillow raises many kinds for a broken file
                raise HTTPException(415, "this file is not an image that can be read") from err
            with busy:
                return store.add(name, img, reader(img))

        return {"id": await run_in_threadpool(work)}

    return app
