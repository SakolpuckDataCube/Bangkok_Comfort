---
inclusion: always
---

# Project structure

```
data/demo_pack/          ข้อมูลจำลองที่ประกาศแล้ว (ห้ามแก้ระหว่างแข่ง ยกเว้นเพิ่มภาพ)
photos/                  ภาพถนนจริงที่ทีมถ่ายเอง ใช้ทดสอบ vision
src/comfort_router/
  data.py                โหลด CSV/JSON → dataclass, ตรวจคอลัมน์ครบ
  graph.py               สร้างกราฟเดินได้สองทาง
  solar.py               ตำแหน่งดวงอาทิตย์ (NOAA) และร่มเงาจากหุบถนน
  cost.py                comfort_multiplier และ edge_cost
  router.py              Dijkstra, หลายโปรไฟล์, route_via
  scoring.py             Comfort Score 0–100 และ wording guard
  llm_client.py          จุดเดียวที่เรียกโมเดล (text + image)
  ai_intent.py           AI ขั้น 1: ข้อความ → คำขอเส้นทาง
  ai_vision.py           AI ขั้น 3: ภาพ → คะแนนถนน → ด่านตรวจ
  ai_explain.py          AI ขั้น 4: ข้อเท็จจริงที่คำนวณแล้ว → คำอธิบาย
  pipeline.py            ต่อทุกขั้นเป็น flow เดียว
  sponsor.py             ด่านนโยบายร้านค้า 4 เพดาน
  api.py                 FastAPI endpoints + error handler
web/index.html           หน้าจอเดียว
tests/                   pytest หนึ่งไฟล์ต่อหนึ่งโมดูล
```

## Conventions
- โค้ดและชื่อตัวแปรเป็นภาษาอังกฤษ ข้อความที่ผู้ใช้เห็นเป็นภาษาไทย
- ทุกผลลัพธ์จาก AI ต้องมีฟิลด์ `source` บอกว่ามาจาก `model` / `cache` / `template`
- ทุก response ที่มีข้อมูลถนนต้องมี `data_label: "mock"`
- ฟังก์ชันที่คำนวณต้องเป็น pure function เทสต์ได้โดยไม่ต้องเรียกโมเดล
- โมดูล AI รับ `call_llm` เป็นพารามิเตอร์ เพื่อให้เทสต์ใส่ตัวปลอมได้ (ตัวปลอมอยู่ใน tests/ เท่านั้น)
