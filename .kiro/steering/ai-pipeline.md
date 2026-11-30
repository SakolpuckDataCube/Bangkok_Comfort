---
inclusion: fileMatch
fileMatchPattern: "src/comfort_router/{assistant,vision,llm,tour}.py"
---

# แนวทางของโมดูล AI

ทุกขั้น AI มีโครงเดียวกัน 4 ส่วน — กรรมการให้คะแนน "pre/post processing" และ "orchestration"

1. **Pre-process** เตรียม input ให้แคบที่สุดก่อนส่งโมเดล
   - ให้โมเดลเลือกจากรายการ (id ของสถานที่, edge_id) ไม่ใช่ให้คิดชื่อเอง
   - ส่งเฉพาะข้อเท็จจริงที่ระบบคำนวณแล้ว ไม่ส่งข้อมูลดิบทั้งก้อน
2. **Call** ผ่าน `llm_client` เท่านั้น ขอผลเป็น JSON ล้วน
3. **Post-process / validate**
   - ดึง JSON ออกจากคำตอบ (ทนต่อ ```json fence และข้อความรอบนอก)
   - ตรวจ schema ทุกฟิลด์ ตรวจช่วงค่า ตรวจ id ว่ามีอยู่จริง
   - คำอธิบาย: ตัวเลขทุกตัวในข้อความต้องตรงกับ facts ที่ส่งไป ถ้าไม่ตรงถือว่าโมเดลแต่งตัวเลข → ไม่ผ่าน
   - ผ่าน wording guard
4. **Fallback ที่ซื่อสัตย์** ถ้าไม่ผ่าน: ใช้ template หรือขอให้ผู้ใช้กรอกฟอร์ม พร้อมบอกเหตุผล
   และบันทึกเหตุผลไว้ใน `ai_trace` ของ response

ทุก response ของ pipeline ต้องมี `ai_trace` เป็นรายการขั้นตอนที่เกิดขึ้นจริง เช่น
`[{"step":"intent","source":"model","ms":820,"ok":true}, {"step":"vision","source":"model","gate":"confidence_below_0.35","ok":false}]`
UI แสดง trace นี้แบบย่อ ให้กรรมการเห็นว่า AI ทำอะไรในแต่ละขั้น
