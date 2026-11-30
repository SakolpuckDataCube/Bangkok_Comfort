---
inclusion: always
---

# Tech

## Decided (โค้ดจริงของทีม)

- Python 3.11+ standard library เท่านั้น ไม่ต้อง `pip install` เซิร์ฟเวอร์เป็น `http.server` (ไม่ใช่ FastAPI, ไม่ใช่ Next.js)
- Frontend: ไฟล์ `web/index.html` ไฟล์เดียว vanilla JS + SVG วาดแผนที่จาก lat/lon ของ node และ geometry ของ edge
  - ไม่ใช้ map tiles หรือ CDN ภายนอก เพราะ WiFi ในงานอาจช้า และหน้าจอต้องไม่พังระหว่าง demo (ต้องทำงาน offline)
  - ฟอนต์: `'Noto Sans Thai', Tahoma, sans-serif` และ line-height 1.6
- Routing: กราฟ + Dijkstra ใน `src/comfort_router/router.py` ด้วย `comfort_cost` (น้ำหนักใน `data/demo_pack/profiles.json`)
- Map data: OpenStreetMap ผ่าน Overpass ดาวน์โหลดครั้งเดียวไว้ใน `data/raw/` (`scripts/fetch_context.py`)
  ห้ามเรียก Overpass หรือ map API สดตอน demo และห้ามเรียกใน `src/`
- LLM: เรียกผ่าน `src/comfort_router/llm.py` ตัวเดียว (Bedrock ถ้ามี boto3 และ credential) ถ้าไม่มีให้ใช้ template/fixture และบอก `source` ตามจริง
  - เลือกโมเดลด้วย env ห้าม hardcode ชื่อโมเดลในโค้ดอื่น timeout 20 วินาที ลองใหม่ 1 ครั้ง
  - ห้ามโยน exception ดิบออกไปถึง API
- ห้ามใช้ฐานข้อมูล ใช้ CSV/JSON ใน `data/demo_pack/` โหลดเข้าหน่วยความจำตอนเริ่ม

## คำสั่ง

- สร้างข้อมูล: `python3 tools/build_demo_pack.py` (ฐาน schematic แล้วต่อด้วย `tools/import_osm.py` อัตโนมัติ)
- รันเซิร์ฟเวอร์: `python3 serve.py` (http://127.0.0.1:8000)
- เทสต์: `python3 tools/test_api.py`
- gate: `python3 tools/verify_demo_gates.py` ต้องรันหลังแก้ `data/demo_pack/`, สูตรคะแนน หรือ profiles.json
  ผล FAIL ที่เกิดจากข้อมูลจริง ต้องรายงานตัวเลข ห้ามปรับคะแนนหรือน้ำหนักให้ผ่าน

## Secrets

เก็บ key ใน `.env` เท่านั้น (อยู่ใน `.gitignore`) commit ได้แค่ `.env.example` ที่ค่าว่าง ห้ามใส่ key ใน log

## Ask before

เพิ่ม backend framework, ฐานข้อมูล, บริการที่เสียเงิน หรือ dependency ใหม่ (ทีมเลือกใช้ stdlib ล้วนโดยตั้งใจ)
