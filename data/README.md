# TortaAPP – seed adatbázis

Az Android app első indításkor ezeket a JSON fájlokat importálja. A séma a `/mnt/project-files/tortaapp/data-schema.md` (v1) szerint készült, néhány **opcionális** kiegészítéssel (lent jelölve). Pénznem: HUF, mennyiségek: `g`, `ml`, `db`.

| Fájl | Tartalom |
|---|---|
| `ingredients.json` | 77 alapanyag, kategória, kiszerelés, tájékoztató bolti ár (2026. dec.) |
| `cakes.json` | 33 torta (klasszikus magyar, nemzetközi, gyümölcsös, csokis, mousse, alkalmi), receptösszetevők az alapméretre, piaci árak forrással |
| `sizes.json` | 8 / 10 / 12 / 16 / 20 szelet ↔ 16 / 18 / 20 / 22 / 24 cm; 4 magasság (6/8/10/12 cm) |
| `decorations.json` | 55 díszítés 13 kategóriában (figura, habcsók, macaron, drip, csoki, cukormáz, fondant, virág, gyümölcs, szórócukor, felirat/topper, gyertya, egyéb) |
| `tools.json` | 21 munkaeszköz ár + várható használatszám (amortizáció) |
| `market_prices.json` | piaci árkutatás: források, szegmensenkénti ársávok méretenként, szeletár, felárak |
| `validate.py` | ellenőrző script + alapanyagköltség-táblázat (`python3 data/validate.py`) |

## Skálázás
Alapméret minden tortánál: `base_slices = 12` (20 cm), `base_height_cm = 8`.

```
faktor = (átmérő / 20)² × (magasság / 8)
mennyiség = amount × faktor
anyagköltség = Σ package_price_huf / package_size × mennyiség
```
`db` egységű tételeknél (tojás, citrom, zselatinlap) a skálázott értéket a UI felfelé kerekítheti.

## Kiegészítések a v1 sémához (mind opcionális)
- `cakes[].default_tool_ids` – a tortához jellemzően használt eszközök (`tools.json` id-k), az amortizáció előtöltéséhez.
- `cakes[].image_url` / `image_credit` – jelenleg `null`: szerzői jogvédett fotót nem tettünk a repóba, a Wikimedia nem volt elérhető a build környezetből. Az app helyőrzőt mutat, a felhasználó saját fotója felülírja.
- `decorations[].market_price_huf` + `market_source` – ha ismert, mennyit kér érte felárként egy tortaműhely (összehasonlításhoz).
- `decorations[].unit` lehet `db`, `torta`, `szett`, `csomag`, `emelet`. A `torta` egység a 12 szeletes alapra értendő, és az app a torta faktorával skálázhatja.
- `market_prices.json` (új fájl):
  - `sources[]`: `id, name, url, type, city, accessed, published?`
  - `segments[]`: `cukraszda_klasszikus`, `cukraszda_egyedi`, `hazi_tortas`, `premium`
  - `bands[]`: `segment, slices, min_huf, typical_huf, max_huf, source_ids[], date, note`
  - `slice_price`: általános Ft/szelet sáv
  - `surcharges[]`: fix (`min_huf/max_huf`) vagy százalékos (`percent_min/percent_max`) felárak
  - `refresh_interval_days`: 90. Az app ennyi idő után jelezheti, hogy az árak elavultak.

## Árak frissítése
1. Nyisd meg a `market_prices.json` → `sources[].url` oldalakat, és frissítsd az `accessed` dátumot.
2. Írd át a `bands[]` és a `cakes[].market_prices[]` értékeit, a `date` mező legyen az új hónap (`YYYY-MM`).
3. Az alapanyagárakat (`ingredients.json`) a KSH / bolti árakhoz igazítsd, és emeld az `updated` mezőt.
4. Futtasd: `python3 data/validate.py`.

A dinamikus (online) frissítéshez az app közvetlenül le tudja tölteni a `raw.githubusercontent.com/.../data/market_prices.json` fájlt, és az `updated` mező alapján eldöntheti, hogy újabb-e.

## Megjegyzések az adatokról
- A receptmennyiségek szakmai becslések egy 20 cm-es, 8 cm magas tortára, nem konkrét forrásból másolt receptek.
- Az alapanyagárak egy része (liszt, cukor, tojás, tej, olaj) 2026. decemberi bolti/KSH adat, a többi becslés. Az app úgyis a felhasználó saját vásárlási árát használja.
- A "házi tortás" ársáv becslés (a cukrászdai ár kb. 75–90%-a), mert nincs nyilvános összesítő róla.

## Tortaképek
- `cakes[].image_url`: alapértelmezett kép a Wikimedia Commonsról (`Special:FilePath/...?width=800`, 800 px széles). Az app első letöltéskor gyorsítótárazza, és a felhasználó saját fotója felülírja.
- `cakes[].image_credit`: "Szerző, licenc, Wikimedia Commons". CC BY / CC BY-SA képeknél ezt az appban meg kell jeleníteni.
- `cakes[].image_source_page`, `cakes[].image_license`: a forrásoldal és a licenc (opcionális mezők).
- `data/images.json`: a képek teljes listája szerzővel, licenccel és licenc URL-lel, valamint a `missing` lista. Ezekhez a tortákhoz nem találtunk olyan szabad licencű képet, ami tényleg az adott tortát ábrázolja, ezért ott `image_url = null`, és az app helyőrzőt mutat.
- Süteményképek (2026-12-14): `pastries.json` elemein ugyanazok a mezők vannak (`image_url`, `image_credit`, `image_source_page`, `image_license`). Az `images.json` `pastry_images` listája tartalmazza a szerzőt és a licencet, a `pastry_missing` lista pedig azokat a süteményeket, amelyekhez még nincs kép. Minden képet egyenként ellenőriztünk, hogy tényleg az adott süteményt vagy tortát mutassa.

## Tortánkénti piaci árak (2026-12-14 bővítés)
- `cakes[].market_prices[]` új mezői: `source_id` (→ `market_prices.json` `sources[].id`), `type` (`egesz` = teljes torta ára adott szeletszámra, `szelet` = pultban mért szeletár, ekkor `slices = 1`), `note`.
- `cakes[].market_summary` (új, opcionális):
  - `source_count`: hány forrásból van ár,
  - `whole_cake_price_per_slice`: {min, median, max} Ft/szelet a teljes tortás árakból,
  - `shop_slice_price_median`: a pultban mért szeletárak mediánja (ez jellemzően drágább a teljes tortánál),
  - `estimated_price_huf`: {"8","10","12","16","20"} becsült piaci ár, medián × szeletszám × méretfaktor (1,04 / 1,02 / 1,00 / 0,97 / 0,95), 100 Ft-ra kerekítve. Ha nincs teljes tortás ár, `null`.
- A források 11 új cukrászdai árlistával bővültek (Budapest, Eger, Sopron, Székesfehérvár, Nyíregyháza, Kozármisleny, Zala megye). A Hoffer "-tól" árai induló árak, és 8 szeletre vannak felvéve. A Marján egész torta árai szeletár × 16.

## Allergének
- `ingredients[].allergens`: lista ezekből: `gluten`, `tej`, `tojas`, `diofelek`, `foldimogyoro`, `szoja`, `szezam`. Üres lista = nincs fő allergén. A tipikus bolti terméket veszi alapul, a nyomokban előforduló allergéneket nem jelöli.
- `decorations[].allergens`: csak a recept nélküli (vásárolt) díszeknél. A recept alapú díszek allergénjeit az app az összetevőkből számolja.
- A torta allergénjei = az összetevők és a kiválasztott díszek allergénjeinek uniója.

## Sütemények és időszakok (2026-12-14)
- `cakes[]` új mezői: `type: "torta"`, `seasons: [...]`, `steps: [...]` (elkészítés lépésenként).
- `data/pastries.json` → `pastries[]`: ugyanaz a szerkezet, mint a tortáknál (`id, name, category, description, image_url, image_credit, prep_minutes, default_tool_ids, ingredients, steps, market_prices, market_summary`), plusz:
  - `type: "sutemeny"`, `category`: bejgli | aprosutemeny | szeletes | peksutemeny | kalacs | retes | desszert | sos
  - `seasons: [...]`
  - `yield`: `{base_unit: tepsi|rud|db|adag, base_label, base_pieces, base_weight_g, options:[{id, name, factor, pieces}]}`. Mennyiség = `amount × factor`.
  - `market_prices[]`: `{unit: db|kg|rud, quantity, price_huf, source, city, date, source_id, type: db|kg|rud|bolti, note}`. A `bolti` (szupermarket) árak csak tájékoztatók, a mediánba nem számítanak.
  - `market_summary`: `{source_count, price_per_piece:{min,median,max}, piece_label, estimated_price_huf:{option_id: Ft}, updated}` vagy `null`, ha nincs adat. A kg-os árakat a darabsúlyra (`base_weight_g / base_pieces`) számoltuk át, a bejgli rúdárakat 500 g-ról a 450 g-os rúdra.
- `data/seasons.json`: `seasons[]` = `{id, name, theme, priority, start/end "MM-DD" vagy start_rule/end_rule "easter" + *_offset_days, highlight}`, valamint `easter_dates` (2026–2032). Ha `end < start`, az időszak átnyúlik az év végén. Átfedésnél a nagyobb `priority` nyer. Az `egesz_ev` nem időszak, csak azt jelzi, hogy nincs kiemelt szezonja.

## Bolti árak és ritka termékek (2026-12-14)

- `data/store_products.json`: boltonkénti csomagárak a GVH Árfigyelőből (arfigyelo.gvh.hu) a sütéshez használt termékekre. Termékenként tartalmazza az aktuális árakat (`prices`, akciónál `promo: true` és `normal_price_huf`), egy heti előzményt legfeljebb 2 hónapra (`history`), és az elmúlt 2 hónap legolcsóbb árát bolttal és dátummal (`low_60d`). A GVH nem ad korábbi árakat, ezért az előzmény az első gyűjtéstől (2026-12-14) épül.
- A GVH csak egy kötelező termékkört listáz (liszt, cukor, olaj, tej, tejföl, tejszín, vaj, margarin, tojás, túró, kakaópor, háztartási keksz, néhány gyümölcs, földimogyoró, kávé).
- `data/rare_products.json`: kézzel karbantartott árak arra a 78 alapanyagra, ami nincs a GVH-ban (például mascarpone, zselatin, csokoládé, dió, mák, díszítők). Ugyanaz a szerkezet, `source: "kezi"`.
- Frissítés: egyelőre kézzel, kérésre. A gyűjtés a `tools/build_store_products.py GYUJTES.json [dátum]` paranccsal épül, és megtartja az előzményt, így később automatizálható.
