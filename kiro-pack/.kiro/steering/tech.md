---
inclusion: always
---

# Tech stack

- Python 3.11+
- FastAPI + uvicorn สำหรับ API
- pytest สำหรับเทสต์
- Frontend: ไฟล์ `web/index.html` ไฟล์เดียว ใช้ vanilla JS และ SVG วาดแผนที่แบบ schematic
  - ไม่ใช้ map tiles หรือ CDN ภายนอก เพราะ WiFi ในงานอาจช้า และหน้าจอต้องไม่พังระหว่าง demo
  - ฟอนต์: `'Noto Sans Thai', Tahoma, sans-serif` และ line-height 1.6
- LLM: เรียกผ่าน `src/comfort_router/llm_client.py` ตัวเดียวเท่านั้น
  - เลือก provider ด้วย env `LLM_PROVIDER` = `bedrock` (boto3 Converse API) หรือ `anthropic`
  - เลือกโมเดลด้วย env `LLM_MODEL` และ `VISION_MODEL` ห้าม hardcode ชื่อโมเดลในโค้ดอื่น
  - timeout 20 วินาที ลองใหม่ 1 ครั้ง แล้วคืน error ที่จับได้ ห้ามโยน exception ดิบออกไปถึง API
- ห้ามใช้ฐานข้อมูล ใช้ CSV/JSON ใน `data/demo_pack/` โหลดเข้าหน่วยความจำตอนเริ่ม
- เก็บ key ใน `.env` เท่านั้น และ `.env` ต้องอยู่ใน `.gitignore`

## คำสั่ง
- รันเซิร์ฟเวอร์: `uvicorn src.comfort_router.api:app --port 8000`
- เทสต์: `pytest -q`
