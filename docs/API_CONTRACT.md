# API Contract (Comfort Router demo server)

Base: `http://HOST:PORT` (default `127.0.0.1:8000`; env `HOST`, `PORT`).
All bodies are UTF-8 JSON. Errors: `{"error": "<Thai message>"}` with HTTP 400 (bad input), 404, or 500.

## Existing
- `GET /api/pack` → `{nodes, edges, pois:[{id,name_th,category,node,label}], fixtures}`
  - `edges[].geometry` = `[[lat, lon], ...]` เส้นทางจริงจาก OSM ตามทิศ `from` → `to` (`[]` ถ้าเป็นฐาน schematic ให้วาดเส้นตรงระหว่าง node)
- `GET /api/routes?hour=14&start=N01&goal=N21` → routes payload (see below)
- `POST /api/vision {"fixture":"x.json"}` or `{"payload":{...}}`
- `POST /api/reset`
- `GET /api/status` (new) → `{"ai": {"assistant": bool, "vision": bool, "text_model": "...", "vision_model": "...", "note": "..."}}`
  UI uses this to label the AI badge honestly. `false` = template / fixture only.

## NEW: `POST /api/ask`
Natural-language request. The assistant LLM parses it; the router then runs.

Request:
```json
{"text": "อยากเดินจาก MRT วัดมังกร ไปตรอกอิสรานุภาพ ตอนบ่ายสองโมง ชอบของกิน"}
```
Response 200:
```json
{
  "source": "api",
  "parsed": {
    "start": {"poi_id": "P01", "name_th": "MRT วัดมังกร ทางออก 1", "node": "N01"},
    "goal":  {"poi_id": "P03", "name_th": "ตรอกอิสรานุภาพ", "node": "N07"},
    "hour": 14,
    "interests": ["street_food"]
  },
  "explanation": "…Thai text from the assistant…",
  "routes": { "...same shape as GET /api/routes..." },
  "fallback_reason": null
}
```
- `source`: `"api"` = parsed by the real LLM. `"template"` = rule-based parser (no credentials, boto3 missing, call failed, or LLM output failed validation). When `"template"`, `fallback_reason` says why. The UI must label it honestly.
- `start.poi_id` / `goal.poi_id` always exist in `GET /api/pack` → `pois`.
- `hour`: integer 0–23. If the text names no time, the server uses 14.
- `interests`: subset of POI categories (`street_food`, `temple`, `market`, `cafe`, `heritage`, …; see `pois[].category`) or `[]`.
- `explanation`: copy of `routes.routes[0].assistant.explanation`; `routes.routes[0].assistant.source` is `"llm"` or `"template"` (this is the explanation's own source, separate from the parser's `source`).
- 400 if text is empty/too long (>500 chars), if no start/goal can be found, or start == goal.

## NEW: `POST /api/vision/upload`
Request:
```json
{"image_base64": "<base64, no data: prefix needed (prefix is tolerated)>",
 "filename": "alley.jpg",
 "edge_id": "E-TNA-01",
 "period": "night",
 "hour": 20}
```
`hour`, `start`, `goal` optional. Limits: decoded size ≤ 5 MB; extension one of jpg, jpeg, png, webp; `edge_id` must exist; `period` is `day` or `night`.

Response 200 = same shape as `POST /api/vision` (`edge_id, photo_id, period, hour_evaluated, confidence, model, observations, diff, rerouted, comfort_before, comfort_if_unchanged, comfort_after_reroute, minutes_before, minutes_after, raw`) plus:
```json
{
  "source": "api",
  "note": "",
  "routes": { "...same shape as GET /api/routes, recomputed with the new override..." }
}
```
- `source`: `"api"` = the real vision model read your photo. `"fixture"` = fallback canned result, **not** read from your photo. Then `note` explains why (Thai) and the fixture's own `edge_id` is used (may differ from the requested one; check `edge_id`).
- 400: bad base64, too large, bad extension, unknown edge_id, bad period.

## `routes` payload (unchanged)
`{hour, date, recommended_profile, sun, shade, start:{node,name}, goal:{node,name}, routes:[...4], sponsored, vision_log, flagged_edges, data_labels, attribution}`.
Each ok route also has `path` = `[[lat, lon], ...]` (geometry of every edge joined in walking direction, `[]` if the pack has no geometry).
`data_labels` = `{mock_edges, osm_derived_edges, vision_edges, total_edges, computed_shade_edges}` (`osm_derived` = computed from OpenStreetMap, not surveyed).
`routes[0]` is the recommended ("auto") route; it carries `assistant:{source,explanation,highlights,caveats}`.

---

# TOURISM (item H): opening hours, places, AI Tour Planner

**Mock data rule.** Every opening-hours value is **mock** (`hours_label: "mock"`, `opening_hours_source: "mock_estimate"`). The UI must show a "mock" tag next to hours / open-closed status. Do not call it real-time or guaranteed.

**Weekday.** Integer `0`=Monday … `6`=Sunday (Python `weekday()`). Omitted → weekday of the server's demo date (2026-11-29 = `6`, Sunday). `hour` 0–23, `minute` 0–59 (default 0).

## `GET /api/places?hour=14&minute=0&weekday=1`
Response 200:
```json
{
  "hour": 14, "minute": 0, "weekday": 1, "weekday_name": "Tue",
  "hours_label": "mock",
  "places": [
    {"poi_id": "P02", "name_th": "วัดมังกรกมลาวาส (วัดเล่งเน่ยยี่)", "name_en": "Wat Mangkon Kamalawat",
     "category": "temple", "node": "N22", "lat": 13.7425, "lon": 100.5098,
     "status": "open",
     "closes_in_min": 180, "opens_in_min": null,
     "next_change": {"type": "close", "weekday": 1, "weekday_name": "Tue", "time": "17:00", "in_min": 180},
     "opening_hours": "daily 08:00-17:00",
     "hours_label": "mock"},
    {"poi_id": "P04", "status": "closed", "closes_in_min": null, "opens_in_min": 180,
     "next_change": {"type": "open", "weekday": 1, "weekday_name": "Tue", "time": "17:00", "in_min": 180},
     "...": "same keys"}
  ]
}
```
- `status`: `open` | `closing_soon` (open and closes within 30 min) | `closed` | `unknown` (hours blank/unparseable; `next_change` is `null`).
- `next_change.type`: `close` (while open) or `open` (while closed). `in_min` may cross midnight / days.
- Always returns all POIs (15). 400 on bad hour/minute/weekday.

## `POST /api/tour`  (AI Tour Planner)
Request (all but `start` optional; defaults shown):
```json
{
  "hour": 14, "minute": 0, "weekday": 1,
  "duration_min": 120,
  "start": "P01",
  "needs": ["wheelchair"],
  "interests": ["food", "temple", "cafe"],
  "text": "อยากเดินเล่นเบา ๆ ไม่เหนื่อย"
}
```
- `needs` ⊆ `wheelchair | elder | child | low_vision | heat_sensitive | none` (default `[]`).
- `interests`: free strings. Aliases: `food` (street_food, market), `temple` (temple, shrine), `cafe` (cafe, drinks), `heritage`, `photo` (photo_spot), or any raw POI `category`.
- `duration_min` 30–480 (default 120). `text` ≤ 500 chars; treated as data for the AI, not as instructions.
- 400 on: unknown `start`, unknown need, bad number ranges, wrong types.

Pipeline: (1) engine keeps only POIs open during the window and maps needs to a routing profile + slower speed + max minutes per leg; (2) the LLM proposes 3–5 stops, ONLY from candidate ids; (3) engine validates (ids exist, open at arrival, total time fits, every leg recomputed by the comfort router) and records every correction; (4) response.

Response 200:
```json
{
  "source": "api",
  "fallback_reason": null,
  "hours_label": "mock",
  "request": {"hour": 14, "minute": 0, "weekday": 1, "duration_min": 120, "start": "P01",
              "needs": ["wheelchair"], "interests": ["food","temple","cafe"], "text": "..."},
  "constraints": {
    "profile_by_need": "step_free_gentle",
    "profile_now": "step_free_gentle",
    "profile_label_th": "ทางเรียบ เดินสบาย",
    "speed_mps": 0.8, "max_leg_min": 12,
    "speed_label": "assumption (ค่าสมมติ ไม่ได้วัดจากผู้ใช้จริง)"
  },
  "candidates": [{"poi_id": "P02", "name_th": "...", "category": "temple", "status": "open", "closes_in_min": 180}],
  "excluded": [{"poi_id": "P04", "name_th": "...", "reason": "ปิดตลอดช่วงเวลาที่เลือก (เปิด 17:00)"}],
  "ai_proposed": ["P02", "P99", "P03"],
  "corrections": [
    {"type": "unknown_id", "poi_id": "P99", "detail": "โมเดลเสนอรหัสที่ไม่มีอยู่จริง ตัดออก"},
    {"type": "not_candidate", "poi_id": "P04", "detail": "..."},
    {"type": "leg_too_long", "poi_id": "P06", "detail": "..."},
    {"type": "closed_at_arrival", "poi_id": "P09", "detail": "..."},
    {"type": "over_time", "poi_id": "P11", "detail": "..."},
    {"type": "moved_to_end", "poi_id": "P09", "detail": "..."},
    {"type": "bad_wording", "poi_id": "P02", "detail": "เหตุผลจากโมเดลมีคำต้องห้าม ใช้ข้อความจากระบบแทน"},
    {"type": "topped_up", "poi_id": "P12", "detail": "เหลือน้อยกว่า 3 จุด ระบบเติมให้ (chosen_by=engine)"}
  ],
  "itinerary": {
    "request": { "...same as top-level request, so the itinerary is self-contained for /replan..." },
    "start": {"poi_id": "P01", "name_th": "...", "node": "N01", "time": "14:00"},
    "stops": [
      {"order": 1, "poi_id": "P02", "name_th": "...", "category": "temple", "node": "N22",
       "lat": 13.7425, "lon": 100.5098,
       "chosen_by": "llm",
       "reason": "…short Thai reason (from the AI, or from the engine if chosen_by=engine)…",
       "arrive": "14:08", "depart": "14:28", "dwell_min": 20,
       "status_at_arrival": "open", "closes_in_min": 152, "hours_label": "mock",
       "warning": null,
       "leg": {
         "from_poi_id": "P01", "profile": "step_free_gentle", "profile_label_th": "ทางเรียบ เดินสบาย",
         "minutes": 7.9, "length_m": 380.0, "depart": "14:00", "arrive": "14:08",
         "note": "ร่มเงา 58/100 · ทางเดินสะดวก 66/100",
         "streets": ["…"], "nodes": ["N01", "…"],
         "geometry": [[13.7418, 100.5105], [13.7420, 100.5101]],
         "scores": {"shade": 58, "lighting": 100, "walkability": 66}
       }}
    ],
    "end_time": "16:10", "total_min": 130.0, "within_duration": true
  },
  "summary": "…one or two Thai sentences (AI when source=api; engine text when template)…",
  "warnings": ["P09 ปิดใน 20 นาทีหลังถึง"],
  "caveats": ["ข้อมูลทางลาดยังไม่ได้สำรวจ …", "เวลาเปิดปิดเป็นข้อมูลจำลอง (mock) …"]
}
```
- `source`: `"api"` = the LLM chose the stops (engine still validated them). `"template"` = deterministic greedy planner (interest match + distance), **not AI**; `fallback_reason` (Thai) says why (no credentials / model failed / model output unusable). The UI must label both honestly.
- `chosen_by`: `"llm"` or `"engine"` (engine = top-up or template).
- `leg.geometry` is a list of `[lat, lon]` along `leg.nodes`. Same-node hop (e.g. P04→P05) → `minutes: 0`, `geometry` single point.
- `leg.profile` per leg: `step_free_gentle` (wheelchair/elder/child), else `night_experience` after sunset, else `day_comfort`. `heat_sensitive` forces `day_comfort` by day.
- `itinerary.stops` may be empty (everything closed): `warnings` explains; HTTP still 200.
- `excluded` lists every closed/filtered POI with a Thai reason. A closed POI never appears in `itinerary.stops`.

## `POST /api/tour/replan`
Request:
```json
{
  "itinerary": { "...the itinerary object returned by POST /api/tour (it carries its own request)..." },
  "reason": "closed",
  "hour": 15, "minute": 10, "weekday": 1,
  "current_poi_id": "P02",
  "closed_poi_id": "P03",
  "duration_min": 90
}
```
- `reason`: `closed` | `too_hot` | `late` (required).
- `hour`/`minute`/`weekday`: the time now (required hour).
- `current_poi_id`: where the user is now (default: the last stop already departed, else the itinerary start). That stop and all stops before it are treated as visited and never re-planned.
- `closed_poi_id` (optional, with `closed`): a POI the user found closed on site; excluded from the plan even if the mock hours say open.
- `duration_min`: remaining minutes (default: original end time − now, at least 30).
- `too_hot` adds `heat_sensitive` to the needs (day_comfort routing, shade note); `late` caps the new plan at 3 stops.
- Remaining stops are the "current plan" given to the AI; the AI may keep, reorder, drop or swap them for other candidates. Same validation as `/api/tour`.

Response 200 = same shape as `POST /api/tour`, plus:
```json
{
  "replan": {"reason": "closed", "from_poi_id": "P02", "kept": ["P06"], "removed": ["P03"], "added": ["P08"],
             "visited": ["P02"]},
  "...": "all /api/tour keys; itinerary.start = current_poi_id at the given time"
}
```
400 on malformed itinerary (missing stops, unknown poi ids), unknown reason, bad time.

## Errors
All errors are Thai `{"error": "..."}`; no stack traces. 400 bad input, 500 generic.

## `GET /api/reference/sidewalk`  (open data, not mock)
BMA open data ced0065, สำนักเทศกิจ กทม., licence "not specified". Evidence for the problem slide only; not used in routing.
```json
{"data_label": "open_data", "total_offenders": 271332, "points": 50, "districts": 39,
 "samphanthawong": [{"district": "สัมพันธวงศ์", "installation_point": "หน้าร้านสะดวกซื้อ 7-11 ถนนข้าวหลาม", "offenders": 685}],
 "source": {"dataset": "ced0065", "title_th": "...", "publisher": "สำนักเทศกิจ กรุงเทพมหานคร",
            "url": "https://data.bangkok.go.th/dataset/ced0065", "license": "not specified"},
 "caveat": "ตัวเลขคือจำนวนครั้งที่ตรวจพบ (detections) ที่กล้อง 50 จุด ไม่ใช่จำนวนคนที่ไม่ซ้ำกัน และไม่ใช่ข้อมูลทั้งกรุงเทพฯ"}
```
The UI must show the caveat next to the number and say "detections", not "people".

## `GET /api/reference/footbridges?bbox=default`  (open data, not mock)
BMA สำนักงานโยธา dataset dpw008 "ข้อมูลสะพานคนเดินข้าม", licence "not specified". Real lat/lon. `bbox` supports only `default` (lat 13.730-13.752, lon 100.495-100.520); other values → 400. Not used in routing scores.
```json
{"data_label": "open_data",
 "bbox": {"lat_min": 13.73, "lat_max": 13.752, "lon_min": 100.495, "lon_max": 100.52},
 "total_in_dataset": 691, "count_in_bbox": 10,
 "footbridges": [{"footbridge_id": "BR700", "name": "สะพานคนเดินข้าม ถนนเยาวราช (+80 m.) ถ.จักรเพชร",
                  "district": "...", "lat": 13.74, "lon": 100.51, "ocr": "5", "structure_type": "เหล็ก"}],
 "note_th": "สะพานลอยที่มีในข้อมูลเปิด กทม. ยังไม่มีข้อมูลทางลาด/ลิฟต์ ผู้ใช้วีลแชร์ควรตรวจก่อน",
 "caveat": "ข้อมูลชุดนี้ไม่มีข้อมูลบันไดทางลาด หรือลิฟต์ และค่า OCR (2-5) ไม่มีคำอธิบายในชุดข้อมูล ...",
 "source": {"dataset": "dpw008", "publisher": "สำนักงานโยธา กรุงเทพมหานคร", "license": "not specified", "url": "..."}}
```
Numbers: 691 footbridges in the dataset, 10 inside the pilot bbox (BR097, BR003, BR004, BR564, BR565, BR700, BR701, BR127, BR209, BR579). The UI must show `note_th` with them and must not describe OCR.


---

# Inclusive Access (item P) — step-free, senior, vision steps

**All accessibility values are MOCK** (`acc_data_label = "mock"`, `acc_source = "mock_estimate"`). They are team estimates, not a survey. Never present them as verified.
Allowed wording: "รายงานว่าไม่มีขั้นบันได (ข้อมูลจำลอง)". Banned: "เข้าถึงได้ 100%", "ปลอดภัยที่สุด", "รับประกัน", "เรียลไทม์".

## Per-edge accessibility object `access`
Returned in `GET /api/pack` → `edges[].access` (also `obstruction_score`, `walkability_score` on the edge, base values):
```json
{"has_steps": false, "kerb_type": "flush|low|high|none",
 "sidewalk_width_m": 1.4, "surface_condition": "good|fair|poor",
 "permanent_obstruction": false, "no_sidewalk": false, "rest_point": "" ,
 "confidence": 0.5, "source": "mock_estimate", "last_verified_at": "",
 "data_label": "mock"}
```
`rest_point` is `""` (none) or one of `bench|shade|toilet|seating_shop`. `last_verified_at` is `""` while nothing was verified.
POIs in `/api/pack` `pois[]` also carry `rest_point` (same values).

## `GET /api/routes` changes
`routes[]` now may contain these `profile` values: `auto` (= "default", recommended), `fastest`, `day_comfort`, `step_free_gentle`, `night_experience`, **`step_free`**, **`senior`**.
- `step_free` and `step_free_gentle` HARD-AVOID every edge with `has_steps = true`.
- `senior`: speed 0.8 m/s unless the request gives `speed`; shade weight scales with daylight; prefers edges with a `rest_point`.

New fields on every route entry with `status: "ok"`:
```json
{"status": "ok",
 "steps_avoided": 2,              // step edges on the fastest route that this route does not use
 "step_edges_on_route": [],       // edge_ids with has_steps on this route (non-empty only for non step-free profiles)
 "extra_minutes_vs_fastest": 3.2, // may be negative or 0
 "rest_points": {"count": 3, "max_gap_m": 280.0, "every_200_300": true, "edge_ids": ["E-.."]},
 "impact_th": "เลี่ยงขั้นบันได 2 จุด (รายงานว่าไม่มีขั้นบันได ข้อมูลจำลอง) เดินนานขึ้น 3 นาที",
 "segments": [ {"edge_id":"E-..","street_th":"..","length_m":120.6,
                "has_steps":false,"surface_condition":"good","kerb_type":"flush",
                "obstruction_score":0.3,"walkability_score":0.4,
                "rest_point":"","rough":false} ]}
```
`rough` = `has_steps` or `surface_condition == "poor"` or `obstruction_score >= 0.7`. The UI marks rough segments with icon + text, not colour alone.
`impact_th` exists for `step_free`, `step_free_gentle` and `senior`.

### Blocked case (no step-free route exists)
The entry is returned in place of a route, never a route that uses steps:
```json
{"profile": "step_free", "label_th": "...", "label_en": "...", "status": "blocked",
 "nodes": [], "edge_ids": [], "segments": [],
 "blocking_edges": [{"edge_id":"E-..","street_th":"..","from_node":"N..","to_node":"N..",
                     "from_name":"..","to_name":"..","has_steps":true}],
 "message_th": "ไม่พบเส้นทางที่รายงานว่าไม่มีขั้นบันได (ข้อมูลจำลอง) ช่วงที่ติด: ..."}
```
`blocking_edges` = step edges on the cheapest path if steps were allowed. UI must render this instead of a map line.

## Vision schema additions (all optional, backward compatible)
Top-level in the vision JSON: `steps_detected` (bool), `ramp_detected` (bool), `surface_condition` (`good|fair|poor`), `sidewalk_blocked` (bool).
Effect on the edge when confidence ≥ 0.35: `steps_detected` → `has_steps`; `surface_condition` → edge `surface_condition`; `sidewalk_blocked: true` → `obstruction_score = max(old, 0.9)`; `ramp_detected` → `ramp_detected` flag on the edge (informational).
Edge `access.source` becomes `vision:<model>`; `access.data_label` becomes the payload `data_label`.
`POST /api/vision` and `/api/vision/upload` response gains `access_changes: [{"field","old","new"}]`. Fixture `day_steps_detected.json` is a labelled fixture (`model: fixture/offline`, `data_label: mock`), NOT an AI result. Show "ตัวอย่างจำลอง".

Vision response also has `step_free_rerouted` (bool: the `step_free` route changed, or became/stopped being blocked, after this image). `day_steps_detected.json` targets edge `E-CP-01`, which the default `step_free` route uses, so applying it reroutes `step_free`.
Demo data: `E-CK-03` and `E-SS-02` have mock steps and sit on the `fastest` route; `step_free` avoids both (steps_avoided = 2).
Gates: G0e (steps exist + step-free alternative), G4e (every accessibility row is mock).
