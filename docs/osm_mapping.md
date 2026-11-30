# การจับคู่ node ของทีมกับ OpenStreetMap (สร้างอัตโนมัติโดย tools/import_osm.py)

ข้อมูลฐาน: OSM base ways 2026-11-30T03:58:13Z, context 2026-07-28T02:16:18Z, bbox ของ query 13.7300,100.5040,13.7460,100.5160

ผลการจับคู่ node: **exact 13 / approx 10 / uncertain 7** (รวม 30)

- `exact` = จุดตัดของถนนที่ชื่อตรงกับชื่อที่ทีมตั้ง (สคริปต์ตรวจชื่อถนนที่ node นั้นให้) หรือ feature ที่ระบุชื่อตรง
- `approx` = เลือกจุดใกล้เคียงตามเหตุผลที่เขียนไว้ ตำแหน่งจริงอาจต่างจากความตั้งใจของทีม
- `uncertain` = ไม่มีของจริงที่ตรงชื่อ ต้องให้คนตรวจและตัดสินใจ

**snap จากพิกัด schematic เดิม** วัดเป็นเมตร (ค่ามากหมายความว่ารูปทรง schematic เดิมไม่ตรงถนนจริง) 
ส่วน **snap จาก feature** ใช้เฉพาะ node ที่จับคู่ผ่าน POI

| node | ชื่อทีม | OSM node | snap จาก schematic เดิม (m) | snap จาก feature (m) | วิธี | คุณภาพ | หมายเหตุ |
| --- | --- | --- | ---: | ---: | --- | --- | --- |
| N01 | Wat Mangkon MRT Exit 1 | [12712575273](https://www.openstreetmap.org/node/12712575273) | 22 | - | given OSM node | exact | MRT วัดมังกร ทางออก 1 (railway=subway_entrance ref=1) ตามที่กำหนด |
| N02 | Charoen Krung x Trok Issaranuphap | [280294778](https://www.openstreetmap.org/node/280294778) | 262 | - | intersection | exact | ตรอกอิสรานุภาพ = ชื่อเก่า (old_name) ของ ซอยเจริญกรุง 16 / ซอยเยาวราช 6 / ซอยเยาวราช 11 ใน OSM ปลายเหนือของตรอกชนถนนเจริญกรุง |
| N03 | Charoen Krung x Soi Phadung Dao | [332068277](https://www.openstreetmap.org/node/332068277) | 178 | - | intersection | exact | ถนนเจริญกรุง x ถนนผดุงด้าว |
| N04 | Charoen Krung x Song Sawat | [280751206](https://www.openstreetmap.org/node/280751206) | 240 | - | intersection | exact | ถนนเจริญกรุง x ถนนทรงสวัสดิ์ |
| N05 | Charoen Krung x Soi Wanit 2 | [11917933237](https://www.openstreetmap.org/node/11917933237) | 490 | - | intersection | approx | ใน OSM ซอยวานิช 2 ไม่ชนถนนเจริญกรุงโดยตรง (วิ่งขนานฝั่งตะวันตก) เลือกจุดบนเจริญกรุงที่ตรงกับ ปลายเหนือของซอยวานิช 2 คือจุดตัดกับถนนทรงวาด |
| N06 | Charoen Krung x Soi Yotha | [11465359615](https://www.openstreetmap.org/node/11465359615) | 844 | - | intersection | exact | ถนนเจริญกรุง x ถนนโยธา (ทีมเรียกซอยโยธา) |
| N07 | Yaowarat x Trok Issaranuphap | [3096838144](https://www.openstreetmap.org/node/3096838144) | 390 | - | intersection | exact | ถนนเยาวราช x ตรอกอิสรานุภาพ (= ซอยเยาวราช 6 / 11) |
| N08 | Yaowarat x Soi Phadung Dao | [332068276](https://www.openstreetmap.org/node/332068276) | 346 | - | intersection | exact | ถนนเยาวราช x ถนนผดุงด้าว |
| N09 | Yaowarat x Song Sawat | [268267248](https://www.openstreetmap.org/node/268267248) | 418 | - | intersection | exact | ถนนเยาวราช x ถนนทรงสวัสดิ์ |
| N10 | Yaowarat east end | [1699503333](https://www.openstreetmap.org/node/1699503333) | 425 | - | intersection | uncertain | ปลายตะวันออกของถนนเยาวราช = จุดตัดกับถนนเจริญกรุง (ชื่อ 'east end' ไม่ใช่จุดตัดที่ระบุชัด) [สคริปต์ตรวจแล้วไม่พบชื่อ Yaowarat Road ที่ node นี้ -> ลดเป็น uncertain] |
| N11 | Sampeng west | [280293671](https://www.openstreetmap.org/node/280293671) | 509 | - | intersection | exact | สำเพ็ง (ซอยวานิช 1) x ตรอกอิสรานุภาพ (ซอยเยาวราช 11) |
| N12 | Sampeng mid | [280293663](https://www.openstreetmap.org/node/280293663) | 608 | - | intersection | approx | 'กลางซอยสำเพ็ง' เลือกจุดตัดบนสำเพ็งที่อยู่ระหว่าง N11 กับ N13 |
| N13 | Sampeng east | [280293667](https://www.openstreetmap.org/node/280293667) | 629 | - | intersection | approx | ปลายตะวันออกของสำเพ็ง = จุดตัดกับถนนทรงสวัสดิ์ |
| N14 | Sampeng x Soi Wanit 2 | [1800231966](https://www.openstreetmap.org/node/1800231966) | 616 | - | named street node | uncertain | ใน OSM สำเพ็ง (ซอยวานิช 1) กับซอยวานิช 2 ไม่ตัดกัน ใช้จุดบนซอยวานิช 2 ใกล้ปลายเหนือ (ซอยภานุรังษี) แทน |
| N15 | Song Wat west | [280294037](https://www.openstreetmap.org/node/280294037) | 684 | - | intersection | approx | ปลายตะวันตกของทรงวาดในพื้นที่นี้ = จุดที่ตรอกอิสรานุภาพ (ซอยเยาวราช 11) ชนทรงวาด |
| N16 | Song Wat x Song Sawat | [2496804685](https://www.openstreetmap.org/node/2496804685) | 501 | - | intersection | exact | ถนนทรงวาด x ถนนทรงสวัสดิ์ (ถนนคู่ one-way มี 2 node เลือกฝั่งตะวันออก) |
| N17 | Song Wat x Soi Wanit 2 | [11799179640](https://www.openstreetmap.org/node/11799179640) | 666 | - | intersection | exact | ถนนทรงวาด x ซอยวานิช 2 |
| N18 | Song Wat mid-east | [280294059](https://www.openstreetmap.org/node/280294059) | 565 | - | intersection | approx | 'ทรงวาดกลางถนน' เลือกจุดบนทรงวาดระหว่าง N16 กับ N17 (ตัดถนนไตรมิตร) |
| N19 | Talat Noi lane north | [3265831721](https://www.openstreetmap.org/node/3265831721) | 659 | 24 | nearest walk node to feature node/9321020617 | approx | ตรอกตลาดน้อยด้านเหนือ ผูกกับบ้านโซวเฮงไถ่ (P09) ใช้ node เดินได้ที่ใกล้ที่สุด |
| N20 | Talat Noi lane south | [3265831709](https://www.openstreetmap.org/node/3265831709) | 625 | - | intersection | approx | ตรอกตลาดน้อยด้านใต้ ผูกกับศาลเจ้าโรงเกือก (P12) = จุดที่ตรอกศาลเจ้าโรงเกือกชนซอยวานิช 2 |
| N21 | Coffee Talad Noi | [3096836212](https://www.openstreetmap.org/node/3096836212) | 535 | 8 | nearest walk node to feature node/6734162786 | exact | Coffee Talad Noi (amenity=cafe) ใช้ node เดินได้ที่ใกล้ร้านที่สุด |
| N22 | Wat Mangkon Kamalawat | [5319165918](https://www.openstreetmap.org/node/5319165918) | 114 | 6 | nearest walk node to feature way/301157259 | approx | วัดมังกรกมลาวาส (place_of_worship) ใช้ node เดินได้ที่ใกล้ศูนย์กลางพื้นที่วัดที่สุด |
| N23 | Yaowarat x Soi Yaowarat 6 | [6652606336](https://www.openstreetmap.org/node/6652606336) | 361 | - | named street node | approx | ชื่อ 'เยาวราช x ซอยเยาวราช 6' ซ้ำกับ N07 ใน OSM จึงใช้จุดกลางเยาวราชระหว่าง N08 กับ N09 แทน |
| N24 | Soi Wanit 2 north | [3265831747](https://www.openstreetmap.org/node/3265831747) | 609 | - | intersection | uncertain | ซอยวานิช 2 ด้านเหนือ ใช้จุดตัดกับซอยเจ้าซือกง (ชื่อทีมไม่ระบุจุดตัด) |
| N25 | Talat Noi link | [3969167546](https://www.openstreetmap.org/node/3969167546) | 533 | - | intersection | uncertain | ทางเชื่อมตลาดน้อย ใช้จุดตัดซอยวานิช 2 กับซอยศาลเจ้าเซียงกง (ชื่อทีมไม่ระบุจุดตัด) |
| N26 | Hong Sieng Kong | [13565737093](https://www.openstreetmap.org/node/13565737093) | 780 | 7 | nearest walk node to feature node/9329112618 | exact | ฮงเซียงกง (amenity=cafe) ใช้ node เดินได้ที่ใกล้ที่สุด |
| N27 | Charoen Krung south link | [888040457](https://www.openstreetmap.org/node/888040457) | 538 | - | intersection | approx | ทางเชื่อมเจริญกรุงใต้ ใช้จุดตัดเจริญกรุงกับซอยเจริญกรุง 20 (ระหว่าง N05 กับ N06) |
| N28 | Covered arcade west | [280293664](https://www.openstreetmap.org/node/280293664) | 547 | - | named street node | uncertain | ตรอกมีหลังคาฝั่งตะวันตก: OSM มีทางมีหลังคาในพื้นที่เป็นช่วงสั้น ๆ ไม่ใช่ตรอกยาว ใช้จุดบนสำเพ็งแทน |
| N29 | Covered arcade east | [3578835673](https://www.openstreetmap.org/node/3578835673) | 659 | - | named street node | uncertain | ตรอกมีหลังคาฝั่งตะวันออก ใช้จุดบนสำเพ็งใกล้ N13 แทน (เหตุผลเดียวกับ N28) |
| N30 | Hua Lamphong MRT Exit 1 | [4327591707](https://www.openstreetmap.org/node/4327591707) | 769 | 5 | nearest walk node to feature way/434839896 | uncertain | ไม่มี MRT หัวลำโพงใน cache (นอก bbox) ใช้ node เดินได้ใกล้ท่าเรือหัวลำโพง (building=yes name=Hua Lamphong Pier) เป็นตัวแทนทิศทาง ไม่ใช่ตำแหน่งสถานี ป้ายข้อมูลยังเป็น mock |

## ข้อสังเกตสำคัญ

- กราฟ schematic ของทีมวางรูปทรงไว้คร่าว ๆ พิกัดเดิมห่างถนนจริงหลายร้อยเมตร (ดูคอลัมน์ snap) จึงทุก edge ถูกคำนวณใหม่เป็นเส้นทางเดินจริงระหว่าง node ที่จับคู่แล้ว
- Coffee Talad Noi จริงอยู่ทางใต้ของทรงวาด (13.7338, 100.5138) ไม่ใช่ทางตะวันออกไกลอย่างใน schematic
- ไม่มีทางออก MRT หัวลำโพงใน cache (นอก bbox) N30 จึงเป็นตัวแทน และยังติดป้าย mock
- ทางออก 1 ของ MRT วัดมังกรใน OSM มี `highway=steps` (way 1372975394) ทุกเส้นทางที่เริ่มจาก N01 จึงผ่านขั้นบันได ทีมยังไม่มี node ของทางออก 2 (OSM node 12617978887)

## edge: เส้นทางจริงที่ใช้

| edge | street_id | จาก-ถึง | ยาวเดิม (m) | ยาวจริง (m) | match | % บนถนนชื่อเดียวกัน | มีขั้นบันได | h_over_w | awning | หมายเหตุ |
| --- | --- | --- | ---: | ---: | --- | ---: | --- | --- | --- | --- |
| E-CK-01 | CK | N01-N02 | 120.6 | 200.4 | named_partial | 70% | ใช่ | 0.56 (osm_buildings) | 0.05 (osm_covered) | บางส่วนอยู่นอกถนนชื่อเดียวกัน |
| E-CK-02 | CK | N02-N03 | 176.0 | 268.2 | named_full | 100% | ไม่ | 0.53 (osm_buildings) | 0.15 (team_mock_kept) |  |
| E-CK-03 | CK | N03-N04 | 176.0 | 125.1 | named_full | 100% | ไม่ | 0.46 (osm_buildings) | 0.15 (team_mock_kept) |  |
| E-CK-04 | CK | N04-N05 | 176.0 | 594.6 | named_low | 13% | ไม่ | 0.75 (osm_buildings) | 0.15 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node); ยาวต่างจาก schematic 3.4x |
| E-CK-05 | CK | N05-N06 | 187.5 | 476.1 | named_full | 99% | ไม่ | 0.62 (osm_buildings) | 0.15 (team_mock_kept) | ยาวต่างจาก schematic 2.5x |
| E-YW-01 | YW | N07-N08 | 198.9 | 244.1 | named_full | 100% | ไม่ | 0.56 (osm_buildings) | 0.15 (team_mock_kept) |  |
| E-YW-02 | YW | N08-N23 | 99.5 | 86.3 | named_full | 100% | ไม่ | 0.55 (osm_buildings) | 0.15 (team_mock_kept) |  |
| E-YW-03 | YW | N23-N09 | 99.5 | 40.4 | named_full | 100% | ไม่ | 0.46 (osm_buildings) | 0.15 (team_mock_kept) | ยาวต่างจาก schematic 0.4x |
| E-YW-04 | YW | N09-N10 | 198.9 | 586.8 | named_low | 11% | ไม่ | 0.75 (osm_buildings) | 0.15 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node); ยาวต่างจาก schematic 3.0x |
| E-SP-01 | SP | N11-N12 | 219.6 | 118.6 | named_full | 100% | ไม่ | 1.12 (osm_buildings) | 0.75 (team_mock_kept) |  |
| E-SP-02 | SP | N12-N13 | 217.8 | 298.6 | named_full | 100% | ไม่ | 1.0 (osm_buildings) | 0.75 (team_mock_kept) |  |
| E-SP-03 | SP | N13-N14 | 163.1 | 280.8 | named_low | 0% | ไม่ | 3.3 (team_mock_kept) | 0.75 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node) |
| E-SW-01 | SW | N15-N16 | 212.6 | 429.5 | named_full | 96% | ไม่ | 0.64 (osm_buildings) | 0.2 (team_mock_kept) | ยาวต่างจาก schematic 2.0x |
| E-SW-02 | SW | N16-N18 | 205.0 | 153.6 | named_full | 100% | ไม่ | 1.2 (team_mock_kept) | 0.2 (team_mock_kept) |  |
| E-SW-03 | SW | N18-N17 | 136.5 | 14.7 | named_full | 100% | ไม่ | 1.2 (team_mock_kept) | 0.2 (team_mock_kept) | ยาวต่างจาก schematic 0.1x |
| E-TI-01 | TI | N02-N07 | 158.4 | 208.4 | named_full | 100% | ไม่ | 0.75 (osm_buildings) | 0.75 (team_mock_kept) |  |
| E-TI-02 | TI | N07-N11 | 146.8 | 131.1 | named_full | 100% | ไม่ | 0.45 (osm_buildings) | 0.75 (team_mock_kept) |  |
| E-PD-01 | PD | N03-N08 | 169.1 | 156.2 | named_full | 100% | ไม่ | 1.33 (osm_buildings) | 0.2 (team_mock_kept) |  |
| E-PD2-01 | PD2 | N08-N12 | 140.2 | 308.1 | named_low | 25% | ไม่ | 0.83 (osm_buildings) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node); ยาวต่างจาก schematic 2.2x |
| E-SS-01 | SS | N04-N09 | 188.2 | 139.6 | named_full | 100% | ไม่ | 1.2 (team_mock_kept) | 0.2 (team_mock_kept) |  |
| E-SS-02 | SS | N09-N13 | 127.8 | 305.7 | named_full | 100% | ไม่ | 0.82 (osm_buildings) | 0.2 (team_mock_kept) | ยาวต่างจาก schematic 2.4x |
| E-SS-03 | SS | N13-N16 | 148.2 | 11.0 | named_full | 100% | ไม่ | 1.2 (team_mock_kept) | 0.2 (team_mock_kept) | ยาวต่างจาก schematic 0.1x |
| E-W2-01 | W2 | N05-N24 | 178.8 | 242.0 | named_low | 9% | ไม่ | 0.55 (osm_buildings) | 0.04 (osm_covered) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node) |
| E-W2-02 | W2 | N24-N14 | 116.3 | 70.8 | named_full | 100% | ไม่ | 0.33 (osm_buildings) | 0.2 (team_mock_kept) |  |
| E-W2-03 | W2 | N14-N17 | 126.4 | 101.5 | named_full | 90% | ไม่ | 1.2 (team_mock_kept) | 0.2 (team_mock_kept) |  |
| E-AR-01 | AR | N12-N28 | 35.6 | 103.2 | named_full | 100% | ไม่ | 2.5 (team_mock_kept) | 0.9 (team_mock_kept) | ยาวต่างจาก schematic 2.9x |
| E-AR-02 | AR | N28-N29 | 176.2 | 76.8 | named_full | 100% | ไม่ | 0.39 (osm_buildings) | 0.9 (team_mock_kept) | ยาวต่างจาก schematic 0.4x |
| E-AR-03 | AR | N29-N13 | 35.6 | 118.6 | named_full | 100% | ไม่ | 0.9 (osm_buildings) | 0.9 (team_mock_kept) | ยาวต่างจาก schematic 3.3x |
| E-TNA-01 | TNA | N17-N21 | 128.0 | 471.5 | no_named_street | - | ไม่ | 1.29 (osm_buildings) | 0.25 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 3.7x |
| E-TNB-01 | TNB | N17-N25 | 80.8 | 195.3 | named_full | 95% | ไม่ | 2.2 (team_mock_kept) | 0.25 (team_mock_kept) | ยาวต่างจาก schematic 2.4x |
| E-TNB-02 | TNB | N25-N19 | 106.3 | 280.2 | named_partial | 57% | ไม่ | 1.12 (osm_buildings) | 0.25 (team_mock_kept) | บางส่วนอยู่นอกถนนชื่อเดียวกัน; ยาวต่างจาก schematic 2.6x |
| E-TNB-03 | TNB | N19-N21 | 71.7 | 243.8 | named_low | 2% | ไม่ | 2.25 (osm_buildings) | 0.25 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node); ยาวต่างจาก schematic 3.4x |
| E-TNC-01 | TNC | N19-N20 | 106.0 | 228.0 | no_named_street | - | ไม่ | 1.29 (osm_buildings) | 0.25 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 2.2x |
| E-TNC-02 | TNC | N20-N26 | 57.5 | 323.3 | no_named_street | - | ไม่ | 0.94 (osm_buildings) | 0.25 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 5.6x |
| E-TND-01 | TND | N20-N21 | 131.1 | 232.8 | no_named_street | - | ไม่ | 1.5 (osm_buildings) | 0.25 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM) |
| E-CP-01 | CP | N11-N15 | 128.1 | 210.9 | named_low | 0% | ไม่ | 1.2 (team_mock_kept) | 0.2 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node) |
| E-Y6-01 | Y6 | N23-N12 | 113.9 | 394.4 | named_low | 0% | ไม่ | 0.75 (osm_buildings) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node); ยาวต่างจาก schematic 3.5x |
| E-WM-01 | WM | N22-N01 | 111.6 | 285.2 | no_named_street | - | ใช่ | 0.53 (osm_buildings) | 0.07 (osm_covered) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 2.6x |
| E-WM2-01 | WM2 | N22-N02 | 233.6 | 127.8 | no_named_street | - | ไม่ | 1.3 (team_mock_kept) | 0.2 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM) |
| E-CKL-01 | CKL | N06-N27 | 180.0 | 302.4 | named_full | 100% | ไม่ | 0.58 (osm_buildings) | 0.2 (team_mock_kept) |  |
| E-CKL-02 | CKL | N27-N17 | 151.8 | 434.2 | named_low | 39% | ไม่ | 0.66 (osm_buildings) | 0.02 (osm_covered) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node); ยาวต่างจาก schematic 2.9x |
| E-YE-01 | YE | N10-N14 | 93.5 | 366.3 | no_named_street | - | ไม่ | 0.75 (osm_buildings) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 3.9x |
| E-SE-01 | SE | N13-N18 | 123.6 | 164.6 | no_named_street | - | ไม่ | 2.5 (team_mock_kept) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM) |
| E-SP2-01 | SP2 | N15-N12 | 153.7 | 281.3 | no_named_street | - | ไม่ | 0.82 (osm_buildings) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM) |
| E-W2B-01 | W2B | N24-N27 | 169.3 | 254.3 | named_low | 39% | ไม่ | 0.9 (osm_buildings) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ถนนชื่อนี้ไม่เชื่อมสอง node) |
| E-TNE-01 | TNE | N25-N26 | 233.9 | 114.8 | no_named_street | - | ไม่ | 0.69 (osm_buildings) | 0.25 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 0.5x |
| E-CKE-01 | CKE | N05-N10 | 210.2 | 139.3 | no_named_street | - | ไม่ | 0.62 (osm_buildings) | 0.3 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM) |
| E-HL-01 | HL | N26-N30 | 118.4 | 1082.0 | no_named_street | - | ไม่ | 0.71 (osm_buildings) | 0.2 (team_mock_kept) | ใช้ทางสั้นสุด (ทีมตั้งชื่อเองไม่มีใน OSM); ยาวต่างจาก schematic 9.1x |

edge ที่ต้องให้คนตรวจ (ไม่อยู่บนถนนชื่อเดียวกันครบ หรือยาวต่างมาก): E-CK-01, E-CK-04, E-CKE-01, E-CKL-02, E-CP-01, E-HL-01, E-PD2-01, E-SE-01, E-SP-03, E-SP2-01, E-TNA-01, E-TNB-02, E-TNB-03, E-TNC-01, E-TNC-02, E-TND-01, E-TNE-01, E-W2-01, E-W2B-01, E-WM-01, E-WM2-01, E-Y6-01, E-YE-01, E-YW-04

## ก่อน/หลัง ต่อ edge (schematic mock -> OSM derived)

| edge | ยาว (m) | shade | lighting | activity | obstruction | walkability |
| --- | --- | --- | --- | --- | --- | --- |
| E-CK-01 | 120.6 -> 200.4 | 0.45 -> 0.28 | 0.80 -> 0.31 | 0.45 -> 0.14 | 0.30 -> 0.45 | 0.40 -> 0.37 |
| E-CK-02 | 176.0 -> 268.2 | 0.45 -> 0.13 | 0.80 -> 0.31 | 0.45 -> 0.14 | 0.30 -> 0.40 | 0.40 -> 0.25 |
| E-CK-03 | 176.0 -> 125.1 | 0.45 -> 0.00 | 0.80 -> 0.26 | 0.45 -> 0.07 | 0.30 -> 0.42 | 0.40 -> 0.25 |
| E-CK-04 | 176.0 -> 594.6 | 0.45 -> 0.61 | 0.80 -> 0.05 | 0.45 -> 0.06 | 0.30 -> 0.26 | 0.40 -> 0.66 |
| E-CK-05 | 187.5 -> 476.1 | 0.45 -> 0.69 | 0.80 -> 0.30 | 0.45 -> 0.21 | 0.30 -> 0.78 | 0.40 -> 0.48 |
| E-YW-01 | 198.9 -> 244.1 | 0.33 -> 0.18 | 0.95 -> 1.00 | 0.95 -> 1.00 | 0.55 -> 0.76 | 0.35 -> 0.25 |
| E-YW-02 | 99.5 -> 86.3 | 0.33 -> 0.00 | 0.95 -> 1.00 | 0.95 -> 1.00 | 0.55 -> 0.40 | 0.35 -> 0.25 |
| E-YW-03 | 99.5 -> 40.4 | 0.33 -> 0.00 | 0.95 -> 1.00 | 0.95 -> 1.00 | 0.55 -> 0.43 | 0.35 -> 0.25 |
| E-YW-04 | 198.9 -> 586.8 | 0.33 -> 0.60 | 0.95 -> 0.14 | 0.95 -> 0.18 | 0.55 -> 0.27 | 0.35 -> 0.68 |
| E-SP-01 | 219.6 -> 118.6 | 0.90 -> 0.30 | 0.30 -> 0.23 | 0.15 -> 0.29 | 0.60 -> 0.93 | 0.90 -> 1.00 |
| E-SP-02 | 217.8 -> 298.6 | 0.90 -> 0.26 | 0.30 -> 0.06 | 0.15 -> 0.08 | 0.60 -> 0.44 | 0.90 -> 0.84 |
| E-SP-03 | 163.1 -> 280.8 | 0.90 -> 0.05 | 0.30 -> 0.06 | 0.15 -> 0.08 | 0.60 -> 0.06 | 0.90 -> 0.61 |
| E-SW-01 | 212.6 -> 429.5 | 0.55 -> 0.20 | 0.55 -> 0.15 | 0.40 -> 0.11 | 0.25 -> 0.27 | 0.55 -> 0.45 |
| E-SW-02 | 205.0 -> 153.6 | 0.55 -> 0.09 | 0.55 -> 0.19 | 0.40 -> 0.15 | 0.25 -> 0.11 | 0.55 -> 0.45 |
| E-SW-03 | 136.5 -> 14.7 | 0.55 -> 0.00 | 0.55 -> 0.07 | 0.40 -> 0.00 | 0.25 -> 0.00 | 0.55 -> 0.45 |
| E-TI-01 | 158.4 -> 208.4 | 0.88 -> 0.20 | 0.35 -> 0.10 | 0.30 -> 0.13 | 0.50 -> 0.60 | 0.85 -> 1.00 |
| E-TI-02 | 146.8 -> 131.1 | 0.88 -> 0.18 | 0.35 -> 0.14 | 0.30 -> 0.17 | 0.50 -> 0.48 | 0.85 -> 1.00 |
| E-PD-01 | 169.1 -> 156.2 | 0.50 -> 0.41 | 0.85 -> 0.43 | 0.80 -> 0.54 | 0.45 -> 0.45 | 0.60 -> 0.70 |
| E-PD2-01 | 140.2 -> 308.1 | 0.55 -> 0.25 | 0.70 -> 0.25 | 0.60 -> 0.31 | 0.40 -> 0.54 | 0.70 -> 0.81 |
| E-SS-01 | 188.2 -> 139.6 | 0.40 -> 0.00 | 0.60 -> 0.47 | 0.30 -> 0.51 | 0.30 -> 0.25 | 0.50 -> 0.45 |
| E-SS-02 | 127.8 -> 305.7 | 0.40 -> 0.26 | 0.60 -> 0.33 | 0.30 -> 0.33 | 0.30 -> 0.40 | 0.50 -> 0.45 |
| E-SS-03 | 148.2 -> 11.0 | 0.40 -> 0.40 | 0.60 -> 0.86 | 0.30 -> 0.99 | 0.30 -> 0.00 | 0.50 -> 0.45 |
| E-W2-01 | 178.8 -> 242.0 | 0.65 -> 0.59 | 0.50 -> 0.03 | 0.45 -> 0.04 | 0.40 -> 0.14 | 0.80 -> 0.78 |
| E-W2-02 | 116.3 -> 70.8 | 0.65 -> 0.00 | 0.50 -> 0.00 | 0.45 -> 0.00 | 0.40 -> 0.25 | 0.80 -> 0.70 |
| E-W2-03 | 126.4 -> 101.5 | 0.65 -> 0.00 | 0.50 -> 0.00 | 0.45 -> 0.00 | 0.40 -> 0.00 | 0.80 -> 0.88 |
| E-AR-01 | 35.6 -> 103.2 | 0.80 -> 0.06 | 0.40 -> 0.18 | 0.25 -> 0.23 | 0.35 -> 0.52 | 0.85 -> 1.00 |
| E-AR-02 | 176.2 -> 76.8 | 0.80 -> 0.15 | 0.40 -> 0.05 | 0.25 -> 0.06 | 0.35 -> 0.53 | 0.85 -> 0.83 |
| E-AR-03 | 35.6 -> 118.6 | 0.80 -> 0.25 | 0.40 -> 0.00 | 0.25 -> 0.00 | 0.35 -> 0.29 | 0.85 -> 0.70 |
| E-TNA-01 | 128.0 -> 471.5 | 0.70 -> 0.28 | 0.45 -> 0.05 | 0.50 -> 0.06 | 0.35 -> 0.50 | 0.85 -> 0.77 |
| E-TNB-01 | 80.8 -> 195.3 | 0.68 -> 0.00 | 0.72 -> 0.00 | 0.62 -> 0.00 | 0.28 -> 0.09 | 0.88 -> 0.79 |
| E-TNB-02 | 106.3 -> 280.2 | 0.68 -> 0.50 | 0.72 -> 0.02 | 0.62 -> 0.03 | 0.28 -> 0.52 | 0.88 -> 0.75 |
| E-TNB-03 | 71.7 -> 243.8 | 0.68 -> 0.43 | 0.72 -> 0.09 | 0.62 -> 0.11 | 0.28 -> 1.00 | 0.88 -> 0.81 |
| E-TNC-01 | 106.0 -> 228.0 | 0.66 -> 0.37 | 0.60 -> 1.00 | 0.55 -> 0.08 | 0.30 -> 0.00 | 0.85 -> 0.90 |
| E-TNC-02 | 57.5 -> 323.3 | 0.66 -> 0.36 | 0.60 -> 1.00 | 0.55 -> 0.17 | 0.30 -> 0.56 | 0.85 -> 0.75 |
| E-TND-01 | 131.1 -> 232.8 | 0.65 -> 0.39 | 0.58 -> 0.17 | 0.50 -> 0.21 | 0.30 -> 1.00 | 0.85 -> 0.75 |
| E-CP-01 | 128.1 -> 210.9 | 0.60 -> 0.03 | 0.50 -> 0.03 | 0.35 -> 0.04 | 0.28 -> 0.35 | 0.70 -> 1.00 |
| E-Y6-01 | 113.9 -> 394.4 | 0.72 -> 0.25 | 0.55 -> 0.30 | 0.40 -> 0.38 | 0.40 -> 0.47 | 0.80 -> 0.69 |
| E-WM-01 | 111.6 -> 285.2 | 0.75 -> 0.11 | 0.70 -> 0.13 | 0.55 -> 0.16 | 0.20 -> 0.41 | 0.95 -> 0.70 |
| E-WM2-01 | 233.6 -> 127.8 | 0.60 -> 0.05 | 0.65 -> 0.23 | 0.45 -> 0.29 | 0.25 -> 0.62 | 0.80 -> 0.47 |
| E-CKL-01 | 180.0 -> 302.4 | 0.50 -> 0.90 | 0.60 -> 0.33 | 0.30 -> 0.24 | 0.30 -> 0.91 | 0.55 -> 0.30 |
| E-CKL-02 | 151.8 -> 434.2 | 0.50 -> 0.44 | 0.60 -> 0.15 | 0.30 -> 0.10 | 0.30 -> 0.38 | 0.55 -> 0.60 |
| E-YE-01 | 93.5 -> 366.3 | 0.62 -> 0.51 | 0.60 -> 0.04 | 0.50 -> 0.05 | 0.40 -> 0.33 | 0.70 -> 0.73 |
| E-SE-01 | 123.6 -> 164.6 | 0.58 -> 0.08 | 0.55 -> 0.18 | 0.35 -> 0.14 | 0.30 -> 0.11 | 0.70 -> 0.45 |
| E-SP2-01 | 153.7 -> 281.3 | 0.65 -> 0.24 | 0.50 -> 0.14 | 0.35 -> 0.18 | 0.35 -> 0.47 | 0.80 -> 0.79 |
| E-W2B-01 | 169.3 -> 254.3 | 0.55 -> 0.59 | 0.55 -> 0.02 | 0.35 -> 0.03 | 0.30 -> 1.00 | 0.60 -> 0.70 |
| E-TNE-01 | 233.9 -> 114.8 | 0.64 -> 0.22 | 0.62 -> 0.03 | 0.52 -> 0.04 | 0.30 -> 0.61 | 0.85 -> 0.79 |
| E-CKE-01 | 210.2 -> 139.3 | 0.55 -> 0.40 | 0.65 -> 0.05 | 0.50 -> 0.06 | 0.35 -> 0.13 | 0.65 -> 0.75 |
| E-HL-01 | 118.4 -> 1082.0 | 0.50 -> 0.51 | 0.75 -> 0.09 | 0.40 -> 0.11 | 0.25 -> 0.37 | 0.70 -> 0.86 |

## POI (location / nearest_node / เวลาเปิด)

| poi | พิกัดเดิม | พิกัดใหม่ | nearest_node เดิม -> ใหม่ | เวลาเปิด | source ของเวลาเปิด | location_source | label |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | 13.7418,100.5105 | 13.7418225,100.5102961 | N01 -> N01 | daily 05:30-24:00 | mock_estimate | osm_feature | osm_derived |
| P02 | 13.742519,100.509853 | 13.7435258,100.5095773 | N22 -> N22 | daily 08:00-17:00 | mock_estimate | osm_feature | osm_derived |
| P03 | 13.740228,100.51198 | 13.7410345,100.5084676 | N07 -> N07 | Mon-Sat 07:00-17:00;Sun closed | mock_estimate | osm_street_node | osm_derived |
| P04 | 13.739599,100.513644 | 13.7400270,100.5104686 | N08 -> N08 | daily 17:00-24:00 | mock_estimate | osm_street_node | osm_derived |
| P05 | 13.739599,100.513644 | 13.7400270,100.5104686 | N08 -> N08 | Tue-Sun 17:00-24:00;Mon closed | mock_estimate | osm_street_node | osm_derived |
| P06 | 13.738476,100.513968 | 13.7412034,100.5060476 | N12 -> N11 | daily 08:00-18:00 | mock_estimate | osm_feature | osm_derived |
| P07 | 13.737443,100.514477 | 13.7370416,100.5098588 | N16 -> N16 | daily 00:00-24:00 | mock_estimate | osm_street_node | osm_derived |
| P08 | 13.737443,100.514477 | 13.7370416,100.5098588 | N16 -> N16 | Tue-Sun 09:00-18:00;Mon closed | mock_estimate | node_proxy | mock |
| P09 | 13.735781,100.517806 | 13.7336206,100.5121101 | N19 -> N19 | Mon-Sat 10:00-16:00;Sun closed | mock_estimate | osm_feature | osm_derived |
| P10 | 13.735512,100.518823 | 13.7347427,100.5115917 | N26 -> N26 | Mon closed;Tue-Sun 10:00-18:00 | osm | osm_feature | osm_derived |
| P11 | 13.73623,100.518176 | 13.7338351,100.5137911 | N21 -> N21 | daily 08:00-17:00 | mock_estimate | osm_feature | osm_derived |
| P12 | 13.735242,100.518453 | 13.7328072,100.5122077 | N20 -> N20 | daily 08:00-17:00 | mock_estimate | osm_feature | osm_derived |
| P13 | 13.735512,100.518823 | 13.7347906,100.5116390 | N26 -> N26 | daily 00:00-24:00 | mock_estimate | node_proxy | mock |
| P14 | 13.735108,100.519748 | 13.7408660,100.5158005 | N30 -> N30 | daily 05:30-24:00 | mock_estimate | node_proxy | mock |
| P15 | 13.736051,100.516973 | 13.7351713,100.5121233 | N25 -> N25 | daily 16:00-24:00 | mock_estimate | node_proxy | mock |

## รูปภาพ

ภาพจาก Wikimedia Commons ที่ license เปิด และอยู่ห่างจาก geometry ของ edge ไม่เกิน 30 m (เลือกภาพที่คำอธิบายตรงกับ condition_tag ก่อน แล้วเลือกใกล้สุด) ทุกแถวเป็น `candidate_needs_review` ยังไม่ได้ดูภาพจริง และไม่ได้ใส่ชื่อไฟล์ (`filename` ว่าง)

| photo | edge | ระยะ (m) | คำตรง tag | ไฟล์ |
| --- | --- | ---: | ---: | --- |
| PH03 | E-YW-01 | 1.0 | 2 | 2016 Bangkok, Dystrykt Samphanthawong, Ulica Yaowarat (15).jpg |
| PH04 | E-YW-02 | 25.7 | 1 | Thanon Yaowarat.jpg |
| PH05 | E-YW-03 | 3.1 | 1 | Shark Fin Soup Sign in Bangkok Chinatown.jpg |
| PH06 | E-CK-02 | 2.3 | 1 | MRT Wat Mangkon train station (Entrance 3).jpg |
| PH07 | E-TI-01 | 23.0 | 1 | Lascar Talat Kao, Chinatown (4510819808).jpg |
| PH08 | E-TNA-01 | 28.7 | 0 | Metal sorters in china town slum. - panoramio.jpg |
| PH09 | E-TNB-02 | 5.3 | 0 | Strassenszene im Taladnoi im Chinatown Bangkok.jpg |
| PH10 | E-SW-02 | 26.2 | 0 | พระประธาน ณ วัดปทุมคงคา.jpg |
