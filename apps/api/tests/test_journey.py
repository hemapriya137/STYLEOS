import io
from datetime import date

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.server import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("STYLEOS_DATA_DIR", str(tmp_path))
    with TestClient(app) as local:
        yield local


def register(client, email="owner@example.com"):
    assert client.post("/api/v1/auth/register", json={
        "email": email, "password": "a long local passphrase",
    }).status_code == 201


def garment(client, name, category, color, **kwargs):
    response = client.post("/api/v1/garments", json={
        "name": name, "category": category, "color": color, **kwargs,
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_local_wardrobe_journey(client):
    assert client.get("/api/v1/garments").status_code == 401
    register(client)
    assert client.put("/api/v1/me", json={"theme": "sage", "colors": ["cream"], "onboarded": True}).status_code == 200
    top = garment(client, "Oxford shirt", "Shirts", "cream")
    bottom = garment(client, "Tailored trousers", "Trousers", "black")
    dirty = garment(client, "Jeans", "Jeans", "navy", laundry="dirty")

    data = io.BytesIO()
    Image.new("RGB", (64, 64), (215, 180, 130)).save(data, "PNG")
    image_url = f"/api/v1/garments/{top}/image"
    upload = client.put(image_url, files={"file": ("garment.png", data.getvalue(), "image/png")})
    assert upload.status_code == 200
    assert upload.json()["suggested_color"] == "#d7b482"
    assert client.get(image_url).headers["content-type"] == "image/webp"
    assert client.put(image_url, files={"file": ("garment.png", b"bad", "image/png")}).status_code == 422
    assert client.get("/api/v1/garments?search=oxford").json()[0]["id"] == top
    assert client.get("/api/v1/garments?limit=-1").status_code == 422

    looks = client.post("/api/v1/recommendations", json={"occasion": "Interview", "required": [top]}).json()
    assert [top, bottom] == looks[0]["ids"]
    assert all(dirty not in look["ids"] for look in looks)
    saved = client.post("/api/v1/outfits", json={"title": "Interview", "garment_ids": looks[0]["ids"]})
    assert saved.status_code == 201, saved.text
    oid = saved.json()["id"]
    layer = {"garment_id": top, "x": 30, "y": 55, "scale": 1, "angle": 15}
    assert client.put(f"/api/v1/outfits/{oid}", json={
        "title": "Interview", "garment_ids": [top, bottom], "layers": [layer],
    }).status_code == 200
    assert client.get("/api/v1/outfits").json()[0]["layers"] == [layer]
    book = client.post("/api/v1/lookbooks", json={"title": "Autumn", "items": [oid]})
    assert book.status_code == 201
    assert client.get("/api/v1/lookbooks").json()[0]["items"] == [oid]
    board = client.post("/api/v1/moodboards", json={"title": "Sand", "items": [top], "palette": ["#d7b482"]})
    assert board.status_code == 201
    assert client.get("/api/v1/moodboards").json()[0]["palette"] == ["#d7b482"]

    entry = {"outfit_id": oid, "day": date.today().isoformat()}
    for _ in range(2):
        assert client.post("/api/v1/calendar", json=entry).status_code == 201
        assert client.post("/api/v1/wears", json=entry).status_code == 201
    assert len(client.get("/api/v1/calendar").json()) == 1
    assert client.get("/api/v1/calendar").json()[0]["worn"] == 1
    assert client.get("/api/v1/analytics").json()["utilized"] == 2
    assert next(g for g in client.get("/api/v1/garments").json() if g["id"] == top)["wear_count"] == 1

    assert client.post("/api/v1/auth/logout").status_code == 200
    register(client, "other@example.com")
    assert client.get(image_url).status_code == 404
    assert client.post("/api/v1/outfits", json={"title": "Private", "garment_ids": [top]}).status_code == 404
    assert client.post("/api/v1/calendar", json=entry).status_code == 404
    assert client.get("/api/v1/lookbooks").json() == []
    assert client.put("/api/v1/moodboards/" + board.json()["id"], json={"title": "Private"}).status_code == 404
    credentials = {"email": "owner@example.com", "password": "a long local passphrase"}
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 200
    assert client.get("/api/v1/me").json()["theme"] == "sage"
    assert client.delete("/api/v1/me").status_code == 200
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 401


def test_mismatched_origin_is_rejected(client):
    assert client.post("/api/v1/auth/logout", headers={"Origin": "https://unrelated.example"}).status_code == 403
