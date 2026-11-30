# Data derivation: how `edge_scores.csv` is computed

Status of all scores: `data_label=osm_derived` (in the data repo this was `data_status=derived_osm`; same meaning). They come from OpenStreetMap and other open data, and nobody has checked them on site (`last_verified_at` is empty). Do not present them as measured. Show them as "Derived from OSM" and the team-assessed ones as "Pilot-assessed".

Pipeline in this repo: `python3 scripts/fetch_context.py` (once, needs internet, see `data/raw/PROVENANCE.md`) wrote `data/raw/*`. `python3 tools/import_osm.py` (offline, deterministic, no random values) reads `data/raw/` and the team's schematic `data/demo_pack/*.csv`, then rewrites them in place. Every team ID is kept. Unlike the data repo (which selected its own segments), the team's 48 edges are fixed; each is the real walking path between its two mapped OSM nodes. The formulas below are the data repo's, applied along that path.

## Sources

| File | Source | Licence |
|---|---|---|
| `data/raw/osm_ways.json`, `osm_pois.json`, `osm_context.json` | OpenStreetMap via Overpass (context base timestamp is in `osm_context.json` > `osm3s.timestamp_osm_base`) | ODbL, © OpenStreetMap contributors |
| `data/raw/weather_openmeteo.json` | Open-Meteo archive API, last 30 complete days, hourly | CC BY 4.0 |
| `data/raw/commons_photos.json` | Wikimedia Commons API (geosearch + imageinfo) | each file has its own licence |

## Method common to all scores

- Each segment is sampled every ~10 m along its geometry (sample = centre of each ~10 m piece).
- Minimum effective length is 30 m. A segment shorter than 30 m is replaced for measurement by a straight 30 m line through its midpoint along its direction. All "per 100 m" values divide by the effective length.
- Distances use a local flat projection (metres) around 13.737, 100.512.
- Buildings use a 40 m grid index. Other layers are scanned directly (hundreds of objects).
- Normalisation: for density features, values are clipped at the 95th percentile over the 48 edges, then min-max scaled to 0..1, rounded to 2 decimals. Clipping keeps a single dense segment from squeezing everything else toward 0. Shade is already a 0..1 ratio and is not rescaled.
- POIs = OSM elements with a `shop` or `amenity` tag or `opening_hours`, from `osm_context.json` plus `osm_pois.json`, deduplicated by OSM type and id. Ways and relations use the centre of their bounds.

## shade_score_day

```
covered   = share of samples within 4 m of a way tagged covered=yes, arcade=* (not "no") or tunnel=building_passage
enclosure = share of samples with a building within 10 m on BOTH sides
            (probes every 2 m, 2..10 m, left and right of the local direction, point-in-polygon on building ways)
trees_100 = trees within 12 m of the segment per 100 m
            (natural=tree nodes, plus one tree per ~6 m along natural=tree_row ways)
shade     = covered + (1 - covered) * (0.6 * enclosure + 0.4 * min(1, trees_100 / 3))
```

A fully covered segment scores 1.0. 3 trees per 100 m counts as full tree cover (a chosen target, not measured). Building height is not used: shade from buildings depends on height and sun angle, which OSM mostly lacks. Confidence 0.5.

## lighting_score_night

- If the segment has an OSM `lit` tag (own tags first, then `osm_context.json`): `yes` = 1.0, `no` = 0.0. Confidence 0.6. Here the tag is read from the OSM ways on the path, weighted by length; it is used only when at least half of the path length carries a `lit` tag (14 ways in the cache have `lit=yes`), otherwise the proxy is used.
- Otherwise: `0.8 * open_poi_norm + 0.2 * road_class`, where `open_poi_norm` is the normalised activity density below and `road_class` is primary 1, secondary 0.67, tertiary 0.33, anything else 0. Confidence 0.3.

It is a proxy: shop fronts and open venues light a street, but the score does not measure light. This is why lighting and activity are strongly correlated.

## activity_score_night

```
open_w   = sum over POIs within 30 m of the segment of:
             1.0  if opening_hours is known and open on Saturday at 20:00
             0.3  if opening_hours is missing or unparseable AND amenity is restaurant, cafe, bar, fast_food, pub, nightclub or marketplace
             0    otherwise (closed, or unknown hours on other POIs)
score    = normalise(open_w per 100 m)
```

Assumption: evaluation time is Saturday 20:00, a normal day (public holidays, "PH", are ignored). The unknown-hours weight 0.3 is a chosen number: most Yaowarat food places carry no hours in OSM. The hours parser supports `24/7`, day ranges and lists (`Mo-Fr`, `Sa, Su`, wrap-around such as `Th-Tu`), several time ranges, `off`, `PH off` (ignored), several `;` rules where later rules override the same days, and ranges past midnight (`18:00-03:00`, `24:00`). Anything else (for example a day list with no times) counts as unknown. Self-test runs on each build. Confidence 0.5.

## obstruction_score (weakest proxy)

```
raw   = shops within 15 m per 100 m  +  2 * (share of samples within 30 m of a marketplace)
score = normalise(raw)
```

Shop density stands in for pavement clutter (goods, stalls, parked motorbikes) and the marketplace term for market crowding. OSM does not record real obstructions. Confidence 0.2.

## Other columns

- `confidence` = minimum of the per-score confidences used for the row. Because obstruction is always 0.2, it is 0.2 on every row. Per-score confidences are the ones above.
- `has_steps` comes from `highway=steps`. Accessibility columns (`kerb_type`, `sidewalk_width_m`, ...) are unchanged and still `unknown`.
- Audit columns: `open_poi_count_20h` (the weighted `open_w`, so it can be fractional), `tree_count` (trees within 12 m), `enclosure_ratio`.
- `photo_id` = closest licensed Commons photo within 25 m, if any.

## photos.csv

From `commons_photos.json`: Commons files found within 150 m of points sampled every ~150 m along the segments. Kept if the licence is CC0, Public domain, CC BY or CC BY-SA (any version) and the file is JPEG, PNG or WebP. Each is snapped to the nearest segment, dropped if farther than 25 m. Image files are not downloaded. `thumb_url` is Commons' 960 px thumbnail bucket (the API returned 960, not 800). `suitable_for_vision` and `review_note` are empty until someone looks at the photos. Geotags on Commons are often approximate, so a photo may show a different street than its `edge_id`. Show `attribution_text` and link `page_url` wherever a photo is displayed.

## weather.json

Mean over the last 30 complete days at 14:00 and 20:00 (Asia/Bangkok) of apparent temperature, temperature and shortwave radiation. The archive returned no `uv_index`, so it is `null` and shortwave radiation is the sun proxy. Source: Open-Meteo (CC BY 4.0).

## Known weaknesses

- Nothing is field-checked. Shade ignores building height and tree canopy size.
- Lighting has no real input. Obstruction is a shop-density proxy.
- OSM `opening_hours` is sparse. The 0.3 weight for unknown hours drives much of the activity score.
- Wide roads (Yaowarat, Rama IV) have no building within 10 m on both sides, so they score ~0 for shade even where awnings exist.
- Scores are relative to these 48 edges (percentile clipping), not absolute.

## Team repo additions (not in the data repo)
These columns the data repo did not have, so this repo defines them. They are proxies, not measurements.
- **Edge path and `length_m`**: Dijkstra over the OSM walkable graph (all ways listed in `import_osm.py` `WALKABLE`, `oneway` ignored for pedestrians, private/`foot=no` excluded) between the two OSM nodes mapped to `from_node` and `to_node`. Ways whose name matches the team's street (`STREET_OSM_NAMES`) cost 1x, other ways 2x, `highway=steps` 4x extra, so a named street is preferred but not forced. `osm_match` says how it went: `named_full` (>=80% of the path length on the named street), `named_partial`, `named_low`, or `no_named_street` (the team's street name does not exist in OSM, plain shortest path). `named_street_pct` has the number. Stored in `edges.csv` as `geometry` = `"lon lat;lon lat;..."` and `osm_way_ids`.
- **`walkability_score`** = length-weighted mean of a score per OSM `highway` class: pedestrian 1.0, footway 0.9, path 0.8, corridor 0.8, living_street 0.8, residential 0.7, service 0.6, unclassified 0.6, tertiary 0.45, secondary 0.3, primary 0.25, steps 0.3. It says how pedestrian-friendly the way class is. It does not know about sidewalk width, surface or traffic speed. Confidence is the common 0.2.
- **`h_over_w`**: at each 10 m sample a ray is cast left and right up to 25 m until it hits a building polygon. Width = the two distances added (minimum 2 m). Height = mean of the two buildings' height (`height` tag, else `building:levels` x 3 m, else 3 levels = 9 m, because 1351 of 3988 buildings have levels and the median is 3). `h_over_w` = median over the samples that hit on both sides, clipped to 0.2-4.0. It is used only when at least 30% of the samples hit on both sides; otherwise the team's value is kept and `h_over_w_source=team_mock_kept` (else `osm_buildings`).
- **`awning_cover`**: share of samples within 4 m of an OSM covered way (same layer as `covered` in the shade formula). Used when it is above 0 (`awning_source=osm_covered`). OSM has almost no awning tags, so most edges keep the team's value (`awning_source=team_mock_kept`), which is still a guess. `sunshade.py` combines `h_over_w` and `awning_cover` with the sun position at request time and overrides `shade_score_day` at runtime. So the stored `shade_score_day` is only the base value, and the real inputs to the shade shown in the UI are these two columns.
- **`bearing_deg`**: length-weighted mean axis (0-180 deg) of the path, used by `sunshade.py` instead of the straight line between the two end nodes, because real paths are not straight.
- **`has_steps`**: 1 if the path contains a `highway=steps` way, else 0. `acc_source` lists the way ids. Everything else in the accessibility group (`kerb_type`, `sidewalk_width_m`, `surface_condition`, `permanent_obstruction`, `no_sidewalk`, `rest_point`) stays the team's mock value, so `acc_data_label=mock`. The team's earlier mock steps on `E-CK-03` and `E-SS-02` are not kept: OSM shows no steps there.
- **Node mapping** and the choice for each team node: `docs/osm_mapping.md`.
- `weather.json` is copied in but no code reads it.

## Known weaknesses in this repo
- The schematic topology of the team graph does not match real streets everywhere (see `docs/osm_mapping.md`). Several edges are long detours on real streets, so total length grows from 7038 m to 12023 m.
- The same weaknesses as above, plus: `E-HL-01` goes to a proxy node for Hua Lamphong MRT (not in the cache), 1082 m long.
- Every route from `N01` starts with the `highway=steps` of MRT Exit 1 (way 1372975394), so `step_free` and `step_free_gentle` are blocked from `N01`. Exit 2 (OSM node 12617978887) is not a node in the pack.
