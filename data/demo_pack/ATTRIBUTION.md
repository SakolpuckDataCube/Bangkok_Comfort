# Attribution และสิทธิ์การใช้งาน

## โครงข่ายถนนและ POI
ข้อมูลโครงข่ายถนนและ POI ตั้งต้นมาจาก OpenStreetMap
ต้องแสดงข้อความนี้บนหน้าแผนที่ทุกหน้า

    (c) OpenStreetMap contributors

สัญญาอนุญาต Open Database License (ODbL) 1.0
https://www.openstreetmap.org/copyright

## สถานะพิกัดในเวอร์ชันนี้
พิกัด node ในโฟลเดอร์นี้ยังเป็น synthetic_schematic ไม่ได้ดึงจาก OSM จริง
ยังไม่ต้องอ้าง OSM เป็นแหล่งพิกัด จนกว่าจะแทนด้วยพิกัดจาก OSM แล้ว
เมื่อแทนแล้วให้แก้ coord_source เป็น osm และกรอก last_verified_at

## ภาพถนน
ทุกภาพต้องกรอก license, attribution_text และ source_url ใน photo_manifest.csv
ก่อนนำขึ้น demo ภาพที่ยัง status = pending ห้ามแสดงบนเวที

แหล่งภาพที่ใช้ได้
  - ภาพที่ทีมถ่ายเอง  license = team_owned  ระบุชื่อผู้ถ่าย
  - Wikimedia Commons ที่เป็น CC BY / CC BY-SA / public domain
  - Mapillary ที่เป็น CC BY-SA

ห้ามใช้
  - ภาพจาก Google Street View หรือ Google Maps
  - ภาพจากโซเชียลมีเดียที่ไม่ได้ระบุสัญญาอนุญาตชัดเจน
  - ภาพที่เห็นใบหน้าบุคคลชัดเจนโดยไม่ได้รับความยินยอม ให้เบลอใบหน้าและป้ายทะเบียน

## ข้อมูลเปิดภายนอก: มอเตอร์ไซค์บนทางเท้า (external/bma_sidewalk_cctv_2568.csv)
- ชุดข้อมูล: การกวดขันรถจักรยานยนต์จอดหรือขับขี่บนทางเท้าผ่านระบบ CCTV ด้วยเทคโนโลยี AI ปี 2568 (dataset ced0065)
- ผู้เผยแพร่: สำนักเทศกิจ กรุงเทพมหานคร (BMA Open Data) https://data.bangkok.go.th/dataset/ced0065
- สัญญาอนุญาต: not specified (ไม่ได้ระบุ) ใช้เป็นหลักฐานประกอบสไลด์พร้อมอ้างที่มาเท่านั้น
- ไฟล์ต้นฉบับเป็น TIS-620/cp874 แปลงเป็น UTF-8 โดยไม่แก้ค่า 50 แถว (District, Installation point, Offenders)
- ข้อควรระวัง: ตัวเลขคือจำนวนครั้งที่ตรวจพบที่กล้อง 50 จุด ไม่ใช่จำนวนคนที่ไม่ซ้ำกัน และไม่ใช่ข้อมูลทั้งกรุงเทพฯ
- ไม่มีพิกัด จึงไม่ใช้เป็นคะแนน edge ใด ๆ  data_label = open_data (ไม่ใช่ mock)

## ข้อมูลเปิดภายนอก: สะพานคนเดินข้าม (external/bma_footbridges.csv)
- ชุดข้อมูล: ข้อมูลสะพานคนเดินข้าม (dataset dpw008) 691 แห่งทั่วกรุงเทพฯ
- ผู้เผยแพร่: สำนักงานโยธา กรุงเทพมหานคร (BMA Open Data) https://data.bangkok.go.th/dataset/dpw008
- สัญญาอนุญาต: not specified (ไม่ได้ระบุ) ไฟล์คัดลอกมาโดยไม่แก้ไข (UTF-8)
- ข้อควรระวัง: ไม่มีข้อมูลบันได ทางลาด หรือลิฟต์ ค่า OCR (2-5) ไม่มีคำอธิบายในชุดข้อมูล ใช้แสดงตำแหน่งสะพานเท่านั้น ไม่ใช้คำนวณคะแนนเส้นทาง
- data_label = open_data (ไม่ใช่ mock)

<!-- osm-geometry -->
## พิกัดและเส้นทางเดินจาก OpenStreetMap

พิกัด node, POI และเส้นของ edge มาจาก OpenStreetMap (2026-11-30T07:05:11Z) © OpenStreetMap contributors สัญญาอนุญาต ODbL 1.0 https://www.openstreetmap.org/copyright
สร้างด้วย tools/apply_osm_geometry.py · คะแนนของแต่ละช่วงยังเป็นข้อมูลจำลอง
