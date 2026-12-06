from fastapi.testclient import TestClient

from app.server import app


def test_packing_list_deduplicates_items_and_is_private(tmp_path, monkeypatch):
    monkeypatch.setenv("STYLEOS_DATA_DIR", str(tmp_path))
    with TestClient(app) as client:
        client.post("/api/v1/auth/register", json={"email": "traveler@example.com", "password": "local passphrase"})
        shirt = client.post("/api/v1/garments", json={
            "name": "Oxford shirt", "category": "Shirts", "color": "white", "laundry": "dirty",
        }).json()["id"]
        outfits = [
            client.post("/api/v1/outfits", json={"title": title, "garment_ids": [shirt]}).json()["id"]
            for title in ("Travel day", "Dinner")
        ]
        payload = {"destination": "Jaipur", "starts": "2027-01-02", "ends": "2027-01-05", "outfit_ids": outfits}
        assert client.post("/api/v1/trips", json={**payload, "ends": "2027-01-01"}).status_code == 422
        created = client.post("/api/v1/trips", json=payload)
        assert created.status_code == 201
        tid = created.json()["id"]
        items_url = f"/api/v1/trips/{tid}/items"
        trips = client.get("/api/v1/trips").json()
        assert len(trips[0]["items"]) == 1
        assert trips[0]["items"][0]["available"] == 0
        iid = client.post(items_url, json={"name": "Passport"}).json()["id"]
        assert client.patch(f"{items_url}/{iid}", json={"packed": True}).status_code == 200
        assert any(item["id"] == iid and item["packed"] for item in client.get("/api/v1/trips").json()[0]["items"])
        client.post("/api/v1/auth/logout")
        client.post("/api/v1/auth/register", json={"email": "other@example.com", "password": "another passphrase"})
        assert client.get("/api/v1/trips").json() == []
        assert client.patch(f"{items_url}/{iid}", json={"packed": False}).status_code == 404
        assert client.post("/api/v1/trips", json=payload).status_code == 404
        assert client.get("/api/v1/trips").json() == []
