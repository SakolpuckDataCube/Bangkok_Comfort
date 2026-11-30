# -*- coding: utf-8 -*-
"""Sponsored Stop policy engine

proposal เขียนไว้ว่า "ไม่อนุญาตให้โฆษณาดันผู้ใช้ไปสู่เส้นทางที่อ้อมหรือด้อยคุณภาพ
โดยไม่มีเหตุผล" ไฟล์นี้ทำให้ข้อนั้นเป็นโค้ดที่รันได้ ไม่ใช่แค่คำสัญญาบนสไลด์

กฎ 4 ข้อที่บังคับใช้
  1. เวลาเดินที่เพิ่มขึ้นต้องไม่เกิน max_added_min
  2. Comfort Score ต้องไม่ลดเกิน max_comfort_drop แต้ม
  3. ต้องมี consent_status = granted ก่อนแสดงป้าย Sponsored
  4. จำกัดจำนวนร้านต่อ 1 เส้นทางไม่เกิน max_stops_per_route

ทุกการปฏิเสธคืนเหตุผลเป็นข้อความ เอาไปโชว์บน dashboard ร้านได้ตรง ๆ
"""

from .router import route, route_via
from .scoring import comfort_score, route_scores

DEFAULT_MAX_ADDED_MIN = 6.0
DEFAULT_MAX_COMFORT_DROP = 8
DEFAULT_MAX_STOPS_PER_ROUTE = 3


def evaluate_stop(pack, graph, start, goal, sponsor, profile_name=None,
                  edges=None, max_added_min=DEFAULT_MAX_ADDED_MIN,
                  max_comfort_drop=DEFAULT_MAX_COMFORT_DROP):
    """ประเมิน sponsored stop 1 ร้าน คืน dict ที่พร้อมแสดงบน UI"""
    profile_name = profile_name or sponsor.get("preferred_profile") or "day_comfort"
    poi = pack.pois.get(sponsor["poi_id"])
    if poi is None:
        return {"sponsor_id": sponsor["sponsor_id"], "decision": "error",
                "reason": "ไม่พบ POI %s" % sponsor["poi_id"]}

    node = poi["nearest_node"]
    mix = pack.profiles.get("comfort_score_mix", {})

    base = route(pack, graph, start, goal, profile_name, edges)
    base_score = comfort_score(base.edges, profile_name, mix)

    if node == goal:
        return {
            "sponsor_id": sponsor["sponsor_id"],
            "display_name": sponsor["display_name"],
            "poi_name": poi["name_th"],
            "profile": profile_name,
            "decision": "destination",
            "reason": "ร้านนี้เป็นจุดหมายอยู่แล้ว ไม่ถือเป็น sponsored stop",
            "added_min": 0.0, "added_m": 0.0,
            "comfort_before": base_score, "comfort_after": base_score,
            "comfort_delta": 0,
            "consent_status": sponsor.get("consent_status", "not_requested"),
            "badge_visible": False,
        }

    if node not in graph:
        return {"sponsor_id": sponsor["sponsor_id"], "decision": "error",
                "reason": "node %s ของร้านไม่อยู่ในกราฟ" % node}

    via, added_min = route_via(pack, graph, start, node, goal, profile_name, edges)
    via_score = comfort_score(via.edges, profile_name, mix)
    added_m = via.length_m - base.length_m
    delta = via_score - base_score

    reasons = []
    if added_min > max_added_min:
        reasons.append("เพิ่มเวลาเดิน %.1f นาที เกินเพดาน %.1f นาที"
                       % (added_min, max_added_min))
    if delta < -max_comfort_drop:
        reasons.append("Comfort Score ลด %d แต้ม เกินเพดาน %d แต้ม"
                       % (-delta, max_comfort_drop))

    consent = sponsor.get("consent_status", "not_requested")
    decision = "rejected" if reasons else "eligible"

    return {
        "sponsor_id": sponsor["sponsor_id"],
        "display_name": sponsor["display_name"],
        "poi_name": poi["name_th"],
        "poi_node": node,
        "profile": profile_name,
        "decision": decision,
        "reason": " · ".join(reasons) if reasons else "ผ่านเกณฑ์ทั้งหมด",
        "added_min": round(added_min, 1),
        "added_m": round(added_m, 1),
        "comfort_before": base_score,
        "comfort_after": via_score,
        "comfort_delta": delta,
        "consent_status": consent,
        # ป้าย Sponsored ขึ้นได้เมื่อผ่านเกณฑ์ และร้านยินยอมแล้วเท่านั้น
        "badge_visible": decision == "eligible" and consent == "granted",
        "user_facing_text": user_facing_text(added_min, delta),
    }


def user_facing_text(added_min, comfort_delta):
    """ข้อความที่ผู้ใช้เห็นบนการ์ด ต้องบอกต้นทุนตรงไปตรงมา"""
    if added_min >= 0.5:
        head = "แวะร้านนี้เพิ่มเวลาเดิน %d นาที" % int(round(added_min))
    elif added_min <= -0.5:
        head = "แวะร้านนี้สั้นกว่าเส้นทางหลัก %d นาที" % int(round(-added_min))
    else:
        head = "แวะร้านนี้แทบไม่เพิ่มเวลาเดิน"

    if comfort_delta >= 3:
        return head + " และคะแนนความสบายดีขึ้น %d แต้ม" % comfort_delta
    if comfort_delta <= -3:
        return head + " แต่คะแนนความสบายลดลง %d แต้ม" % (-comfort_delta)
    return head + " และคะแนนความสบายใกล้เคียงเดิม"


def select_stops(pack, graph, start, goal, profile_name, edges=None,
                 max_stops=DEFAULT_MAX_STOPS_PER_ROUTE, **kw):
    """เลือก sponsored stop สำหรับ 1 เส้นทาง

    เรียงตาม comfort_delta มากไปน้อย แล้วตัดที่ max_stops
    ร้านที่ถูกปฏิเสธจะติดมาด้วยพร้อมเหตุผล เพื่อความโปร่งใส
    """
    evaluated = []
    for sid in sorted(pack.sponsors):
        sp = pack.sponsors[sid]
        if sp.get("preferred_profile") and sp["preferred_profile"] != profile_name:
            continue
        evaluated.append(evaluate_stop(pack, graph, start, goal, sp,
                                       profile_name, edges, **kw))

    eligible = [e for e in evaluated if e["decision"] == "eligible"]
    eligible.sort(key=lambda e: (-e["comfort_delta"], e["added_min"]))
    chosen = eligible[:max_stops]
    chosen_ids = set(e["sponsor_id"] for e in chosen)
    for e in evaluated:
        if e["decision"] == "eligible" and e["sponsor_id"] not in chosen_ids:
            e["decision"] = "not_selected"
            e["reason"] = "ผ่านเกณฑ์แต่เกินโควตา %d ร้านต่อเส้นทาง" % max_stops
    return {"profile": profile_name, "chosen": chosen, "all": evaluated}
