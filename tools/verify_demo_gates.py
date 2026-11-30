#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ตรวจ Definition of Done ก่อนขึ้นเวที

    python3 tools/verify_demo_gates.py

exit code 0 = ผ่านทุก gate ที่บังคับ
exit code 1 = มี gate ที่ไม่ผ่าน ห้ามขึ้นเวที

FAIL = บังคับ ต้องแก้
WARN = ต้องมีคนทำ (ถ่ายภาพ ขอ consent ลงสำรวจ) แต่โค้ดตรวจแทนไม่ได้

รันสคริปต์นี้เป็นสิ่งสุดท้ายก่อนซ้อม demo ทุกครั้ง
"""

import csv
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACK = os.path.join(ROOT, "data", "demo_pack")
sys.path.insert(0, os.path.join(ROOT, "src"))

from comfort_router import load_demo_pack, Graph, route, route_scores  # noqa: E402
from comfort_router import vision as V  # noqa: E402
from comfort_router.scoring import (  # noqa: E402
    route_reason, FORBIDDEN_PHRASES, comfort_score,
)
from comfort_router.sponsor import select_stops  # noqa: E402

START, GOAL = "N01", "N21"

results = []


def gate(gid, title, ok, detail="", level="FAIL"):
    results.append({"id": gid, "title": title, "ok": bool(ok),
                    "detail": detail, "level": level})


def read_rows(name):
    with open(os.path.join(PACK, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    print("=" * 78)
    print("Bangkok Comfort Router - ตรวจ Definition of Done")
    print("=" * 78)

    pack = load_demo_pack(PACK)
    g = Graph(pack.edges)

    # ---- G0 ขอบเขตข้อมูล -------------------------------------------------
    n_edges = len(pack.edges)
    gate("G0a", "segment อยู่ในช่วง 40-60 ที่ล็อกไว้",
         40 <= n_edges <= 60, "มี %d segment" % n_edges)

    n_pois = len(pack.pois)
    gate("G0b", "POI อยู่ในช่วง 10-15 จุด",
         10 <= n_pois <= 15, "มี %d จุด" % n_pois)

    gate("G0c", "Sponsored Stop ตัวอย่าง 3 ร้าน",
         len(pack.sponsors) == 3, "มี %d ร้าน" % len(pack.sponsors))

    rep = g.health_report(pack.nodes.keys())
    gate("G0d", "กราฟเชื่อมกันทั้งหมด route ได้จริง",
         not rep["orphan_nodes"] and not rep["unreachable_from_largest"],
         "node โดดเดี่ยว %s / เดินไม่ถึง %s"
         % (rep["orphan_nodes"] or "ไม่มี", rep["unreachable_from_largest"] or "ไม่มี"))

    step_ids = [e for e, ed in pack.edges.items() if ed.get("has_steps")]
    try:
        sfr = route(pack, g, START, GOAL, "step_free")
        sf_ok, sf_bad = True, [e for e in sfr.edge_ids if pack.edges[e].get("has_steps")]
    except ValueError:
        sf_ok, sf_bad = False, []
    fr = route(pack, g, START, GOAL, "fastest")
    on_fast = [e for e in fr.edge_ids if e in step_ids]
    gate("G0e", "เส้นทาง demo มี edge ขั้นบันได (จำลอง) 1-2+ จุด และมีทางเลี่ยงที่ไม่มีขั้น",
         len(on_fast) >= 1 and sf_ok and not sf_bad,
         "ขั้นบนเส้นเร็วสุด %s / step_free หาเจอ %s / ใช้ขั้น %s" % (on_fast, sf_ok, sf_bad))

    # ---- G1 เลื่อนเวลาแล้วเส้นทางเปลี่ยน ---------------------------------
    routes = {}
    for name in ("fastest", "day_comfort", "night_experience"):
        r = route(pack, g, START, GOAL, name)
        route_scores(pack, r)
        routes[name] = r

    gate("G1a", "14:00 Day Comfort ต่างจาก Fastest",
         routes["day_comfort"].signature() != routes["fastest"].signature(),
         "Day %d segment / Fastest %d segment"
         % (len(routes["day_comfort"].edge_ids), len(routes["fastest"].edge_ids)))

    gate("G1b", "20:00 Night Experience ต่างจาก Day Comfort",
         routes["night_experience"].signature() != routes["day_comfort"].signature(),
         "Night %d segment" % len(routes["night_experience"].edge_ids))

    try:
        sf = route(pack, g, START, GOAL, "step_free_gentle")
        sf_err = ""
    except ValueError as exc:     # NoStepFreeRoute: ทุกเส้นจาก START ต้องผ่านขั้นบันได
        sf, sf_err = None, str(exc)
    def _pen(r):
        return sum(e["length_m"] * (e["obstruction_score"] + 1 - e["walkability_score"])
                   for e in r.edges) / r.length_m
    gate("G10a", "โปรไฟล์ ทางเรียบ เดินสบาย ต่างจาก Fastest และมีคะแนนอุปสรรค+ความน่าเดินดีกว่า (คำนวณจริง)",
         sf is not None and sf.signature() != routes["fastest"].signature()
         and _pen(sf) < _pen(routes["fastest"])
         and bool(pack.profile("step_free_gentle").get("warning_th")),
         ("penalty %.3f vs %.3f" % (_pen(sf), _pen(routes["fastest"]))) if sf is not None
         else "หาเส้นทางไม่ได้: %s" % sf_err)
    gate("G1c", "ทั้ง 3 เส้นทางมีเวลา ระยะทาง และ Comfort Score ครบ",
         all(r.comfort_score is not None and r.length_m > 0 and r.duration_min > 0
             for r in routes.values()),
         ", ".join("%s=%d" % (k, v.comfort_score) for k, v in routes.items()))

    # ---- G1d-G1f shade model และ Time Slider ต่อเนื่อง --------------------
    from comfort_router.sunshade import (  # noqa: PLC0415
        solar_position, apply_computed_shade, auto_profile, daylight_blend,
    )
    from comfort_router.router import _dijkstra  # noqa: PLC0415

    alt_noon, _ = solar_position(2026, 11, 29, 12, 0, 13.7418, 100.5105, 7.0)
    alt_night, _ = solar_position(2026, 11, 29, 21, 0, 13.7418, 100.5105, 7.0)
    # ปลาย พ.ย. ที่ละติจูด 13.74N มุมเงยเที่ยงวันต้องอยู่ราว 55 องศา
    gate("G1d", "โมเดลดวงอาทิตย์ให้ค่าถูกต้องตามฟิสิกส์",
         52.0 < alt_noon < 58.0 and alt_night < -10.0,
         "เที่ยง %.1f องศา (คาด 52-58), 21:00 %.1f องศา (ต้องติดลบ)"
         % (alt_noon, alt_night))

    gate("G1e", "น้ำหนักไล่ต่อเนื่องตามมุมดวงอาทิตย์ ไม่ใช่สวิตช์",
         daylight_blend(30) == 1.0 and daylight_blend(-20) == 0.0
         and 0.0 < daylight_blend(6) < 1.0,
         "blend ที่ 30/6/-20 องศา = %.2f / %.2f / %.2f"
         % (daylight_blend(30), daylight_blend(6), daylight_blend(-20)))

    sigs, sun_log = [], []
    for h in (8, 12, 14, 16, 18, 20):
        ed = pack.copy_edges()
        apply_computed_shade(ed, pack.nodes, 2026, 11, 29, h)
        prof, info = auto_profile(pack, 2026, 11, 29, h)
        nds, _eids, _c = _dijkstra(Graph(ed), ed, START, GOAL, prof,
                                   pack.confidence_floor)
        sigs.append(tuple(nds))
        sun_log.append("%02d:00=%.0f°" % (h, info["sun_altitude_deg"]))
    distinct = len(set(sigs))
    gate("G1f", "Time Slider ทำให้เส้นทางเปลี่ยนหลายครั้งในหนึ่งวัน",
         distinct >= 3,
         "ได้ %d เส้นทางต่างกันจาก 6 ช่วงเวลา (%s)" % (distinct, ", ".join(sun_log)))

    # ---- G2 Vision คืน JSON ที่ตรวจสอบได้ --------------------------------
    fixture_dir = os.path.join(PACK, "vision_fixtures")
    fixtures = sorted(f for f in os.listdir(fixture_dir) if f.endswith(".json"))
    gate("G2a", "มี fallback fixture สำหรับกรณี API หรือเน็ตล่ม",
         len(fixtures) >= 2, "มี %d ไฟล์: %s" % (len(fixtures), ", ".join(fixtures)))

    valid, invalid = [], []
    for fx in fixtures:
        try:
            valid.append(V.load_fixture(pack, fx))
        except Exception as exc:  # noqa: BLE001
            invalid.append("%s: %s" % (fx, exc))
    gate("G2b", "ทุก fixture ผ่าน schema validation",
         not invalid, "ไม่ผ่าน: %s" % ("; ".join(invalid) if invalid else "ไม่มี"))

    # ต้องปฏิเสธ payload ที่ผิดจริง ไม่ใช่รับทุกอย่าง
    bad_payloads = [
        ({"edge_id": "E-SP-02"}, "ขาดฟิลด์"),
        ({"edge_id": "E-SP-02", "captured_period": "day", "model": "x",
          "confidence": 0.5, "scores": {"shade_score_day": 1.7}}, "คะแนนเกิน 1"),
        ({"edge_id": "E-NOPE-99", "captured_period": "day", "model": "x",
          "confidence": 0.5, "scores": {"shade_score_day": 0.5}}, "edge ไม่มีจริง"),
        ({"edge_id": "E-SP-02", "captured_period": "afternoon", "model": "x",
          "confidence": 0.5, "scores": {"shade_score_day": 0.5}}, "period ผิด"),
    ]
    not_rejected = []
    for payload, why in bad_payloads:
        try:
            V.validate_vision(payload, set(pack.edges.keys()))
            not_rejected.append(why)
        except V.VisionError:
            pass
    gate("G2c", "schema ปฏิเสธ payload ที่ผิดได้ทุกแบบที่ทดสอบ",
         not not_rejected,
         "ไม่ปฏิเสธ: %s" % ("; ".join(not_rejected) if not_rejected else "ไม่มี"))

    gate("G2d", "มี vision_schema.json ให้ตรวจย้อนได้",
         os.path.exists(os.path.join(PACK, "vision_schema.json")))

    # ---- G3 คะแนนเปลี่ยนแล้ว reroute จริง --------------------------------
    reroute_checks = [("day_awning_removed.json", "day_comfort"),
                      ("night_dark_alley.json", "night_experience")]
    mix = pack.profiles.get("comfort_score_mix", {})
    for fx, prof in reroute_checks:
        try:
            res = V.load_fixture(pack, fx)
        except Exception as exc:  # noqa: BLE001
            gate("G3:%s" % fx, "reroute จาก %s" % fx, False, str(exc))
            continue
        edges = pack.copy_edges()
        diff = V.apply_vision(edges, res)
        before = routes[prof]
        after = route(pack, Graph(edges), START, GOAL, prof, edges)
        route_scores(pack, after)
        stale = comfort_score([edges[e] for e in before.edge_ids], prof, mix)
        changed = after.signature() != before.signature()
        gate("G3:%s" % fx,
             "ภาพชี้ปัญหาแล้ว %s reroute จริง" % prof,
             changed and diff["applied"],
             "แก้ %d คะแนนบน %s / ถ้าไม่ reroute Comfort เหลือ %d, reroute แล้วได้ %d"
             % (len(diff.get("changes", [])), diff["edge_id"], stale, after.comfort_score))

    # ---- G2e-G2h AI Itinerary Assistant (ฟีเจอร์ AI ตัวที่สอง) -----------
    from comfort_router import assistant as AS  # noqa: PLC0415
    from comfort_router.router import nearest_transit  # noqa: PLC0415

    ed = pack.copy_edges()
    apply_computed_shade(ed, pack.nodes, 2026, 11, 29, 14)
    prof14, sun14 = auto_profile(pack, 2026, 11, 29, 14)
    g14 = Graph(ed)
    base14 = route(pack, g14, START, GOAL, "fastest", ed)
    route_scores(pack, base14, mix_override=prof14.get("score_mix"))
    pack.profiles["profiles"]["auto"] = prof14
    r14 = route(pack, g14, START, GOAL, "auto", ed)
    route_scores(pack, r14, mix_override=prof14.get("score_mix"))
    _, tmin = nearest_transit(pack, g14, GOAL, ed)
    r14.transit_access_min = tmin
    pack.profiles["profiles"].pop("auto", None)

    exp = AS.explain(pack, r14, sun=sun14, baseline=base14)
    gate("G2e", "AI Assistant อธิบายเส้นทางได้ และมี fallback เมื่อไม่ต่อโมเดล",
         bool(exp.get("explanation")) and exp["source"] in ("llm", "template"),
         "source=%s · ยาว %d ตัวอักษร" % (exp["source"], len(exp["explanation"])))

    bad_llm = [
        ({"explanation": "เส้นทางนี้ปลอดภัยที่สุดในย่าน"}, "อ้างความปลอดภัย"),
        ({"explanation": "เราใช้ข้อมูลเรียลไทม์จากเซนเซอร์"}, "อ้างเรียลไทม์"),
        ({"explanation": ""}, "ข้อความว่าง"),
        ({"explanation": "ok", "highlights": "ไม่ใช่ list"}, "ชนิดผิด"),
    ]
    leaked = []
    for payload, why in bad_llm:
        try:
            AS.validate(payload)
            leaked.append(why)
        except AS.AssistantError:
            pass
    gate("G2f", "ผลจากโมเดลที่ละเมิดกฎถูกปฏิเสธก่อนถึงผู้ใช้",
         not leaked, "หลุด: %s" % (leaked or "ไม่มี"))

    # ข้อเท็จจริงที่ส่งให้โมเดลต้องมาจากการคำนวณ ไม่ใช่ให้โมเดลเดาเอง
    facts = exp.get("facts_sent", {})
    gate("G2g", "โมเดลได้รับข้อเท็จจริงที่ระบบคำนวณแล้ว ไม่ต้องเดาตัวเลขเอง",
         all(k in facts for k in ("เวลาเดิน_นาที", "comfort_score",
                                  "ถนนที่ผ่าน", "ดวงอาทิตย์")),
         "ส่ง %d ฟิลด์ให้โมเดล" % len(facts))

    # ตัวกันคำต้องแยกคำปฏิเสธออกจากคำกล่าวอ้าง
    from comfort_router.scoring import assert_wording_safe as _aws  # noqa: PLC0415
    wording_cases = [("ระบบไม่รับประกันความปลอดภัย", True),
                     ("ไม่ใช่เส้นทางที่ปลอดภัยที่สุด", True),
                     ("เส้นทางนี้ปลอดภัยที่สุดในย่าน", False),
                     ("This is the safest route", False),
                     ("We do not guarantee safety", True)]
    wrong = []
    for text, should_pass in wording_cases:
        try:
            _aws(text)
            got = True
        except AssertionError:
            got = False
        if got != should_pass:
            wrong.append(text[:28])
    gate("G2h", "ตัวกันคำแยกคำปฏิเสธออกจากคำกล่าวอ้างได้",
         not wrong, "ผิด %d/%d เคส %s"
         % (len(wrong), len(wording_cases), wrong or ""))

    # ---- G2i-G2k ตัวเชื่อมโมเดลจริง --------------------------------------
    from comfort_router import llm as L  # noqa: PLC0415

    # โมเดลมักห่อ JSON ด้วย fence หรือเขียนคำอธิบายนำหน้า แม้จะสั่งว่าอย่าทำ
    parse_cases = [
        '{"a": 1}',
        '```json\n{"a": 1}\n```',
        '```\n{"a": 1}\n```',
        'นี่คือผลวิเคราะห์\n{"a": 1}\nหวังว่าเป็นประโยชน์',
        '{"note": "ข้อความมี } อยู่ข้างใน", "a": 1}',
    ]
    failed_parse = []
    for raw in parse_cases:
        try:
            if L.extract_json(raw).get("a") != 1:
                failed_parse.append(raw[:24])
        except L.LLMError:
            failed_parse.append(raw[:24])
    gate("G2i", "ดึง JSON ออกจากคำตอบโมเดลได้ทุกรูปแบบที่พบบ่อย",
         not failed_parse, "พลาด %d/%d รูปแบบ %s"
         % (len(failed_parse), len(parse_cases), failed_parse or ""))

    rejected_ok = []
    for raw in ("", "ขอโทษครับ วิเคราะห์ไม่ได้", '{"a": 1', '{"a": }'):
        try:
            L.extract_json(raw)
            rejected_ok.append(repr(raw)[:20])
        except L.LLMError:
            pass
    gate("G2j", "คำตอบที่ใช้ไม่ได้ถูกปฏิเสธ เพื่อให้ fallback ทำงาน",
         not rejected_ok, "ไม่ปฏิเสธ: %s" % (rejected_ok or "ไม่มี"))

    # ไม่มี boto3 หรือ credential ต้อง fallback ไม่ใช่ล้ม
    caller = L.make_vision_caller(edge_id="E-TNA-01", period="night")
    try:
        _res, src = V.analyze(pack, "ไม่มีไฟล์นี้.jpg", call_api=caller,
                              fixture="night_dark_alley.json")
        ok_fb, detail = (src == "fixture"), "source=%s" % src
    except Exception as exc:  # noqa: BLE001
        ok_fb, detail = False, "ล้มแทนที่จะ fallback: %s" % exc
    rd = L.readiness()
    gate("G2k", "ต่อโมเดลไม่ได้แล้วระบบ fallback ไม่ล้ม",
         ok_fb, "%s · สถานะโมเดล: %s" % (detail, rd["note"]))

    # ---- G1g คะแนนของทุกเส้นทางเทียบกันได้ -------------------------------
    broken_hours = []
    for h in (8, 12, 16, 18, 20, 22):
        e2 = pack.copy_edges()
        apply_computed_shade(e2, pack.nodes, 2026, 11, 29, h)
        p, _i = auto_profile(pack, 2026, 11, 29, h)
        mix = p.get("score_mix")
        g2 = Graph(e2)
        pack.profiles["profiles"]["auto"] = p
        scores = {}
        for nm in ("auto", "fastest", "day_comfort", "night_experience"):
            rr = route(pack, g2, START, GOAL, nm, e2)
            route_scores(pack, rr, mix_override=mix)
            scores[nm] = rr.comfort_score
        pack.profiles["profiles"].pop("auto", None)
        if scores["auto"] < max(scores.values()):
            broken_hours.append("%02d:00 auto=%d best=%d"
                                % (h, scores["auto"], max(scores.values())))
    gate("G1g", "เส้นทางทุกเส้นถูกให้คะแนนด้วยสูตรเดียวกันของเวลานั้น "
                "และเส้นที่ระบบแนะนำไม่เคยแพ้",
         not broken_hours, "ช่วงที่ผิด: %s" % (broken_hours or "ไม่มี"))

    # ---- G4 ป้ายกำกับ mock ------------------------------------------------
    allowed = {"mock", "osm_derived", "pilot_assessed", "vision_derived"}
    bad_labels = []
    for name, key in (("nodes.csv", "data_label"), ("edges.csv", "data_label"),
                      ("edge_scores.csv", "data_label"), ("demo_pois.csv", "data_label"),
                      ("sponsor_candidates.csv", "data_label")):
        for r in read_rows(name):
            v = (r.get(key) or "").strip()
            if v not in allowed:
                bad_labels.append("%s:%s" % (name, v or "(ว่าง)"))
    gate("G4a", "ทุกแถวของข้อมูลมี data_label ที่ถูกต้อง",
         not bad_labels, "ผิด %d แถว %s" % (len(bad_labels), sorted(set(bad_labels))[:5]))

    n_mock = sum(1 for e in pack.edges.values() if e.get("score_data_label") == "mock")
    n_osm = pack.osm_derived_edge_count()
    n_pilot = sum(1 for e in pack.edges.values() if e.get("score_data_label") == "pilot_assessed")
    # G4b เดิมเช็กแค่ว่า "นับ mock ได้" ตอนนี้เช็กว่าป้ายตรงกับที่มาจริงของข้อมูลแต่ละแถว
    node_rows = dict((r["node_id"], r) for r in read_rows("nodes.csv"))
    edge_rows = dict((r["edge_id"], r) for r in read_rows("edges.csv"))
    score_rows = dict((r["edge_id"], r) for r in read_rows("edge_scores.csv"))
    untruthful = []
    for nid, r in node_rows.items():
        real = r.get("coord_source") == "osm"
        if r["data_label"] == "osm_derived" and not (real and r.get("osm_node_id")):
            untruthful.append("%s ป้าย osm_derived แต่ไม่มี osm_node_id/coord_source=osm" % nid)
        if r["data_label"] == "mock" and real:
            untruthful.append("%s พิกัดจาก OSM แต่ติดป้าย mock" % nid)
    for eid, r in edge_rows.items():
        sr = score_rows[eid]
        if r["data_label"] == "osm_derived" and not (r.get("geometry_source") == "osm"
                                                     and (r.get("geometry") or "").count(";") >= 1):
            untruthful.append("%s ป้าย osm_derived แต่ไม่มี geometry จาก OSM" % eid)
        if sr["data_label"] == "osm_derived" and "OSM" not in (sr.get("source") or ""):
            untruthful.append("%s คะแนนป้าย osm_derived แต่ source ไม่ระบุ OSM" % eid)
        if r["data_label"] == "mock" and r.get("geometry_source") == "osm":
            untruthful.append("%s geometry จาก OSM แต่ติดป้าย mock" % eid)
    gate("G4b", "ป้าย mock / osm_derived ตรงกับที่มาจริงของข้อมูล และ UI นับแยกได้",
         not untruthful and n_mock + n_osm + n_pilot <= n_edges,
         "คะแนน mock %d / osm_derived %d / pilot_assessed %d จาก %d segment %s"
         % (n_mock, n_osm, n_pilot, n_edges, untruthful[:3] or ""))
    if n_pilot == 0:
        gate("G4c", "มี segment ที่สำรวจจริง (pilot_assessed) อย่างน้อย 1 ช่วง",
             False, "ยังไม่ได้ลงสำรวจเลย osm_derived ไม่นับเป็นการสำรวจ - กรอก survey_template.csv",
             level="WARN")

    pois_no_hours = [p["poi_id"] for p in pack.pois.values()
                     if p["category"] not in ("transit",) and not p["opening_hours"]]
    gate("G4d", "POI ที่ต้องมีเวลาเปิดถูกกรอกแล้ว",
         not pois_no_hours,
         "ยังไม่มีเวลาเปิด %d จุด: %s" % (len(pois_no_hours), pois_no_hours[:6]),
         level="WARN")

    # ---- G11 Tourism: เวลาเปิดต้องเป็น mock ที่ติดป้าย และ planner ไม่หลุดกติกา ----
    from comfort_router import hours as HR  # noqa: PLC0415
    from comfort_router.server import DemoState  # noqa: PLC0415
    from comfort_router.tour import BANNED_WORDS  # noqa: PLC0415
    bad_h = []
    for r in read_rows("demo_pois.csv"):
        if not (r.get("opening_hours") or "").strip():
            bad_h.append("%s ว่าง" % r["poi_id"])
            continue
        try:
            HR.parse_hours(r["opening_hours"])
        except HR.HoursError:
            bad_h.append("%s อ่านไม่ได้" % r["poi_id"])
        # เวลาเปิดจาก OSM (source=osm) ติดป้าย osm_derived ได้ ที่เหลือต้องเป็น mock_estimate
        # แถวที่พิกัดมาจาก OSM แต่เวลาเปิดยังเป็นค่าจำลองใช้ label osm_derived ได้ โดย source ยังบอกว่า mock_estimate
        src, lab = r.get("opening_hours_source"), r.get("data_label")
        if not ((src == "mock_estimate" and lab in ("mock", "osm_derived"))
                or (src == "osm" and lab == "osm_derived")):
            bad_h.append("%s source/label ของเวลาเปิดไม่ตรงกัน (%s/%s)" % (r["poi_id"], src, lab))
    gate("G11a", "ฟิลด์เวลาเปิดของทุก POI อ่านได้และติดป้ายตรงที่มา (mock_estimate หรือ osm)",
         not bad_h, "ผิด: %s" % (bad_h or "ไม่มี"))

    ds = DemoState(PACK, os.path.join(ROOT, "web"))
    places = ds.places({"hour": "14", "weekday": "1"})["places"]
    def _want_label(p):
        return "osm_derived" if pack.pois[p["poi_id"]]["opening_hours_source"] == "osm" else "mock"
    gate("G11b", "/api/places คืนทุก POI พร้อมสถานะและป้ายที่มาของเวลาเปิด (mock หรือ osm_derived)",
         len(places) == len(pack.pois)
         and all(p["hours_label"] == _want_label(p) and p["status"] in
                 ("open", "closing_soon", "closed", "unknown") for p in places),
         "%d จุด" % len(places))

    tour_bad, closed_leak = [], []
    for hr, wd in ((14, 1), (19, 1), (10, 6), (3, 2)):
        for needs in ([], ["wheelchair"]):
            out = ds.tour({"hour": hr, "weekday": wd, "start": "P01", "needs": needs,
                           "interests": ["food"]})
            blob = json.dumps(out, ensure_ascii=False).lower()
            tour_bad += [w for w in BANNED_WORDS if w in blob]
            if out["source"] != "template":
                tour_bad.append("template path ติดป้ายผิด")
            for st in out["itinerary"]["stops"]:
                if st["status_at_arrival"] == "closed":
                    closed_leak.append((hr, wd, st["poi_id"]))
    gate("G11c", "Tour Planner (template) ไม่มีคำต้องห้ามและไม่มี POI ที่ปิดในแผน",
         not tour_bad and not closed_leak,
         "คำต้องห้าม %s ปิดแต่อยู่ในแผน %s" % (tour_bad[:3] or "ไม่มี", closed_leak[:3] or "ไม่มี"))

    acc_rows = read_rows("edge_scores.csv")
    # accessibility: kerb/กว้าง/พื้นผิว ยังเป็น mock ทุกแถว (acc_data_label=mock)
    # has_steps มาจาก OSM (highway=steps) ถ้า acc_source ระบุ osm_has_steps ต้องสอดคล้องกับค่าจริง
    acc_bad = []
    for r in acc_rows:
        src = r.get("acc_source") or ""
        steps_in_src = "highway=steps" in src
        if r.get("acc_data_label") != "mock" or not src.startswith("mock_estimate") \
                or r.get("has_steps") not in ("0", "1"):
            acc_bad.append(r["edge_id"])
        elif "osm_has_steps" in src and steps_in_src != (r["has_steps"] == "1"):
            acc_bad.append(r["edge_id"])
    gate("G4e", "ค่า accessibility ติดป้าย mock (mock_estimate) ไม่อ้างว่าสำรวจจริง และ has_steps ตรงกับ OSM ที่ระบุ",
         not acc_bad and bool(acc_rows), "แถวที่ผิด %s" % (acc_bad[:5] or "ไม่มี"))
    # ---- G5 attribution ---------------------------------------------------
    attr_path = os.path.join(PACK, "ATTRIBUTION.md")
    attr_text = ""
    if os.path.exists(attr_path):
        with io.open(attr_path, encoding="utf-8") as f:
            attr_text = f.read()
    gate("G5a", "มีไฟล์ ATTRIBUTION.md และอ้าง OpenStreetMap",
         "OpenStreetMap contributors" in attr_text)

    photos = read_rows("photo_manifest.csv")
    pending = [p["photo_id"] for p in photos if p.get("status") != "ready"]
    no_attr = [p["photo_id"] for p in photos
               if p.get("status") == "ready" and not (p.get("attribution_text") or "").strip()]
    gate("G5b", "ภาพที่ขึ้น demo ทุกภาพมี attribution",
         not no_attr, "ภาพ ready ที่ยังไม่มี attribution: %s" % (no_attr or "ไม่มี"))
    gate("G5c", "ภาพถนน 10-12 ภาพพร้อมใช้งาน",
         not pending,
         "ยังไม่พร้อม %d/%d ภาพ: %s" % (len(pending), len(photos), pending[:6]),
         level="WARN")

    bad_photo_edges = [p["photo_id"] for p in photos
                       if p.get("edge_id") not in pack.edges]
    gate("G5d", "ทุกภาพผูกกับ edge_id ที่มีอยู่จริง",
         not bad_photo_edges, "ผูกผิด: %s" % (bad_photo_edges or "ไม่มี"))

    # ---- G6 ทำงานจาก cache ไม่เรียกเน็ต ----------------------------------
    # server.py เป็น local HTTP server ที่ bind 127.0.0.1 ไม่ใช่การเรียกออกนอกเครื่อง
    # จึงยกเว้นไว้ ส่วนที่เหลือคือ core engine ต้องสะอาดจริง
    offenders = []
    for dirpath, _dirs, files in os.walk(os.path.join(ROOT, "src")):
        for fn in files:
            if not fn.endswith(".py") or fn == "server.py":
                continue
            with io.open(os.path.join(dirpath, fn), encoding="utf-8") as f:
                body = f.read()
            for needle in ("overpass", "requests.get", "urllib.request",
                           "urlopen", "http://", "https://", "nominatim", "socket."):
                if needle in body:
                    offenders.append("%s -> %s" % (fn, needle))
    gate("G6a", "core engine ไม่มีการเรียกเน็ตหรือ OSM/Overpass ตอน runtime",
         not offenders, "พบ: %s (ยกเว้น server.py ที่ bind 127.0.0.1)"
         % (offenders or "ไม่มี"))

    # ---- G9 endpoint AI (/api/ask, /api/vision/upload) ทดสอบด้วย caller ปลอม ไม่ใช้เน็ต ----
    import subprocess  # noqa: PLC0415
    t = subprocess.run([sys.executable, os.path.join(HERE, "test_api.py")],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, timeout=300)
    gate("G9a", "tools/test_api.py ผ่านทุกข้อ (ask, vision upload, fallback)",
         t.returncode == 0, "exit %d  %s" % (t.returncode, t.stdout.strip()[-200:]))

    required_files = ["nodes.csv", "edges.csv", "edge_scores.csv", "demo_pois.csv",
                      "sponsor_candidates.csv", "profiles.json", "vision_schema.json",
                      "photo_manifest.csv", "ATTRIBUTION.md"]
    missing = [f for f in required_files if not os.path.exists(os.path.join(PACK, f))]
    gate("G6b", "ไฟล์ demo pack ครบใน repo", not missing, "ขาด: %s" % (missing or "ไม่มี"))

    # ---- G7 ถ้อยคำ -------------------------------------------------------
    texts = []
    for name in ("day_comfort", "night_experience"):
        texts.append(route_reason(routes["fastest"], routes[name]))
    for prof in ("day_comfort", "night_experience"):
        for e in select_stops(pack, g, START, GOAL, prof)["all"]:
            texts.append(e.get("user_facing_text", ""))
    hits = []
    for t in texts:
        for p in FORBIDDEN_PHRASES:
            if p.lower() in t.lower():
                hits.append((p, t))
    gate("G7a", "ข้อความที่ผู้ใช้เห็นไม่มีคำว่าปลอดภัยที่สุดหรือการรับประกัน",
         not hits, "พบ %s" % (hits[:3] or "ไม่มี"))

    # ---- G8 consent ------------------------------------------------------
    not_granted = [s["sponsor_id"] for s in pack.sponsors.values()
                   if s["consent_status"] != "granted"]
    gate("G8a", "ร้านที่จะขึ้นป้าย Sponsored ได้รับ consent แล้ว",
         not not_granted,
         "ยังไม่ได้ consent %s - บนเวทีต้องใช้ชื่อสมมติหรือปิดป้าย" % (not_granted or "ไม่มี"),
         level="WARN")

    # ---- สรุป -------------------------------------------------------------
    print()
    fails = [r for r in results if not r["ok"] and r["level"] == "FAIL"]
    warns = [r for r in results if not r["ok"] and r["level"] == "WARN"]
    for r in results:
        if r["ok"]:
            mark = "  OK  "
        elif r["level"] == "WARN":
            mark = " WARN "
        else:
            mark = " FAIL "
        print("[%s] %-6s %s" % (mark, r["id"], r["title"]))
        if r["detail"]:
            print("              %s" % r["detail"])

    print()
    print("=" * 78)
    print("ผ่าน %d / ไม่ผ่าน %d / ต้องมีคนทำ %d"
          % (len(results) - len(fails) - len(warns), len(fails), len(warns)))
    if fails:
        print("ยังขึ้นเวทีไม่ได้ ต้องแก้ FAIL ให้หมดก่อน")
    elif warns:
        print("โค้ดพร้อมแล้ว เหลืองานที่ต้องมีคนทำตามรายการ WARN")
    else:
        print("ผ่านทุก gate พร้อมขึ้นเวที")
    print("=" * 78)

    with open(os.path.join(ROOT, "gate_report.json"), "w", encoding="utf-8") as f:
        json.dump({"results": results,
                   "fail": len(fails), "warn": len(warns)}, f,
                  ensure_ascii=False, indent=2)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
