# Bangkok Comfort Router — Task Preparation

เป้าหมายวันแข่ง: สาธิตให้เห็นว่าเส้นทางเดินใน pilot corridor เปลี่ยนจริงตามเวลาและข้อมูลจาก AI Vision

> **Core demo:** เวลาเปลี่ยน → route เปลี่ยน; ภาพถนนเปลี่ยน → AI วิเคราะห์ → route เปลี่ยน

## Scope ที่ล็อกไว้

- **Pilot area:** MRT วัดมังกร → เยาวราช → ทรงวาด → ตลาดน้อย
- **Demo journey ที่แนะนำ:** MRT วัดมังกร ทางออก 1 → ตลาดน้อย / Coffee Talad Noi
- **Candidate corridors:** Food, Song Wat, Talat Noi
- **สิ่งที่ต้องทำจริง:** Map, dynamic routing, Time Slider, Vision-to-Reroute, sponsored stop 3 ร้าน
- **สิ่งที่อยู่ใน roadmap:** Event Engine เต็มรูปแบบ, merchant dashboard เต็มรูปแบบ, SME Location Intelligence

## วันนี้: ล็อกข้อมูลและเส้นทาง

- [ ] ยืนยันจุดเริ่มและจุดจบของ demo journey
- [ ] ลด 88 route segments เหลือ 40–60 segments ที่อยู่บน candidate corridors จริง
- [ ] เลือก POI 10–15 จุดจาก `data/demo_pack/demo_pois.csv`
- [ ] เลือกร้านตัวอย่าง 3 ร้านสำหรับ Sponsored Stop และตรวจเวลาเปิดจากแหล่งข้อมูลสาธารณะ
- [ ] ระบุ route ที่ต้องมีใน demo: Fastest, Day Comfort, Night Experience
- [ ] ระบุทุกข้อมูลที่เป็น mock ให้ชัดเจน

## Data: ให้ route มีหลักฐาน

- [ ] หา/คัดภาพถนน 10–12 ภาพที่มี licence และ attribution ใช้งานได้
- [ ] ผูกทุกภาพกับ `edge_id` ใน `data/demo_pack/edge_scores.csv`
- [ ] เก็บภาพให้ครอบคลุม: ร่มเงา, แดดจัด, สิ่งกีดขวาง, สว่าง, มืด, กิจกรรมหนาแน่น
- [ ] กรอก `shade_score_day`, `lighting_score_night`, `activity_score_night`, `obstruction_score`
- [ ] เพิ่ม `confidence`, `source` และ `last_verified_at` สำหรับคะแนนที่ทีมกรอก
- [ ] แสดง attribution: `© OpenStreetMap contributors` และ attribution ของภาพที่ใช้

## Engineering: ทำ core loop ก่อน UI

- [ ] โหลด GeoJSON และ POI ที่ cache ไว้ โดยไม่เรียก OSM/Overpass ตอน demo
- [ ] สร้าง graph สำหรับเดินจาก walkable segments และระบุ node/edge ที่ route ได้จริง
- [ ] สร้าง `comfort_cost` ที่เปลี่ยนน้ำหนักตามเวลา
- [ ] เวลา 14:00 ต้องให้ Day Comfort Route ต่างจาก Fastest Route
- [ ] เวลา 20:00 ต้องให้ Night Experience Route ต่างจาก Day Comfort Route
- [ ] ต่อ Vision AI ให้คืน JSON ตาม schema ที่ตรวจสอบได้
- [ ] เมื่อภาพชี้ว่าทางมืดหรือมีสิ่งกีดขวาง ให้เพิ่ม edge cost และ reroute บน map
- [ ] มี fallback JSON/fixture หาก Vision API หรืออินเทอร์เน็ตล่ม
- [ ] เขียนป้าย `Sponsored` และแสดงเวลาเดินเพิ่มขึ้นเมื่อ route แวะร้าน

## UX และ Story

- [ ] หน้า map แสดง 3 route พร้อมเวลา ระยะทาง และ Comfort Score
- [ ] Time Slider เปรียบเทียบ 14:00 กับ 20:00 ได้ชัดเจน
- [ ] Route card อธิบายเหตุผลแบบสั้น เช่น “เพิ่ม 4 นาที แต่มีช่วงร่มเงามากกว่า”
- [ ] หลีกเลี่ยงคำว่า “เส้นทางปลอดภัยที่สุด”; ใช้ “better-lit”, “active”, “more navigable”
- [ ] มีป้ายระบุ Pilot-assessed data และ Mock data ตรงส่วนที่เกี่ยวข้อง

## Inclusive Access: ผู้พิการ ผู้สูงอายุ และผู้ไม่คล่องเทคโนโลยี

> **Demo เพิ่มเติม:** เปิดโปรไฟล์ Step-free → route เลี่ยงขั้นบันได; ภาพชี้ว่ามีขั้นบันได → AI วิเคราะห์ → route เปลี่ยน

### Scope สำหรับวันแข่ง

- **ทำจริง:** โปรไฟล์ Step-free / Senior, คอลัมน์ accessibility ใน edge, Vision ตรวจขั้นบันไดและสิ่งกีดขวาง, ตัวอักษรใหญ่, ใช้กับ screen reader ได้ในระดับพื้นฐาน
- **อยู่ใน roadmap:** บอกทางด้วยเสียง, ส่งเส้นทางผ่าน LINE, แผนที่สำหรับพิมพ์, ปุ่ม "ฉันหลงทาง", ป้ายร้านที่เข้าถึงง่าย, ข้อมูลเบรลล์บล็อก

### Data

- [ ] เพิ่มคอลัมน์ใน `data/demo_pack/edge_scores.csv`: `has_steps`, `kerb_type`, `sidewalk_width_m`, `surface_condition`, `permanent_obstruction`, `no_sidewalk`
- [ ] เพิ่มคอลัมน์ `rest_point` (ม้านั่ง, ร่มเงา, ห้องน้ำ, ร้านที่นั่งได้) ให้ POI หรือ edge ที่เกี่ยวข้อง
- [ ] ยืนยันว่าในเส้นทาง demo มีอย่างน้อย 1–2 edge ที่มีขั้นบันไดหรือขอบทางเท้าสูงจริง และมีทางเลี่ยงที่ไม่มีขั้น
- [ ] ภาพถนน 10–12 ภาพต้องมีภาพขั้นบันได ขอบทางเท้าสูง หรือทางลาด อย่างน้อย 2–3 ภาพ
- [ ] ดึง tag จาก OSM ที่มีอยู่ (`wheelchair`, `kerb`, `surface`, `smoothness`, `highway=steps`) และกรอกส่วนที่ขาดจากการประเมินของทีม
- [ ] ใส่ `confidence`, `source`, `last_verified_at` ให้ทุกคะแนน accessibility

### Engineering

- [ ] สร้างโปรไฟล์ `default`, `step_free` และ `senior` ที่ใช้น้ำหนัก `comfort_cost` ต่างกัน
- [ ] `step_free` ห้ามใช้ edge ที่ `has_steps = true` ทั้งเส้น ไม่ใช่แค่เพิ่ม cost
- [ ] ถ้าไม่มี route ที่ไม่มีขั้นบันได ให้แสดงว่าช่วงไหนติด แทนการแนะนำ route ที่ใช้ไม่ได้
- [ ] `senior` คำนวณเวลาเดินที่ 0.8 m/s, ให้น้ำหนักความร้อนมากขึ้นตอนกลางวัน และให้คะแนนดีกับ route ที่มีจุดพักทุก 200–300 เมตร
- [ ] เพิ่ม field ใน JSON schema ของ Vision: `steps_detected`, `ramp_detected`, `surface_condition`, `sidewalk_blocked`
- [ ] เตรียม fixture JSON สำหรับภาพขั้นบันไดที่ใช้บนเวที
- [ ] เขียน test: เปิด `step_free` แล้ว route ต้องไม่ผ่าน edge ที่มีขั้นบันได

### UX

- [ ] ปุ่มเลือกโปรไฟล์อยู่ในหน้าแรก กดครั้งเดียวเปลี่ยนได้
- [ ] Route card บอกผลกระทบ เช่น "เลี่ยงขั้นบันได 2 จุด แต่เดินนานขึ้น 3 นาที"
- [ ] ปุ่มปรับขนาดตัวอักษร และพื้นที่กดของปุ่มไม่เล็กกว่า 44×44 px
- [ ] สีตัวอักษรตัดกับพื้นหลังตามเกณฑ์ WCAG AA และไม่ใช้สีอย่างเดียวเพื่อแยกประเภทเส้นทาง
- [ ] ทดสอบหน้าหลักด้วย VoiceOver หรือ TalkBack อย่างน้อย 1 รอบ
- [ ] ใช้คำว่า "รายงานว่าไม่มีขั้นบันได" หรือ "reported step-free" และไม่ใช้คำว่า "เข้าถึงได้ 100%"

### Pitch

- [ ] เพิ่มโปรไฟล์ Step-free ในสไลด์ Live Demo โดยไม่ทำให้เวลาเกิน 2 นาที 30 วินาที
- [ ] เพิ่ม accessibility ในสไลด์ Responsible design ว่าข้อมูลมาจากการประเมินของทีม มีระดับความเชื่อมั่น และไม่รับประกันการเข้าถึง
- [ ] เพิ่มในสไลด์ Roadmap: บอกทางด้วยเสียง, LINE, แผนที่พิมพ์, ป้ายร้านที่เข้าถึงง่าย และขายข้อมูลจุดที่ต้องปรับปรุงทางเท้าให้หน่วยงานเมือง

## Pitch และ Demo

- [ ] สไลด์ 1: ปัญหา — กรุงเทพฯ เที่ยวยากทั้งตอนแดดจัดและหลังตะวันตกดิน
- [ ] สไลด์ 2: Solution — From Shade to Shine
- [ ] สไลด์ 3: Live Demo — Time Slider และ Vision-to-Reroute
- [ ] สไลด์ 4: Responsible design — privacy, data sources, no safety guarantee
- [ ] สไลด์ 5: Business — Sponsored Stop และ District Campaign
- [ ] สไลด์ 6: Roadmap — Comfort Trails → Merchant Growth → SME Location Intelligence
- [ ] ซ้อม live demo 3 รอบโดยจับเวลาไม่เกิน 2 นาที 30 วินาที
- [ ] อัดวิดีโอสำรองไม่เกิน 3 นาที
- [ ] เตรียมหน้า fallback สำหรับ API/อินเทอร์เน็ตล่ม

## Definition of Done ก่อนขึ้นเวที

- [ ] เลื่อนเวลาแล้วเส้นทางเปลี่ยนจริง
- [ ] อัปโหลดภาพแล้ว AI ส่งผล JSON ที่ตรวจสอบได้
- [ ] คะแนน edge เปลี่ยนและแผนที่ reroute จริง
- [ ] เปิดโปรไฟล์ Step-free แล้ว route เปลี่ยนจริงบนแผนที่
- [ ] Vision ตรวจเจอขั้นบันไดจากภาพแล้ว reroute ได้
- [ ] ทุกข้อมูล mock มีป้ายกำกับ
- [ ] ทุกคะแนน accessibility มีป้าย Pilot-assessed หรือ Mock
- [ ] ทุกแหล่งข้อมูลและภาพมี attribution
- [ ] Demo ทำงานได้จาก data ที่ cache ใน repo
- [ ] Video backup เปิดได้และอธิบาย flow เดียวกับ live demo

## สิ่งที่ไม่ทำในเวอร์ชันแข่ง

- GPS tracking ต่อเนื่อง
- ระบบจ่ายเงินหรือแจก reward จริง
- Merchant self-service dashboard เต็มรูปแบบ
- Real-time crowdsourcing ทั้งเมือง
- SME Location Intelligence ใน production
- Citywide routing
