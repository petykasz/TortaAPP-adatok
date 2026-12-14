import os
#!/usr/bin/env python3
"""Seed adat ellenőrzése: hivatkozások, kötelező mezők, és alapanyagköltség-számítás mintának.
Futtatás: python3 data/validate.py"""
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
load = lambda n: json.load(open(os.path.join(D, n), encoding="utf-8"))
ing = {i["id"]: i for i in load("ingredients.json")["ingredients"]}
tools = {t["id"]: t for t in load("tools.json")["tools"]}
sizes = load("sizes.json")
diam = {s["slices"]: s["diameter_cm"] for s in sizes["sizes"]}
errors = []
def check_ids(owner, items):
    for x in items:
        if x["ingredient_id"] not in ing: errors.append(f"{owner}: ismeretlen ingredient_id {x['ingredient_id']}")
        if x["amount"] <= 0: errors.append(f"{owner}: nem pozitív mennyiség")
def cost(items, factor=1.0):
    return sum(ing[x["ingredient_id"]]["package_price_huf"] / ing[x["ingredient_id"]]["package_size"] * x["amount"] * factor for x in items)
ids = set()
cakes = load("cakes.json")["cakes"]
for c in cakes:
    if c["id"] in ids: errors.append(f"duplikált id {c['id']}")
    ids.add(c["id"]); check_ids(c["id"], c["ingredients"])
    for t in c.get("default_tool_ids", []):
        if t not in tools: errors.append(f"{c['id']}: ismeretlen tool {t}")
    for m in c["market_prices"]:
        for k in ("slices", "price_huf", "source", "date"):
            if k not in m: errors.append(f"{c['id']}: market_prices hiányzó {k}")
for d in load("decorations.json")["decorations"]:
    check_ids(d["id"], d.get("ingredients", []))
mp = load("market_prices.json"); src = {s["id"] for s in mp["sources"]}
for b in mp["bands"] + mp["surcharges"] + [mp["slice_price"]]:
    for s in b["source_ids"]:
        if s not in src: errors.append(f"ismeretlen source_id {s}")
if errors:
    print("\n".join(errors)); sys.exit(1)
print(f"OK: {len(cakes)} torta, {len(ing)} alapanyag, {len(tools)} eszköz\n")
print(f"{'torta':42} " + " ".join(f"{n:>4}sz/8cm" for n in diam) + "  12sz/12cm")
for c in cakes:
    base_d = diam[c["base_slices"]]
    row = [cost(c["ingredients"], (diam[n] / base_d) ** 2) for n in diam]
    tall = cost(c["ingredients"], 12 / c["base_height_cm"])
    print(f"{c['name'][:42]:42} " + " ".join(f"{v:9.0f}" for v in row) + f"  {tall:9.0f}")

# --- Sütemények és időszakok ---
pas = load("pastries.json")["pastries"]
seasons = load("seasons.json")
sids = {s["id"] for s in seasons["seasons"]} | {"egesz_ev"}
perr = []
for p in pas:
    if p["id"] in ids: perr.append(f"duplikált id (torta/sütemény) {p['id']}")
    ids.add(p["id"]); check_ids(p["id"], p["ingredients"])
    perr += [f"{p['id']}: ismeretlen időszak {s}" for s in p["seasons"] if s not in sids]
    perr += [f"{p['id']}: ismeretlen tool {t}" for t in p.get("default_tool_ids", []) if t not in tools]
    if not p.get("steps"): perr.append(f"{p['id']}: nincs elkészítési leírás")
    y = p["yield"]
    if not any(o["factor"] == 1 for o in y["options"]): perr.append(f"{p['id']}: nincs factor=1 opció")
    for m in p["market_prices"]:
        if m["source_id"] not in src: perr.append(f"{p['id']}: ismeretlen source_id {m['source_id']}")
for c in cakes:
    perr += [f"{c['id']}: ismeretlen időszak {s}" for s in c.get("seasons", []) if s not in sids]
    if not c.get("steps"): perr.append(f"{c['id']}: nincs elkészítési leírás")
perr += errors
if perr:
    print("\n".join(perr)); sys.exit(1)
print(f"\nOK: {len(pas)} sütemény, {len(seasons['seasons'])} időszak")
for p in pas:
    base = [o for o in p["yield"]["options"] if o["factor"] == 1][0]
    print(f"{p['name'][:42]:42} {base['name'][:22]:22} {cost(p['ingredients']):8.0f} Ft")

# --- Bolti termékek (store_products.json, rare_products.json) ---
def check_products(fn):
    pth = os.path.join(os.path.dirname(os.path.abspath(__file__)), fn)
    if not os.path.exists(pth):
        return
    d = json.load(open(pth, encoding="utf-8"))
    ing_ids = {i["id"] for i in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ingredients.json"), encoding="utf-8"))["ingredients"]}
    stores = {s["id"] for s in d["stores"]}
    seen = set()
    for p in d["products"]:
        assert p["id"] not in seen, f"{fn}: dupla id {p['id']}"; seen.add(p["id"])
        assert p.get("ingredient_id") in ing_ids or p.get("ingredient_id") is None, f"{fn}: ismeretlen alapanyag {p['id']}"
        assert p["unit"] in ("g", "ml", "db") and p["package_size"] > 0, f"{fn}: hibás kiszerelés {p['id']}"
        for pr in p["prices"]:
            assert pr["store"] in stores and pr["price_huf"] > 0, f"{fn}: hibás ár {p['id']}"
    print(f"OK: {fn}: {len(seen)} termék, {len(stores)} bolt")

check_products("store_products.json")
check_products("rare_products.json")
