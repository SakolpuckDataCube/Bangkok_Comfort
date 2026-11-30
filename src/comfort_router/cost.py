# -*- coding: utf-8 -*-
"""comfort_cost - หัวใจของระบบ

แนวคิด
------
    comfort_cost(edge, profile) = length_m * multiplier(edge, profile)

multiplier เริ่มที่ 1.0 แล้วบวกค่าปรับตามสภาพของ segment โดยน้ำหนักของแต่ละ
สภาพเปลี่ยนตามเวลา น้ำหนักอยู่ใน data/demo_pack/profiles.json แก้ได้ไม่ต้องแก้โค้ด

    multiplier = 1
        + w_shade       * (1 - shade_score_day)
        + w_lighting    * (1 - lighting_score_night)
        + w_activity    * activity_score_night        <- น้ำหนักติดลบ = โบนัส
        + w_obstruction * obstruction_score
        + w_walkability * (1 - walkability_score)

ทำไมเวลาเปลี่ยนแล้ว route เปลี่ยน
    14:00 ให้น้ำหนัก shade สูง  -> ตรอกมีกันสาดถูกลง ถนนโล่งแพงขึ้น
    20:00 ให้น้ำหนัก lighting สูงและ activity เป็นโบนัส
          -> ถนนที่สว่างและมีร้านเปิดถูกลง ตรอกที่ปิดแล้วแพงขึ้น

การหดค่าปรับตาม confidence
    คะแนนที่ confidence ต่ำไม่ควรดึง route แรง ๆ เราจึงหดส่วนที่เบี่ยงจาก 1.0

        deviation = multiplier - 1
        shrink    = confidence_floor + (1 - confidence_floor) * confidence
        multiplier = 1 + deviation * shrink

    confidence_floor = 0.4 แปลว่าแม้ confidence = 0 ก็ยังมีผล 40%
"""

MULTIPLIER_MIN = 0.15

_TERMS = (
    # (ชื่อน้ำหนักใน profiles.json, ชื่อฟิลด์คะแนน, ใช้ 1-x หรือไม่)
    ("shade", "shade_score_day", True),
    ("lighting", "lighting_score_night", True),
    ("activity", "activity_score_night", False),
    ("obstruction", "obstruction_score", False),
    ("walkability", "walkability_score", True),
)


def comfort_multiplier(edge, profile, confidence_floor=0.4, explain=False):
    """คืนตัวคูณ comfort ของ edge หนึ่งเส้นภายใต้ profile หนึ่ง"""
    weights = profile.get("weights", {})
    deviation = 0.0
    parts = []
    for wname, field, invert in _TERMS:
        w = float(weights.get(wname, 0.0))
        if w == 0.0:
            continue
        raw = float(edge.get(field, 0.5))
        value = (1.0 - raw) if invert else raw
        contrib = w * value
        deviation += contrib
        if explain:
            parts.append({
                "term": wname, "weight": w, "field": field,
                "raw": raw, "used": round(value, 3), "contribution": round(contrib, 4),
            })

    # จุดพัก: edge ที่ไม่มี rest_point โดนปรับ เฉพาะ profile ที่ใส่น้ำหนัก "rest" (senior)
    w_rest = float(weights.get("rest", 0.0))
    if w_rest:
        deviation += w_rest * (0.0 if edge.get("rest_point") else 1.0)
        if explain:
            parts.append({"term": "rest", "weight": w_rest, "field": "rest_point",
                          "raw": edge.get("rest_point", ""), "used": 0.0 if edge.get("rest_point") else 1.0,
                          "contribution": round(w_rest * (0.0 if edge.get("rest_point") else 1.0), 4)})

    conf = float(edge.get("confidence", 0.5))
    conf = min(max(conf, 0.0), 1.0)
    shrink = confidence_floor + (1.0 - confidence_floor) * conf
    multiplier = max(1.0 + deviation * shrink, MULTIPLIER_MIN)

    if explain:
        return multiplier, {
            "raw_deviation": round(deviation, 4),
            "confidence": conf,
            "shrink": round(shrink, 4),
            "multiplier": round(multiplier, 4),
            "terms": parts,
        }
    return multiplier


def edge_cost(edge, profile, confidence_floor=0.4):
    """ต้นทุนของ edge ที่ใช้ใน Dijkstra หน่วยเป็นเมตรเทียบเท่าความสบาย"""
    return float(edge["length_m"]) * comfort_multiplier(edge, profile, confidence_floor)


def explain_edge(edge, profile, confidence_floor=0.4):
    """ใช้ตอน debug หรือตอบคำถามกรรมการว่าทำไม edge นี้แพง"""
    _, detail = comfort_multiplier(edge, profile, confidence_floor, explain=True)
    detail["edge_id"] = edge["edge_id"]
    detail["street"] = edge["street_name_th"]
    detail["length_m"] = edge["length_m"]
    detail["cost"] = round(edge["length_m"] * detail["multiplier"], 1)
    return detail
