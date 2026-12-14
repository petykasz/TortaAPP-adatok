"""store_products.json építése egy GVH Árfigyelő-gyűjtésből.

Használat:
    python tools/build_store_products.py GYUJTES.json [ÉÉÉÉ-HH-NN]

A GYUJTES.json formátuma (kézi gyűjtésnél és egy későbbi automatizálásnál is ugyanez):
    { "<ingredient_id>": [ [gvh_id, név, gvh_egység, gvh_kiszerelés, [[lánc, legkisebb_ár, normál_ár], ...]], ... ] }

A meglévő data/store_products.json előzményét megtartja: termékenként és hetente egy sort
(legkisebb ár, medián, legolcsóbb bolt, dátum), a 63 napnál régebbieket eldobja,
és ebből számolja a low_60d mezőt (az elmúlt 2 hónap legolcsóbb ára bolttal és dátummal).
"""
import datetime as dt
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "store_products.json")
KEEP_DAYS = 63
ACCENTS = str.maketrans("üöáéíóőúű", "uoaeiooou")


def store_id(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower().translate(ACCENTS)).strip("_")


def size_of(name, unit, packaging):
    """Kiszerelés g/ml/db-ban. A névben szereplő mennyiség az elsődleges (a GVH-adat néha hibás)."""
    m = re.findall(r"(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|db)\b", name.lower())
    if m:
        v, u = m[-1]
        v = float(v.replace(",", "."))
        if u == "kg":
            return round(v * 1000), "g"
        if u == "l":
            return round(v * 1000), "ml"
        return round(v), u
    p = float(packaging)
    if unit == "kg":
        return round(p * 1000), "g"
    if unit == "l":
        return round(p * 1000), "ml"
    return round(p), "db"


def main():
    raw = json.load(open(sys.argv[1], encoding="utf-8"))
    day = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date.today()
    iso = day.isocalendar()
    week = f"{iso[0]}-W{iso[1]:02d}"
    prev = {}
    if os.path.exists(OUT):
        prev = {p["id"]: p for p in json.load(open(OUT, encoding="utf-8"))["products"]}
    ings = {i["id"]: i for i in json.load(open(os.path.join(ROOT, "data", "ingredients.json"), encoding="utf-8"))["ingredients"]}
    stores, products = {}, []
    for ing_id, items in raw.items():
        for gvh_id, name, unit, packaging, chains in items:
            size, u = size_of(name, unit, packaging)
            prices = []
            for chain, min_amt, normal in chains:
                sid = store_id(chain)
                stores[sid] = chain
                promo = normal is not None and min_amt < normal
                e = {"store": sid, "price_huf": round(min_amt), "promo": promo, "date": day.isoformat()}
                if promo:
                    e["normal_price_huf"] = round(normal)
                prices.append(e)
            if not prices:
                continue
            pid = "gvh_" + gvh_id
            best = min(prices, key=lambda x: x["price_huf"])
            row = {"week": week, "min_huf": best["price_huf"],
                   "median_huf": round(statistics.median(p["price_huf"] for p in prices)),
                   "min_store": best["store"], "min_date": day.isoformat(), "promo": best["promo"]}
            hist = [h for h in prev.get(pid, {}).get("history", [])
                    if h["week"] != week and (day - dt.date.fromisoformat(h["min_date"])).days <= KEEP_DAYS]
            hist = sorted(hist + [row], key=lambda h: h["min_date"])
            low = min(hist, key=lambda h: (h["min_huf"], h["min_date"]))
            products.append({
                "id": pid, "name": " ".join(name.split()), "brand": None,
                "ingredient_id": ing_id if ing_id in ings else None,
                "category": ings.get(ing_id, {}).get("category"), "package_size": size, "unit": u,
                "source": "gvh", "gvh_id": gvh_id, "image_url": None,
                "prices": sorted(prices, key=lambda x: x["price_huf"]), "history": hist,
                "low_60d": {"price_huf": low["min_huf"], "store": low["min_store"],
                            "date": low["min_date"], "promo": low.get("promo", False)}})
    head = {
        "schema_version": 1, "updated": day.isoformat(), "week": week,
        "note": "Boltonkénti árak a GVH Árfigyelőből (arfigyelo.gvh.hu), a sütéshez használt termékekre. "
                "Az ár csomagár; az egységár = ár / package_size. Az akciós árak promo=true jelöléssel szerepelnek, "
                "mellettük a normál ár (normal_price_huf). A history termékenként és hetente egy sort tart, legfeljebb "
                "2 hónapra visszamenőleg; a low_60d ebből az elmúlt 2 hónap legolcsóbb ára bolttal és dátummal. "
                "A GVH nem ad korábbi árakat, ezért az előzmény az első gyűjtéstől épül. Kézi gyűjtés, a "
                "tools/build_store_products.py később automatizálható.",
        "coverage": "A GVH csak egy kötelező termékkört listáz (liszt, cukor, olaj, tej, tejföl, tejszín, vaj, margarin, "
                    "tojás, túró, kakaópor, háztartási keksz, néhány gyümölcs, földimogyoró, kávé). A többi alapanyag "
                    "a rare_products.json-ban van.",
        "stores": [{"id": k, "name": v} for k, v in sorted(stores.items())]}
    s = json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "products": [\n' + ",\n".join(
        "  " + json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in products) + "\n ]\n}\n"
    json.loads(s)
    open(OUT, "w", encoding="utf-8").write(s)
    print(f"{len(products)} termék, {len(stores)} bolt, {os.path.getsize(OUT)} bájt -> {OUT}")


if __name__ == "__main__":
    main()
