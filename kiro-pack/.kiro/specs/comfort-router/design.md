# Design — Bangkok Comfort Router

## ภาพรวม flow

```
ข้อความไทย ─▶ [AI 1: intent] ─▶ validate id ─▶ [solar] ─▶ [cost + Dijkstra ×4] ─▶ [score]
                    │ fail                                                         │
                    ▼                                                              ▼
              ฟอร์มเลือกเอง                                          [AI 4: explain] ─▶ validate ตัวเลข
                                                                                   │
ภาพถนน ─▶ ตรวจไฟล์ ─▶ [AI 3: vision] ─▶ schema 7 ข้อ ─▶ confidence ≥ 0.35 ─▶ ทับคะแนน ─▶ คิดเส้นทางใหม่
```

ทุกลูกศรที่มี AI เป็น pipeline ของ `pipeline.py` และบันทึกลง `ai_trace`

## ข้อมูล (data/demo_pack)

| ไฟล์ | คอลัมน์สำคัญ |
|---|---|
| nodes.csv | node_id, name_th, lat, lon, is_transit_entrance, data_label |
| edges.csv | edge_id, street_name_th, kind, from_node, to_node, length_m, h_over_w, awning_cover |
| edge_scores.csv | edge_id, shade_score_day, lighting_score_night, activity_score_night, obstruction_score, walkability_score, confidence |
| demo_pois.csv | poi_id, name_th, name_en, category, nearest_node |
| sponsor_candidates.csv | sponsor_id, poi_id, display_name, preferred_profile, consent_status |
| profiles.json | walk_speed_mps=1.15, confidence_floor=0.4, profiles{weights}, comfort_score_mix |
| vision_schema.json | JSON Schema ของผล vision |

kind ที่มี: arterial, local_street, market_alley, arcade

## solar.py

- `solar_position(y, m, d, hh, mm, lat, lon, tz=7.0) -> (altitude_deg, azimuth_deg)` สูตร NOAA
  (declination, equation of time, hour angle) — ค่าอ้างอิง: 29 พ.ย. 12:00 กรุงเทพฯ มุมเงยราว 55°
- `segment_bearing(lat1, lon1, lat2, lon2) -> 0..180`
- `shade_fraction(bearing, h_over_w, alt, az, awning)`:
  - alt ≤ 0.5 → 1.0
  - θ = (az − bearing) mod 180
  - geometric = clamp(h_over_w · |sin θ| / tan(alt), 0, 1)
  - combined = 1 − (1 − geometric)(1 − awning)
- `daylight_blend(alt, lo=-6, hi=14) = clamp((alt − lo)/(hi − lo), 0, 1)`
- `auto_profile(...)`: weights = night·(1−t) + day·t และ score_mix ผสมแบบเดียวกัน

## cost.py

```
multiplier = 1 + Σ w_i · term_i
  shade:       w · (1 − shade_score_day)
  lighting:    w · (1 − lighting_score_night)
  activity:    w · activity_score_night        (น้ำหนักติดลบ = โบนัส)
  obstruction: w · obstruction_score
  walkability: w · (1 − walkability_score)
shrink     = floor + (1 − floor) · confidence          floor = 0.4
multiplier = max(1 + (multiplier − 1) · shrink, 0.15)
edge_cost  = length_m · multiplier
```

## router.py

- กราฟไม่มีทิศ (เดินได้สองทาง) Dijkstra ด้วย heapq
- `route(start_node, goal_node, profile, edges) -> RouteResult(nodes, edges, length_m, minutes, cost)`
- `route_via(start, via, goal, profile)` สำหรับ sponsored stop
- `nearest_transit(node)` ระยะถึงทางเข้ารถไฟฟ้าที่ใกล้สุด
- RouteResult เก็บ edge ทั้งเส้นเพื่อทำ facts และวาดแผนที่

## scoring.py

- คะแนนแต่ละด้าน = ค่าเฉลี่ยถ่วงด้วยความยาว
- Comfort Score = 100 · Σ(mix_k · value_k) / Σ mix_k โดย `inv_x` = 1 − x
- ทุกเส้นใช้ mix ของ auto ณ เวลานั้น (`mix_override`)
- `wording_ok(text)`: หาคำต้องห้าม ยกเว้นถ้ามี "ไม่" หรือ "not" อยู่ภายใน 20 ตัวอักษรก่อนหน้า

## llm_client.py

```python
def complete_json(system: str, user: str, image: bytes | None = None,
                  model_env: str = "LLM_MODEL", max_tokens: int = 800) -> dict:
    """คืน {"ok": bool, "data": dict|None, "raw": str, "ms": int, "model": str, "error": str|None}"""
```
- provider จาก `LLM_PROVIDER` (bedrock → boto3 `converse`, anthropic → SDK messages)
- `extract_json(text)`: ตัด code fence, หา `{` แรกถึง `}` ที่ปิดคู่, json.loads
- จับทุก exception แล้วคืน `ok=False` พร้อม error ภาษาไทยสั้นๆ
- `health()` คืนว่ามี key / provider / model ครบไหม โดยไม่เรียกโมเดลจริง

## ai_intent.py (AI ขั้น 1 — classify + retrieve)

- input: text, pois (list), now
- prompt: system บอกให้เลือก id จากรายการเท่านั้น และตอบ JSON ตาม schema
- validate: id อยู่ในรายการ, start ≠ goal, depart_time รูปแบบ HH:MM, preference ∈ {shade, lively, fast, auto}
- output: `{ok, request, source, missing_fields[], trace}`

## ai_explain.py (AI ขั้น 4 — generate)

- `build_facts(route, baseline, sun_info, vision_log)` → dict ไม่เกิน ~12 ฟิลด์
- `numbers_consistent(text, facts)`: ดึงตัวเลขทุกตัวในข้อความ ต้องตรงกับค่าใน facts (ยอมคลาด ±1 สำหรับปัดเศษ)
- `template(facts)`: สร้างคำอธิบายจาก facts ด้วยเงื่อนไข ใช้เมื่อโมเดลไม่ผ่าน

## ai_vision.py (AI ขั้น 3 — classify ภาพ + validate + apply)

- `analyze(image_bytes, edge_id, period) -> {ok, result, source, gate, trace}`
- ด่าน 1: ไฟล์ · ด่าน 2: schema 7 ข้อ · ด่าน 3: confidence ≥ 0.35
- `apply(edges_copy, result)`: ทับเฉพาะคะแนนที่ส่งมา ตั้ง `source="vision"` และ `vision_fields`
- แคช: `cache/vision/<edge_id>_<period>.json` เขียนเฉพาะเมื่อเรียกโมเดลจริงสำเร็จ มี `called_at`, `model`

## pipeline.py

```python
def plan(text: str | None, form: dict | None, now: datetime) -> dict
    # intent → solar → routes ×4 → score → explain(auto route) → response + ai_trace
def report_photo(image: bytes, edge_id: str, hour: int) -> dict
    # vision → apply → plan ใหม่ด้วยคำขอเดิม → before/after
```
state ของคะแนนที่ถูกทับเก็บในหน่วยความจำ (session เดียวพอสำหรับ demo) และรีเซ็ตได้

## api.py

| method | path | หน้าที่ |
|---|---|---|
| GET | /api/health | สถานะข้อมูลและโมเดล |
| GET | /api/pois | รายการสถานที่ |
| POST | /api/plan | `{text}` หรือ `{start_poi, goal_poi, time}` |
| GET | /api/route?start=&goal=&hour= | สำหรับ time slider (ไม่เรียกโมเดล) |
| POST | /api/vision | multipart: image, edge_id, hour |
| POST | /api/reset | คืนคะแนนเดิม |
| GET | / | เสิร์ฟ web/index.html |

exception handler กลาง: log รายละเอียดฝั่งเซิร์ฟเวอร์ คืน `{"ok": false, "message_th": "...", "action_th": "..."}`

## web/index.html

1. ช่องพิมพ์คำขอ + ตัวอย่าง 3 แบบให้กด
2. แถบ ai_trace
3. แผนที่ SVG (วาดจาก local_x_m/local_y_m) 4 เส้นสีต่างกัน + ป้าย "ข้อมูลจำลอง"
4. Time slider 06:00–23:00 เรียก /api/route ทุกครั้งที่ปล่อยมือ
5. การ์ดเส้นทาง 4 ใบ: ระยะ, นาที, Comfort Score, คะแนน 4 ด้าน (มีคำกำกับ ไม่ใช้สีอย่างเดียว)
6. กล่องคำอธิบาย AI พร้อมป้าย source
7. แผงส่งภาพ: เลือก edge, อัปโหลด, ผลก่อน/หลัง, ปุ่มรีเซ็ต
8. สถานะ: ว่าง / กำลังโหลด / ผิดพลาด / ไม่ได้ใช้ AI

## การทดสอบ

- เทสต์คำนวณทั้งหมดไม่เรียกโมเดล
- เทสต์ AI ใช้ fake `call_llm` ใน tests/ ส่งผลดี ผลเพี้ยน ผลมี id ปลอม ผลมีตัวเลขแต่ง
- property ที่ต้องผ่าน: auto ≥ เส้นอื่นทุกชั่วโมง 06–23 · 14:00 กับ 20:00 เส้น auto ต่างกัน · ไม่มีคำต้องห้ามในทุก template
