# Implementation Plan

เวลาในวงเล็บคือเป้าหมาย ถ้าเลยเวลา ให้ตัดตาม "เส้นตัด" ใน RUNBOOK.md

## ช่วง A — แกนคำนวณ (10:00–10:40)

- [ ] 1. ตั้งโครงโปรเจกต์
  - สร้าง `src/comfort_router/__init__.py`, `tests/`, `requirements.txt` (fastapi, uvicorn, pytest, python-multipart, boto3, anthropic)
  - `.gitignore` ต้องมี `.env`, `cache/`, `__pycache__/`
  - _Requirements: 7.4_

- [ ] 2. โหลดข้อมูลและสร้างกราฟ
  - `data.py`: โหลดทุกไฟล์ ตรวจคอลัมน์ รวม edges กับ edge_scores
  - `graph.py`: adjacency list สองทาง
  - เทสต์: จำนวน node/edge ตรงไฟล์, ทุก edge มีคะแนนครบ, ทุก POI มี nearest_node ในกราฟ
  - _Requirements: 1.1, 1.2, 1.3_

- [ ] 3. ตำแหน่งดวงอาทิตย์และร่มเงา
  - `solar.py` ตาม design
  - เทสต์: 29 พ.ย. 12:00 มุมเงย 50–60°, 19:00 ต่ำกว่า 0°, shade = 1 เมื่อกลางคืน, ตรอก H/W สูงร่มกว่าถนนใหญ่ตอนบ่าย
  - _Requirements: 2.1, 2.2, 2.3_

- [ ] 4. comfort_cost, Dijkstra, Comfort Score
  - `cost.py`, `router.py`, `scoring.py`
  - เทสต์: เส้น fastest สั้นสุด, auto ≥ ทุกเส้นทุกชั่วโมง 6–23, เส้น auto ตอน 14:00 ต่างจาก 20:00, start = goal ได้ error ไทย
  - _Requirements: 2.4, 2.5, 2.6, 2.7_

## ช่วง B — API และหน้าจอขั้นต่ำ (10:40–11:00) → Checkpoint 11:00

- [ ] 5. API ไม่ใช้ AI
  - `api.py`: /api/health, /api/pois, /api/route, เสิร์ฟหน้าเว็บ, exception handler กลาง
  - _Requirements: 7.1, 7.2, 7.4, 1.4_

- [ ] 6. หน้าจอขั้นต่ำ
  - SVG map + 4 เส้น + time slider + การ์ด 4 ใบ + ป้ายข้อมูลจำลอง
  - **โชว์ที่ checkpoint 11:00: ลาก slider แล้วเส้นทางเปลี่ยน**
  - _Requirements: 8.3, 7.3_

## ช่วง C — AI ใน flow หลัก (11:00–11:50)

- [ ] 7. llm_client
  - `complete_json` + `extract_json` + `health` ตาม design รองรับภาพ
  - เทสต์ extract_json: มี fence, มีข้อความรอบนอก, JSON เสีย
  - ทดสอบเรียกจริง 1 ครั้งด้วย key ของทีม
  - _Requirements: 7.5_

- [ ] 8. AI ขั้น 1 — intent
  - `ai_intent.py` ตาม design, prompt ภาษาไทย, ส่งรายการ POI เป็น retrieval context
  - เทสต์ด้วย fake: ผลถูก, id ปลอม, start = goal, ไม่มีเวลา
  - ลองจริงกับ 5 ประโยคใน PROMPTS.md
  - _Requirements: 3.1–3.7_

- [ ] 9. AI ขั้น 4 — explain
  - `ai_explain.py`: build_facts, prompt, numbers_consistent, wording guard, template
  - เทสต์ด้วย fake: ตัวเลขแต่ง → template, คำต้องห้าม → template, กลางคืนไม่ชมร่มเงา
  - _Requirements: 4.1–4.6_

- [ ] 10. pipeline.plan + /api/plan + ai_trace บนหน้าจอ
  - ช่องพิมพ์คำขอเป็นทางเข้าหลัก ฟอร์มเป็นทางสำรอง
  - _Requirements: 8.1, 8.2, 3.6_

- [ ] 11. Commit + push + ตรวจ README ก่อน 12:00 (กรรมการเริ่มอ่าน repo ตอนพักเที่ยง)

## ช่วง D — Vision (13:00–13:35)

- [ ] 12. AI ขั้น 3 — vision
  - `ai_vision.py`: ตรวจไฟล์, prompt + schema, validate 7 ข้อ, confidence gate, apply, แคชผลจริง
  - เทสต์ด้วย fake: schema ผิด, edge_id ไม่ตรง, ค่าเกิน 1, confidence 0.2
  - _Requirements: 5.1–5.5, 5.7, 5.8_

- [ ] 13. pipeline.report_photo + /api/vision + /api/reset + แผงส่งภาพ
  - ก่อน/หลัง และบอกว่าเส้นเปลี่ยนไหม
  - ลองจริงกับภาพใน `photos/` อย่างน้อย 3 ภาพ เพื่อให้มีแคชที่เรียกจริงวันนี้
  - _Requirements: 5.6, 5.9_

## ช่วง E — เก็บงาน (13:35–13:55)

- [ ] 14. Sponsored stop (ตัดได้ถ้าเวลาไม่พอ)
  - `sponsor.py` ตาม requirement 6 + การ์ดร้านพร้อมเวลาที่เพิ่ม
  - _Requirements: 6.1–6.4_

- [ ] 15. ไล่ทดสอบนอก happy path
  - ข้อความว่าง, ข้อความภาษาอังกฤษ, สถานที่นอกย่าน, ไฟล์ PDF, ภาพ 10 MB, ปิด WiFi
  - ทุกกรณีต้องได้ข้อความไทย ไม่ใช่ error ดิบ
  - _Requirements: 7.1, 7.5_

- [ ] 16. README สุดท้าย + export Kiro log + push ก่อน 14:00
