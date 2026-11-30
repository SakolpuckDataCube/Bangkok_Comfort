# data/raw: ที่มาของข้อมูลดิบ

ไฟล์ในโฟลเดอร์นี้ดาวน์โหลดมาครั้งเดียว ห้ามแก้ด้วยมือ และห้ามเรียก API เหล่านี้ตอน demo

| ไฟล์ | แหล่ง | เวลาของข้อมูล | หมายเหตุ |
| --- | --- | --- | --- |
| osm_ways.json | Overpass API (OpenStreetMap, ODbL) | OSM base 2026-11-30T03:58:13Z | way ที่เดินได้ พร้อม geometry bbox S,W,N,E = 13.7300,100.5040,13.7460,100.5160 |
| osm_pois.json | Overpass API (OpenStreetMap, ODbL) | OSM base 2026-11-30T03:58:13Z | POI ใน bbox เดียวกัน |
| osm_context.json | Overpass API (OpenStreetMap, ODbL) | OSM base 2026-07-28T02:16:18Z | ต้นไม้ อาคาร ร้าน amenity+opening_hours ทางมีหลังคา ตลาด; bbox S,W,N,E = 13.7310,100.5045,13.7445,100.5165 (scripts/fetch_context.py) |
| weather_openmeteo.json | Open-Meteo archive API (CC BY 4.0) | 2026-10-31 ถึง 2026-11-29 | ค่าเฉลี่ย 30 วันที่ 14:00 และ 20:00 |
| commons_photos.json | Wikimedia Commons API | fetched 2026-11-30 | 306 รายการ รัศมี 150 m รอบจุดตัวอย่าง 21 จุด พร้อมข้อมูล license |

หมายเหตุ: เวลา OSM base ของ osm_context.json เก่ากว่า osm_ways.json (คนละรอบ query) ถ้าจะ refresh ให้ดึงใหม่ทั้งชุดด้วย
scripts/fetch_context.py ถูกคัดลอกมาจาก data repo เพื่อการทำซ้ำ: สคริปต์นี้อ่าน data/demo_pack/segments.geojson (ไฟล์นี้ไม่มีใน repo ของทีม) เพื่อสร้างจุดตัวอย่างสำหรับ Commons ต้องปรับก่อนใช้ใน repo นี้
