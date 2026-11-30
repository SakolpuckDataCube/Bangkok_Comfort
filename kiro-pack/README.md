# Kiro Spec Pack — Bangkok Comfort Router

ชุดนี้คือ spec, steering และ prompt สำหรับให้ Kiro สร้างระบบใหม่ทั้งหมดในวันแข่ง
ไม่มีโค้ดของระบบอยู่ในชุดนี้ เพื่อให้โค้ดทุกบรรทัดเกิดขึ้นในวันแข่งผ่าน Kiro และ Activity Log แสดงได้จริง

## ในชุดมีอะไร

```
.kiro/steering/
  product.md               ปัญหา persona ธีม และกติกาความซื่อสัตย์ของข้อมูล
  tech.md                  stack และคำสั่ง
  structure.md             โครงไฟล์และ convention
  competition-rules.md     สิ่งที่โค้ดห้ามทำ ไม่งั้นถูกตัดสิทธิ
  ai-pipeline.md           โครง pre-process → call → validate → fallback ของทุกขั้น AI
.kiro/specs/comfort-router/
  requirements.md          8 requirement แบบ EARS พร้อมระดับ P0–P2
  design.md                สูตร โมดูล API และหน้าจอ
  tasks.md                 16 task เรียงตามเวลา
data/demo_pack/            ข้อมูลจำลองที่ต้องประกาศกับกรรมการ
photos/                    ใส่ภาพถนนที่ทีมถ่ายเอง
PROMPTS.md                 prompt ที่ป้อนให้ Kiro ตามลำดับ + system prompt ของ AI 3 ตัว
RUNBOOK.md                 งานวันนี้ ไทม์ไลน์วันแข่ง เส้นตัด และประโยคประกาศกับกรรมการ
```

## เริ่มใช้ในวันแข่ง (หลัง 09:45 เท่านั้น)

1. สร้าง GitHub repo ใหม่ ตั้งเป็น public
2. คัดลอกทุกอย่างในโฟลเดอร์นี้เข้า repo (ยกเว้น README.md นี้ ให้ Kiro เขียนใหม่ใน P9)
3. commit แรก แล้วเปิดโฟลเดอร์ใน Kiro
4. ทำตาม PROMPTS.md ตั้งแต่ P0

## AI อยู่ตรงไหน (ตรงกับเกณฑ์ข้อ 2)

| เกณฑ์ | ในระบบนี้ |
|---|---|
| 2.1 AI เป็น core | ทางเข้าหลักคือพิมพ์ภาษาไทยให้ AI อ่าน และภาพที่ AI อ่านเปลี่ยนเส้นทางทันที |
| 2.2 orchestration | intent (classify + retrieve รายชื่อสถานที่) → คำนวณ → explain (generate) · vision → ด่านตรวจ → reroute |
| 2.3 context-aware | ข้อความ เวลา และภาพต่างกัน ได้เส้นทางและคำอธิบายต่างกัน |
| 2.4 pre/post | จำกัดตัวเลือก id, ส่งแค่ facts, ตรวจ schema, ตรวจตัวเลขแต่ง, wording guard |
| 2.5 Kiro depth | PROMPTS P5–P8, P10–P11 ให้ Kiro เขียนส่วน AI ทั้งหมด |
