from app.styling import harmony, recommend


def piece(gid, category, color, **details):
    return {"id": gid, "category": category, "color": color, "laundry": "clean", "archived": False, **details}


def test_color_heuristic():
    assert harmony("black", "red") == 1
    assert harmony("red", "orange") == 1
    assert harmony("red", "green") < harmony("red", "black")


def test_recommendations_respect_exclusions_and_requirements():
    wardrobe = [
        piece("shirt", "Shirts", "white"),
        piece("jeans", "Jeans", "blue"),
        piece("dress", "Dresses", "black"),
    ]
    assert recommend(wardrobe, "casual", required=["shirt"])[0]["ids"] == ["shirt", "jeans"]
    assert recommend(wardrobe, "casual", required=["shirt"], excluded=["jeans"]) == []
    assert recommend(wardrobe, "casual", excluded=["jeans"])[0]["ids"] == ["dress"]
