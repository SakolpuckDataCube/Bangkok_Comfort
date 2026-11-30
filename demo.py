#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bangkok Comfort Router - demo บนบรรทัดคำสั่ง

    python3 demo.py

แสดงทุกอย่างที่ต้องโชว์บนเวที
  1. สุขภาพของกราฟ
  2. 3 เส้นทาง: Fastest / Day Comfort 14:00 / Night Experience 20:00
  3. Vision-to-Reroute ทั้งกลางวันและกลางคืน
  4. Sponsored Stop กับเวลาที่เพิ่มขึ้น
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from comfort_router import (  # noqa: E402
    load_demo_pack, Graph, route, route_scores,
)
from comfort_router.router import (  # noqa: E402
    nearest_transit, route_via, route_cost_breakdown,
)
from comfort_router.scoring import (  # noqa: E402
    route_reason, assert_wording_safe, comfort_score,
)
from comfort_router import vision as V  # noqa: E402
from comfort_router.sponsor import select_stops  # noqa: E402

PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "demo_pack")
START = "N01"   # MRT วัดมังกร ทางออก 1
GOAL = "N21"    # Coffee Talad Noi

BAR = "=" * 78


def hr(title):
    print("\n" + BAR)
    print(title)
    print(BAR)


def show(pack, r, baseline=None):
    print("\n  %s (%s)" % (r.label_th, r.label_en))
    print("  %5.0f ม.   %4.1f นาที   Comfort %d/100"
          % (r.length_m, r.duration_min, r.comfort_score))
    print("  ทาง: " + " -> ".join(r.street_sequence()))
    s = r.scores
    print("  คะแนน: ร่มเงา %d · ความน่าเดิน %d · แสงสว่าง %d · กิจกรรม %d · ทางโปร่ง %d"
          % (s["shade"]["value"], s["walkability"]["value"], s["lighting"]["value"],
             s["activity"]["value"], s["clearance"]["value"]))
    if r.transit_access_min is not None:
        print("  Transit access: เดินถึงรถไฟฟ้า %g นาที" % r.transit_access_min)
    for n in r.notes:
        print("  หมายเหตุ: %s" % n)
    if baseline is not None:
        print("  เหตุผล: " + assert_wording_safe(route_reason(baseline, r)))


def build(pack, edges=None):
    g = Graph(edges if edges is not None else pack.edges)
    out = {}
    for name in ("fastest", "day_comfort", "night_experience"):
        r = route(pack, g, START, GOAL, name, edges)
        route_scores(pack, r)
        node, mins = nearest_transit(pack, g, GOAL, edges)
        r.transit_access_min = mins
        out[name] = r
    return g, out


def main():
    pack = load_demo_pack(PACK)

    hr("1. สุขภาพของกราฟ")
    g = Graph(pack.edges)
    rep = g.health_report(pack.nodes.keys())
    print("  node ในกราฟ %d / node ทั้งหมด %d" % (rep["nodes_in_graph"], len(pack.nodes)))
    print("  edge %d" % rep["edges"])
    print("  component ใหญ่สุด %d node" % rep["largest_component_size"])
    print("  node โดดเดี่ยว: %s" % (rep["orphan_nodes"] or "ไม่มี"))
    print("  node ที่เดินไปไม่ถึง: %s" % (rep["unreachable_from_largest"] or "ไม่มี"))
    print("  edge ที่ยังเป็น mock: %d / %d" % (pack.mock_edge_count(), len(pack.edges)))

    hr("2. สามเส้นทาง  %s -> %s" % (pack.node_name(START), pack.node_name(GOAL)))
    g, routes = build(pack)
    fast = routes["fastest"]
    show(pack, fast)
    show(pack, routes["day_comfort"], baseline=fast)
    show(pack, routes["night_experience"], baseline=fast)

    print("\n  ตรวจเงื่อนไข Definition of Done")
    d_vs_f = routes["day_comfort"].signature() != fast.signature()
    n_vs_d = routes["night_experience"].signature() != routes["day_comfort"].signature()
    print("    14:00 Day Comfort ต่างจาก Fastest           : %s"
          % ("ผ่าน" if d_vs_f else "ไม่ผ่าน"))
    print("    20:00 Night Experience ต่างจาก Day Comfort  : %s"
          % ("ผ่าน" if n_vs_d else "ไม่ผ่าน"))

    hr("3. ช่วงที่แพงที่สุดของ Night Experience")
    for row in route_cost_breakdown(pack, routes["night_experience"])[:5]:
        print("  %-12s %-28s %5.0f ม.  x%.2f = %6.0f"
              % (row["edge_id"], row["street"], row["length_m"],
                 row["multiplier"], row["cost"]))

    hr("4. Vision-to-Reroute")
    for fixture, profile in (("day_awning_removed.json", "day_comfort"),
                             ("night_dark_alley.json", "night_experience")):
        print("\n  --- fixture %s  profile %s ---" % (fixture, profile))
        result, source = V.analyze(pack, call_api=None, fixture=fixture)
        print("  แหล่งข้อมูล: %s" % source)
        print(result.summary_th())

        edges = pack.copy_edges()
        diff = V.apply_vision(edges, result)
        if not diff["applied"]:
            print("  ไม่ทับคะแนน: %s" % diff["reason"])
            continue
        print("  ทับคะแนนบน %s (%s)" % (diff["edge_id"], diff["street"]))
        for c in diff["changes"]:
            print("    %-24s %.2f -> %.2f" % (c["field"], c["old"], c["new"]))

        before = routes[profile]
        g2 = Graph(edges)
        after = route(pack, g2, START, GOAL, profile, edges)
        route_scores(pack, after)
        changed = after.signature() != before.signature()

        # คะแนนของ "เส้นทางเดิม" ถ้าคิดด้วยข้อมูลใหม่ คือสิ่งที่ผู้ใช้จะเจอถ้าไม่ reroute
        stale_edges = [edges[eid] for eid in before.edge_ids]
        stale = comfort_score(stale_edges, profile, pack.profiles["comfort_score_mix"])

        print("  ก่อน: %s" % " -> ".join(before.street_sequence()))
        print("  หลัง: %s" % " -> ".join(after.street_sequence()))
        print("  เวลา %4.1f -> %4.1f นาที" % (before.duration_min, after.duration_min))
        print("  Comfort เดิม %d  ->  ถ้าเดินเส้นเดิมต่อจะเหลือ %d  ->  เส้นใหม่ได้ %d"
              % (before.comfort_score, stale, after.comfort_score))
        print("  ระบบช่วยกู้คืนคะแนนได้ %d แต้ม" % (after.comfort_score - stale))
        print("  reroute เกิดขึ้นจริง: %s" % ("ผ่าน" if changed else "ไม่ผ่าน"))

    hr("5. Sponsored Stop + policy engine")
    print("  เกณฑ์: เพิ่มเวลาไม่เกิน 6 นาที, Comfort ลดไม่เกิน 8 แต้ม,")
    print("         ต้องมี consent ก่อนขึ้นป้าย, ไม่เกิน 3 ร้านต่อเส้นทาง")
    for prof in ("day_comfort", "night_experience"):
        res = select_stops(pack, g, START, GOAL, prof)
        print("\n  --- profile %s ---" % prof)
        if not res["all"]:
            print("    ไม่มีร้านที่ตั้ง preferred_profile นี้")
        for e in res["all"]:
            print("    %s %s" % (e["sponsor_id"], e["display_name"]))
            print("       แวะที่ %s" % e.get("poi_name", "-"))
            print("       เวลา %+.1f นาที (%+.0f ม.)   Comfort %d -> %d (%+d)"
                  % (e["added_min"], e["added_m"], e["comfort_before"],
                     e["comfort_after"], e["comfort_delta"]))
            print("       ผล: %-12s %s" % (e["decision"], e["reason"]))
            print("       ป้าย Sponsored แสดงได้: %s (consent %s)"
                  % ("ใช่" if e["badge_visible"] else "ไม่", e["consent_status"]))
            print("       ข้อความบนการ์ด: %s"
                  % assert_wording_safe(e["user_facing_text"]))

    print("\n" + BAR)
    print("จบ demo - ไม่มีการเรียกเน็ตเลยตลอดการรัน")
    print(BAR)


if __name__ == "__main__":
    main()
