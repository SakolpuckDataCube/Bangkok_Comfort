# Attribution และสิทธิ์การใช้งาน

## โครงข่ายถนนและ POI
ข้อมูลโครงข่ายถนนและ POI ตั้งต้นมาจาก OpenStreetMap
ต้องแสดงข้อความนี้บนหน้าแผนที่ทุกหน้า

    (c) OpenStreetMap contributors

สัญญาอนุญาต Open Database License (ODbL) 1.0
https://www.openstreetmap.org/copyright

## สถานะข้อมูลในเวอร์ชันนี้ (import จาก OpenStreetMap)
พิกัด node, เส้นทาง (geometry) ของ edge และคะแนน 5 ตัว มาจาก OpenStreetMap ที่ cache ไว้ใน data/raw
(OSM base: ways 2026-11-30T03:58:13Z, context 2026-07-28T02:16:18Z) ผ่าน tools/import_osm.py
ป้าย `osm_derived` = คำนวณจาก OSM ไม่ได้สำรวจจริง ไม่ใช่ pilot_assessed
ค่าที่ยังเป็น mock: kerb_type, sidewalk_width_m, surface_condition, permanent_obstruction, no_sidewalk,
rest_point, เวลาเปิดของ POI ที่ OSM ไม่มี, และ node N30 (ไม่มี MRT หัวลำโพงใน cache)

## แหล่งข้อมูลและสัญญาอนุญาต
  - OpenStreetMap contributors, Open Database License (ODbL) 1.0
    https://www.openstreetmap.org/copyright  (ถนน อาคาร ต้นไม้ POI เวลาเปิด ทางมีหลังคา)
    ข้อมูลที่ได้ต่อยอดต้องแจกจ่ายภายใต้ ODbL เช่นกัน (share-alike)
  - Open-Meteo, CC BY 4.0, https://open-meteo.com/  (ค่าเฉลี่ยอากาศ 30 วัน ใน data/demo_pack/weather.json)
  - ภาพจาก Wikimedia Commons ตามตารางด้านล่าง (แต่ละภาพมี license ของตัวเอง)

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

### ภาพที่ผูกไว้ใน photo_manifest.csv (status = candidate_needs_review ยังไม่ผ่านการตรวจ ห้ามขึ้นเวที)
  - PH03 -> E-YW-01: 2016 Bangkok, Dystrykt Samphanthawong, Ulica Yaowarat (15).jpg by Marcin Konsek, CC BY-SA 4.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:2016_Bangkok,_Dystrykt_Samphanthawong,_Ulica_Yaowarat_(15).jpg>
  - PH04 -> E-YW-02: Thanon Yaowarat.jpg by Christophe95, CC BY-SA 4.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:Thanon_Yaowarat.jpg>
  - PH05 -> E-YW-03: Shark Fin Soup Sign in Bangkok Chinatown.jpg by Immanuelle, CC BY 4.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:Shark_Fin_Soup_Sign_in_Bangkok_Chinatown.jpg>
  - PH06 -> E-CK-02: MRT Wat Mangkon train station (Entrance 3).jpg by Rachasak Ragkamnerd, CC BY-SA 4.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:MRT_Wat_Mangkon_train_station_(Entrance_3).jpg>
  - PH07 -> E-TI-01: Lascar Talat Kao, Chinatown (4510819808).jpg by Jorge Láscar from Australia, CC BY 2.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:Lascar_Talat_Kao,_Chinatown_(4510819808).jpg>
  - PH08 -> E-TNA-01: Metal sorters in china town slum. - panoramio.jpg by Sergey Kutuzov, CC BY 3.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:Metal_sorters_in_china_town_slum._-_panoramio.jpg>
  - PH09 -> E-TNB-02: Strassenszene im Taladnoi im Chinatown Bangkok.jpg by Sternenjaeger, CC BY-SA 4.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:Strassenszene_im_Taladnoi_im_Chinatown_Bangkok.jpg>
  - PH10 -> E-SW-02: พระประธาน ณ วัดปทุมคงคา.jpg by Thanaporn Sorrawitsakul, CC BY-SA 4.0, via Wikimedia Commons <https://commons.wikimedia.org/wiki/File:%E0%B8%9E%E0%B8%A3%E0%B8%B0%E0%B8%9B%E0%B8%A3%E0%B8%B0%E0%B8%98%E0%B8%B2%E0%B8%99_%E0%B8%93_%E0%B8%A7%E0%B8%B1%E0%B8%94%E0%B8%9B%E0%B8%97%E0%B8%B8%E0%B8%A1%E0%B8%84%E0%B8%87%E0%B8%84%E0%B8%B2.jpg>
