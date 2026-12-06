"""Create a separate, disposable demo account in the running local STYLEOS app."""
from datetime import date, timedelta
from pathlib import Path

import httpx

EMAIL = "demo@styleos.test"
PASSWORD = "StyleOS-Demo-2027!"
GARMENTS = (
    ("Oxford shirt", "Shirts", "white", "clean"),
    ("Sand trench coat", "Jackets", "beige", "clean"),
    ("Tailored trousers", "Trousers", "black", "clean"),
    ("Straight-leg jeans", "Jeans", "blue", "dirty"),
    ("Merino crewneck", "Sweaters", "grey", "drying"),
    ("Silk blouse", "Blouses", "cream", "ready to wear"),
    ("Linen blazer", "Blazers", "navy", "clean"),
    ("Block-print kurti", "Kurtis", "green", "clean"),
    ("Pleated midi skirt", "Skirts", "brown", "clean"),
    ("Cotton midi dress", "Dresses", "black", "ready to wear"),
    ("Leather loafers", "Footwear", "black", "clean"),
    ("Canvas trainers", "Footwear", "white", "ready to wear"),
    ("Sage floral wrap dress", "Dresses", "sage green", "clean"),
    ("Burgundy satin slip dress", "Dresses", "burgundy", "clean"),
    ("Navy belted shirt dress", "Dresses", "navy", "clean"),
    ("Ivory tiered maxi dress", "Dresses", "ivory", "clean"),
    ("Dusty rose pleated dress", "Dresses", "dusty rose", "clean"),
    ("Teal embroidered Anarkali dress", "Dresses", "teal", "clean"),
)


def seed():
    with httpx.Client(base_url="http://localhost:3000/api/v1/", timeout=10) as client:
        def send(method, path, data=None, **kwargs):
            response = client.request(method, path, json=data, **kwargs)
            response.raise_for_status()
            return response.json()

        registered = client.post("auth/register", json={"email": EMAIL, "password": PASSWORD})
        if registered.status_code == 409:
            print(f"{EMAIL} already exists. The existing account was left unchanged.")
            return
        registered.raise_for_status()

        try:
            send("PUT", "me", {
                "theme": "atelier", "aesthetics": ["Modern tailoring", "Indo-Western"],
                "colors": ["cream", "navy", "green"], "goals": "Build a repeatable work and travel wardrobe.",
                "onboarded": True,
            })
            pieces = {}
            assets = Path(__file__).resolve().parent / "demo_assets"
            for index, (name, category, color, laundry) in enumerate(GARMENTS, start=1):
                pieces[name] = send("POST", "garments", {
                    "name": name, "category": category, "color": color, "laundry": laundry,
                    "favorite": name in {"Sand trench coat", "Block-print kurti", "Leather loafers"},
                    "notes": "Sample wardrobe entry for the STYLEOS demo.",
                })["id"]
                photo = assets / f"garment-{index:02}.webp"
                send("PUT", f"garments/{pieces[name]}/image", files={
                    "file": (photo.name, photo.read_bytes(), "image/webp"),
                })

            looks = {}
            for title, names in {
                "Studio Workday": ("Oxford shirt", "Tailored trousers", "Linen blazer", "Leather loafers"),
                "Weekend in Jaipur": ("Block-print kurti", "Tailored trousers", "Sand trench coat", "Canvas trainers"),
                "Gallery Evening": ("Cotton midi dress", "Sand trench coat", "Leather loafers"),
                "Slow Sunday": ("Silk blouse", "Pleated midi skirt", "Canvas trainers"),
            }.items():
                garment_ids = [pieces[name] for name in names]
                looks[title] = send("POST", "outfits", {
                    "title": title, "garment_ids": garment_ids,
                    "layers": [
                        {"garment_id": gid, "x": 28 + 44 * (index % 2), "y": 28 + 44 * (index // 2),
                         "scale": 1, "angle": 0}
                        for index, gid in enumerate(garment_ids)
                    ],
                })["id"]

            today = date.today()
            for look, offset in (("Studio Workday", -4), ("Slow Sunday", -1),
                                 ("Gallery Evening", 1), ("Weekend in Jaipur", 3)):
                entry = {"outfit_id": looks[look], "day": (today + timedelta(days=offset)).isoformat()}
                send("POST", "calendar", entry)
                if offset < 0:
                    send("POST", "wears", entry)

            send("POST", "moodboards", {
                "title": "Ochre and Indigo", "notes": "A travel palette with warm neutrals and indigo.",
                "palette": ["#a68a72", "#394969", "#f5f1eb"],
                "items": [pieces[name] for name in ("Sand trench coat", "Linen blazer", "Block-print kurti")],
            })
            send("POST", "lookbooks", {
                "title": "City Weekend", "notes": "Three looks for travel, a gallery visit, and a quiet morning.",
                "items": [looks[name] for name in ("Weekend in Jaipur", "Gallery Evening", "Slow Sunday")],
            })
            tid = send("POST", "trips", {
                "destination": "Jaipur", "starts": (today + timedelta(days=3)).isoformat(),
                "ends": (today + timedelta(days=6)).isoformat(),
                "outfit_ids": [looks["Weekend in Jaipur"], looks["Gallery Evening"]],
            })["id"]
            for name in ("Phone charger", "Travel documents", "Toiletry bag"):
                iid = send("POST", f"trips/{tid}/items", {"name": name})["id"]
                if name == "Travel documents":
                    send("PATCH", f"trips/{tid}/items/{iid}", {"packed": True})

            totals = send("GET", "analytics")
            packing = next(trip["items"] for trip in send("GET", "trips") if trip["id"] == tid)
        except Exception:
            client.delete("me").raise_for_status()
            raise

        print(f"Demo account created. {totals['pieces']} garments, {totals['outfits']} outfits, "
              f"{totals['utilized']} garments worn and {len(packing)} packing items.")


if __name__ == "__main__":
    seed()
