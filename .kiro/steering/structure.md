---
inclusion: always
---

# Structure (Python standard library web app)

```
serve.py                    เปิด HTTP server (stdlib http.server) พอร์ต 8000 ตั้งต้น
demo.py                     demo บนบรรทัดคำสั่ง
src/comfort_router/
  data.py                   โหลด data/demo_pack เข้าหน่วยความจำ (DemoPack) ตรวจคอลัมน์ที่อ่าน
  graph.py                  กราฟเดินได้สองทาง ตรวจ node โดดเดี่ยว
  cost.py                   comfort_multiplier / edge_cost (น้ำหนักอยู่ใน profiles.json)
  sunshade.py               ตำแหน่งดวงอาทิตย์ + ร่มเงาจาก h_over_w, awning_cover, bearing_deg ของ edge
  router.py                 Dijkstra หลายโปรไฟล์, Route.path() = geometry จริงตามทิศที่เดิน
  scoring.py                Comfort Score 0-100, notes ป้ายข้อมูล, wording guard
  vision.py                 อ่านผลภาพถนน ตรวจด้วย vision_schema.json แล้วทับคะแนน edge
  llm.py                    จุดเดียวที่เรียกโมเดล (Bedrock ผ่าน boto3 ถ้ามี) ไม่มีก็ใช้ template/fixture
  assistant.py              คำอธิบายเส้นทาง + แปลคำขอภาษาไทย (มี fallback template)
  tour.py, hours.py         Tour Planner และตรวจเวลาเปิด (รูปแบบ Mon-Sat 10:00-18:00;Sun closed)
  sponsor.py                ด่านนโยบายร้านค้า 4 เพดาน
  sidewalk_ref.py           ข้อมูลอ้างอิง BMA (external/)
  server.py                 DemoState + HTTP handlers (/api/pack /api/routes ...) ดู docs/API_CONTRACT.md
web/index.html              หน้าจอเดียว vanilla JS + SVG แผนที่ ฉายจาก lat/lon ไม่ใช้ tile
web/tour.js, tour.css, k.js
data/raw/                   ข้อมูลดิบจาก OSM/Open-Meteo/Commons ดาวน์โหลดครั้งเดียว ห้ามแก้ด้วยมือ (PROVENANCE.md)
data/demo_pack/             ข้อมูลที่ระบบอ่านตอนรัน (CSV/JSON)
  nodes.csv                 N01..N30 + osm_node_id, osm_match
  edges.csv                 E-XX-NN + geometry ("lon lat;lon lat"), osm_way_ids, osm_match, *_source
  edge_scores.csv           คะแนน 5 ตัว + accessibility (join ด้วย edge_id)
  demo_pois.csv, sponsor_candidates.csv, photo_manifest.csv, profiles.json, vision_schema.json
  weather.json             Open-Meteo 30 วัน (CC BY 4.0) ยังไม่ถูกใช้ในโค้ด
  ATTRIBUTION.md           OSM ODbL, Open-Meteo, ภาพ Commons
tools/
  build_demo_pack.py        สร้างฐาน schematic (mock) แล้วเรียก import_osm.py ต่อถ้ามี data/raw
  import_osm.py             ข้อมูลจริงจาก OSM ทับฐาน ใช้ ID เดิมทั้งหมด (offline, deterministic)
  verify_demo_gates.py      gate ตรวจ Definition of Done  (ต้องรันหลังแก้ data/demo_pack หรือสูตรคะแนน)
  test_api.py               unittest ของ API ทั้งชุด
scripts/                    log_activity.py (activity log), fetch_context.py (ดาวน์โหลดข้อมูลดิบ ใช้มือครั้งเดียว)
docs/                       เอกสารทีม + osm_mapping.md (รายงานการจับคู่ node) + data-derivation.md (สูตรคะแนน)
kiro-pack/                  ชุดเอกสารเริ่มต้นของทีม (steering เดิมอยู่ที่ kiro-pack/.kiro เก็บไว้ไม่แก้)
activity_log.json           บันทึกกิจกรรมโปรเจกต์ (อยู่ใน git)
.kiro/steering, .kiro/hooks guidance ของ agent และ hook ที่เขียน activity_log.json
```

## Pipeline ของข้อมูล

`python3 tools/build_demo_pack.py` (ฐาน schematic, mock) → `python3 tools/import_osm.py` (ข้อมูลจริงจาก data/raw ทับลงใน data/demo_pack)
build_demo_pack.py เรียก import_osm ต่อให้เองเมื่อมี data/raw/osm_ways.json ใช้ `--schematic-only` เพื่อข้าม

## Data rules

- `edge_id` เป็น join key ระหว่าง `edges.csv`, `edge_scores.csv` และ `photo_manifest.csv`. ID ของทีม (N01..N30, E-XX-NN, P01..P15, S01..S03, PH01..) ห้ามเปลี่ยน
- `osm_derived` = คำนวณจาก OSM ไม่ได้สำรวจ ห้ามเรียก `pilot_assessed`
- เมื่อทีมสำรวจจริงแล้วแทนค่า ให้ตั้ง `data_label=pilot_assessed` และกรอก `confidence`, `source`, `last_verified_at`
- รัน `import_osm.py` หรือ `build_demo_pack.py` ซ้ำจะเขียนทับ `edge_scores.csv` และ `photo_manifest.csv`
  เมื่อทีมเริ่มกรอกคะแนนสำรวจจริงแล้วให้หยุดสร้างใหม่ และแก้ CSV ตรง ๆ
- ภาพทุกภาพต้องมี license, attribution_text, source_url และ status=ready ก่อนขึ้นเวที (candidate_needs_review ยังห้ามขึ้น)

## Conventions

- โค้ดและชื่อตัวแปรเป็นภาษาอังกฤษ ข้อความที่ผู้ใช้เห็นเป็นภาษาไทย
- ทุกผลลัพธ์จาก AI ต้องมีฟิลด์ `source` บอกว่ามาจาก `model` / `cache` / `template` / `fixture`
- ทุก response ที่มีข้อมูลถนนต้องบอกป้ายข้อมูล (`data_labels`: mock / osm_derived / pilot_assessed / vision) และ `attribution`
- ฟังก์ชันที่คำนวณต้องเป็น pure function เทสต์ได้โดยไม่ต้องเรียกโมเดล
- โมดูล AI รับ `call_llm` เป็นพารามิเตอร์ เพื่อให้เทสต์ใส่ตัวปลอมได้ (ตัวปลอมอยู่ใน tools/test_api.py เท่านั้น ห้าม import จาก `src/`)
