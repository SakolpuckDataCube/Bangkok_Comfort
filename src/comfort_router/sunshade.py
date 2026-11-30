# -*- coding: utf-8 -*-
"""คำนวณร่มเงาจากตำแหน่งดวงอาทิตย์จริง ไม่ใช่คะแนนที่กรอกมือ

ทำไมต้องมีโมดูลนี้
------------------
ถ้า shade_score_day เป็นเลขที่คนกรอก เราจะขยายออกนอก corridor นำร่องไม่ได้
และตอบกรรมการไม่ได้ว่า "ร่มเงาตอน 10:00 กับ 16:00 ต่างกันอย่างไร"

โมดูลนี้คำนวณร่มเงาจากฟิสิกส์ 3 อย่างที่หาได้จาก OpenStreetMap ทั้งเมือง
  1. ตำแหน่งดวงอาทิตย์ (คำนวณจากวันเวลาและพิกัด ไม่ต้องมีข้อมูลภายนอก)
  2. ทิศทางของถนน (คำนวณจากพิกัดปลายทั้งสองของ segment)
  3. อัตราส่วนความสูงอาคารต่อความกว้างถนน H/W (จาก building:levels ของ OSM)

โมเดล street canyon
-------------------
ถ้าถนนกว้าง W มีอาคารสูง H ขนาบสองข้าง มุมเงยดวงอาทิตย์ alpha และ theta คือ
มุมระหว่างทิศดวงอาทิตย์กับแนวถนน เงาที่อาคารทอดข้ามถนนกว้าง

    shadow_width = H * |sin(theta)| / tan(alpha)

สัดส่วนพื้นถนนที่อยู่ในเงา

    geometric_shade = min(1, (H/W) * |sin(theta)| / tan(alpha))

ความหมายที่ตรวจสอบได้ด้วยสามัญสำนึก
  - ดวงอาทิตย์ต่ำ (เช้า/เย็น) -> tan(alpha) น้อย -> เงาเยอะ
  - ดวงอาทิตย์ส่องตรงแนวถนน (theta = 0) -> sin(theta) = 0 -> ไม่มีเงาเลย
  - ตรอกแคบอาคารสูง (H/W มาก) -> เงาเยอะเกือบทั้งวัน
  - ดวงอาทิตย์ตกแล้ว (alpha <= 0) -> คืน 1.0 ไม่มีแดดให้หลบ

กันสาดและหลังคาคลุม
    final_shade = 1 - (1 - geometric_shade) * (1 - awning_cover)

ข้อจำกัดที่ต้องบอกกรรมการตรง ๆ
  - ถือว่าอาคารสูงเท่ากันสองข้างถนน ของจริงไม่เท่า
  - ไม่คิดเงาต้นไม้แยก ต้องรวมไว้ใน awning_cover
  - ไม่คิดเมฆ ต้องเอาข้อมูลพยากรณ์มาคูณทีหลัง
  - ความแม่นระดับ segment ไม่ใช่ระดับเมตร
"""

import math

# ค่า H/W ตั้งต้นตามประเภททาง ใช้เมื่อ OSM ไม่มี building:levels
# W ประมาณจากความกว้างทางจริงในย่านเยาวราช-ตลาดน้อย
DEFAULT_H_OVER_W = {
    "arterial": 0.6,       # เจริญกรุง เยาวราช  W~20m H~12m
    "local_street": 1.2,   # ทรงวาด ทรงสวัสดิ์  W~10m H~12m
    "market_alley": 3.3,   # สำเพ็ง ตรอกอิสรานุภาพ  W~3m H~10m
    "arcade": 2.5,
    "lane": 2.2,           # ตรอกตลาดน้อย  W~4m H~9m
    "alley": 2.5,
    "footway": 1.3,
}

# สัดส่วนที่มีกันสาด ผ้าใบ หรือหลังคาคลุมถาวร
DEFAULT_AWNING = {
    "arterial": 0.15,
    "local_street": 0.20,
    "market_alley": 0.75,  # สำเพ็งมีผ้าใบคลุมเกือบทั้งซอย
    "arcade": 0.90,        # ตรอกมีหลังคา
    "lane": 0.25,
    "alley": 0.30,
    "footway": 0.20,
}


def solar_position(year, month, day, hour, minute, lat, lon, tz_hours=7.0):
    """คืน (altitude_deg, azimuth_deg) ของดวงอาทิตย์

    azimuth วัดจากทิศเหนือตามเข็มนาฬิกา 180 = ทิศใต้
    ใช้สูตร NOAA แบบย่อ คลาดเคลื่อนไม่เกินราว 0.5 องศา พอสำหรับงานนี้
    """
    # day of year
    n = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][month - 1] + day
    if month > 2 and (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)):
        n += 1

    frac_hour = hour + minute / 60.0
    gamma = 2.0 * math.pi / 365.0 * (n - 1 + (frac_hour - 12.0) / 24.0)

    eqtime = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    decl = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.001480 * math.sin(3 * gamma)
    )

    time_offset = eqtime + 4.0 * lon - 60.0 * tz_hours
    tst = frac_hour * 60.0 + time_offset
    ha = math.radians(tst / 4.0 - 180.0)

    latr = math.radians(lat)
    cos_zen = (math.sin(latr) * math.sin(decl)
               + math.cos(latr) * math.cos(decl) * math.cos(ha))
    cos_zen = max(-1.0, min(1.0, cos_zen))
    zenith = math.acos(cos_zen)
    altitude = 90.0 - math.degrees(zenith)

    sin_zen = math.sin(zenith)
    if abs(sin_zen) < 1e-6:
        azimuth = 180.0
    else:
        cos_az = ((math.sin(decl) - math.sin(latr) * cos_zen)
                  / (math.cos(latr) * sin_zen))
        cos_az = max(-1.0, min(1.0, cos_az))
        azimuth = math.degrees(math.acos(cos_az))
        if math.sin(ha) > 0:          # บ่าย ดวงอาทิตย์อยู่ครึ่งตะวันตก
            azimuth = 360.0 - azimuth
    return altitude, azimuth


def segment_bearing(lat1, lon1, lat2, lon2):
    """ทิศของ segment องศาจากทิศเหนือตามเข็มนาฬิกา 0-180 (ไม่สนทิศทางเดิน)"""
    dlon = math.radians(lon2 - lon1)
    la1, la2 = math.radians(lat1), math.radians(lat2)
    y = math.sin(dlon) * math.cos(la2)
    x = (math.cos(la1) * math.sin(la2)
         - math.sin(la1) * math.cos(la2) * math.cos(dlon))
    b = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
    return b % 180.0


def shade_fraction(bearing_deg, h_over_w, sun_altitude_deg, sun_azimuth_deg,
                   awning_cover=0.0):
    """สัดส่วนร่มเงาของ segment 0.0-1.0"""
    if sun_altitude_deg <= 0.5:
        return 1.0                     # ดวงอาทิตย์ลับขอบฟ้าแล้ว

    theta = math.radians((sun_azimuth_deg - bearing_deg) % 180.0)
    tan_alt = math.tan(math.radians(sun_altitude_deg))
    if tan_alt <= 1e-6:
        return 1.0

    geometric = h_over_w * abs(math.sin(theta)) / tan_alt
    geometric = max(0.0, min(1.0, geometric))
    combined = 1.0 - (1.0 - geometric) * (1.0 - max(0.0, min(1.0, awning_cover)))
    return round(combined, 3)


def daylight_blend(altitude_deg, lo=-6.0, hi=14.0):
    """สัดส่วน "ความเป็นกลางวัน" 0.0-1.0 จากมุมเงยดวงอาทิตย์

    altitude <= -6  คืน 0.0  มืดแล้ว ใช้ตรรกะกลางคืนเต็มที่
    altitude >= 14  คืน 1.0  แดดแรง ใช้ตรรกะกลางวันเต็มที่
    ระหว่างนั้นไล่ระดับ ช่วงพลบค่ำจึงได้ตรรกะผสม

    นี่คือเหตุผลที่ Time Slider เปลี่ยนเส้นทางแบบต่อเนื่อง ไม่ใช่สวิตช์ที่ 17:00
    """
    if hi <= lo:
        return 1.0
    return max(0.0, min(1.0, (altitude_deg - lo) / (hi - lo)))


def blended_weights(day_weights, night_weights, altitude_deg):
    """ผสมน้ำหนักกลางวันกับกลางคืนตามมุมดวงอาทิตย์"""
    t = daylight_blend(altitude_deg)
    keys = set(day_weights) | set(night_weights)
    return dict((k, round(float(night_weights.get(k, 0.0)) * (1.0 - t)
                          + float(day_weights.get(k, 0.0)) * t, 4))
                for k in keys)


def auto_profile(pack, year, month, day, hour, minute=0, tz_hours=7.0,
                 ref_node="N01"):
    """สร้าง profile "ตามเวลาจริง" ที่น้ำหนักเลื่อนตามดวงอาทิตย์

    คืน (profile_dict, info) โดย profile_dict ใช้กับ router.route ได้ทันที
    """
    ref = pack.nodes[ref_node]
    alt, az = solar_position(year, month, day, hour, minute,
                             ref["lat"], ref["lon"], tz_hours)
    dayw = pack.profile("day_comfort")["weights"]
    nightw = pack.profile("night_experience")["weights"]
    t = daylight_blend(alt)
    profile = {
        "label_th": "ตามเวลาจริง",
        "label_en": "Auto by sun position",
        "weights": blended_weights(dayw, nightw, alt),
    }

    # สูตร Comfort Score ต้องไล่ตามน้ำหนักด้วย ไม่งั้นช่วงพลบค่ำจะเกิดเรื่องแปลก
    # คือ route ถูกเลือกด้วยตรรกะกลางคืน แต่ถูกให้คะแนนด้วยสูตรกลางวัน
    # ทำให้เส้นที่ระบบแนะนำได้คะแนนต่ำกว่าเส้นที่ไม่ได้แนะนำ
    mixes = pack.profiles.get("comfort_score_mix", {})
    day_mix = mixes.get("day_comfort", {})
    night_mix = mixes.get("night_experience", {})
    score_mix = {}
    for k in set(day_mix) | set(night_mix):
        v = float(night_mix.get(k, 0.0)) * (1.0 - t) + float(day_mix.get(k, 0.0)) * t
        if v > 0.001:
            score_mix[k] = round(v, 4)
    profile["score_mix"] = score_mix

    info = {
        "sun_altitude_deg": round(alt, 1),
        "sun_azimuth_deg": round(az, 1),
        "daylight_blend": round(t, 3),
        "mode_th": ("กลางวันเต็มที่" if t > 0.85 else
                    "กลางคืนเต็มที่" if t < 0.15 else "ช่วงเปลี่ยนผ่าน"),
        "weights": profile["weights"],
    }
    return profile, info


def edge_shade(edge, nodes, year, month, day, hour, minute=0, tz_hours=7.0):
    """คำนวณ shade ของ edge หนึ่งเส้นที่วันเวลาหนึ่ง

    ใช้ h_over_w และ awning_cover จาก edge ถ้ามี ถ้าไม่มีใช้ค่าตั้งต้นตาม kind
    """
    a, b = nodes[edge["from_node"]], nodes[edge["to_node"]]
    lat_mid = (a["lat"] + b["lat"]) / 2.0
    lon_mid = (a["lon"] + b["lon"]) / 2.0

    alt, az = solar_position(year, month, day, hour, minute,
                             lat_mid, lon_mid, tz_hours)
    bearing = edge.get("bearing_deg")
    if bearing is None:
        # ฐาน schematic: edge เป็นเส้นตรง ใช้ทิศจากปลายทั้งสอง
        # ถ้ามี geometry จริง import_osm.py ใส่ bearing_deg (ทิศถ่วงด้วยความยาว) ไว้ให้
        bearing = segment_bearing(a["lat"], a["lon"], b["lat"], b["lon"])

    kind = edge.get("kind", "local_street")
    hw = edge.get("h_over_w") or DEFAULT_H_OVER_W.get(kind, 1.2)
    aw = edge.get("awning_cover")
    if aw is None or aw == "":
        aw = DEFAULT_AWNING.get(kind, 0.2)

    return shade_fraction(bearing, float(hw), alt, az, float(aw))


def apply_computed_shade(edges, nodes, year, month, day, hour, minute=0,
                         tz_hours=7.0, confidence=0.85):
    """เขียน shade_score_day ใหม่ทุก edge ตามวันเวลาที่ให้

    edges ควรเป็นสำเนา ไม่ใช่ pack.edges ตัวจริง
    คืน dict สรุปไว้โชว์บน UI
    """
    ref = next(iter(nodes.values()))
    alt, az = solar_position(year, month, day, hour, minute,
                             ref["lat"], ref["lon"], tz_hours)
    changed = 0
    skipped = 0
    for e in edges.values():
        # ถ้า Vision เพิ่งอ่านร่มเงาจากภาพจริง ภาพชนะการคำนวณ
        if "shade_score_day" in e.get("vision_fields", []):
            skipped += 1
            continue
        new = edge_shade(e, nodes, year, month, day, hour, minute, tz_hours)
        if abs(new - float(e.get("shade_score_day", 0.5))) > 1e-6:
            changed += 1
        e["shade_score_day"] = new
        e["shade_source"] = "computed_sun_geometry"
        # ร่มเงาที่คำนวณได้มีความเชื่อมั่นสูงกว่าเลขที่กรอกมือ
        e["confidence"] = max(float(e.get("confidence", 0.5)), confidence)
    return {
        "edges_kept_from_vision": skipped,
        "sun_altitude_deg": round(alt, 1),
        "sun_azimuth_deg": round(az, 1),
        "is_daylight": alt > 0.5,
        "edges_updated": changed,
        "datetime": "%04d-%02d-%02d %02d:%02d +%g" % (year, month, day, hour, minute, tz_hours),
    }
