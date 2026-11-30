# Technical Specification

---

## 1. สถาปัตยกรรม

```
                 เบราว์เซอร์ (web/index.html)
                         │  fetch JSON
                         ▼
          ┌──────────────────────────────┐
          │  server.py  (stdlib HTTP)    │
          │  GET  /api/pack              │
          │  GET  /api/routes?hour=14    │
          │  POST /api/vision            │
          │  POST /api/reset             │
          └──────────────┬───────────────┘
                         ▼
   ┌─────────────────────────────────────────────┐
   │  การประกอบคะแนนของ edge ในแต่ละ request      │
   │                                             │
   │  1. edge_scores.csv        ฐานตั้งต้น        │
   │  2. sunshade.py            ร่มเงาคำนวณใหม่   │
   │  3. vision.py              ภาพทับลงบนสุด     │
   └─────────────────────┬───────────────────────┘
                         ▼
        graph.py ──► cost.py ──► router.py (Dijkstra)
                         │
                         ▼
             scoring.py + sponsor.py
```

**ไม่มีฐานข้อมูล ไม่มี external service ตอนรัน** ทุกอย่างอ่านจาก CSV/JSON ใน repo
เหตุผล: demo บนเวทีต้องไม่พังเพราะเน็ตห้องแข่ง และกรรมการตรวจย้อนข้อมูลได้ทุกบรรทัด

---

## 2. comfort_cost

### สูตร

```
comfort_cost(edge, profile) = length_m × multiplier

multiplier_raw = 1
    + w_shade       × (1 − shade_score_day)
    + w_lighting    × (1 − lighting_score_night)
    + w_activity    × activity_score_night
    + w_obstruction × obstruction_score
    + w_walkability × (1 − walkability_score)

deviation  = multiplier_raw − 1
shrink     = confidence_floor + (1 − confidence_floor) × confidence
multiplier = max(1 + deviation × shrink, 0.15)
```

### การหดตาม confidence — ทำไมสำคัญ

คะแนนที่ `confidence` ต่ำไม่ควรดึงเส้นทางแรงเท่าคะแนนที่มั่นใจ
`confidence_floor = 0.4` แปลว่าแม้ confidence = 0 คะแนนนั้นยังมีผล 40%
ไม่ใช่ 0 เพราะข้อมูลที่ไม่มั่นใจก็ยังดีกว่าไม่มีข้อมูล

ผลที่ตามมาซึ่งเป็นข้อดี: เมื่อ Vision อ่านภาพได้ `confidence` สูง (0.74-0.88)
คะแนนจากภาพจะมีน้ำหนักมากกว่าคะแนนที่ทีมกรอกมือ (0.50-0.80) โดยอัตโนมัติ

### น้ำหนักตามโปรไฟล์

แก้ได้ที่ `data/demo_pack/profiles.json` ไม่ต้องแก้โค้ด

| profile | shade | lighting | activity | obstruction | walkability |
| --- | --- | --- | --- | --- | --- |
| `fastest` | 0 | 0 | 0 | 0 | 0 |
| `day_comfort` | 1.4 | 0 | 0 | 0.8 | 0.5 |
| `night_experience` | 0 | 1.6 | −0.6 | 1.0 | 0.4 |
| `auto` | ไล่ต่อเนื่อง | ไล่ต่อเนื่อง | ไล่ต่อเนื่อง | ไล่ต่อเนื่อง | ไล่ต่อเนื่อง |

`activity` เป็นน้ำหนัก**ติดลบ** หมายถึงยิ่งมีร้านเปิดและมีคน ยิ่งถูกลง
ไม่ใช่ค่าปรับ แต่เป็นโบนัส

### profile `auto` — ไล่ต่อเนื่องตามดวงอาทิตย์

```python
t = daylight_blend(sun_altitude_deg)      # 0.0 ถึง 1.0
w = night_weights × (1 − t) + day_weights × t
```

```
daylight_blend:  altitude ≤ −6°  →  0.0   มืดแล้ว ใช้ตรรกะกลางคืนเต็มที่
                 altitude ≥ +14° →  1.0   แดดแรง ใช้ตรรกะกลางวันเต็มที่
                 ระหว่างนั้น         ไล่เชิงเส้น
```

ทำไมเลือก −6° กับ +14°
- **−6°** คือ civil twilight ซึ่งเป็นจุดที่ต้องเริ่มเปิดไฟถนนจริง
- **+14°** คือมุมที่แดดเริ่มแรงพอให้คนเดินหลบร่ม (ประมาณ 07:30 และ 16:30 ในกรุงเทพฯ)

สองค่านี้ปรับได้ และควรปรับถ้าทีมสำรวจพบว่าพฤติกรรมคนจริงต่างจากนี้

---

## 3. โมเดลร่มเงา — `sunshade.py`

### ตำแหน่งดวงอาทิตย์

ใช้สูตร NOAA Solar Position แบบย่อ คลาดเคลื่อนไม่เกินราว 0.5°
รับ (ปี, เดือน, วัน, ชั่วโมง, นาที, lat, lon, timezone) คืน (altitude, azimuth)

ตรวจความถูกต้องแล้ว: กรุงเทพฯ 29 พ.ย. เที่ยงวัน altitude = **54.9°**
ค่าที่คำนวณมือได้ = 90 − |13.74 − (−21.5)| = **54.8°** ตรงกัน
ดวงอาทิตย์ตกระหว่าง 17:00 กับ 18:00 ตรงกับปลายพฤศจิกายนจริง
บังคับด้วย gate G1d

### โมเดล street canyon

```
shadow_width    = H × |sin θ| ÷ tan α
geometric_shade = min(1, (H/W) × |sin θ| ÷ tan α)
final_shade     = 1 − (1 − geometric_shade) × (1 − awning_cover)

H = ความสูงอาคาร    W = ความกว้างถนน
θ = มุมระหว่างทิศดวงอาทิตย์กับแนวถนน
α = มุมเงยดวงอาทิตย์
```

ตรวจด้วยสามัญสำนึก
- ดวงอาทิตย์ต่ำ → `tan α` น้อย → เงาเยอะ
- ดวงอาทิตย์ส่องตรงแนวถนน (θ = 0) → `sin θ = 0` → **ไม่มีเงาเลย** ถนนกลายเป็นช่องรับแดด
- ตรอกแคบอาคารสูง (H/W มาก) → เงาเยอะเกือบทั้งวัน
- `α ≤ 0` → คืน 1.0 ไม่มีแดดให้หลบ

### ค่า H/W ตั้งต้น

| ประเภททาง | H/W | awning_cover | ที่มาของตัวเลข |
| --- | --- | --- | --- |
| `arterial` | 0.6 | 0.15 | เจริญกรุง เยาวราช W≈20m H≈12m |
| `local_street` | 1.2 | 0.20 | ทรงวาด ทรงสวัสดิ์ W≈10m H≈12m |
| `market_alley` | 3.3 | 0.75 | สำเพ็ง W≈3m H≈10m มีผ้าใบคลุม |
| `arcade` | 2.5 | 0.90 | ตรอกมีหลังคา |
| `lane` | 2.2 | 0.25 | ตรอกตลาดน้อย W≈4m H≈9m |
| `alley` | 2.5 | 0.30 | |
| `footway` | 1.3 | 0.20 | |

ค่าเหล่านี้เขียนลง `edges.csv` ทีละ segment แก้รายเส้นได้หลังลงสำรวจ
ใน production ดึง `building:levels` จาก OSM มาคำนวณ H ต่อ segment

### ข้อจำกัดที่ต้องบอกกรรมการตรง ๆ

- ถือว่าอาคารสูงเท่ากันสองข้างถนน ของจริงไม่เท่า
- ไม่คิดเงาต้นไม้แยก ต้องรวมไว้ใน `awning_cover`
- ไม่คิดเมฆ ต้องเอาข้อมูลพยากรณ์มาคูณทีหลัง
- ความแม่นระดับ segment ไม่ใช่ระดับเมตร

**ข้อจำกัดเหล่านี้ไม่ใช่จุดอ่อน แต่เป็นสิ่งที่ต้องพูดก่อนกรรมการถาม**
การบอกข้อจำกัดเองสร้างความน่าเชื่อถือมากกว่าการถูกจับได้

---

## 4. Routing

**Dijkstra** บน `comfort_cost` ไม่ใช่ A\* เพราะกราฟเล็ก (30 node 48 edge)
และ heuristic ของ A\* ใช้กับ comfort_cost ไม่ตรงไปตรงมา (ไม่ใช่ metric เชิงระยะทางแท้)

3 เส้นทางมาจาก 3 profile ที่ต่างกัน **ไม่ใช่ k-shortest paths**
เหตุผล: k-shortest ให้เส้นทางที่คล้ายกันและอธิบายให้ผู้ใช้ยาก
ส่วน profile ให้เส้นทางที่มีเหตุผลต่างกันชัดเจน ซึ่งเป็นสิ่งที่ผู้ใช้ตัดสินใจจากมันได้

ความเร็วเดิน **1.15 m/s** (≈4.1 km/h) ต่ำกว่าค่ามาตรฐาน 1.4 m/s เพราะย่านเยาวราชแออัด
ค่านี้ควรปรับจากข้อมูล Event Engine ในอนาคต

### Transit Access

วัดจาก**จุดหมาย**ไปสถานีรถไฟฟ้าที่ใกล้ที่สุด ด้วย profile `fastest`
เพราะเป็นการวัดระยะเดินจริง ไม่ใช่ความสบาย
ในพื้นที่นำร่องมี 2 ทางเข้า: MRT วัดมังกร (N01) และ MRT หัวลำโพง (N30)

### Route via waypoint

`route_via()` ต่อ 2 leg: start→waypoint และ waypoint→goal
**ข้อจำกัดที่รู้ตัว**: ไม่กันการเดินซ้ำเส้นเดิม ถ้า waypoint อยู่ด้านหลัง เส้นทางจะวนกลับ
สำหรับ corridor ขนาดนี้ยอมรับได้ ถ้าขยายต้องเปลี่ยนเป็น k-shortest with mandatory node

---

## 5. Comfort Score

ค่าเฉลี่ย**ถ่วงน้ำหนักด้วยความยาว** ของ segment แล้วแปลงเป็น 0-100
ไม่ใช่ค่าเฉลี่ยธรรมดา เพราะ segment ยาว 200 ม. ควรมีผลมากกว่า segment ยาว 30 ม.

| profile | สูตร |
| --- | --- |
| `day_comfort` | 0.55 ร่มเงา + 0.25 (1−สิ่งกีดขวาง) + 0.20 ความน่าเดิน |
| `night_experience` | 0.45 แสงสว่าง + 0.30 กิจกรรม + 0.15 (1−สิ่งกีดขวาง) + 0.10 ความน่าเดิน |
| `auto` | 0.30 ร่มเงา + 0.25 แสงสว่าง + 0.20 กิจกรรม + 0.15 (1−สิ่งกีดขวาง) + 0.10 ความน่าเดิน |

คะแนน 5 ด้านที่แสดงบน route card ตามที่ proposal กำหนด:
**ร่มเงา · ความน่าเดิน · แสงสว่าง · กิจกรรม · ความโปร่งของทาง**
บวก **Transit Access** เป็นนาทีแยกออกมา

---

## 6. Vision-to-Reroute

### Schema ที่ Vision API ต้องคืน

```json
{
  "edge_id": "E-SP-02",
  "photo_id": "PH02",
  "captured_period": "day",
  "scores": {
    "shade_score_day": 0.30,
    "obstruction_score": 0.95,
    "walkability_score": 0.45
  },
  "observations": ["กันสาดถูกรื้อ เปิดรับแดดเต็มช่วง"],
  "confidence": 0.81,
  "model": "ชื่อโมเดลที่ใช้จริง",
  "analyzed_at": "2026-11-29T14:05:00+07:00",
  "data_label": "vision_derived"
}
```

ไฟล์ schema เต็ม: `data/demo_pack/vision_schema.json`

### การตรวจ

`validate_vision()` ตรวจเอง 7 อย่าง ไม่ต้องลง `jsonschema`
1. มีฟิลด์บังคับครบ 5 ฟิลด์
2. `edge_id` ขึ้นต้นด้วย `E-` และมีอยู่จริงในกราฟ
3. `captured_period` เป็น `day` หรือ `night` เท่านั้น
4. `scores` ไม่ว่าง และทุกคีย์เป็นฟิลด์ที่รู้จัก
5. ทุกคะแนนเป็นตัวเลขในช่วง 0-1
6. `confidence` เป็นตัวเลขในช่วง 0-1
7. `observations` เป็น list ของสตริง

**ผิดข้อใดข้อหนึ่งถือว่าใช้ไม่ได้ทั้งก้อน** ไม่รับบางส่วน
แล้ว `analyze()` จะ fallback ไป fixture โดยอัตโนมัติ

gate G2c ทดสอบว่าระบบปฏิเสธ payload ที่ผิดได้จริง 4 แบบ

### ลำดับความสำคัญ

```
ภาพที่ Vision อ่านได้  >  ร่มเงาที่คำนวณจากดวงอาทิตย์  >  คะแนนที่สำรวจมา
```

ทำได้ด้วยฟิลด์ `vision_fields` บน edge
`apply_computed_shade()` จะข้าม edge ที่ `shade_score_day` มาจาก Vision
เพราะภาพเห็นสภาพจริงวันนี้ ส่วนสูตรเห็นแต่เรขาคณิต

ตรวจแล้วด้วย: fixture `day_awning_removed.json` ตั้ง shade = 0.30
หลังรัน `apply_computed_shade` ค่ายังเป็น 0.30 ไม่ถูกเขียนทับ

### เกณฑ์ confidence ขั้นต่ำ

`apply_vision(min_confidence=0.35)` ถ้า Vision มั่นใจต่ำกว่า 0.35
ระบบ**ไม่ทับคะแนน** แต่บันทึกเหตุผลไว้ให้ UI แสดง
ไม่ทิ้งข้อมูลเงียบ ๆ

### Vision prompt ที่แนะนำ

```
วิเคราะห์ภาพถนนนี้ แล้วคืน JSON เท่านั้น ไม่ต้องมีข้อความอื่น

ประเมิน 0.00-1.00
  shade_score_day       สัดส่วนทางเดินที่อยู่ในร่ม (กันสาด ต้นไม้ อาคารบัง)
  lighting_night        ความสว่างของทางเดิน (ไฟถนน ไฟหน้าร้าน)
  activity_score_night  ร้านที่เปิด คน กิจกรรม
  obstruction_score     สิ่งกีดขวางทางเดิน (ของวางขาย มอเตอร์ไซค์ ก่อสร้าง)
  walkability_score     คุณภาพทางเดิน พื้นผิว ความกว้างที่เดินได้จริง

ใส่เฉพาะฟิลด์ที่ภาพบอกได้ ภาพกลางวันไม่ต้องให้คะแนนแสงกลางคืน
observations: 1-3 ข้อ สิ่งที่เห็นในภาพที่ทำให้ให้คะแนนแบบนั้น เป็นภาษาไทย
confidence: ความมั่นใจของคุณเอง ถ้าภาพมืด เบลอ หรือเห็นทางเดินไม่ชัด ให้ต่ำ

{"edge_id":"<ที่ส่งมา>","captured_period":"day|night","scores":{...},
 "observations":[...],"confidence":0.0,"model":"<ชื่อโมเดล>",
 "analyzed_at":"<ISO8601>","data_label":"vision_derived"}
```

---

## 7. Sponsored Stop policy engine

proposal เขียนว่า "ไม่อนุญาตให้โฆษณาดันผู้ใช้ไปสู่เส้นทางที่อ้อมหรือด้อยคุณภาพ
โดยไม่มีเหตุผล" — `sponsor.py` ทำให้ข้อนั้นเป็นโค้ดที่รันได้

| กฎ | ค่าตั้งต้น | ผลเมื่อไม่ผ่าน |
| --- | --- | --- |
| เวลาเดินที่เพิ่ม | ≤ 6 นาที | `decision = rejected` พร้อมเหตุผล |
| Comfort Score ที่ลด | ≤ 8 แต้ม | `decision = rejected` พร้อมเหตุผล |
| consent ของร้าน | ต้องเป็น `granted` | `badge_visible = false` ปิดป้าย Sponsored |
| จำนวนร้านต่อเส้นทาง | ≤ 3 | `decision = not_selected` |

ทุกการปฏิเสธคืนเหตุผลเป็นข้อความไทย เอาไปแสดงบน merchant dashboard ได้ตรง ๆ
และ `user_facing_text` บอกต้นทุนตรงไปตรงมาเสมอ เช่น
"แวะร้านนี้เพิ่มเวลาเดิน 5 นาที และคะแนนความสบายใกล้เคียงเดิม"

---

## 8. API

### `GET /api/routes?hour=14`

```json
{
  "hour": 14,
  "date": "2026-11-29",
  "recommended_profile": "auto",
  "sun": {
    "sun_altitude_deg": 45.2,
    "sun_azimuth_deg": 218.9,
    "daylight_blend": 1.0,
    "mode_th": "กลางวันเต็มที่",
    "weights": {"shade": 1.4, "lighting": 0.0, "activity": 0.0,
                "obstruction": 0.8, "walkability": 0.5}
  },
  "shade": {"sun_altitude_deg": 45.2, "edges_updated": 48,
            "edges_kept_from_vision": 0, "is_daylight": true},
  "routes": [
    {
      "profile": "auto", "label_th": "ตามเวลาจริง",
      "nodes": ["N01", "..."], "edge_ids": ["E-CK-01", "..."],
      "length_m": 1234.5, "duration_min": 17.9, "comfort_score": 66,
      "scores": {"shade": {"value": 76, "label_th": "ร่มเงา"}, "...": {}},
      "transit_access_min": 4.4,
      "streets": ["ถนนเจริญกรุง", "..."],
      "reason": "เพิ่ม 1 นาที แต่มีช่วงที่มีร่มเงามากกว่า 27%",
      "expensive_segments": [{"edge_id": "...", "cost": 264}],
      "notes": ["ความเชื่อมั่นข้อมูลเฉลี่ย 85%", "Mock data 8/8 segment"],
      "recommended": true
    }
  ],
  "sponsored": {"profile": "day_comfort", "chosen": [], "all": []},
  "vision_log": [],
  "flagged_edges": ["E-TNA-01"],
  "data_labels": {"mock_edges": 48, "total_edges": 48,
                  "vision_edges": 1, "computed_shade_edges": 48},
  "attribution": "© OpenStreetMap contributors"
}
```

### `POST /api/vision`

```json
// ส่ง fixture
{"fixture": "night_dark_alley.json", "hour": 20}
// หรือส่งผลจาก API จริง
{"payload": { ...ตาม vision_schema.json... }, "hour": 20}
```

ตอบกลับ
```json
{
  "source": "fixture",
  "edge_id": "E-TNA-01",
  "rerouted": true,
  "comfort_before": 77,
  "comfort_if_unchanged": 74,
  "comfort_after_reroute": 78,
  "minutes_before": 17.6,
  "minutes_after": 19.5,
  "observations": ["ไม่พบโคมไฟถนนในเฟรม", "..."],
  "diff": {"changes": [{"field": "lighting_score_night", "old": 0.45, "new": 0.08}]},
  "raw": { ...payload เดิม... }
}
```

`comfort_if_unchanged` คือตัวเลขที่ทำให้ demo มีพลัง
มันตอบว่า "ถ้าระบบไม่ reroute ผู้ใช้จะเจออะไร"

---

## 9. ข้อจำกัดของสถาปัตยกรรมนี้

เขียนไว้ให้ชัดเพื่อไม่ให้ขายเกินจริงบนเวที

1. **สถานะ Vision เก็บในหน่วยความจำของ process เดียว** ไม่มี session แยกผู้ใช้
2. **`_route_with_profile` ยัด profile เข้า pack ชั่วคราว** ไม่ thread-safe ถ้ามีหลายคนใช้พร้อมกัน
   ต้องแก้ `route()` ให้รับ profile ตรง ๆ ก่อนขึ้น production
3. **ไม่มี caching** ทุก request คำนวณร่มเงาใหม่ทั้ง 48 edge — เร็วพอที่ขนาดนี้ แต่ไม่ scale
4. **ไม่คิดสภาพอากาศ ฝุ่น หรือฝน** proposal พูดถึง แต่ยังไม่ทำ
   โครงรองรับแล้ว: เพิ่มคะแนนใหม่ลง `edge_scores.csv` และน้ำหนักลง `profiles.json`
5. **ไม่มี cycling profile** proposal พูดถึงการปั่นจักรยาน ยังไม่ทำ
   ต้องเพิ่มความเร็ว ความชัน และข้อจำกัดเลนจักรยาน
6. **Route via waypoint ไม่กันการเดินซ้ำเส้น**

ทั้ง 6 ข้อนี้เป็นหนี้ทางเทคนิคที่รู้ตัว ไม่ใช่สิ่งที่ลืม
