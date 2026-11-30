# Bangkok Comfort Router

**ทำให้ช่วงสุดท้ายของการเดินทางด้วยขนส่งสาธารณะเดินได้จริง — From Shade to Shine**

ทุกการเดินทางด้วยรถไฟฟ้าเริ่มและจบด้วยการเดิน ถ้าช่วง 500 เมตรนั้นเดินไม่ไหว
คนก็เรียกรถแทน ซึ่งย้อนกลับไปเพิ่มรถบนถนน

ลิงก์โค้ด: https://github.com/SakolpuckDataCube/Bangkok_Comfort · วิธี deploy ดู `docs/09_DEPLOY.md` (GitHub Pages ใช้ไม่ได้ ต้องมี server Python)

ระบบนี้แนะนำเส้นทางเดินที่เปลี่ยนตามมุมดวงอาทิตย์จริงและตามสภาพถนนที่ AI อ่านจากภาพ
พร้อมบอกว่าเดินต่อถึงสถานีรถไฟฟ้าอีกกี่นาที

**ใหม่: โหมดท่องเที่ยว (AI Tour Planner)** เลือกว่าใครเดิน (รถเข็น ไม้เท้า รถเข็นเด็ก ผู้สูงอายุ เด็ก สายตาเลือนราง ร้อนง่าย)
โดยไม่ต้องพิมพ์ AI เสนอแผนเที่ยวทีละจุดจากร้านที่เปิดอยู่ตามวันและเวลา
แล้วระบบคำนวณตรวจเวลาเปิด เวลาเดิน และเส้นทางสบายอีกรอบ แก้ที่ AI เสนอผิด
และวางแผนใหม่เมื่อร้านปิด (`GET /api/places`, `POST /api/tour`, `POST /api/tour/replan` ดู `docs/API_CONTRACT.md`)
**เวลาเปิดร้านทุกร้านเป็นข้อมูลจำลอง (mock)** ไม่ได้ถามร้านจริง ป้ายบนจอบอก "AI จริง" หรือ "โหมดสำรอง (ไม่ได้เรียก AI)" ตามจริง

พื้นที่นำร่อง MRT วัดมังกร → เยาวราช → ทรงวาด → ตลาดน้อย
แนวทางที่เลือกตามโจทย์: **การเดินทางและจราจร**

---

> **สำหรับกรรมการ** ตรวจงานนี้ได้เองโดยไม่ต้องเชื่อคำพูดบนเวที
> `python3 tools/verify_demo_gates.py` จะรันการตรวจอัตโนมัติ (gate) แล้วรายงานผล
> ไม่ต้องติดตั้งอะไร ไม่ต้องต่อเน็ต

## เริ่มใช้งานใน 30 วินาที

```bash
python3 demo.py                       # ดูผลทั้งหมดบนบรรทัดคำสั่ง
python3 serve.py                      # เปิด http://127.0.0.1:8000
python3 tools/verify_demo_gates.py    # ตรวจ Definition of Done ก่อนขึ้นเวที
```

ข้อมูลใน `data/demo_pack/` commit ไว้แล้ว (ข้อมูลจริงจาก OpenStreetMap ที่ import แล้ว) รันได้ทันที ไม่ต้องสร้างใหม่
สร้างข้อมูลใหม่ (ปกติไม่ต้องทำ) pipeline คือ ฐาน schematic (mock) → ข้อมูลจริงจาก OSM:
```bash
python3 tools/build_demo_pack.py   # 1) ฐาน schematic 2) เติม accessibility 3) เรียก tools/import_osm.py ต่ออัตโนมัติ (--schematic-only = ข้ามขั้น 2-3)
python3 tools/import_osm.py        # ขั้น 3 อย่างเดียว ใช้ได้เฉพาะกับฐาน schematic ที่ยังไม่ import (offline, อ่าน data/raw)
```
ข้อควรระวัง: `build_demo_pack.py` ยังเขียน `profiles.json` และ `vision_schema.json` แบบเก่าทับของที่ commit ไว้
หลังรันให้ `git checkout data/demo_pack/profiles.json data/demo_pack/vision_schema.json`
ไม่ต้อง `pip install` อะไรเลย ใช้ Python 3 standard library ล้วน
ไม่เรียกเน็ต ไม่เรียก OSM/Overpass ตอนรัน ข้อมูลทั้งหมด cache อยู่ใน repo

---

## สิ่งที่ระบบทำได้จริงแล้ว

| ความสามารถ | สถานะ | หลักฐาน |
| --- | --- | --- |
| 7 เส้นทาง: ตามเวลาจริง / Fastest / Day Comfort / Night Experience / ทางเรียบ เดินสบาย / ไม่มีขั้นบันได (step_free) / ผู้สูงอายุ (senior) | ทำได้ | `GET /api/routes` · `docs/API_CONTRACT.md` หัวข้อ Inclusive Access |
| หลีกเลี่ยงช่วงที่ข้อมูลระบุว่ามีขั้นบันได; ถ้าไม่มีทางจะบอกว่าช่วงไหนติด (**ข้อมูลขั้นบันไดเป็นข้อมูลจำลอง** ถ้อยคำ "รายงานว่าไม่มีขั้นบันได (ข้อมูลจำลอง)") | ทำได้ (ยังไม่ได้สำรวจจริง) | `reports/P_done.md` · gate G0e, G4e |
| โปรไฟล์ผู้สูงอายุ (0.8 ม./วินาที, จุดพัก) และปุ่มโปรไฟล์ที่หน้าแรก | ทำได้ (ข้อมูลจุดพักเป็นข้อมูลจำลอง) | `reports/Q_done.md` |
| Vision อ่านขั้นบันได ทางลาด สภาพผิว ทางเท้าถูกกีด แล้วคำนวณเส้นใหม่ | ทำได้ด้วยไฟล์สำรอง (fixture ติดป้ายจำลอง) ยังไม่ได้ทดสอบกับภาพจริงและโมเดลจริง | `data/demo_pack/vision_fixtures/day_steps_detected.json` |
| การ์ดเส้นทางพร้อมข้อแลกเปลี่ยน ผู้ใช้เลือกเอง | ทำได้ | `reports/K_done.md` |
| ข้อมูลเปิด กทม.: สะพานลอย dpw008 (`GET /api/reference/footbridges`) และหลักฐานทางเท้าถูกกีด ced0065 (`GET /api/reference/sidewalk`: 271,332 ครั้ง 50 จุดกล้อง 39 เขต ไม่ใช่จำนวนคน ไม่ใช่ทั้งเมือง ไม่ใช่ข้อมูลความร้อน ไม่ระบุสัญญาอนุญาต) | ทำได้ (ป้าย open_data ไม่ป้อนเข้าการคำนวณเส้นทาง) | `reports/H_done.md` |
| Time Slider เปลี่ยนเส้นทางต่อเนื่องตลอดวัน | ทำได้ | 5 เส้นทางต่างกันจาก 6 ช่วงเวลา (gate G1f) |
| ร่มเงาคำนวณจากตำแหน่งดวงอาทิตย์จริง ไม่ใช่เลขที่กรอกมือ | ทำได้ | `src/comfort_router/sunshade.py` (gate G1d) |
| Vision-to-Reroute พร้อม schema validation | ทำได้ | `demo.py` ข้อ 4 (gate G2, G3) |
| Fallback fixture เมื่อ Vision API หรือเน็ตล่ม | ทำได้ | `data/demo_pack/vision_fixtures/` |
| Sponsored Stop + policy engine ที่ปฏิเสธโฆษณาได้ | ทำได้ | `src/comfort_router/sponsor.py` |
| Comfort Score 5 ด้าน + เหตุผลเป็นภาษาคน | ทำได้ | `src/comfort_router/scoring.py` |
| ร้านเปิด/ปิดตามวันและเวลา (ข้อมูลจำลอง) + AI Tour Planner + วางแผนใหม่ | ทำได้ (ทดสอบด้วย LLM ปลอม ยังไม่ได้ทดสอบกับ Bedrock จริง) | `src/comfort_router/tour.py`, `hours.py` · `tools/test_api.py` TourTests · gate G11a-c |
| ป้ายกำกับ Mock / Pilot-assessed / Vision-derived ทุกแถว | ทำได้ | gate G4 |

### สิ่งที่ยังเป็น mock และต้องมีคนทำ

ทุกข้อนี้ `verify_demo_gates.py` จะขึ้น **WARN** ให้เห็นทุกครั้งที่รัน

1. **พิกัดและเส้นทางมาจาก OpenStreetMap แล้ว** (`osm_derived`) แต่การจับคู่ node บางจุดเป็น approx/uncertain
   ต้องให้คนตรวจตาม `docs/osm_mapping.md` และ N30 (MRT หัวลำโพง) ยังเป็นตัวแทน (mock)
2. **คะแนนทั้ง 48 segment คำนวณจาก OSM (`osm_derived`) ไม่ได้สำรวจจริง** ต้องลงเดินสำรวจแล้วกรอก `survey_template.csv`
   ค่า accessibility (kerb ความกว้าง พื้นผิว) ยังเป็น mock ยกเว้น `has_steps` ที่อ่านจาก OSM
   ทางออก 1 ของ MRT วัดมังกรใน OSM มีขั้นบันได โปรไฟล์ step-free จึงหาเส้นทางจาก N01 ไม่ได้ (ดู docs/osm_mapping.md)
3. **ภาพถนน: มีภาพ Commons ที่เป็นตัวเลือก 8 จาก 12 ช่อง (`candidate_needs_review`)** ต้องมีคนดูภาพว่าตรงสภาพจริง แล้วเปลี่ยนเป็น `ready` ที่เหลือต้องถ่ายหรือหาเพิ่ม
4. **เวลาเปิดร้านเป็นข้อมูลจำลอง (mock_estimate)** ต้องตรวจกับร้านหรือแหล่งข้อมูลสาธารณะก่อนใช้จริง
5. **ยังไม่ได้ขอความยินยอมจากร้าน** ห้ามขึ้นป้าย `Sponsored` บนชื่อร้านจริงจนได้ consent

---

## โครงสร้างโฟลเดอร์

```
bangkok-comfort-router/
├── README.md
├── demo.py                      demo บนบรรทัดคำสั่ง เห็นทุกอย่างในหน้าเดียว
├── serve.py                      เปิด HTTP server สำหรับ demo บนเวที
├── docs/
│   ├── 01_BUILD_PLAN.md          แผนงานถึงวันแข่ง ใครทำอะไร gate อยู่ไหน
│   ├── 02_TECH_SPEC.md           สถาปัตยกรรม สูตร comfort_cost API schema
│   ├── 03_DATA_DICTIONARY.md     ทุกคอลัมน์ของทุกไฟล์ หมายถึงอะไร
│   ├── 04_DEMO_SCRIPT.md         สคริปต์ 2:30 นาที พูดอะไรตอนไหน
│   ├── 05_RESPONSIBLE_DESIGN.md  privacy ถ้อยคำที่ห้ามใช้ attribution
│   ├── 06_RISKS_AND_FALLBACK.md  ความเสี่ยงและแผนสำรองเมื่อของพังบนเวที
│   └── 07_RECOMMENDATIONS.md     ข้อเสนอแนะ คำถามกรรมการ สิ่งที่ควรตัด
├── data/demo_pack/               ข้อมูลทั้งหมด cache ไว้ที่นี่
│   ├── nodes.csv                 30 node
│   ├── edges.csv                 48 segment
│   ├── edge_scores.csv           คะแนนของแต่ละ segment
│   ├── survey_template.csv       แบบฟอร์มให้ทีมกรอกตอนลงพื้นที่
│   ├── demo_pois.csv             15 POI
│   ├── sponsor_candidates.csv    3 ร้านตัวอย่าง
│   ├── photo_manifest.csv        12 ภาพที่ต้องหา + ช่อง attribution
│   ├── profiles.json             น้ำหนัก comfort_cost แก้ได้ไม่ต้องแก้โค้ด
│   ├── vision_schema.json        schema ที่ Vision API ต้องคืน
│   ├── vision_fixtures/          fallback 3 ไฟล์
│   └── ATTRIBUTION.md            สิทธิ์การใช้งานข้อมูลและภาพ
├── data/raw/                     ข้อมูลดิบ OSM / Open-Meteo / Commons (ดาวน์โหลดครั้งเดียว ที่มาใน PROVENANCE.md)
├── src/comfort_router/
│   ├── data.py                   โหลด demo pack
│   ├── graph.py                  สร้าง graph สำหรับเดิน + ตรวจสุขภาพกราฟ
│   ├── sunshade.py               ตำแหน่งดวงอาทิตย์ + โมเดลร่มเงา street canyon
│   ├── cost.py                   comfort_cost
│   ├── router.py                 Dijkstra + route via waypoint + transit access
│   ├── scoring.py                Comfort Score + ข้อความเหตุผล + ตัวกันคำที่ห้ามใช้
│   ├── vision.py                 ตรวจ schema + fallback + ทับคะแนน edge
│   ├── sponsor.py                policy engine ของ Sponsored Stop
│   └── server.py                 HTTP API
├── web/index.html                หน้า demo ที่ใช้งานได้จริง
└── tools/
    ├── build_demo_pack.py        สร้างฐาน schematic (mock) แล้วเรียก import_osm.py ต่อ
    ├── import_osm.py             ข้อมูลจริงจาก OSM (data/raw) ทับฐาน คง ID ทีม รายงาน docs/osm_mapping.md
    └── verify_demo_gates.py      ตรวจ Definition of Done (gate ผ่าน 40 ข้อ)
```

---

## แก่นของระบบใน 20 บรรทัด

```
comfort_cost(segment, เวลา) = ความยาว × ตัวคูณ

ตัวคูณ = 1
       + w_ร่มเงา      × (1 − คะแนนร่มเงา)
       + w_แสงสว่าง    × (1 − คะแนนแสงสว่าง)
       + w_กิจกรรม     × คะแนนกิจกรรม        ← น้ำหนักติดลบ เป็นโบนัส
       + w_สิ่งกีดขวาง  × คะแนนสิ่งกีดขวาง
       + w_ความน่าเดิน  × (1 − คะแนนความน่าเดิน)

จากนั้นหดส่วนที่เบี่ยงจาก 1.0 ตามค่า confidence
ข้อมูลที่เชื่อถือได้น้อยจะดึงเส้นทางได้น้อยกว่า
```

น้ำหนัก `w` ไม่ได้ตั้งเป็นค่าคงที่ตามช่วงเวลา แต่**ไล่ต่อเนื่องตามมุมเงยของดวงอาทิตย์**
เมื่อดวงอาทิตย์สูง ร่มเงามีน้ำหนักมาก เมื่อดวงอาทิตย์ลับขอบฟ้า แสงสว่างและกิจกรรมเข้ามาแทน
ช่วงพลบค่ำได้ตรรกะผสม นี่คือเหตุผลที่ Time Slider เปลี่ยนเส้นทางแบบลื่นไหล ไม่ใช่สวิตช์ที่ 17:00

และ `คะแนนร่มเงา` เองก็ไม่ใช่เลขที่คนกรอก แต่คำนวณจาก

```
ร่มเงา = min(1, (ความสูงอาคาร ÷ ความกว้างถนน) × |sin θ| ÷ tan α)
θ = มุมระหว่างทิศดวงอาทิตย์กับแนวถนน
α = มุมเงยดวงอาทิตย์
```

สามอย่างที่สูตรนี้ต้องใช้ — วันเวลา ทิศถนน และอัตราส่วน H/W — หาได้จาก
OpenStreetMap ทั่วกรุงเทพฯ ไม่ต้องเดินสำรวจทุกซอย **นี่คือคำตอบของคำถาม
"ขยายออกนอกพื้นที่นำร่องได้ไหม"**

---

## ลำดับความสำคัญของข้อมูล

เมื่อข้อมูลหลายแหล่งพูดไม่ตรงกัน ระบบตัดสินตามลำดับนี้

1. **ภาพถนนที่ Vision อ่านได้** ชนะทุกอย่าง เพราะเห็นสภาพจริงวันนี้
2. **ร่มเงาที่คำนวณจากดวงอาทิตย์** ชนะคะแนนที่กรอกมือ
3. **คะแนนจากการสำรวจพื้นที่** เป็นฐานตั้งต้น

ตรวจได้ด้วย `python3 tools/verify_demo_gates.py` gate G3

---

## ขอบเขตที่ไม่ทำในเวอร์ชันแข่ง

- GPS tracking ต่อเนื่อง
- ระบบจ่ายเงินหรือแจก reward จริง
- Merchant self-service dashboard เต็มรูปแบบ
- Real-time crowdsourcing ทั้งเมือง
- SME Location Intelligence ใน production
- Citywide routing

---

## คำที่ห้ามใช้

ระบบ **ไม่รับประกันว่าเส้นทางใดปลอดภัยที่สุด** ถ้อยคำที่แสดงผู้ใช้ห้ามมีคำว่า
"ปลอดภัยที่สุด" "ปลอดภัยกว่า" "safest" "safer" "รับประกัน"
ให้ใช้ **สว่างกว่า · มีกิจกรรมมากกว่า · เดินสะดวกกว่า · มีร่มเงามากกว่า** แทน

ข้อนี้บังคับด้วยโค้ด ไม่ใช่ความตั้งใจ ดู `scoring.assert_wording_safe()` และ gate G7a

---

## Attribution

ข้อมูลโครงข่ายถนน อาคาร ต้นไม้ และ POI จาก OpenStreetMap — © OpenStreetMap contributors (ODbL 1.0)
ข้อมูลอากาศจาก Open-Meteo (CC BY 4.0) ภาพจาก Wikimedia Commons ตาม license ของแต่ละภาพ
รายละเอียดสิทธิ์ภาพและข้อมูลทั้งหมดอยู่ใน `data/demo_pack/ATTRIBUTION.md`
