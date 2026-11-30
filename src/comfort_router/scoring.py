# -*- coding: utf-8 -*-
"""Comfort Score และคะแนน 5 ด้านที่แสดงบน route card

คะแนนทั้งหมดเป็นค่าเฉลี่ยถ่วงน้ำหนักด้วยความยาวของ segment แล้วแปลงเป็น 0-100

ข้อความอธิบายเส้นทางต้องไม่ใช้คำว่า "ปลอดภัยที่สุด"
ให้ใช้ สว่างกว่า มีกิจกรรมมากกว่า เดินสะดวกกว่า มีร่มเงามากกว่า
"""

FORBIDDEN_PHRASES = (
    "ปลอดภัยที่สุด", "ปลอดภัยกว่า", "safest", "safer", "guarantee", "รับประกัน",
    "เข้าถึงได้ 100%", "เรียลไทม์",
)

DISPLAY_SCORES = (
    ("shade", "shade_score_day", "ร่มเงา", "Shade"),
    ("walkability", "walkability_score", "ความน่าเดิน", "Walkability"),
    ("lighting", "lighting_score_night", "แสงสว่าง", "Lighting"),
    ("activity", "activity_score_night", "กิจกรรม", "Activity"),
)


def _weighted(edges, field):
    total_len = sum(e["length_m"] for e in edges)
    if total_len <= 0:
        return 0.0
    return sum(e["length_m"] * float(e.get(field, 0.5)) for e in edges) / total_len


def comfort_score(edges, profile_name, mix_config):
    """Comfort Score 0-100 ตามสูตรของ profile นั้น"""
    mix = mix_config.get(profile_name)
    if not mix:
        mix = mix_config.get("day_comfort", {})
    total = 0.0
    weight_sum = 0.0
    for field, w in mix.items():
        w = float(w)
        if field.startswith("inv_"):
            value = 1.0 - _weighted(edges, field[4:])
        else:
            value = _weighted(edges, field)
        total += w * value
        weight_sum += w
    if weight_sum <= 0:
        return 0
    return int(round(100.0 * total / weight_sum))


def route_scores(pack, result, mix_override=None):
    """เติม comfort_score และคะแนน 5 ด้านลงใน RouteResult แล้วคืนกลับ

    mix_override สำคัญมากเมื่อแสดงหลายเส้นทางเคียงกัน
    ----------------------------------------------
    ถ้าปล่อยให้แต่ละเส้นถูกคิดด้วยสูตรของ profile ตัวเอง คะแนนจะอยู่คนละสเกล
    และเอามาเทียบกันไม่ได้ เช่นตอนกลางคืนดวงอาทิตย์ตกแล้ว ทุกเส้นได้ร่มเงา 100
    เส้น Fastest ที่ถูกคิดด้วยสูตรกลางวัน (ร่มเงา 55%) จึงได้คะแนนสูงลอย
    ทั้งที่เป็นเส้นที่มืดที่สุด

    เวลาจะโชว์เทียบกัน ให้ส่ง mix เดียวกันของ "เวลานั้น" ให้ทุกเส้น
    """
    mix_config = pack.profiles.get("comfort_score_mix", {})
    if mix_override:
        result.comfort_score = comfort_score(result.edges, "__override__",
                                             {"__override__": mix_override})
        result.score_mix_used = "time_based"
    else:
        result.comfort_score = comfort_score(result.edges, result.profile_name,
                                             mix_config)
        result.score_mix_used = result.profile_name

    scores = {}
    for key, field, th, en in DISPLAY_SCORES:
        scores[key] = {
            "value": int(round(100 * _weighted(result.edges, field))),
            "label_th": th,
            "label_en": en,
        }
    # obstruction แสดงกลับด้าน ค่าสูง = โปร่ง
    scores["clearance"] = {
        "value": int(round(100 * (1.0 - _weighted(result.edges, "obstruction_score")))),
        "label_th": "ความโปร่งของทาง",
        "label_en": "Clearance",
    }
    result.scores = scores

    # confidence เฉลี่ยของข้อมูลที่ใช้ตัดสินใจ ควรโชว์ให้กรรมการเห็น
    result.notes.append("ความเชื่อมั่นข้อมูลเฉลี่ย %d%%"
                        % int(round(100 * _weighted(result.edges, "confidence"))))
    mock_edges = [e for e in result.edges if e.get("data_label") == "mock"]
    if mock_edges:
        result.notes.append("Mock data %d/%d segment"
                            % (len(mock_edges), len(result.edges)))
    osm_edges = [e for e in result.edges if e.get("data_label") == "osm_derived"]
    if osm_edges:
        result.notes.append("OSM-derived %d/%d segment (คำนวณจาก OpenStreetMap ไม่ได้สำรวจจริง)"
                            % (len(osm_edges), len(result.edges)))
    return result


def route_reason(baseline, candidate):
    """สร้างข้อความสั้นอธิบายว่าทำไมควรเลือก candidate แทน baseline

    baseline มักเป็น Fastest  candidate เป็น Day Comfort หรือ Night Experience
    """
    added = candidate.duration_min - baseline.duration_min
    bits = []

    if candidate.profile_name == "night_experience":
        pairs = [("lighting", "ช่วงที่มีแสงสว่าง"), ("activity", "ช่วงที่มีร้านเปิดและมีคน")]
    elif candidate.profile_name in ("step_free_gentle", "step_free", "senior"):
        pairs = [("walkability", "ช่วงที่เดินสะดวก"), ("clearance", "ช่วงที่ทางโปร่ง")]
    else:
        pairs = [("shade", "ช่วงที่มีร่มเงา"), ("clearance", "ช่วงที่ทางโปร่ง")]

    for key, phrase in pairs:
        b = baseline.scores.get(key, {}).get("value")
        c = candidate.scores.get(key, {}).get("value")
        if b is None or c is None:
            continue
        diff = c - b
        if diff >= 5:
            bits.append("%sมากกว่า %d%%" % (phrase, diff))

    if added >= 0.5:
        head = "เพิ่ม %d นาที" % int(round(added))
    elif added <= -0.5:
        head = "สั้นกว่า %d นาที" % int(round(-added))
    else:
        head = "เวลาใกล้เคียงกัน"

    if bits:
        text = "%s แต่มี%s" % (head, " และ".join(bits))
    else:
        text = "%s โดยคะแนนความสบายต่างกันเล็กน้อย" % head

    if candidate.transit_access_min is not None:
        text += " · เดินถึงรถไฟฟ้า %g นาที" % candidate.transit_access_min
    return text


# คำปฏิเสธที่ทำให้ประโยคกลายเป็นคำปฏิเสธการรับประกัน ไม่ใช่การรับประกัน
# "ไม่รับประกันความปลอดภัย" คือข้อความที่เราต้องการให้มี ไม่ใช่ข้อความที่ห้าม
NEGATORS = ("ไม่", "มิ", "ปราศจาก", "ห้าม", "no ", "not ", "never ", "without ")

# ระยะที่มองย้อนกลับไปหาคำปฏิเสธ
#
# ตั้งใจให้แคบ เพราะการแลกสองทางไม่เท่ากัน
#   บล็อกข้อความที่จริง ๆ ปฏิเสธอยู่แล้ว = รำคาญ ทีมเห็นแล้วแก้คำ ปลอดภัย
#   ปล่อยคำกล่าวอ้างหลุดไปถึงผู้ใช้        = เสียจุดยืนทั้งหมดที่เราประกาศไว้
# จึงเลือกพลาดไปทางบล็อกเกิน ประโยคปฏิเสธที่ซ้อนยาว เช่น
# "เราไม่ได้บอกว่านี่คือเส้นทางที่ปลอดภัยที่สุด" จะยังถูกบล็อก และนั่นถูกแล้ว
# ให้เขียนใหม่ให้สั้นลงเป็น "เราไม่บอกว่าเส้นไหนปลอดภัยที่สุด"
NEGATION_WINDOW = 20


def _find_unnegated(text):
    """คืนรายการคำต้องห้ามที่ใช้แบบ "กล่าวอ้าง" จริง ไม่ใช่แบบปฏิเสธ"""
    low = text.lower()
    hits = []
    for phrase in FORBIDDEN_PHRASES:
        p = phrase.lower()
        start = 0
        while True:
            idx = low.find(p, start)
            if idx < 0:
                break
            window = low[max(0, idx - NEGATION_WINDOW):idx]
            if not any(n in window for n in NEGATORS):
                hits.append((phrase, text[max(0, idx - 30):idx + len(phrase) + 10]))
            start = idx + len(p)
    return hits


def assert_wording_safe(text):
    """กันไม่ให้ข้อความที่แสดงผู้ใช้หลุดคำที่เราสัญญาว่าจะไม่ใช้

    ยอมให้ใช้ในรูปปฏิเสธได้ เช่น "ไม่รับประกันความปลอดภัย"
    เพราะนั่นคือสิ่งที่เราตั้งใจจะบอกผู้ใช้ ไม่ใช่สิ่งที่เราหลีกเลี่ยง
    """
    hits = _find_unnegated(text)
    if hits:
        raise AssertionError(
            "ข้อความกล่าวอ้างด้วยคำที่ห้ามใช้ %s -> %r"
            % ([h[0] for h in hits], hits[0][1]))
    return text
