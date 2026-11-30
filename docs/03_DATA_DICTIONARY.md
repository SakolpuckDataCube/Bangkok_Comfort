# Data Dictionary

ทุกไฟล์อยู่ใน `data/demo_pack/` สร้างใหม่ได้ด้วย `python3 tools/build_demo_pack.py`
(ฐาน schematic) ตามด้วย `python3 tools/import_osm.py` (ข้อมูลจริงจาก OSM ใน `data/raw/`) build_demo_pack เรียกให้เองเมื่อมี data/raw
ที่มาของข้อมูลดิบ: `data/raw/PROVENANCE.md` สูตรคะแนน: `docs/data-derivation.md` การจับคู่ node: `docs/osm_mapping.md`

**คำเตือน** การรัน `build_demo_pack.py` ใหม่จะ**เขียนทับ**ข้อมูลที่กรอกมือไว้
หลังลงสำรวจจริงแล้ว ให้สำรองไฟล์ก่อน หรือแก้ค่าตั้งต้นในสคริปต์แทน

---

## ป้ายกำกับข้อมูล — `data_label`

ทุกไฟล์มีคอลัมน์นี้ และ UI ต้องแสดงป้ายตามค่านี้ บังคับด้วย gate G4a

| ค่า | ความหมาย | UI แสดงอะไร |
| --- | --- | --- |
| `mock` | ทีมเดาหรือสร้างขึ้น ยังไม่ได้ยืนยัน | ป้ายส้ม **Mock data** |
| `osm_derived` | **คำนวณจาก OpenStreetMap ไม่ได้สำรวจจริง** พิกัด เส้นทาง และคะแนนมาจากข้อมูลเปิดด้วยสูตรใน `docs/data-derivation.md` | ป้ายน้ำเงิน **OSM-derived** |
| `pilot_assessed` | ทีมลงพื้นที่สำรวจเองแล้ว | ป้ายเขียว **Pilot-assessed** |
| `vision_derived` | AI อ่านจากภาพถนน | ป้ายแดง **Vision** + confidence |

หลัง `import_osm.py`: nodes (ยกเว้น N30), edges และ edge_scores ทุกแถวเป็น `osm_derived`
POI ที่พิกัดมาจาก OSM เป็น `osm_derived` (เวลาเปิดบอกที่มาแยกใน `opening_hours_source`)
ที่ยังเป็น `mock`: N30 (ไม่มี MRT หัวลำโพงใน cache), POI ตัวอย่าง (P08 P13 P14 P15), ค่า accessibility ทั้งหมด (`acc_data_label=mock`) ยกเว้น `has_steps`, sponsor, เวลาเปิดที่ OSM ไม่มี
`osm_derived` **ไม่ใช่** `pilot_assessed` เปลี่ยนเป็น `pilot_assessed` ได้เฉพาะเมื่อมีคนไปเดินจริงแล้ว

---

## `nodes.csv` — 30 จุดต่อ

| คอลัมน์ | ชนิด | ความหมาย |
| --- | --- | --- |
| `node_id` | `N01`-`N30` | รหัสจุดต่อ ใช้อ้างใน edges และ POI |
| `name_th` / `name_en` | ข้อความ | ชื่อแยกหรือสถานที่ |
| `lat` / `lon` | ทศนิยม 6 ตำแหน่ง | พิกัด WGS84 |
| `local_x_m` / `local_y_m` | เมตร | พิกัดท้องถิ่นจากจุดอ้างอิง (MRT วัดมังกร ทางออก 1) x = ตะวันออก y = เหนือ |
| `is_transit_entrance` | `0` / `1` | เป็นทางเข้าสถานีรถไฟฟ้า ใช้คำนวณ Transit Access |
| `coord_source` | `synthetic_schematic` / `osm` / `osm_proxy` / `gps_survey` | พิกัดมาจากไหน `osm_proxy` = node จริงของ OSM แต่ไม่ใช่ตำแหน่งของสิ่งที่ชื่อบอก (N30) |
| `osm_node_id` | เลข OSM node | node จริงที่จับคู่ (ว่างในฐาน schematic) ไม่ถูกอ่านโดย loader |
| `osm_match` | `exact` / `approx` / `uncertain` | คุณภาพการจับคู่ ดู `docs/osm_mapping.md` ไม่ถูกอ่านโดย loader |
| `last_verified_at` | ISO8601 หรือว่าง | ตรวจพิกัดครั้งล่าสุดเมื่อไหร่ |
| `data_label` | ดูด้านบน | |

ทำแล้ว: `import_osm.py` แทนพิกัดด้วย node จริงของ OSM (`coord_source = osm`) จับคู่ exact / approx / uncertain ดูรายงานใน `docs/osm_mapping.md`
node ที่ `osm_match = uncertain` ต้องให้คนตรวจ ฐาน schematic (ก่อน import) ยังมี `coord_source = synthetic_schematic`
N01 = OSM node 12712575273 (ทางออก 1 ซึ่งใน OSM มี `highway=steps`) ยังไม่มี node ของทางออก 2 (12617978887)

---

## `edges.csv` — 48 ช่วงถนน

| คอลัมน์ | ชนิด | ความหมาย |
| --- | --- | --- |
| `edge_id` | `E-<รหัสถนน>-<ลำดับ>` | เช่น `E-SP-02` คือช่วงที่ 2 ของสำเพ็ง |
| `street_id` | ข้อความ | รหัสถนน `CK` `YW` `SP` `SW` ... |
| `street_name_th` / `street_name_en` | ข้อความ | ชื่อถนน แสดงบน route card |
| `kind` | ดูตารางล่าง | ประเภททาง กำหนดค่า H/W และ awning ตั้งต้น |
| `from_node` / `to_node` | `node_id` | ปลายทั้งสองข้าง |
| `length_m` | เมตร | **ระยะเดินจริง** หลัง import = ความยาว geometry จาก OSM (ฐาน schematic = ระยะเส้นตรง × ตัวคูณความคดเคี้ยว) |
| `oneway_walk` | `0` / `1` | `0` = เดินได้สองทาง ปัจจุบันทุกแถวเป็น `0` |
| `h_over_w` | ทศนิยม | ความสูงอาคาร ÷ ความกว้างถนน ใช้คำนวณร่มเงา |
| `awning_cover` | 0.00-1.00 | สัดส่วนที่มีกันสาด ผ้าใบ หรือหลังคาคลุมถาวร |
| `geometry_source` | `synthetic_schematic` / `osm` | ที่มาของรูปร่าง |
| `geometry` | `lon lat;lon lat;...` | เส้นทางเดินจริงจาก OSM ตามทิศ `from_node` → `to_node` ใช้วาดแผนที่ (`/api/pack` ส่งเป็น `[[lat, lon], ...]`) ว่างในฐาน schematic |
| `osm_way_ids` | รายการคั่น `,` | OSM way ที่เส้นทางผ่าน (ไม่ถูกอ่านโดย loader) |
| `osm_match` | `named_full` / `named_partial` / `named_low` / `no_named_street` | เส้นทางอยู่บนถนนที่ชื่อตรงกับ `street_name_en` แค่ไหน ดู `named_street_pct` |
| `h_over_w_source` / `awning_source` | `osm_buildings` `osm_covered` / `team_mock_kept` | ค่า `h_over_w` `awning_cover` มาจาก OSM หรือยังเป็นค่าของทีม |
| `bearing_deg` | 0-180 | ทิศของเส้นทางที่ใช้คิดเงา (ถ่วงด้วยความยาว) `sunshade.py` ใช้ถ้ามี |
| `data_label` | ดูด้านบน | |

### ประเภททาง `kind`

| `kind` | ตัวอย่างในพื้นที่ | H/W ตั้งต้น | awning ตั้งต้น |
| --- | --- | --- | --- |
| `arterial` | เจริญกรุง เยาวราช | 0.6 | 0.15 |
| `local_street` | ทรงวาด ทรงสวัสดิ์ | 1.2 | 0.20 |
| `market_alley` | สำเพ็ง ตรอกอิสรานุภาพ | 3.3 | 0.75 |
| `arcade` | ตรอกมีหลังคา | 2.5 | 0.90 |
| `lane` | ตรอกตลาดน้อย | 2.2 | 0.25 |
| `alley` | ซอยเชื่อมต่าง ๆ | 2.5 | 0.30 |
| `footway` | ทางเดินเข้าวัด ทางไปสถานี | 1.3 | 0.20 |

### ตัวคูณความคดเคี้ยว (sinuosity) — ใช้เฉพาะฐาน schematic ก่อน import_osm

`length_m` ไม่ใช่ระยะเส้นตรงระหว่าง node เพราะทางเดินจริงคดเคี้ยว
ตัวคูณที่ใช้: ถนนใหญ่ 1.03 · ถนนรองและซอย 1.05-1.10 · ตรอกตลาด 1.12 · ตรอกตลาดน้อย 1.12-1.30

ค่าเหล่านี้ประมาณมา **ถ้าวัดระยะจริงด้วย GPS ได้ ให้แทนค่า `length_m` ตรง ๆ**

---

## `edge_scores.csv` — คะแนนของแต่ละช่วงถนน

ไฟล์นี้คือหัวใจของระบบ และคือสิ่งที่ต้องกรอกจากการสำรวจจริง

| คอลัมน์ | ช่วง | ความหมาย |
| --- | --- | --- |
| `edge_id` | | ผูกกับ `edges.csv` ต้องมีทุกแถวครบ ไม่งั้นโหลดไม่ขึ้น |
| `shade_score_day` | 0.00-1.00 | **สูง = ร่มเงามาก** ถูกเขียนทับโดย `sunshade.py` ทุก request |
| `lighting_score_night` | 0.00-1.00 | สูง = สว่างมากตอนกลางคืน |
| `activity_score_night` | 0.00-1.00 | สูง = มีร้านเปิด มีคน มีกิจกรรม |
| `obstruction_score` | 0.00-1.00 | **สูง = กีดขวางมาก** (กลับทางกับตัวอื่น) |
| `walkability_score` | 0.00-1.00 | สูง = ทางเดินดี รถรบกวนน้อย |
| `confidence` | 0.00-1.00 | มั่นใจแค่ไหน มีผลต่อการหดค่าปรับใน `cost.py` |
| `source` | ข้อความ | `team_estimate` / `field_survey` / `vision:<โมเดล>` / ข้อความ "OSM derived: ..." พร้อมเวลา OSM base |
| `last_verified_at` | ISO8601 | |
| `data_label` | | |

### เกณฑ์การให้คะแนน — ใช้ตอนลงพื้นที่

**`shade_score_day`** ยืนกลางทางเดิน มองขึ้น
| คะแนน | เกณฑ์ |
| --- | --- |
| 0.0-0.2 | เปิดโล่ง ไม่มีอะไรบัง แดดเต็มตัว |
| 0.3-0.5 | มีอาคารบังบางช่วง เดิน 10 ก้าวโดนแดด 5 ก้าว |
| 0.6-0.8 | มีกันสาดหรือต้นไม้ต่อเนื่อง แดดเล็ดลอดบ้าง |
| 0.9-1.0 | มีหลังคาหรือผ้าใบคลุมเต็ม ไม่โดนแดดเลย |

**`lighting_score_night`** ไปเวลา 19:30-21:00
| คะแนน | เกณฑ์ |
| --- | --- |
| 0.0-0.2 | มืด ต้องใช้ไฟมือถือดูพื้น |
| 0.3-0.5 | มีไฟห่าง ๆ มีช่วงมืดระหว่างเสา |
| 0.6-0.8 | เห็นพื้นชัดตลอดทาง อ่านป้ายได้ |
| 0.9-1.0 | สว่างเหมือนกลางวัน ไฟหน้าร้านต่อเนื่อง |

**`activity_score_night`**
| คะแนน | เกณฑ์ |
| --- | --- |
| 0.0-0.2 | ร้านปิดหมด ไม่เห็นคนเดิน |
| 0.3-0.5 | มีร้านเปิด 1-2 ร้าน เห็นคนผ่านบ้าง |
| 0.6-0.8 | ร้านเปิดหลายร้าน มีคนเดินตลอด |
| 0.9-1.0 | แผงอาหารเต็มสองข้าง คนหนาแน่น |

**`obstruction_score`** (สูง = แย่)
| คะแนน | เกณฑ์ |
| --- | --- |
| 0.0-0.2 | เดินสองคนเคียงกันได้สบาย |
| 0.3-0.5 | ต้องเดินเรียงเดี่ยวบางช่วง |
| 0.6-0.8 | ต้องหลบของวางขายหรือมอเตอร์ไซค์บ่อย |
| 0.9-1.0 | เกือบเดินไม่ได้ ต้องเลี่ยงลงถนน |

**`walkability_score`**
| คะแนน | เกณฑ์ |
| --- | --- |
| 0.0-0.2 | ไม่มีทางเท้า ต้องเดินบนถนนที่รถวิ่งเร็ว |
| 0.3-0.5 | ทางเท้าแคบหรือชำรุด รถผ่านใกล้ |
| 0.6-0.8 | ทางเท้าใช้ได้ หรือซอยที่รถน้อย |
| 0.9-1.0 | ไม่มีรถเลย หรือทางเท้ากว้างพื้นเรียบ |

### `confidence` ให้เท่าไหร่

| สถานการณ์ | confidence |
| --- | --- |
| เดินสำรวจเองทั้งช่วง 2 รอบ (บ่ายและค่ำ) | 0.85-0.95 |
| เดินสำรวจเองรอบเดียว | 0.70-0.80 |
| ดูจากภาพถ่ายอย่างเดียว | 0.50-0.65 |
| ประมาณจากประเภทถนน ไม่ได้ไปดู | 0.35-0.50 |

**อย่าให้ 0.9 กับทุกแถว** นั่นทำให้ `confidence` ไม่มีความหมาย
และกรรมการที่รู้เรื่องจะถามว่าวัดมาอย่างไร

---

## `survey_template.csv` — แบบฟอร์มลงพื้นที่

48 แถว มีช่องคะแนนว่างให้กรอก พร้อม `surveyor`, `surveyed_at`, `notes`
กรอกเสร็จแล้วย้ายค่าลง `edge_scores.csv` แล้วเปลี่ยน `source` เป็น `field_survey`
และ `data_label` เป็น `pilot_assessed`

ให้คนละคนกรอกซ้ำ 5 segment แล้วเทียบกัน ถ้าต่างกันเกิน 0.2 ให้ปรับเกณฑ์ร่วมกันก่อนกรอกต่อ

---

## `demo_pois.csv` — 15 จุดสนใจ

| คอลัมน์ | ความหมาย |
| --- | --- |
| `poi_id` | `P01`-`P15` |
| `name_th` / `name_en` | ชื่อสถานที่ |
| `category` | `transit` `temple` `shrine` `market` `street_food` `cafe` `drinks` `heritage` `photo_spot` |
| `corridor` | `food` / `song_wat` / `talat_noi` / `all` ตาม candidate corridor |
| `nearest_node` | ผูกกับ node ในกราฟ ใช้เป็น waypoint ได้ |
| `lat` / `lon` | พิกัด หลัง import = พิกัด feature ใน OSM (`location_source=osm_feature`) หรือ node ถนนที่จับคู่ (`osm_street_node`) หรือ node ตัวแทนของ POI ตัวอย่าง (`node_proxy`) |
| `location_source` | `osm_feature` / `osm_street_node` / `node_proxy` | ที่มาของพิกัด (ไม่ถูกอ่านโดย loader) |
| `opening_hours` | หลัง import มี 1 จุดที่มาจาก OSM (P10 ฮงเซียงกง) ที่เหลือยังเป็นค่าจำลอง ต้องตรวจจากแหล่งสาธารณะ |
| `opening_hours_source` | `osm` (ป้าย `osm_derived`) / `mock_estimate` (ป้าย `mock`) |
| `data_label` | |

**ห้ามเดาเวลาเปิดร้าน** ถ้าหาไม่ได้ให้ปล่อยว่างและ UI แสดงว่า "ไม่ทราบเวลาเปิด"
การแสดงเวลาเปิดที่ผิดคือการให้ข้อมูลเท็จกับผู้ใช้

---

## `sponsor_candidates.csv` — 3 ร้านตัวอย่าง

| คอลัมน์ | ความหมาย |
| --- | --- |
| `sponsor_id` | `S01`-`S03` |
| `poi_id` | ผูกกับ POI |
| `display_name` | ชื่อที่แสดง **ตอนนี้ใส่ "(ตัวอย่าง)" ไว้ทุกร้านโดยเจตนา** |
| `category` | ประเภทกิจการ |
| `preferred_profile` | ร้านเหมาะกับเส้นทางแบบไหน |
| `detour_added_minutes` | เวลาที่คาดว่าจะเพิ่ม ระบบคำนวณจริงให้อีกที |
| `consent_status` | `not_requested` / `requested` / `granted` / `declined` |
| `data_label` | |

**`consent_status` ต้องเป็น `granted` ก่อนขึ้นป้าย `Sponsored` บนชื่อร้านจริง**
บังคับด้วยโค้ดใน `sponsor.py` → `badge_visible` และ gate G8a

ทั้ง 3 ร้านถูกเลือกให้อยู่**นอก**เส้นทางที่ดีที่สุด เพื่อให้เวลาที่เพิ่มขึ้นมีจริงและโชว์ได้
ถ้าเลือกร้านที่อยู่บนเส้นทางอยู่แล้ว ระบบจะรายงานว่าเพิ่ม 0 นาที ซึ่งทำให้เรื่องเล่าอ่อน

---

## `photo_manifest.csv` — 12 ภาพถนน

| คอลัมน์ | ความหมาย |
| --- | --- |
| `photo_id` | `PH01`-`PH12` |
| `filename` | ชื่อไฟล์ใน `assets/photos/` **ยังว่าง** |
| `edge_id` | ผูกกับช่วงถนน บังคับด้วย gate G5d |
| `condition_tag` | `shade_heavy` `full_sun` `moderate_shade` `bright_night` `dark_night` `high_activity` `obstruction` |
| `license` | `team_owned` / `CC-BY-4.0` / `CC-BY-SA-4.0` / `public_domain` |
| `attribution_text` | ข้อความที่ต้องแสดงใต้ภาพ |
| `source_url` | ที่มา ถ้าไม่ใช่ภาพที่ทีมถ่าย |
| `captured_at` | ISO8601 |
| `status` | `pending` / `candidate_needs_review` / `ready` — **ภาพที่ยังไม่ `ready` ห้ามแสดงบนเวที** `candidate_needs_review` = `import_osm.py` เจอภาพ Commons ที่ license เปิดและอยู่ห่าง geometry ไม่เกิน 30 m แต่ยังไม่มีคนดูภาพ (ชื่อไฟล์ว่าง) |
| `notes` | คำอธิบายว่าต้องการภาพแบบไหน |

ครอบคลุม 6 สภาพตามที่ Task Preparation กำหนด: ร่มเงา · แดดจัด · สิ่งกีดขวาง · สว่าง · มืด · กิจกรรมหนาแน่น

### แหล่งภาพที่ใช้ได้
- ภาพที่ทีมถ่ายเอง → `license = team_owned` ระบุชื่อผู้ถ่าย
- Wikimedia Commons ที่เป็น CC BY / CC BY-SA / public domain
- Mapillary ที่เป็น CC BY-SA

### แหล่งที่ห้ามใช้
- Google Street View หรือ Google Maps
- โซเชียลมีเดียที่ไม่ระบุสัญญาอนุญาตชัดเจน
- ภาพที่เห็นใบหน้าคนชัด → **ต้องเบลอใบหน้าและป้ายทะเบียนก่อน**

---

## `profiles.json` — น้ำหนักและสูตรคะแนน

แก้ไฟล์นี้แล้วพฤติกรรมของระบบเปลี่ยนทันที **ไม่ต้องแก้โค้ด**

```
walk_speed_mps        ความเร็วเดิน 1.15 m/s (ย่านแออัด)
confidence_floor      0.4 — คะแนนที่ confidence = 0 ยังมีผล 40%
profiles.<ชื่อ>.weights  น้ำหนักของแต่ละสภาพ ติดลบ = โบนัส
comfort_score_mix     สูตร Comfort Score ของแต่ละ profile
```

ถ้าหลังลงสำรวจจริงแล้วเส้นทางทั้ง 3 เหมือนกัน **ให้ปรับน้ำหนักที่ไฟล์นี้
ห้ามแก้คะแนนที่สำรวจมา**

---

## `vision_schema.json` และ `vision_fixtures/`

Schema ที่ Vision API ต้องคืน รายละเอียดอยู่ใน `docs/02_TECH_SPEC.md` หัวข้อ 6

Fixture 3 ไฟล์
| ไฟล์ | ใช้โชว์อะไร |
| --- | --- |
| `day_awning_removed.json` | กันสาดถูกรื้อ + ของกีดขวาง → Day route เลี่ยงไปตรอกมีหลังคา |
| `night_dark_alley.json` | ตรอกมืดและมีของกอง → Night route เลี่ยงไปตรอกที่มีไฟ |
| `night_bright_ok.json` | ยืนยันว่าถนนเยาวราชสว่างจริง → ไม่ reroute (เคสที่ไม่เปลี่ยนก็ต้องมี) |

**ต้องมี fixture ที่ไม่ทำให้ reroute ด้วย** ไม่งั้นดูเหมือนระบบเปลี่ยนเส้นทางทุกครั้งที่เห็นภาพ
ซึ่งไม่ใช่พฤติกรรมที่ถูก

---

## `ATTRIBUTION.md`

สิทธิ์การใช้งานข้อมูลและภาพทั้งหมด ต้องแสดง `© OpenStreetMap contributors`
บนหน้าแผนที่ทุกหน้า บังคับด้วย gate G5a
