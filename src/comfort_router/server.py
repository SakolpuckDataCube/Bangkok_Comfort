# -*- coding: utf-8 -*-
"""HTTP server สำหรับ demo ใช้ stdlib ล้วน ไม่ต้อง pip install

    python3 serve.py          แล้วเปิด http://127.0.0.1:8000

API
    GET  /api/pack                      โครงข่ายถนนและ POI สำหรับวาดแผนที่
    GET  /api/routes?hour=14            4 เส้นทาง + sponsored stop + ข้อมูลดวงอาทิตย์
    POST /api/vision  {"fixture": "..."} หรือ {"payload": {...}}
    POST /api/reset                     ล้างผล vision ทั้งหมด
    POST /api/ask {"text": "..."}       AI แปลงคำขอภาษาไทย แล้วคืนเส้นทาง
    POST /api/vision/upload {...}       อัปโหลดภาพให้ Vision AI อ่าน
    GET  /api/status                    บอกว่า AI ตัวไหนต่ออยู่จริง
    GET  /api/places?hour=14&weekday=1  POI ทุกจุดพร้อมสถานะเปิด/ปิด (เวลาเปิดเป็น mock)
    GET  /api/reference/sidewalk        ข้อมูลเปิด กทม. มอเตอร์ไซค์บนทางเท้า (open_data)
    POST /api/tour {...}                AI Tour Planner วางโปรแกรมเดินเที่ยว
    POST /api/tour/replan {...}         วางแผนส่วนที่เหลือใหม่ (closed / too_hot / late)
สัญญาละเอียดดู docs/API_CONTRACT.md

การประกอบคะแนนของ edge ในแต่ละ request ทำตามลำดับนี้
    1. คะแนนตั้งต้นจาก edge_scores.csv
    2. ร่มเงาคำนวณใหม่จากตำแหน่งดวงอาทิตย์ที่ชั่วโมงนั้น (sunshade)
    3. ผล Vision ทับลงบนสุด ฟิลด์ที่ Vision อ่านจากภาพจริงชนะการคำนวณ

ผล Vision เก็บเป็น list ในหน่วยความจำของ process เดียว พอสำหรับ demo
ถ้าขึ้น production ต้องย้ายไปเก็บเป็น session จริง
"""

import base64
import binascii
import json
import os
import posixpath
import sys
import tempfile
import traceback
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from .data import load_demo_pack, access_dict
from .graph import Graph
from .weather import WeatherService
from .router import (route, nearest_transit, route_cost_breakdown, NoStepFreeRoute,
                     rest_summary, segment_info)
from .scoring import route_scores, route_reason, comfort_score
from .sponsor import select_stops
from .sunshade import apply_computed_shade, auto_profile
from . import vision as V
from . import assistant
from . import tour
from .sidewalk_ref import load_sidewalk_ref, load_footbridges

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
UPLOAD_EXTS = (".jpg", ".jpeg", ".png", ".webp")
# fixture สำรองเมื่อ Vision API ใช้ไม่ได้ เลือกตามช่วงเวลา
FALLBACK_FIXTURE = {"day": "day_awning_removed.json",
                    "night": "night_dark_alley.json"}


class BadRequest(ValueError):
    """input จากผู้ใช้ใช้ไม่ได้ ตอบ 400"""


class TooLarge(Exception):
    """body ใหญ่เกินกำหนด ตอบ 413"""


MAX_ASK_BYTES = 16 * 1024
MAX_JSON_BYTES = MAX_UPLOAD_BYTES * 4 // 3 + 4096
GENERIC_500 = "ระบบขัดข้อง ลองใหม่อีกครั้ง"
NAMED_PROFILES = ("fastest", "day_comfort", "night_experience", "step_free_gentle",
                  "step_free", "senior")
IMPACT_PROFILES = ("step_free", "step_free_gentle", "senior")
STEP_FREE_WORDING = "รายงานว่าไม่มีขั้นบันได (ข้อมูลจำลอง)"
# ความเร็วเดินที่รับได้ (เมตร/วินาที) นอกช่วงนี้ตอบ 400
SPEED_MIN, SPEED_MAX = 0.3, 2.0


def parse_speed(v):
    """แปลง speed จากผู้ใช้ คืน float หรือ None (ใช้ค่าเริ่มต้นของ pack)"""
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        raise BadRequest("speed ต้องเป็นตัวเลข")
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise BadRequest("speed ต้องเป็นตัวเลข")
    if not SPEED_MIN <= f <= SPEED_MAX:
        raise BadRequest("speed ต้องอยู่ระหว่าง %g-%g เมตร/วินาที" % (SPEED_MIN, SPEED_MAX))
    return f


def parse_flag(v):
    return v in (True, 1, "1", "true")
MIME = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
    ".txt": "text/plain; charset=utf-8"}


class DemoState(object):
    def __init__(self, pack_dir, web_dir, start="N01", goal="N21",
                 date=(2026, 11, 29), tz_hours=7.0):
        self.pack = load_demo_pack(pack_dir)
        self.web_dir = web_dir
        self.start = start
        self.goal = goal
        self.date = date
        self.tz_hours = tz_hours
        # ตั้งเป็นฟังก์ชันเรียก LLM จริงเมื่อพร้อม รับ prompt คืน dict
        # ปล่อย None ไว้ ระบบจะใช้ template และบอก source ตามความจริง
        self.call_llm = None
        # ฟังก์ชัน (edge_id, period) -> caller สำหรับอ่านภาพ ปล่อย None = ใช้ fixture
        self.make_vision_caller = None
        # อากาศตอนนี้จาก Open-Meteo ที่กึ่งกลางพื้นที่นำร่อง (เรียกเน็ตเมื่อมีคนขอ /api/weather เท่านั้น)
        lats = [n["lat"] for n in self.pack.nodes.values()]
        lons = [n["lon"] for n in self.pack.nodes.values()]
        self.weather = WeatherService((min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2)
        self.reset()

    def reset(self):
        self.vision_results = []
        self.vision_log = []

    # -- การประกอบคะแนน ---------------------------------------------------
    def working_edges(self, hour, minute=0):
        """คืน (edges, shade_info, vision_diffs) ของชั่วโมงที่ขอ"""
        y, m, d = self.date
        edges = self.pack.copy_edges()

        # Vision ก่อน เพื่อให้ vision_fields ถูกตั้งไว้แล้วตอนคำนวณร่มเงา
        diffs = []
        for res in self.vision_results:
            try:
                diffs.append(V.apply_vision(edges, res))
            except V.VisionError as exc:
                diffs.append({"edge_id": res.edge_id, "applied": False,
                              "reason": str(exc), "changes": []})

        shade_info = apply_computed_shade(edges, self.pack.nodes, y, m, d,
                                          hour, minute, self.tz_hours)
        return edges, shade_info, diffs

    def routes_payload(self, hour, minute=0, start=None, goal=None,
                       speed=None, easy=False):
        pack = self.pack
        y, m, d = self.date
        # ผู้ใช้เลือกต้นทางปลายทางได้จริง ไม่ใช่ฮาร์ดโค้ด
        start = start or self.start
        goal = goal or self.goal
        if start not in pack.nodes or goal not in pack.nodes:
            raise ValueError("ไม่รู้จัก node %s หรือ %s" % (start, goal))
        if start == goal:
            raise ValueError("จุดเริ่มต้นกับจุดหมายเป็นที่เดียวกัน")
        edges, shade_info, diffs = self.working_edges(hour, minute)
        graph = Graph(edges)
        auto_prof, sun = auto_profile(pack, y, m, d, hour, minute,
                                      self.tz_hours, start)
        recommended = "auto"
        user_speed = parse_speed(speed)
        speed = user_speed or pack.walk_speed_mps

        # ทุกเส้นทางที่โชว์เคียงกันต้องถูกให้คะแนนด้วยสูตรเดียวกันของเวลานั้น
        # ไม่งั้นตัวเลข Comfort ของคนละเส้นเทียบกันไม่ได้
        time_mix = auto_prof.get("score_mix")

        out = []
        base = None
        for name in NAMED_PROFILES:
            try:
                if name == "senior":
                    # ความร้อนมีน้ำหนักมากขึ้นตอนกลางวัน ตามมุมดวงอาทิตย์
                    sp = dict(pack.profile("senior"))
                    sp["weights"] = dict(sp["weights"])
                    sp["weights"]["shade"] = round(
                        sp["weights"]["shade"] * sun["daylight_blend"], 3)
                    r = _route_with_profile(pack, graph, start, goal,
                                            "senior", sp, edges)
                else:
                    r = route(pack, graph, start, goal, name, edges)
            except NoStepFreeRoute as exc:
                out.append(self._blocked_entry(name, exc.blocking, edges))
                continue
            r_speed = user_speed or pack.profile(name).get("walk_speed_mps") or speed
            r.duration_s = r.length_m / r_speed
            route_scores(pack, r, mix_override=time_mix)
            _, mins = nearest_transit(pack, graph, goal, edges)
            r.transit_access_min = mins
            if name == "fastest":
                base = r
            dd = r.to_dict()
            dd["reason"] = (route_reason(base, r) if name != "fastest"
                            else "เส้นทางที่ใช้เวลาน้อยที่สุด ไม่คิดคะแนนความสบาย")
            dd["expensive_segments"] = route_cost_breakdown(pack, r, edges)[:3]
            dd["recommended"] = False
            if pack.profile(name).get("warning_th"):
                dd["warning"] = pack.profile(name)["warning_th"]
            self._add_access(dd, r, base, r_speed, name in IMPACT_PROFILES)
            if name == "senior":
                dd["walk_speed_mps"] = r_speed
            out.append(dd)

        # เส้นทาง "ตามเวลาจริง" น้ำหนักเลื่อนตามมุมดวงอาทิตย์
        ra = _route_with_profile(pack, graph, start, goal,
                                 "auto", auto_prof, edges)
        ra.duration_s = ra.length_m / speed
        route_scores(pack, ra, mix_override=time_mix)
        _, mins = nearest_transit(pack, graph, goal, edges)
        ra.transit_access_min = mins
        da = ra.to_dict()
        da["reason"] = route_reason(base, ra)
        da["expensive_segments"] = route_cost_breakdown(pack, ra, edges)[:3]
        da["recommended"] = True
        self._add_access(da, ra, base, speed, False)
        da["label_th"] = auto_prof["label_th"]
        da["label_en"] = auto_prof["label_en"]
        out.insert(0, da)

        # ฟีเจอร์ AI ตัวที่สอง อธิบายเส้นทางที่แนะนำเป็นภาษาคน
        # call_llm ฉีดเข้ามาตรงนี้เมื่อต่อโมเดลจริง ตอนนี้ fallback เป็น template
        try:
            da["assistant"] = assistant.explain(
                pack, ra, sun=sun, baseline=base,
                vision_log=self.vision_log, call_llm=self.call_llm,
                style="easy" if parse_flag(easy) else None)
        except Exception as exc:  # noqa: BLE001
            da["assistant"] = {"source": "error", "explanation": "",
                               "highlights": [], "caveats": [],
                               "error": "อธิบายเส้นทางไม่ได้ตอนนี้"}
            sys.stderr.write("[assistant error] %r\n" % (exc,))

        stops = select_stops(pack, graph, start, goal,
                             "night_experience" if sun["daylight_blend"] < 0.4
                             else "day_comfort", edges)

        return {
            "hour": hour,
            "date": "%04d-%02d-%02d" % (y, m, d),
            "recommended_profile": recommended,
            "sun": sun,
            "shade": shade_info,
            "start": {"node": start, "name": pack.node_name(start)},
            "goal": {"node": goal, "name": pack.node_name(goal)},
            "routes": out,
            "walk_speed_mps": speed,
            "easy": parse_flag(easy),
            "sponsored": stops,
            "vision_log": self.vision_log,
            "flagged_edges": [e["edge_id"] for e in edges.values()
                              if e.get("vision_applied")],
            "data_labels": {
                "mock_edges": sum(1 for e in edges.values()
                                  if e.get("score_data_label") == "mock"),
                "total_edges": len(edges),
                "vision_edges": sum(1 for e in edges.values()
                                    if e.get("vision_applied")),
                "computed_shade_edges": shade_info["edges_updated"],
            },
            "attribution": "© OpenStreetMap contributors",
        }

    @staticmethod
    def _add_access(dd, r, base, speed, impact):
        """ฟิลด์ accessibility ของ route (ข้อมูลจำลอง) ดู docs/API_CONTRACT.md"""
        on = set(r.edge_ids)
        step_ids = [e for e in r.edge_ids if r.edges[r.edge_ids.index(e)].get("has_steps")]
        base_steps = [e for e, ed in zip(base.edge_ids, base.edges) if ed.get("has_steps")]
        avoided = len([e for e in base_steps if e not in on])
        extra = round((r.length_m - base.length_m) / speed / 60.0, 1)
        dd["status"] = "ok"
        dd["steps_avoided"] = avoided
        dd["step_edges_on_route"] = step_ids
        dd["extra_minutes_vs_fastest"] = extra
        dd["rest_points"] = rest_summary(r)
        dd["segments"] = [segment_info(e) for e in r.edges]
        if impact:
            bits = []
            if avoided:
                bits.append("เลี่ยงขั้นบันได %d จุด · %s ·" % (avoided, STEP_FREE_WORDING))
            else:
                bits.append("เส้นทางนี้ไม่มีช่วงที่เลี่ยงขั้นบันไดเพิ่มจากเส้นเร็วที่สุด")
            if extra >= 0.5:
                bits.append("เดินนานขึ้น %d นาที" % int(round(extra)))
            elif extra <= -0.5:
                bits.append("เดินสั้นลง %d นาที" % int(round(-extra)))
            else:
                bits.append("ใช้เวลาใกล้เคียงกัน")
            dd["impact_th"] = " ".join(bits)

    def _blocked_entry(self, name, blocking, edges):
        pack = self.pack
        prof = pack.profile(name)
        be = []
        for eid in blocking:
            e = edges[eid]
            be.append({"edge_id": eid, "street_th": e["street_name_th"],
                       "from_node": e["from_node"], "to_node": e["to_node"],
                       "from_name": pack.node_name(e["from_node"]),
                       "to_name": pack.node_name(e["to_node"]),
                       "has_steps": True})
        where = ", ".join("%s (%s → %s)" % (b["street_th"], b["from_name"], b["to_name"])
                          for b in be)
        return {
            "profile": name, "label_th": prof.get("label_th", name),
            "label_en": prof.get("label_en", name), "status": "blocked",
            "nodes": [], "edge_ids": [], "segments": [], "scores": {},
            "streets": [], "notes": [], "recommended": False,
            "blocking_edges": be,
            "message_th": "ไม่พบเส้นทางที่%s ช่วงที่ติด: %s" % (STEP_FREE_WORDING, where),
        }

    def status_payload(self):
        from . import llm  # noqa: PLC0415 - แค่อ่านชื่อโมเดล ไม่เรียกเน็ต
        return {"ai": {
            "assistant": self.call_llm is not None,
            "vision": self.make_vision_caller is not None,
            "text_model": llm.DEFAULT_TEXT_MODEL,
            "vision_model": llm.DEFAULT_VISION_MODEL,
            "note": ("ต่อโมเดลจริงอยู่" if self.call_llm or self.make_vision_caller
                     else "ไม่ได้ต่อโมเดล ระบบใช้ template และ fixture"),
        }}

    def places(self, q):
        try:
            return tour.places_payload(self, q.get("hour"), q.get("minute"), q.get("weekday"))
        except tour.TourError as exc:
            raise BadRequest(str(exc))

    def tour(self, b):
        try:
            return tour.plan_tour(self, b)
        except tour.TourError as exc:
            raise BadRequest(str(exc))

    def replan(self, b):
        try:
            return tour.replan_tour(self, b)
        except tour.TourError as exc:
            raise BadRequest(str(exc))

    def ask(self, text, speed=None, easy=False):
        """POST /api/ask"""
        try:
            parsed, source, reason = assistant.parse_request(
                self.pack, text, self.call_llm)
        except assistant.RequestParseError as exc:
            raise BadRequest(str(exc))
        pois = self.pack.pois
        sp, gp = pois[parsed["start_poi"]], pois[parsed["goal_poi"]]
        try:
            routes = self.routes_payload(parsed["hour"], start=sp["nearest_node"],
                                         goal=gp["nearest_node"],
                                       speed=speed, easy=easy)
        except BadRequest:
            raise
        except ValueError as exc:
            raise BadRequest(str(exc))
        return {
            "source": source,
            "fallback_reason": reason,
            "parsed": {
                "start": {"poi_id": sp["poi_id"], "name_th": sp["name_th"],
                          "node": sp["nearest_node"]},
                "goal": {"poi_id": gp["poi_id"], "name_th": gp["name_th"],
                         "node": gp["nearest_node"]},
                "hour": parsed["hour"],
                "interests": parsed["interests"],
            },
            "notice": parsed.get("notice"),
            "explanation": routes["routes"][0].get("assistant", {}).get("explanation", ""),
            "routes": routes,
        }

    def upload_vision(self, b):
        """POST /api/vision/upload"""
        if not isinstance(b, dict):
            raise BadRequest("body ต้องเป็น object")
        edge_id, period = b.get("edge_id"), b.get("period")
        if edge_id not in self.pack.edges:
            raise BadRequest("ไม่รู้จัก edge_id %r" % (edge_id,))
        if period not in ("day", "night"):
            raise BadRequest("period ต้องเป็น day หรือ night")
        name = b.get("filename")
        ext = os.path.splitext(name)[1].lower() if isinstance(name, str) else ""
        if ext not in UPLOAD_EXTS:
            raise BadRequest("รองรับเฉพาะไฟล์ jpg, jpeg, png, webp")
        data = b.get("image_base64")
        if not isinstance(data, str) or not data:
            raise BadRequest("ไม่มี image_base64")
        if data.startswith("data:") and "," in data[:100]:
            data = data.split(",", 1)[1]
        if len(data) > MAX_UPLOAD_BYTES * 4 // 3 + 16:
            raise BadRequest("ภาพใหญ่เกิน 5 MB")
        try:
            raw = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError):
            raise BadRequest("image_base64 ไม่ใช่ base64 ที่ถูกต้อง")
        if not raw:
            raise BadRequest("ภาพว่าง")
        if len(raw) > MAX_UPLOAD_BYTES:
            raise BadRequest("ภาพใหญ่เกิน 5 MB")
        hour = b.get("hour")
        if hour is not None and (isinstance(hour, bool) or not isinstance(hour, int)
                                 or not 0 <= hour <= 23):
            raise BadRequest("hour ต้องเป็นจำนวนเต็ม 0-23")

        result, source, note = None, "fixture", ""
        if self.make_vision_caller is None:
            note = "ไม่ได้ต่อ Vision API ผลนี้มาจาก fixture ไม่ได้อ่านจากภาพที่อัปโหลด"
        else:
            tmp = None
            try:
                fd, tmp = tempfile.mkstemp(suffix=ext)
                with os.fdopen(fd, "wb") as f:
                    f.write(raw)
                caller = self.make_vision_caller(edge_id, period)
                # ไม่ส่ง fixture เข้า analyze เพื่อให้ได้เหตุผลที่พังจริงมาใส่ note
                result, source = V.analyze(self.pack, tmp, call_api=caller)
            except Exception as exc:  # noqa: BLE001
                note = "Vision API ใช้ไม่ได้ (%s) ผลนี้มาจาก fixture" % exc
            finally:
                if tmp and os.path.exists(tmp):
                    os.remove(tmp)
        if result is None:
            source = "fixture"
            result = V.load_fixture(self.pack, FALLBACK_FIXTURE[period])
            note += " (edge_id ของ fixture คือ %s)" % result.edge_id
        entry = self.apply_vision(result=result, source=source, hour=hour,
                                  start=b.get("start"), goal=b.get("goal"))
        out = dict(entry)
        out["note"] = note
        ev_hour = entry["hour_evaluated"]
        out["routes"] = self.routes_payload(ev_hour, start=b.get("start"),
                                            goal=b.get("goal"))
        return out

    def pack_payload(self):
        pack = self.pack
        return {
            "nodes": [
                {"id": n["node_id"], "name_th": n["name_th"], "name_en": n["name_en"],
                 "lat": n["lat"], "lon": n["lon"], "transit": n["is_transit_entrance"],
                 "coord_source": n.get("coord_source", "")}
                for n in pack.nodes.values()
            ],
            "edges": [
                {"id": e["edge_id"], "from": e["from_node"], "to": e["to_node"],
                 "street_th": e["street_name_th"], "kind": e["kind"],
                 "length_m": e["length_m"], "h_over_w": e["h_over_w"],
                 "awning_cover": e["awning_cover"],
                 "obstruction_score": e["obstruction_score"],
                 "walkability_score": e["walkability_score"],
                 "access": access_dict(e),
                 # [[lat, lon], ...] จาก from ไป to ตามทางเดินจริงใน OSM
                 "geometry": pack.edge_coords(e["edge_id"]),
                 "geometry_source": e.get("geometry_source", "")}
                for e in pack.edges.values()
            ],
            "pois": [
                {"id": p["poi_id"], "name_th": p["name_th"], "category": p["category"],
                 "node": p["nearest_node"], "label": p["data_label"],
                 "rest_point": p.get("rest_point", "")}
                for p in pack.pois.values()
            ],
            "fixtures": sorted(
                f for f in os.listdir(os.path.join(pack.pack_dir, "vision_fixtures"))
                if f.endswith(".json")),
        }

    def apply_vision(self, fixture=None, payload=None, hour=None,
                     start=None, goal=None, result=None, source=None):
        pack = self.pack
        y, m, d = self.date
        start = start or self.start
        goal = goal or self.goal
        if result is not None:
            source = source or "api"
        elif payload is not None:
            result = V.validate_vision(payload, set(pack.edges.keys()))
            source = "api"
        else:
            if not isinstance(fixture, str) or not fixture or "/" in fixture or "\\" in fixture:
                raise BadRequest("ต้องระบุ fixture (ชื่อไฟล์) หรือ payload")
            try:
                result = V.load_fixture(pack, fixture)
            except (IOError, OSError):
                raise BadRequest("ไม่พบ fixture ที่ระบุ")
            source = "fixture"

        if hour is None:
            hour = 20 if result.captured_period == "night" else 14

        # เส้นทางก่อนรับภาพ
        edges_before, _, _ = self.working_edges(hour)
        prof_before, _ = auto_profile(pack, y, m, d, hour, 0, self.tz_hours, start)
        g_before = Graph(edges_before)
        before = _route_with_profile(pack, g_before, start, goal,
                                     "auto", prof_before, edges_before)
        route_scores(pack, before)

        # รับภาพแล้วคิดใหม่
        self.vision_results.append(result)
        edges_after, shade_info, diffs = self.working_edges(hour)
        g_after = Graph(edges_after)
        after = _route_with_profile(pack, g_after, start, goal,
                                    "auto", prof_before, edges_after)
        route_scores(pack, after)

        mix = pack.profiles.get("comfort_score_mix", {})
        stale = comfort_score([edges_after[e] for e in before.edge_ids], "auto", mix)
        diff = next((d for d in diffs if d["edge_id"] == result.edge_id),
                    {"applied": False, "changes": [], "edge_id": result.edge_id})

        sf_before = self._step_free_sig(g_before, edges_before, start, goal)
        sf_after = self._step_free_sig(g_after, edges_after, start, goal)
        entry = {
            "source": source,
            "edge_id": result.edge_id,
            "photo_id": result.photo_id,
            "period": result.captured_period,
            "hour_evaluated": hour,
            "confidence": result.confidence,
            "model": result.model,
            "observations": result.observations,
            "diff": diff,
            "rerouted": after.signature() != before.signature(),
            "access_changes": diff.get("access_changes", []),
            "step_free_rerouted": sf_before != sf_after,
            "comfort_before": before.comfort_score,
            "comfort_if_unchanged": stale,
            "comfort_after_reroute": after.comfort_score,
            "minutes_before": round(before.duration_min, 1),
            "minutes_after": round(after.duration_min, 1),
            "raw": result.raw,
        }
        self.vision_log.append(entry)
        return entry


def _step_free_sig(self, graph, edges, start, goal):
    """เส้นทาง step_free เป็น tuple ของ node หรือ "blocked" ใช้เทียบก่อน/หลัง Vision"""
    try:
        return route(self.pack, graph, start, goal, "step_free", edges).signature()
    except NoStepFreeRoute:
        return "blocked"


DemoState._step_free_sig = _step_free_sig


def _route_with_profile(pack, graph, start, goal, name, profile, edges):
    """route() อ่าน profile จาก pack ไฟล์นี้ต้องใช้ profile ที่สร้างสด

    จึงยัด profile ชั่วคราวเข้า pack แล้วถอดออก ทำแบบนี้เพราะ demo เป็น
    single process ถ้าขึ้น production ควรเปลี่ยน route() ให้รับ profile ตรง ๆ
    """
    had_p = pack.profiles["profiles"].get(name)
    pack.profiles.setdefault("comfort_score_mix", {})
    had_m = pack.profiles["comfort_score_mix"].get(name)
    pack.profiles["profiles"][name] = profile
    # สูตรคะแนนของ auto ไล่ตามดวงอาทิตย์เหมือนน้ำหนัก มาจาก auto_profile()
    pack.profiles["comfort_score_mix"][name] = profile.get("score_mix") or {
        "shade_score_day": 0.30, "lighting_score_night": 0.25,
        "activity_score_night": 0.20, "inv_obstruction_score": 0.15,
        "walkability_score": 0.10,
    }
    try:
        return route(pack, graph, start, goal, name, edges)
    finally:
        # คืนค่าเดิม (profile ชื่อจริงอย่าง senior ต้องไม่หายไป)
        if had_p is None:
            pack.profiles["profiles"].pop(name, None)
        else:
            pack.profiles["profiles"][name] = had_p
        if had_m is not None:
            pack.profiles["comfort_score_mix"][name] = had_m


def make_handler(state):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _body(self, limit=MAX_JSON_BYTES):
            """อ่าน JSON object จาก body ตรวจขนาดจาก Content-Length ก่อนอ่าน"""
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                raise BadRequest("Content-Length ไม่ถูกต้อง")
            if n < 0:
                raise BadRequest("Content-Length ไม่ถูกต้อง")
            if n > limit:
                # ตัดสินจาก header ก่อน ไม่เก็บ body ไว้ แต่ทิ้งข้อมูลที่ client กำลังส่ง
                # (ไม่เกิน 32 MB) เพื่อให้ client ได้รับ 413 แทน broken pipe
                # shortcut: เกิน 32 MB ปิดการเชื่อมต่อเลย ถ้าขึ้น production ให้ proxy จำกัดขนาด
                left = min(n, 32 * 1024 * 1024)
                while left > 0:
                    chunk = self.rfile.read(min(left, 65536))
                    if not chunk:
                        break
                    left -= len(chunk)
                self.close_connection = True
                raise TooLarge()
            try:
                b = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
            except ValueError:
                raise BadRequest("ข้อมูลที่ส่งมาไม่ใช่ JSON ที่ถูกต้อง")
            if not isinstance(b, dict):
                raise BadRequest("ข้อมูลที่ส่งมาต้องเป็น JSON แบบ object เช่น {\"text\": \"...\"}")
            return b

        def _server_error(self):
            # รายละเอียดอยู่ใน log ของ server เท่านั้น ไม่ส่งให้ client
            sys.stderr.write("[server error]\n" + traceback.format_exc())
            return self._json({"error": GENERIC_500}, 500)

        def _query(self):
            if "?" not in self.path:
                return {}
            q = {}
            for part in self.path.split("?", 1)[1].split("&"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    q[k] = v
            return q

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            try:
                if path == "/api/pack":
                    return self._json(state.pack_payload())
                if path == "/api/routes":
                    q = self._query()
                    return self._json(state.routes_payload(
                        int(q.get("hour", 14)),
                        start=q.get("start"), goal=q.get("goal"),
                        speed=q.get("speed"), easy=q.get("easy")))
                if path == "/api/status":
                    return self._json(state.status_payload())
                if path == "/api/weather":
                    return self._json(state.weather.current())
                if path == "/api/reference/sidewalk":
                    return self._json(load_sidewalk_ref(state.pack.pack_dir))
                if path == "/api/reference/footbridges":
                    try:
                        return self._json(load_footbridges(
                            state.pack.pack_dir, self._query().get("bbox", "default")))
                    except ValueError:
                        return self._json({"error": "bbox รองรับเฉพาะ default"}, 400)
                if path == "/api/places":
                    try:
                        return self._json(state.places(self._query()))
                    except BadRequest as exc:
                        return self._json({"error": str(exc)}, 400)
                if path.startswith("/api/"):
                    return self._json({"error": "ไม่รู้จัก endpoint"}, 404)
            except (BadRequest, ValueError):
                return self._json({"error": "พารามิเตอร์ไม่ถูกต้อง hour ต้องเป็นตัวเลข 0-23 "
                                   "start/goal ต้องเป็นรหัสจุดที่มีอยู่ speed ต้องอยู่ระหว่าง %g-%g"
                                   % (SPEED_MIN, SPEED_MAX)}, 400)
            except Exception:  # noqa: BLE001
                return self._server_error()
            return self._serve_static(path)

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            try:
                if path == "/api/vision":
                    b = self._body()
                    hour = b.get("hour")
                    return self._json(state.apply_vision(
                        fixture=b.get("fixture"), payload=b.get("payload"),
                        hour=int(hour) if hour is not None else None,
                        start=b.get("start"), goal=b.get("goal")))
                if path == "/api/reset":
                    self._body()
                    state.reset()
                    return self._json({"ok": True})
                if path == "/api/ask":
                    b = self._body(MAX_ASK_BYTES)
                    return self._json(state.ask(
                        b.get("text"), speed=b.get("speed"), easy=b.get("easy")))
                if path == "/api/tour":
                    return self._json(state.tour(self._body(MAX_ASK_BYTES)))
                if path == "/api/tour/replan":
                    return self._json(state.replan(self._body(MAX_JSON_BYTES)))
                if path == "/api/vision/upload":
                    return self._json(state.upload_vision(self._body()))
            except TooLarge:
                return self._json({"error": "ข้อมูลใหญ่เกินกำหนด (ภาพต้องไม่เกิน 5 MB)"
                                   if path == "/api/vision/upload"
                                   else "ข้อมูลใหญ่เกินกำหนด"}, 413)
            except BadRequest as exc:
                return self._json({"error": str(exc)}, 400)
            except V.VisionError as exc:
                return self._json({"error": "ข้อมูลผลอ่านภาพใช้ไม่ได้: %s" % exc}, 400)
            except ValueError:
                # input อื่นที่ผู้ใช้ส่งมาผิดรูปแบบ ไม่ส่งข้อความ Python ออกไป
                return self._json({"error": "คำขอใช้ไม่ได้ ตรวจรูปแบบข้อมูลที่ส่งอีกครั้ง"}, 400)
            except Exception:  # noqa: BLE001
                return self._server_error()
            return self._json({"error": "ไม่รู้จัก endpoint"}, 404)

        def _serve_static(self, path):
            rel = posixpath.normpath("/index.html" if path == "/" else path).lstrip("/")
            full = os.path.join(state.web_dir, rel)
            if not os.path.abspath(full).startswith(os.path.abspath(state.web_dir)):
                return self._json({"error": "ห้ามออกนอกโฟลเดอร์ web"}, 403)
            # โฟลเดอร์ที่มี index.html เช่น /app/ ; /app ไม่มี / ท้าย ส่งต่อไป /app/ ให้ path สัมพัทธ์ถูก
            if os.path.isdir(full) and os.path.isfile(os.path.join(full, "index.html")):
                if not path.endswith("/"):
                    self.send_response(301)
                    # สร้างจาก rel ที่ normalize แล้ว ไม่ใช้ path ดิบ กัน //host กลายเป็น redirect ออกนอกเว็บ
                    self.send_header("Location", "/" + rel + "/")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return None
                full = os.path.join(full, "index.html")
            if not os.path.isfile(full):
                return self._json({"error": "ไม่พบไฟล์ %s" % rel}, 404)
            with open(full, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type",
                             MIME.get(os.path.splitext(full)[1].lower(),
                                      "application/octet-stream"))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

    return Handler


def serve(pack_dir, web_dir, host="127.0.0.1", port=8000,
          start="N01", goal="N21", date=(2026, 11, 29), call_llm=None,
          make_vision_caller=None):
    state = DemoState(pack_dir, web_dir, start, goal, date)
    state.call_llm = call_llm
    state.make_vision_caller = make_vision_caller
    httpd = ThreadingHTTPServer((host, port), make_handler(state))
    print("Comfort Router demo -> http://%s:%d" % (host, port))
    print("  segment %d  POI %d  sponsored %d"
          % (len(state.pack.edges), len(state.pack.pois), len(state.pack.sponsors)))
    print("  วันที่ใช้คำนวณดวงอาทิตย์: %04d-%02d-%02d" % date)
    print("  ไม่มีการเรียกเน็ต ข้อมูลทั้งหมดมาจาก %s" % pack_dir)
    print("  Ctrl+C เพื่อหยุด")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nหยุดแล้ว")
    finally:
        httpd.server_close()
