---
inclusion: always
---

# Product: Bangkok Comfort Router

Walking-route recommender for Bangkok that changes with the time of day and the user's walking profile.
Tagline: "From Shade to Shine — one itinerary, all day, for everyone."

Full documents: #[[file:docs/Bangkok-Comfort-Router-Proposal.md]], #[[file:docs/Task-Preparation.md]] and the team docs in `docs/01_BUILD_PLAN.md` to `docs/10_INCLUSIVE_DESIGN.md`.

## ปัญหา

คนที่เดินเท้าในย่านเก่าของกรุงเทพฯ (เยาวราช ตลาดน้อย เจริญกรุง) ต้องเลือกระหว่างเส้นที่สั้นที่สุดกับเส้นที่เดินไหว
ตอนบ่ายแดดแรงและร้อน ตอนค่ำบางตรอกมืดและร้านปิด แอปนำทางทั่วไปตอบแค่ "เร็วที่สุด"
และไม่รู้ว่าเวลาเปลี่ยนแล้วถนนเส้นเดิมเปลี่ยนไปแค่ไหน

## ผู้ใช้หลัก (persona — ห้ามเขียนว่า "ทุกคนในกรุงเทพฯ")

1. **คนเดินต่อรถไฟฟ้า** ลง MRT วัดมังกรแล้วเดินต่อ 1 กม. ไปที่ทำงานหรือร้าน ตอนบ่าย
2. **นักท่องเที่ยวไทย/ต่างชาติ** มาเดินกินเยาวราชตอนค่ำ ไม่รู้ว่าตรอกไหนยังเปิด
3. **ผู้สูงอายุหรือคนพาเด็ก** สนใจทางที่โล่ง มีร่ม และมีที่พัก มากกว่าความเร็ว
4. **ร้านเล็กในย่าน (SME)** อยากให้คนเดินผ่าน แต่ระบบจะไม่ยอมให้ร้านซื้อความสะดวกของคนเดิน

## สิ่งที่ระบบทำ

- รับคำขอเป็นภาษาไทยธรรมดา เช่น "จาก MRT วัดมังกรไปตลาดน้อยตอนบ่ายสอง อยากได้ทางร่มๆ"
- AI แปลงคำขอเป็นต้นทาง ปลายทาง เวลา ความสนใจ โดยเลือกจากรายชื่อสถานที่ที่มีอยู่จริงในระบบ
- คำนวณตำแหน่งดวงอาทิตย์ ณ เวลานั้น แล้วหาเส้นทาง 3–4 แบบด้วย comfort_cost
- AI อธิบายเหตุผลจากตัวเลขที่ระบบคำนวณจริงเท่านั้น
- ผู้ใช้ส่งภาพถนน → AI vision อ่านสภาพ → ผ่านด่านตรวจ → ทับคะแนนถนน → คิดเส้นทางใหม่
- ร้านค้าแนะนำได้เฉพาะเมื่อผ่าน 4 เพดาน และต้องบอกผู้ใช้ว่าเสียเวลาเพิ่มกี่นาที

## ธีม (ครอบคลุม 2 แนวทาง)

- Smart Mobility & Traffic: การเดินต่อจากขนส่งสาธารณะ (first/last mile)
- Urban Living & Environment: ความร้อน ร่มเงา และร้าน SME ในย่าน

## Current goal: competition POC live demo

- Pilot area: MRT Wat Mangkon → Yaowarat → Song Wat → Talat Noi.
- Demo journey: MRT Wat Mangkon Exit 1 (N01) → Coffee Talad Noi (N21). OSM maps Exit 1 with `highway=steps`,
  so a step-free start needs Exit 2 (OSM node 12617978887, not yet a node in the team pack, see `docs/osm_mapping.md`).
- Core demo: time changes → route changes; street photo changes → Vision AI → edge cost changes → reroute; Step-free profile → route avoids steps.
- Routes: `fastest`, `day_comfort`, `night_experience`, plus `step_free_gentle`, `step_free`, `senior` (use these names everywhere: code, UI, slides).
- Sponsored Stop: at most 3 shops, always labelled `Sponsored`, always show the extra walking time, and only after consent.
- Live demo must fit in 2 min 30 s and run from data cached in the repo.

## Out of scope for the competition build

Continuous GPS tracking, payments or real rewards, full merchant dashboard, citywide routing, real-time crowdsourcing, SME Location Intelligence in production.

## ความซื่อสัตย์ของข้อมูล (สำคัญที่สุด)

ป้ายข้อมูล (`data_label`) มี 4 ค่า ต้องติดให้ตรงที่มาจริงของแต่ละค่า ห้ามอัปเกรดป้ายเอง

| ป้าย | ความหมาย |
| --- | --- |
| `mock` | ค่าจำลองที่ทีมประมาณเอง ต้องติดป้าย "ข้อมูลจำลอง" / `Mock data` บนจอ |
| `osm_derived` | คำนวณจาก OpenStreetMap ด้วยสูตรใน `docs/data-derivation.md` ไม่ได้ไปสำรวจจริง ติดป้าย "Derived from OSM" |
| `pilot_assessed` | ทีมไปสำรวจจริง ต้องมี `confidence`, `source`, `last_verified_at` |
| `vision_derived` | ได้จากภาพที่ผู้ใช้ส่งและผ่านด่านตรวจ |

- ห้ามมีผลลัพธ์ของ AI ที่เขียนไว้ล่วงหน้า (hardcoded / pre-baked outputs) ในโค้ด
- ห้ามอ้างว่า "ปลอดภัย" "ปลอดภัยที่สุด" "รับประกัน" "เรียลไทม์" และห้ามอ้างว่า "100% accessible"
  ใช้คำว่า "better-lit", "active", "more navigable", "reported step-free" แทน
- ค่า accessibility (kerb, ความกว้างทางเท้า, พื้นผิว) ยังเป็น `mock` ทั้งหมด ยกเว้น `has_steps` ที่อ่านจาก OSM `highway=steps`
- แสดง `© OpenStreetMap contributors` เสมอ และ attribution ของทุกภาพที่ใช้
- Walking profiles (Step-free, Senior) อาจเผยข้อมูลสุขภาพ: เก็บไว้ในเครื่อง ไม่ผูกกับตัวตน
