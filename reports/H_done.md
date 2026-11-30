# H: เวลาเปิดจำลอง + /api/places + AI Tour Planner

## สิ่งที่เปลี่ยน
| ไฟล์ | การเปลี่ยน |
| --- | --- |
| `data/demo_pack/demo_pois.csv` | กรอก `opening_hours` ครบ 15 จุด (เดิมว่างทั้งหมด) รูปแบบ `Mon-Sat 10:00-18:00;Sun closed`, `daily 17:00-24:00` · `opening_hours_source=mock_estimate`, `data_label=mock` |
| `tools/build_demo_pack.py` | ตาราง `MOCK_HOURS` เขียนลง CSV (ไม่ได้รันซ้ำ เพราะสคริปต์เก่ากว่า `profiles.json` จะเขียนทับโปรไฟล์ `step_free_gentle` จึงแก้ CSV ตรงด้วย) |
| `src/comfort_router/hours.py` (ใหม่) | อ่านเวลาเปิด, `is_open`, `closes_in`, `opens_in`, `status` (open / closing_soon / closed / unknown + เวลาเปลี่ยนสถานะถัดไป) · weekday 0=จันทร์..6=อาทิตย์ · รองรับช่วงข้ามเที่ยงคืน |
| `src/comfort_router/tour.py` (ใหม่) | `places_payload`, `Planner` (คัดตัวเลือก -> LLM -> ตรวจ/จัดตารางใหม่ -> template), `plan_tour`, `replan_tour` |
| `src/comfort_router/server.py` | `GET /api/places`, `POST /api/tour`, `POST /api/tour/replan` |
| `docs/API_CONTRACT.md` | ตัวอย่าง request/response ของ 3 endpoint (เขียนก่อนลงมือโค้ด ให้ item I ใช้) |
| `tools/test_api.py` | `TourTests` 15 ข้อ (รวมเดิม 39 ข้อ) |
| `tools/verify_demo_gates.py` | G11a (ทุก POI มีเวลาเปิดที่อ่านได้และติดป้าย mock), G11b (/api/places), G11c (template ไม่มีคำต้องห้าม ไม่มีจุดปิดในแผน) |

## ท่อ Tour Planner
1. ระบบคัด POI ที่เปิดในช่วงเวลา (ตัดที่ปิด พร้อมเหตุผลใน `excluded`) และแปลง needs: wheelchair/elder/child -> `step_free_gentle` + เดินช้า 0.8 ม./วินาที, heat_sensitive -> `day_comfort`, หลังพระอาทิตย์ตก -> `night_experience`, จำกัดนาทีเดินต่อช่วง (wheelchair 12, elder/child/low_vision/heat 15, อื่น ๆ 25)
2. LLM (`state.call_llm`, ต่อด้วย `llm.make_assistant_caller` ใน `serve.py` เดิม) เสนอ 3-5 จุดจากรายการเท่านั้น
3. ระบบตรวจ: รหัสมีจริง, อยู่ในรายการที่เลือกได้, เปิดตอนถึง, เดินต่อช่วงไม่เกินกำหนด, เวลารวมไม่เกิน `duration_min`; คำนวณทุกช่วงเดินใหม่ด้วย comfort router (นาที/ร่มเงา/แสง/geometry ไม่ได้มาจากโมเดล) บันทึกทุกการแก้ใน `corrections` (`unknown_id`, `not_candidate`, `leg_too_long`, `closed_at_arrival`, `over_time`, `moved_to_end`, `bad_wording`, `topped_up`)
4. ถ้าไม่มี LLM / พัง / ไม่มีจุดผ่านเลย -> planner แบบกฎ (ความสนใจก่อน แล้วระยะใกล้) `source="template"` พร้อม `fallback_reason` บอกว่า "ไม่ใช่ AI" · จุดที่ระบบเติมเองใน `source="api"` ติด `chosen_by="engine"`
5. ข้อความจากโมเดลที่มี ปลอดภัย / รับประกัน / เรียลไทม์ ถูกแทนด้วยข้อความของระบบ
6. Replan: `closed` (ตัดจุดที่แจ้งปิด), `too_hot` (เพิ่ม heat_sensitive), `late` (ไม่เกิน 3 จุด) · จุดที่ไปแล้วไม่ถูกวางใหม่ · ใช้ validation เดียวกัน

## ผลทดสอบ
- `python3 tools/test_api.py`: 39 ข้อ OK (เดิม 24 + Tour 15)
- `python3 tools/verify_demo_gates.py`: ผ่าน 38 / ไม่ผ่าน 0 / WARN 3 (G4c, G5c, G8a เป็นงานคน) · G4d ที่เคย WARN ตอนนี้ผ่าน
- ทดสอบที่ครอบ: id ที่โมเดลมั่วถูกตัด, POI ที่ปิดไม่เคยอยู่ในแผน, wheelchair ใช้ step_free_gentle ทุกช่วง (ทั้งทาง LLM และ template), ปิดใน N นาทีมีคำเตือน, LLM พัง/ตอบผิดรูปแบบ -> template และไม่รั่วข้อความ error, คำต้องห้ามถูกแทน, ทุกอย่างปิด -> 200 แผนว่าง + คำเตือน, input ผิด -> 400, replan

## ยังไม่ได้ทดสอบ / ข้อจำกัด
- ไม่ได้ทดสอบกับ Bedrock จริง (ใช้ LLM ปลอมที่ฉีดเข้าไป) prompt จริงอาจต้องปรับ
- เวลาเปิดปิดทั้งหมดเป็น **mock** ไม่ได้ตรวจกับร้านจริง · วันหยุดนักขัตฤกษ์ไม่รองรับ
- ความเร็ว 0.8 ม./วินาที, ค่านาทีเดินสูงสุดต่อช่วง, เวลาที่ใช้ที่แต่ละจุด เป็นค่าสมมติ
- ไม่มีข้อมูลทางลาด/ที่นั่งพัก/ห้องน้ำ จึงใส่ caveat ตาม need และไม่อ้างว่าใช้รถเข็นได้
- ไม่ได้เพิ่ม POI ใหม่ (15 จุดคือเพดานของ gate G0b 10-15 และหลาย POI ใช้ node เดียวกัน) ระยะ P04/P05 และ P07/P08 และ P10/P13 เป็น 0 นาที
- แผนข้ามเที่ยงคืน: ตำแหน่งดวงอาทิตย์ใช้วันเดิม
- ไม่ได้แตะ `web/`, `deck/`, `docs/04,08,10`; `README.md` ยังไม่กล่าวถึง endpoint ใหม่

## เพิ่มเติม: ข้อมูลเปิด กทม. (ced0065)
- `data/demo_pack/external/bma_sidewalk_cctv_2568.csv` (แปลง cp874 -> UTF-8 ไม่แก้ค่า) · รายการใน `ATTRIBUTION.md` (licence not specified + ข้อควรระวัง)
- `src/comfort_router/sidewalk_ref.py` + `GET /api/reference/sidewalk` (data_label=open_data): รวม 271,332 ครั้ง, 50 จุด, 39 เขต, สัมพันธวงศ์ ถนนข้าวหลาม 685 · เขียนใน `docs/API_CONTRACT.md`
- ทดสอบ `SidewalkRefTests` (ผลรวม = ผลรวมในไฟล์) · ไม่ใช้เป็นคะแนน edge

## เพิ่มเติม: สะพานคนเดินข้าม กทม. (dpw008)
- `data/demo_pack/external/bma_footbridges.csv` (คัดลอกไม่แก้) · `ATTRIBUTION.md` · `GET /api/reference/footbridges?bbox=default` (open_data, 691 แห่งทั้งชุด, 10 แห่งในกรอบนำร่อง) · `FootbridgeRefTests` · `docs/API_CONTRACT.md`
- ไม่มีข้อมูลบันได/ทางลาด/ลิฟต์ OCR ไม่มีคำอธิบาย ไม่เข้าคะแนนเส้นทาง · test_api 41 ผ่าน, gates 38 ผ่าน/0 FAIL
