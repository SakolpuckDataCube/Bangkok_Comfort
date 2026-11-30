# Requirements — Bangkok Comfort Router

ระดับความสำคัญ: **P0** ต้องเสร็จก่อน checkpoint 11:00 หรือก่อนพักเที่ยง · **P1** ทำหลัง 13:00 · **P2** ทำถ้ามีเวลาเหลือ

---

## Requirement 1 — โหลดข้อมูลจำลองที่ประกาศแล้ว (P0)

**User story:** ในฐานะทีม ฉันต้องการให้ระบบโหลดข้อมูลถนนจาก `data/demo_pack/` และติดป้ายว่าเป็นข้อมูลจำลอง เพื่อให้กรรมการตรวจได้ว่าไม่มีข้อมูลแต่งซ่อนอยู่

1. WHEN ระบบเริ่มทำงาน THE SYSTEM SHALL โหลด nodes.csv, edges.csv, edge_scores.csv, demo_pois.csv, sponsor_candidates.csv, profiles.json
2. IF ไฟล์ใดขาดคอลัมน์ที่ต้องใช้ THEN THE SYSTEM SHALL หยุดเริ่มทำงานพร้อมบอกชื่อไฟล์และคอลัมน์ที่ขาด
3. THE SYSTEM SHALL รวม edges กับ edge_scores ด้วย edge_id และทุก edge ต้องมีคะแนนครบ 5 ด้านกับ confidence
4. THE SYSTEM SHALL ใส่ `data_label: "mock"` ในทุก response ที่มีข้อมูลถนน

## Requirement 2 — เส้นทางเปลี่ยนตามตำแหน่งดวงอาทิตย์ (P0)

**User story:** ในฐานะคนเดินต่อรถไฟฟ้า ฉันต้องการเส้นทางที่เหมาะกับเวลาที่ฉันจะเดิน เพราะบ่ายสองกับสองทุ่ม ถนนเส้นเดียวกันไม่เหมือนกัน

1. WHEN ผู้ใช้ระบุเวลา THE SYSTEM SHALL คำนวณมุมเงยและมุมทิศของดวงอาทิตย์ที่กรุงเทพฯ (UTC+7) ด้วยสูตร NOAA
2. WHILE ดวงอาทิตย์อยู่เหนือขอบฟ้า THE SYSTEM SHALL คำนวณร่มเงาของแต่ละ edge จาก h_over_w ทิศของถนน และ awning_cover
3. THE SYSTEM SHALL ผสมน้ำหนักกลางวันและกลางคืนแบบต่อเนื่องตามมุมเงย ระหว่าง -6° ถึง 14° (ไม่ใช่สวิตช์ที่ 17:00)
4. THE SYSTEM SHALL คืนเส้นทาง 4 แบบ: เร็วที่สุด, สบายกลางวัน, กลางคืนมีชีวิต, ตามเวลาจริง (auto)
5. THE SYSTEM SHALL ให้ Comfort Score 0–100 แก่ทุกเส้นด้วยสูตรเดียวกันของเวลานั้น เพื่อให้เทียบกันได้
6. THE SYSTEM SHALL ทำให้เส้น auto ได้ Comfort Score ไม่ต่ำกว่าเส้นอื่น ณ เวลาเดียวกัน
7. WHEN ต้นทางเท่ากับปลายทาง THE SYSTEM SHALL ไม่คำนวณ และแจ้งให้เลือกใหม่เป็นภาษาไทย

## Requirement 3 — AI แปลงคำขอภาษาไทยเป็นคำขอเส้นทาง (P0)

**User story:** ในฐานะนักท่องเที่ยว ฉันอยากพิมพ์ว่าจะไปไหน ตอนไหน อยากได้แบบไหน โดยไม่ต้องรู้ชื่อทางการของสถานที่

1. WHEN ผู้ใช้ส่งข้อความอิสระ THE SYSTEM SHALL ส่งข้อความพร้อมรายการ POI (id, ชื่อไทย, ชื่ออังกฤษ, ประเภท) ให้โมเดล
2. THE SYSTEM SHALL รับผลเป็น JSON `{start_poi, goal_poi, depart_time, interests[], preference, confidence, unresolved[]}`
3. IF poi id ที่โมเดลคืนไม่มีในรายการ THEN THE SYSTEM SHALL ปฏิเสธผลนั้นและถามผู้ใช้เฉพาะช่องที่ขาด
4. IF ไม่ระบุเวลา THEN THE SYSTEM SHALL ใช้เวลาปัจจุบันของกรุงเทพฯ และบอกผู้ใช้ว่าใช้เวลาไหน
5. WHEN preference เป็น "ร่ม/เย็น/ไม่ร้อน" THE SYSTEM SHALL ไฮไลต์เส้นสบายกลางวัน, "สว่าง/คึกคัก/ของกิน" ไฮไลต์เส้นกลางคืน, ไม่ระบุ ไฮไลต์เส้น auto
6. IF โมเดลใช้ไม่ได้ THEN THE SYSTEM SHALL เปิดฟอร์มเลือกต้นทาง ปลายทาง เวลา แทน และบอกว่าไม่ได้ใช้ AI ครั้งนี้
7. THE SYSTEM SHALL ให้ข้อความต่างกันได้ผลต่างกัน (เช่น ต่างปลายทาง หรือต่างเวลา)

## Requirement 4 — AI อธิบายเหตุผลจากตัวเลขจริง (P0)

**User story:** ในฐานะผู้สูงอายุ ฉันอยากรู้ว่าทำไมระบบให้เดินทางนี้ เป็นภาษาคน ไม่ใช่ตัวเลข

1. THE SYSTEM SHALL สร้าง facts จากผลคำนวณ: ระยะ, เวลาเดิน, Comfort Score, คะแนน 4 ด้าน, เทียบกับเส้นเร็วที่สุด, มุมดวงอาทิตย์, ช่วงถนนที่ดี/แย่ที่สุด, ส่วนที่มาจาก vision
2. THE SYSTEM SHALL ส่ง facts เท่านั้นให้โมเดล และขอผล `{explanation, highlights[≤3], caveats[≤2]}`
3. IF ข้อความมีตัวเลขที่ไม่อยู่ใน facts THEN THE SYSTEM SHALL ถือว่าไม่ผ่านและใช้ template
4. IF ข้อความมีคำต้องห้าม (ที่ไม่ได้อยู่ในรูปปฏิเสธ) THEN THE SYSTEM SHALL ถือว่าไม่ผ่าน
5. WHILE ดวงอาทิตย์ลับขอบฟ้า THE SYSTEM SHALL ไม่พูดถึงร่มเงาเป็นข้อดี และพูดถึงแสงสว่าง/กิจกรรมแทน
6. THE SYSTEM SHALL ติด `source` = model หรือ template ในผลทุกครั้ง

## Requirement 5 — Vision-to-Reroute (P1)

**User story:** ในฐานะคนเดิน ฉันอยากส่งภาพถนนที่เจอจริง แล้วให้ระบบปรับเส้นทางตาม

1. WHEN ผู้ใช้อัปโหลดภาพและเลือก edge THE SYSTEM SHALL ตรวจชนิดไฟล์ (jpg/png/webp) และขนาด ≤ 5 MB
2. THE SYSTEM SHALL ส่งภาพ + edge_id + ช่วงเวลา (day/night) ให้โมเดล vision ขอผลตาม `vision_schema.json`
3. THE SYSTEM SHALL ตรวจผลตาม schema ทุกข้อ: ฟิลด์บังคับ, edge_id ตรงกับที่ส่ง, ช่วงค่า 0–1, ไม่มีฟิลด์เกิน, observations ≤ 6
4. IF confidence < 0.35 THEN THE SYSTEM SHALL ไม่ทับคะแนน และบอกเหตุผล
5. WHEN ผ่านด่าน THE SYSTEM SHALL ทับเฉพาะคะแนนที่โมเดลส่งมา ติด `vision_derived` และคิดเส้นทางใหม่ทันที
6. THE SYSTEM SHALL แสดงคะแนน Comfort ก่อน/หลัง และบอกว่าเส้นทางเปลี่ยนหรือไม่
7. WHILE vision ทับค่าร่มเงาของ edge ใด THE SYSTEM SHALL ใช้ค่าจากภาพแทนค่าที่คำนวณจากดวงอาทิตย์
8. IF โมเดลใช้ไม่ได้ และมีแคชของ edge นั้นที่เรียกจริงวันนี้ THEN THE SYSTEM SHALL ใช้แคชพร้อมป้ายเวลาที่เรียก มิฉะนั้นบอกว่าวิเคราะห์ไม่ได้
9. THE SYSTEM SHALL มีปุ่มรีเซ็ตคะแนนกลับเป็นค่าเดิม

## Requirement 6 — Sponsored Stop ภายใต้ 4 เพดาน (P2)

1. THE SYSTEM SHALL คำนวณเส้นทางปกติและเส้นทางที่แวะร้าน แล้วหาส่วนต่างเวลาและ Comfort
2. THE SYSTEM SHALL ปฏิเสธถ้าเพิ่มเวลา > 6 นาที หรือ Comfort ลด > 8 แต้ม
3. THE SYSTEM SHALL แสดงไม่เกิน 3 ร้านต่อเส้นทาง เรียงตาม Comfort ที่เสียน้อยที่สุด
4. THE SYSTEM SHALL แสดงป้าย Sponsored เฉพาะร้านที่ consent_status = granted และบอกเวลาที่เพิ่มเสมอ

## Requirement 7 — ความเสถียรระหว่าง demo 10 นาที (P0)

1. THE SYSTEM SHALL ไม่แสดง stack trace หรือ error ดิบ ทุก error เป็นข้อความไทยพร้อมสิ่งที่กดต่อได้
2. THE SYSTEM SHALL ตอบ `/api/route` ภายใน 1 วินาทีเมื่อไม่เรียกโมเดล
3. WHILE รอโมเดล THE SYSTEM SHALL แสดงสถานะกำลังโหลดพร้อมบอกว่ากำลังรออะไร
4. THE SYSTEM SHALL มี `/api/health` คืนสถานะข้อมูลและการเชื่อมต่อโมเดล
5. THE SYSTEM SHALL ทำงานได้ (ด้วย fallback ที่บอกตรงๆ) แม้ไม่มีอินเทอร์เน็ต

## Requirement 8 — ความโปร่งใสของ AI (P0)

1. THE SYSTEM SHALL ใส่ `ai_trace` ในทุก response ของ pipeline บอกขั้น, source, เวลาที่ใช้, ผ่าน/ไม่ผ่าน, เหตุผล
2. THE SYSTEM SHALL แสดง trace แบบย่อบนหน้าจอ เช่น "AI อ่านคำขอ ✓ → คำนวณ 4 เส้น → AI อธิบาย ✓"
3. THE SYSTEM SHALL แสดงป้าย "ข้อมูลจำลอง" บนแผนที่และการ์ดคะแนนตลอดเวลา
