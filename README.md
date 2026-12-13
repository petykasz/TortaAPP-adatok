# TortaAPP adatok

A TortaAPP Android app innen tölti le hetente a friss torta-, díszítés-, alapanyag- és piaci árakat
(`data/` mappa, `main` ág). Az app a `updated` mező alapján dönti el, hogy újabb-e az adat.

- `data/cakes.json`, `data/ingredients.json`, `data/decorations.json`, `data/tools.json`, `data/sizes.json`
- `data/market_prices.json` – piaci ársávok, források
- `data/arfigyelo_config.json` – az Árfigyelő (arfigyelo.gvh.hu) lekérdezés beállításai. Ha az oldal megváltozik, elég ezt átírni.

Árfrissítés után emeld az érintett fájl `updated` mezőjét (YYYY-MM-DD), és futtasd: `python3 data/validate.py`.
