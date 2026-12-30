import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from docdefer.fields import FIELDS
from docdefer.web import Store, create_app


def result(name="Mèo"):
    e = {
        "text": name,
        "value": name,
        "box": [1, 1, 20, 9],
        "decision": "review",
        "reasons": ["ocr_differs"],
        "score": 0.4,
    }
    ok = e | {"decision": "accept", "reasons": []}
    return {"size": [100, 60], "fields": {f: e if f in ("buyer_name", "total") else ok for f in FIELDS}}


@pytest.fixture
def store(tmp_path):
    saved = tmp_path / "saved"
    saved.mkdir()
    Image.new("RGB", (100, 60)).save(saved / "one.jpg")
    (saved / "one.json").write_text(json.dumps(result()), "utf-8")
    return Store(tmp_path / "out", saved)


def test_review_is_logged_and_survives_a_restart(store, tmp_path):
    c = TestClient(create_app(store))
    assert c.get("/api/pages").json()["pages"] == [{"id": "one", "todo": 2, "saved": True}]
    assert "docdefer" in c.get("/").text and c.get("/api/pages/one/image").status_code == 200
    r = c.post("/api/pages/one/review", json={"field": "total", "action": "correct", "value": "1.000 đ"})
    assert r.json()["final_value"] == 1000 and r.json()["model_text"] == "Mèo"
    assert (
        c.post("/api/pages/one/review", json={"field": "total", "action": "correct", "value": "x"}).status_code == 422
    )
    assert c.post("/api/pages/one/review", json={"field": "no", "action": "absent"}).status_code == 422
    assert c.post("/api/pages/one/review", json={"field": "buyer_name", "action": "absent"}).status_code == 200
    again = TestClient(create_app(Store(tmp_path / "out", tmp_path / "saved")))
    assert again.get("/api/pages").json()["pages"][0]["todo"] == 0
    assert len(again.get("/api/log").text.splitlines()) == 2


def test_upload(store):
    kind = {"content-type": "application/octet-stream"}
    assert TestClient(create_app(store)).post("/api/upload", content=b"x", headers=kind).status_code == 409
    c = TestClient(create_app(store, lambda img: result()))
    assert c.post("/api/upload", content=b"x", headers=kind).status_code == 415
    assert c.post("/api/upload", content=b"x").status_code == 415
    import io

    buf = io.BytesIO()
    Image.new("RGB", (50, 50)).save(buf, "PNG")
    ids = [c.post("/api/upload?name=../../a b.png", content=buf.getvalue(), headers=kind).json()["id"] for _ in "12"]
    assert ids == ["a-b", "a-b-2"] and c.get("/api/pages/a-b").json()["saved"] is False


def test_other_hosts_and_unknown_pages_are_refused(store):
    c = TestClient(create_app(store))
    assert c.get("/api/pages", headers={"host": "evil.example"}).status_code == 400
    assert c.get("/api/pages/..%2F..%2Fetc/image").status_code == 404
