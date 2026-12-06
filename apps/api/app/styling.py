import colorsys
import itertools
import re

NEUTRALS = {"black", "white", "beige", "navy", "grey", "gray", "cream", "brown"}
NAMED = {"red": 0, "orange": 30, "yellow": 60, "green": 120, "blue": 230, "purple": 280, "pink": 330}
TOPS = {"tops", "shirts", "t-shirts", "blouses", "sweaters", "hoodies", "kurtis"}
BOTTOMS = {"trousers", "jeans", "shorts", "skirts"}
ONE_PIECE = {"dresses", "sarees", "salwar suits", "lehengas", "sherwanis"}
FORMAL = {"shirts", "blouses", "trousers", "dresses", "sarees", "blazers", "sherwanis", "lehengas"}


def hue(color):
    if color in NAMED:
        return NAMED[color]
    if re.fullmatch(r"#[0-9a-f]{6}", color):
        channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        angle, saturation, value = colorsys.rgb_to_hsv(*channels)
        if saturation >= .24 and value >= .22:
            return angle * 360
    return None


def harmony(first, second):
    if first == second or first in NEUTRALS or second in NEUTRALS:
        return 1
    a, b = hue(first), hue(second)
    if a is None or b is None:
        return .65
    difference = min(abs(a - b), 360 - abs(a - b))
    return 1 if difference <= 35 or difference >= 155 else .45


def recommend(garments, occasion, required=(), excluded=(), preferences=(), temperature=None):
    eligible = sorted(
        (g for g in garments if g["laundry"] in {"clean", "ready to wear"}
         and not g["archived"] and g["id"] not in excluded),
        key=lambda g: (g["id"] not in required, g.get("wear_count", 0), g["id"])
    )
    tops = [g for g in eligible if g["category"].lower() in TOPS][:35]
    bottoms = [g for g in eligible if g["category"].lower() in BOTTOMS][:35]
    full = [(g,) for g in eligible if g["category"].lower() in ONE_PIECE]
    shoes = [g for g in eligible if g["category"].lower() == "footwear"][:8]
    layers = [g for g in eligible if g["category"].lower() in {"blazers", "jackets"}][:8]
    formal = bool(set(re.findall(r"\w+", occasion.lower())) & {"formal", "interview", "wedding", "office"})
    rank = []
    for base in itertools.chain(itertools.product(tops, bottoms), full):
        for layer, shoe in itertools.product([None, *layers], [None, *shoes]):
            look = tuple(g for g in (*base, layer, shoe) if g is not None)
            ids = [g["id"] for g in look]
            if not set(required).issubset(ids):
                continue
            pairs = list(itertools.combinations(look, 2))
            color = sum(harmony(a["color"].lower(), b["color"].lower()) for a, b in pairs) / max(1, len(pairs)) if pairs else 1
            occasion_fit = (.4 + .6 * sum(g["category"].lower() in FORMAL for g in look) / len(look)) if formal else .8
            preference = sum(g["color"].lower() in preferences for g in look) / len(look) if preferences else .7
            weather = .7 if temperature is None else (1 if (temperature < 18) == bool(layer) else .3)
            compatibility = .65 + .35 * bool(shoe or layer)
            novelty = sum(1 / (1 + g.get("wear_count", 0)) for g in look) / len(look)
            factors = dict(color=color, occasion=occasion_fit, preference=preference, weather=weather, compatibility=compatibility, novelty=novelty)
            score = sum(value * weight for value, weight in zip(factors.values(), (.25,.20,.20,.15,.10,.10), strict=True))
            rank.append({"ids": ids, "score": round(score * 100), "factors": factors})
    return sorted(rank, key=lambda item: (-item["score"], item["ids"]))[:5]
