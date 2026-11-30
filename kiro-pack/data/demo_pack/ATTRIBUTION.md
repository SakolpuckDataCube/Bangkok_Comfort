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
