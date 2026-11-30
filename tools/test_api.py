#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ทดสอบ /api/ask และ /api/vision/upload ด้วย caller ปลอมที่ฉีดเข้าไป ไม่ใช้เน็ต

    python3 tools/test_api.py

caller ปลอมในไฟล์นี้ใช้เฉพาะเพื่อทดสอบท่อ (parse -> validate -> route) ไม่ใช่ผลลัพธ์ AI
ของ demo จริง ตัว server ไม่มีคำตอบฮาร์ดโค้ด
"""

import base64
import http.client
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from comfort_router import assistant  # noqa: E402
from comfort_router.server import DemoState, make_handler  # noqa: E402

PACK = os.path.join(ROOT, "data", "demo_pack")
WEB = os.path.join(ROOT, "web")
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 64).decode()


def fake_llm(prompt):
    """ปลอมโมเดลข้อความ: แยกตามชนิด prompt"""
    if "ตัวแปลงคำขอ" in prompt:
        return {"start_poi_id": "P01", "goal_poi_id": "P03", "hour": 19,
                "interests": ["street_food", "not_a_category"]}
    return {"explanation": "คำอธิบายจากโมเดลปลอม", "highlights": ["a"], "caveats": []}


def fake_vision_factory(edge_id, period):
    def call(_path):
        return {"edge_id": edge_id, "captured_period": period,
                "scores": {"lighting_score_night": 0.1} if period == "night"
                else {"shade_score_day": 0.2},
                "observations": ["จากโมเดลปลอม"], "confidence": 0.8,
                "model": "fake/test", "data_label": "vision_derived"}
    return call


def broken_vision_factory(edge_id, period):
    def call(_path):
        raise RuntimeError("boom")
    return call


class Server(object):
    def __init__(self, llm=None, vision=None):
        self.state = DemoState(PACK, WEB)
        self.state.call_llm = llm
        self.state.make_vision_caller = vision
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.state))
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def post(self, path, body):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:%d%s" % (self.port, path), data=data,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def get(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path)) as r:
            return json.loads(r.read().decode())


class AskTests(unittest.TestCase):
    def test_llm_path(self):
        s = Server(llm=fake_llm)
        self.addCleanup(s.close)
        code, out = s.post("/api/ask", {"text": "พาเดินหน่อย"})
        self.assertEqual(code, 200)
        self.assertEqual(out["source"], "api")
        p = out["parsed"]
        self.assertEqual((p["start"]["poi_id"], p["goal"]["poi_id"], p["hour"]),
                         ("P01", "P03", 19))
        self.assertEqual(p["interests"], ["street_food"])  # ค่านอกรายการถูกตัด
        self.assertEqual(out["routes"]["hour"], 19)
        self.assertEqual(out["routes"]["start"]["node"], "N01")
        self.assertEqual(out["routes"]["goal"]["node"], "N07")
        self.assertTrue(out["explanation"])
        self.assertEqual(len(out["routes"]["routes"]), 7)

    def test_llm_invented_poi_falls_back(self):
        bad = lambda prompt: {"start_poi_id": "P99", "goal_poi_id": "P03", "hour": 10}
        s = Server(llm=bad)
        self.addCleanup(s.close)
        code, out = s.post("/api/ask", {"text": "จาก MRT วัดมังกร ไป ตรอกอิสรานุภาพ"})
        self.assertEqual(code, 200)
        self.assertEqual(out["source"], "template")
        self.assertIn("P99", out["fallback_reason"])

    def test_template_parser(self):
        s = Server()
        self.addCleanup(s.close)
        code, out = s.post("/api/ask", {
            "text": "อยากไปตรอกอิสรานุภาพ จาก MRT วัดมังกร ตอนสองทุ่ม ชอบของกิน"})
        self.assertEqual(code, 200)
        self.assertEqual(out["source"], "template")
        self.assertTrue(out["fallback_reason"])
        p = out["parsed"]
        self.assertEqual((p["start"]["poi_id"], p["goal"]["poi_id"], p["hour"]),
                         ("P01", "P03", 20))
        self.assertIn("street_food", p["interests"])

    def test_template_default_hour_and_order(self):
        s = Server()
        self.addCleanup(s.close)
        code, out = s.post("/api/ask", {"text": "เดินจาก หัวลำโพง ไป ทรงวาด"})
        self.assertEqual(code, 200)
        self.assertEqual(out["parsed"]["start"]["poi_id"], "P14")
        self.assertEqual(out["parsed"]["goal"]["poi_id"], "P07")
        self.assertEqual(out["parsed"]["hour"], 14)

    def test_bad_input(self):
        s = Server()
        self.addCleanup(s.close)
        for body in ({}, {"text": ""}, {"text": "สวัสดี"}, {"text": "ก" * 501},
                     {"text": "จากเยาวราช ไปเยาวราช"}):
            code, out = s.post("/api/ask", body)
            self.assertEqual(code, 400, body)
            self.assertIn("error", out)
        code, _ = s.post("/api/ask", b"{not json")
        self.assertEqual(code, 400)

    def test_hour_parser(self):
        cases = {"บ่ายสองโมง": 14, "14:30": 14, "สามทุ่ม": 21, "ตอนเช้า": 9,
                 "บ่ายโมง": 13, "7pm": 19, "ตี 5": 5, "เที่ยง": 12}
        for text, h in cases.items():
            self.assertEqual(assistant._parse_hour(text), h, text)


class RobustnessTests(unittest.TestCase):
    def test_non_object_body_is_400_everywhere(self):
        s = Server()
        self.addCleanup(s.close)
        for path in ("/api/ask", "/api/vision", "/api/vision/upload", "/api/reset"):
            for body in (b"[1]", b'"x"', b"5", b"null"):
                code, out = s.post(path, body)
                self.assertEqual(code, 400, (path, body))
                self.assertNotIn("object", out["error"].replace("JSON แบบ object", ""))
                self.assertNotIn("attribute", out["error"])

    def test_unexpected_error_is_generic_500(self):
        s = Server()
        self.addCleanup(s.close)

        def boom(*a, **k):
            raise RuntimeError("secret internal detail")
        s.state.ask = boom
        old, sys.stderr = sys.stderr, open(os.devnull, "w")
        try:
            code, out = s.post("/api/ask", {"text": "x"})
        finally:
            sys.stderr.close()
            sys.stderr = old
        self.assertEqual(code, 500)
        self.assertNotIn("secret", out["error"])

    def test_oversize_upload_is_413(self):
        s = Server()
        self.addCleanup(s.close)
        big = {"image_base64": "A" * (7 * 1024 * 1024), "filename": "x.png",
               "edge_id": "E-TNA-01", "period": "night"}
        code, out = s.post("/api/vision/upload", big)
        self.assertEqual(code, 413)
        self.assertIn("5 MB", out["error"])
        code, out = s.post("/api/ask", {"text": "ก" * 40000})
        self.assertEqual(code, 413)
        # server ยังใช้งานได้หลัง 413
        self.assertEqual(s.post("/api/ask", {"text": "ไปวัดมังกร"})[0], 200)

    def test_missing_origin_defaults_to_first_transit(self):
        s = Server()
        self.addCleanup(s.close)
        code, out = s.post("/api/ask", {"text": "พาเดินร่มๆ ไปวัดมังกร"})
        self.assertEqual(code, 200)
        self.assertEqual(out["parsed"]["start"]["poi_id"], "P01")
        self.assertEqual(out["parsed"]["goal"]["poi_id"], "P02")
        self.assertIn("ไม่ได้ระบุต้นทาง", out["notice"])
        self.assertEqual(len(out["routes"]["routes"]), 7)

    def test_missing_goal_is_clear_400(self):
        s = Server()
        self.addCleanup(s.close)
        for text in ("พาเดินร่มๆ หน่อย", "ไป MRT วัดมังกร ทางออก 1"):
            code, out = s.post("/api/ask", {"text": text})
            self.assertEqual(code, 400, text)
            self.assertIn("ปลายทาง", out["error"])
            self.assertIn("เช่น", out["error"])


class UploadTests(unittest.TestCase):
    def body(self, **kw):
        b = {"image_base64": PNG, "filename": "x.png",
             "edge_id": "E-TNA-01", "period": "night"}
        b.update(kw)
        return b

    def test_api_path(self):
        s = Server(vision=fake_vision_factory)
        self.addCleanup(s.close)
        code, out = s.post("/api/vision/upload", self.body())
        self.assertEqual(code, 200, out)
        self.assertEqual(out["source"], "api")
        self.assertEqual(out["model"], "fake/test")
        self.assertEqual(out["edge_id"], "E-TNA-01")
        self.assertTrue(out["diff"]["applied"])
        self.assertIn("routes", out)
        self.assertIn("E-TNA-01", out["routes"]["flagged_edges"])
        self.assertEqual(len(s.state.vision_log), 1)

    def test_no_caller_uses_fixture_and_says_so(self):
        s = Server()
        self.addCleanup(s.close)
        code, out = s.post("/api/vision/upload", self.body())
        self.assertEqual(code, 200, out)
        self.assertEqual(out["source"], "fixture")
        self.assertIn("fixture", out["note"])
        self.assertIn("routes", out)

    def test_caller_failure_falls_back(self):
        s = Server(vision=broken_vision_factory)
        self.addCleanup(s.close)
        code, out = s.post("/api/vision/upload", self.body(period="day"))
        self.assertEqual(code, 200, out)
        self.assertEqual(out["source"], "fixture")
        self.assertIn("boom", out["note"])
        self.assertEqual(out["period"], "day")

    def test_validation_errors(self):
        s = Server(vision=fake_vision_factory)
        self.addCleanup(s.close)
        big = base64.b64encode(b"0" * (5 * 1024 * 1024 + 1)).decode()
        bads = [self.body(filename="x.gif"), self.body(filename="x"),
                self.body(edge_id="E-NOPE"), self.body(period="dusk"),
                self.body(image_base64="@@@"), self.body(image_base64=""),
                self.body(image_base64=big), self.body(hour=99)]
        for b in bads:
            code, out = s.post("/api/vision/upload", b)
            self.assertEqual(code, 400, str(b)[:80])
            self.assertIn("error", out)
        self.assertEqual(s.state.vision_log, [])

    def test_out_of_schema_api_result_falls_back(self):
        def factory(edge_id, period):
            return lambda _p: {"edge_id": edge_id, "captured_period": period,
                               "scores": {"shade_score_day": 7}, "confidence": 0.9,
                               "model": "fake/bad"}
        s = Server(vision=factory)
        self.addCleanup(s.close)
        code, out = s.post("/api/vision/upload", self.body(period="day"))
        self.assertEqual(code, 200, out)
        self.assertEqual(out["source"], "fixture")


class StatusTests(unittest.TestCase):
    def test_status(self):
        s = Server(llm=fake_llm)
        self.addCleanup(s.close)
        ai = s.get("/api/status")["ai"]
        self.assertTrue(ai["assistant"])
        self.assertFalse(ai["vision"])


class StaticTests(unittest.TestCase):
    """ไฟล์ static ใน web/: index ของโฟลเดอร์, redirect เติม /, MIME และกัน path traversal"""

    def setUp(self):
        self.s = Server()
        self.addCleanup(self.s.close)

    def raw(self, path):
        """GET ดิบผ่าน http.client เพื่อไม่ให้ตาม redirect เอง"""
        conn = http.client.HTTPConnection("127.0.0.1", self.s.port, timeout=10)
        self.addCleanup(conn.close)
        conn.request("GET", path)
        r = conn.getresponse()
        return r.status, r.getheader("Content-Type") or "", r.getheader("Location"), r.read()

    def test_dir_with_slash_serves_index(self):
        code, ctype, _, body = self.raw("/app/")
        self.assertEqual(code, 200)
        self.assertTrue(ctype.startswith("text/html"), ctype)
        self.assertIn(b'id="map"', body)

    def test_dir_without_slash_redirects(self):
        code, _, loc, _ = self.raw("/app")
        self.assertEqual(code, 301)
        self.assertEqual(loc, "/app/")

    def test_double_slash_redirect_is_normalized(self):
        code, _, loc, _ = self.raw("//app")
        self.assertEqual(code, 301)
        self.assertEqual(loc, "/app/")

    def test_root_index(self):
        code, ctype, _, _ = self.raw("/")
        self.assertEqual(code, 200)
        self.assertTrue(ctype.startswith("text/html"), ctype)

    def test_txt_mime(self):
        code, ctype, _, _ = self.raw("/app/vendor/MAPLIBRE-LICENSE.txt")
        self.assertEqual(code, 200)
        self.assertTrue(ctype.startswith("text/plain"), ctype)

    def test_traversal_blocked(self):
        with open(os.path.join(ROOT, "README.md"), "rb") as f:
            readme = f.read()
        for path in ("/app/../../README.md", "/../README.md", "/app/%2e%2e/%2e%2e/README.md"):
            code, _, _, body = self.raw(path)
            self.assertIn(code, (403, 404), path)
            self.assertNotEqual(body, readme, path)


def _penalty(route_dict, edges):
    """ความไม่สะดวกเฉลี่ยตามความยาว = obstruction + (1 - walkability) คำนวณจาก edge จริง"""
    es = [edges[e] for e in route_dict["edge_ids"]]
    tot = sum(e["length_m"] for e in es)
    return sum(e["length_m"] * (e["obstruction_score"] + 1 - e["walkability_score"])
               for e in es) / tot


class InclusiveTests(unittest.TestCase):
    def setUp(self):
        self.s = Server()
        self.addCleanup(self.s.close)

    def routes(self, q=""):
        return {r["profile"]: r for r in self.s.get("/api/routes?hour=14" + q)["routes"]}

    def test_step_free_differs_from_fastest_and_is_smoother(self):
        rs = self.routes()
        g, f = rs["step_free_gentle"], rs["fastest"]
        self.assertEqual(g["label_th"], "ทางเรียบ เดินสบาย")
        self.assertNotEqual(g["nodes"], f["nodes"])
        edges = self.s.state.pack.edges
        self.assertLess(_penalty(g, edges), _penalty(f, edges))

    def test_step_free_warning_in_api_and_no_accessible_claim(self):
        g = self.routes()["step_free_gentle"]
        self.assertIn("ยังไม่ได้สำรวจ (ข้อมูลจำลอง)", g["warning"])
        self.assertIn("ไม่ควรใช้แทนการตรวจทางจริง", g["warning"])
        self.assertNotIn("warning", self.routes()["fastest"])
        self.assertNotIn("wheelchair accessible", json.dumps(g, ensure_ascii=False).lower())

    def test_speed_scales_minutes_only(self):
        base, slow = self.routes(), self.routes("&speed=0.5")
        for k in base:
            self.assertEqual(base[k]["nodes"], slow[k]["nodes"])
            self.assertAlmostEqual(slow[k]["duration_min"],
                                   slow[k]["length_m"] / 0.5 / 60, delta=0.1)
        self.assertAlmostEqual(base["fastest"]["duration_min"],
                               base["fastest"]["length_m"] / 1.15 / 60, delta=0.1)

    def test_bad_speed_is_400(self):
        for bad in ("abc", "0", "9"):
            try:
                self.s.get("/api/routes?hour=14&speed=" + bad)
                self.fail("ต้องตอบ 400")
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 400)

    def test_easy_template_is_short(self):
        for q in ("", "&easy=1"):
            a = [r for r in self.s.get("/api/routes?hour=14" + q)["routes"]
                 if r["recommended"]][0]["assistant"]
            n = assistant._sentence_count(a["explanation"])
            if q:
                self.assertLessEqual(n, 3)
                self.assertEqual(a["style"], "easy")
                self.assertNotIn("องศา", a["explanation"])
            else:
                self.assertEqual(a["style"], "normal")

    def test_easy_prompt_and_long_llm_answer_rejected(self):
        long = lambda p: {"explanation": "หนึ่ง. สอง. สาม. สี่.", "highlights": [], "caveats": []}
        self.s.state.call_llm = long
        a = self.s.get("/api/routes?hour=14&easy=1")["routes"][0]["assistant"]
        self.assertEqual(a["source"], "template")  # ยาวเกิน 3 ประโยค ถูกปฏิเสธ
        seen = []
        self.s.state.call_llm = lambda p: seen.append(p) or {"explanation": "สั้น. ง่าย.",
                                                            "highlights": [], "caveats": []}
        a = self.s.get("/api/routes?hour=14&easy=1")["routes"][0]["assistant"]
        self.assertEqual(a["source"], "llm")
        self.assertIn("สไตล์ง่าย", seen[0])

    def test_ask_accepts_speed(self):
        code, out = self.s.post("/api/ask", {"text": "จาก MRT วัดมังกร ไป อิสรานุภาพ 14:00",
                                             "speed": 0.8})
        self.assertEqual(code, 200, out)
        self.assertEqual(out["routes"]["walk_speed_mps"], 0.8)
        code, _ = self.s.post("/api/ask", {"text": "จาก MRT วัดมังกร ไป อิสรานุภาพ", "speed": 99})
        self.assertEqual(code, 400)


def tour_llm(ids, summary="เดินเที่ยวสบาย ๆ", reasons=None):
    """LLM ปลอมสำหรับท่อ Tour Planner: คืนรายการ poi_id ตามที่สั่ง"""
    def call(prompt):
        assert "<<<" in prompt and "poi_id" in prompt
        return {"stops": [{"poi_id": i, "reason": (reasons or {}).get(i, "เหตุผลจากโมเดลปลอม")}
                          for i in ids], "summary": summary}
    return call


class TourTests(unittest.TestCase):
    """Tour Planner: เวลาเปิด (mock), places, ท่อ LLM -> ตรวจ -> คำนวณเส้นทางใหม่, replan"""

    BASE = {"hour": 14, "weekday": 1, "duration_min": 120, "start": "P01",
            "interests": ["food", "temple"]}

    def srv(self, llm=None):
        s = Server(llm=llm)
        self.addCleanup(s.close)
        return s

    def ids(self, out):
        return [x["poi_id"] for x in out["itinerary"]["stops"]]

    def test_hours_parser(self):
        from comfort_router import hours as H
        self.assertTrue(H.is_open("Mon-Sat 10:00-18:00;Sun closed", 1, 600))
        self.assertFalse(H.is_open("Mon-Sat 10:00-18:00;Sun closed", 6, 700))
        self.assertEqual(H.closes_in("daily 08:00-17:00", 1, 840), 180)
        self.assertEqual(H.opens_in("daily 17:00-24:00", 1, 840), 180)
        self.assertTrue(H.is_open("Fri-Sat 18:00-02:00", 6, 60))   # ช่วงข้ามเที่ยงคืนของคืนวันเสาร์
        self.assertIsNone(H.is_open("", 0, 0))
        self.assertEqual(H.status("", 0, 0)["status"], "unknown")

    def test_places_endpoint_and_mock_label(self):
        s = self.srv()
        out = s.get("/api/places?hour=14&minute=0&weekday=1")
        self.assertEqual(len(out["places"]), 15)
        self.assertEqual(out["hours_label"], "mock")
        by = dict((p["poi_id"], p) for p in out["places"])
        self.assertEqual(by["P02"]["status"], "open")
        self.assertEqual(by["P04"]["status"], "closed")
        self.assertEqual(by["P04"]["next_change"]["time"], "17:00")
        self.assertTrue(all(p["hours_label"] == "mock" for p in out["places"]))
        self.assertEqual(s.get("/api/places?hour=19&weekday=1")["places"][3]["status"], "open")
        # วันอาทิตย์ P03 ปิด
        sun = dict((p["poi_id"], p) for p in s.get("/api/places?hour=10&weekday=6")["places"])
        self.assertEqual(sun["P03"]["status"], "closed")
        for q in ("hour=99", "weekday=9", "hour=abc"):
            with self.assertRaises(urllib.error.HTTPError) as cm:
                s.get("/api/places?" + q)
            self.assertEqual(cm.exception.code, 400)

    def test_hallucinated_id_dropped_and_closed_poi_excluded(self):
        # P99 ไม่มีจริง, P04 ปิดตอน 14:00 (เปิด 17:00 ไม่ทันใน 120 นาที)
        s = self.srv(tour_llm(["P99", "P04", "P03", "P02", "P06"]))
        code, out = s.post("/api/tour", self.BASE)
        self.assertEqual(code, 200, out)
        self.assertEqual(out["source"], "api")
        self.assertEqual(out["ai_proposed"][:2], ["P99", "P04"])
        types = dict((c["poi_id"], c["type"]) for c in out["corrections"])
        self.assertEqual(types["P99"], "unknown_id")
        self.assertEqual(types["P04"], "not_candidate")
        self.assertNotIn("P99", self.ids(out))
        self.assertNotIn("P04", self.ids(out))
        self.assertIn("P04", [e["poi_id"] for e in out["excluded"]])
        self.assertTrue(all(x["chosen_by"] in ("llm", "engine") for x in out["itinerary"]["stops"]))

    def test_legs_are_recomputed_and_schedule_is_consistent(self):
        s = self.srv(tour_llm(["P03", "P02", "P06"]))
        code, out = s.post("/api/tour", self.BASE)
        self.assertEqual(code, 200, out)
        prev_end, prev = 14 * 60, "P01"
        for st in out["itinerary"]["stops"]:
            leg = st["leg"]
            self.assertEqual(leg["from_poi_id"], prev)
            self.assertGreater(len(leg["geometry"]), 0)
            # เส้นลากตามทางเดินจริงใน OSM จึงมีจุดมากกว่าหรือเท่าจำนวน node
            self.assertGreaterEqual(len(leg["geometry"]), len(leg["nodes"]))
            h, m = map(int, st["arrive"].split(":"))
            self.assertGreaterEqual(h * 60 + m, prev_end)
            h, m = map(int, st["depart"].split(":"))
            prev_end, prev = h * 60 + m, st["poi_id"]
        self.assertTrue(out["itinerary"]["within_duration"])
        self.assertLessEqual(out["itinerary"]["total_min"], 120)

    def test_closing_soon_warning_and_closed_at_end_excluded(self):
        # 16:20 วัดปิด 17:00 -> ยังเข้าได้ แต่ต้องเตือน
        s = self.srv(tour_llm(["P02"]))
        code, out = s.post("/api/tour", dict(self.BASE, hour=16, minute=20, duration_min=60))
        self.assertEqual(code, 200, out)
        self.assertIn("P02", self.ids(out))
        self.assertTrue(any("ปิดใน" in w for w in out["warnings"]), out["warnings"])
        # 16:55 เหลือ 5 นาที ไม่ทัน -> ไม่อยู่ในแผน
        code, out = s.post("/api/tour", dict(self.BASE, hour=16, minute=55, duration_min=60))
        self.assertNotIn("P02", self.ids(out))

    def test_wheelchair_uses_step_free_profile(self):
        for llm in (tour_llm(["P03", "P02", "P06"]), None):
            s = self.srv(llm)
            code, out = s.post("/api/tour", dict(self.BASE, needs=["wheelchair"]))
            self.assertEqual(code, 200, out)
            self.assertEqual(out["constraints"]["profile_by_need"], "step_free_gentle")
            self.assertLessEqual(out["constraints"]["speed_mps"], 0.8)
            legs = [x["leg"] for x in out["itinerary"]["stops"]]
            self.assertTrue(legs)
            self.assertTrue(all(l["profile"] == "step_free_gentle" for l in legs))
            self.assertTrue(all(l["minutes"] <= out["constraints"]["max_leg_min"] for l in legs))
            self.assertTrue(any("ทางลาด" in c for c in out["caveats"]))

    def test_profile_for_heat_and_night(self):
        s = self.srv()
        _, hot = s.post("/api/tour", dict(self.BASE, needs=["heat_sensitive"]))
        self.assertEqual(hot["constraints"]["profile_now"], "day_comfort")
        _, night = s.post("/api/tour", dict(self.BASE, hour=19))
        self.assertEqual(night["constraints"]["profile_now"], "night_experience")

    def test_template_path_without_llm_is_labelled(self):
        s = self.srv(None)
        code, out = s.post("/api/tour", self.BASE)
        self.assertEqual(code, 200, out)
        self.assertEqual(out["source"], "template")
        self.assertIn("ไม่ใช่ AI", out["fallback_reason"])
        self.assertGreaterEqual(len(self.ids(out)), 3)
        self.assertTrue(all(x["chosen_by"] == "engine" for x in out["itinerary"]["stops"]))
        self.assertNotIn("P04", self.ids(out))
        self.assertEqual(out["ai_proposed"], [])

    def test_llm_failure_or_all_invalid_falls_back_to_template(self):
        def boom(prompt):
            raise RuntimeError("secret internal detail")
        for llm in (boom, tour_llm(["P98", "P99"]), lambda p: "ไม่ใช่ json"):
            s = self.srv(llm)
            code, out = s.post("/api/tour", self.BASE)
            self.assertEqual(code, 200, out)
            self.assertEqual(out["source"], "template")
            self.assertNotIn("secret", json.dumps(out, ensure_ascii=False))
            self.assertTrue(self.ids(out))

    def test_banned_wording_from_llm_replaced(self):
        s = self.srv(tour_llm(["P03", "P02", "P06"], summary="รับประกันว่าเรียลไทม์",
                              reasons={"P03": "เส้นนี้ปลอดภัยที่สุด"}))
        code, out = s.post("/api/tour", self.BASE)
        blob = json.dumps(out, ensure_ascii=False)
        for w in ("ปลอดภัย", "รับประกัน", "เรียลไทม์"):
            self.assertNotIn(w, blob)
        self.assertEqual(out["source"], "api")
        self.assertTrue(any(c["type"] == "bad_wording" for c in out["corrections"]))

    def test_all_closed_gives_empty_plan_not_error(self):
        s = self.srv(tour_llm(["P04"]))
        code, out = s.post("/api/tour", dict(self.BASE, hour=3, duration_min=30))
        self.assertEqual(code, 200, out)
        self.assertEqual(self.ids(out), [])
        self.assertTrue(out["warnings"])

    def test_bad_requests_are_400_without_stack_trace(self):
        s = self.srv()
        for body in ({"start": "P99"}, {"needs": ["flying"]}, {"needs": "wheelchair"},
                     {"hour": 30}, {"duration_min": 5}, {"duration_min": 9999},
                     {"weekday": 7}, {"text": "ก" * 501}, {"interests": [1]}):
            code, out = s.post("/api/tour", body)
            self.assertEqual(code, 400, body)
            self.assertNotIn("Traceback", json.dumps(out))

    def test_replan_closed_and_visited_excluded(self):
        s = self.srv(tour_llm(["P03", "P02", "P06"]))
        _, first = s.post("/api/tour", self.BASE)
        s.state.call_llm = tour_llm(["P03", "P02", "P06", "P07"])
        code, out = s.post("/api/tour/replan", {
            "itinerary": first["itinerary"], "reason": "closed", "hour": 15,
            "current_poi_id": "P03", "closed_poi_id": "P02"})
        self.assertEqual(code, 200, out)
        ids = self.ids(out)
        self.assertNotIn("P03", ids)   # ไปแล้ว
        self.assertNotIn("P02", ids)   # ผู้ใช้แจ้งว่าปิด
        self.assertEqual(out["replan"]["visited"], ["P03"])
        self.assertIn("P02", out["replan"]["removed"])
        self.assertEqual(out["itinerary"]["start"]["poi_id"], "P03")

    def test_replan_too_hot_adds_heat_need_and_late_caps_stops(self):
        s = self.srv(None)
        _, first = s.post("/api/tour", dict(self.BASE, duration_min=240))
        code, out = s.post("/api/tour/replan", {"itinerary": first["itinerary"],
                                                "reason": "too_hot", "hour": 14})
        self.assertEqual(code, 200, out)
        self.assertIn("heat_sensitive", out["request"]["needs"])
        code, out = s.post("/api/tour/replan", {"itinerary": first["itinerary"],
                                                "reason": "late", "hour": 15})
        self.assertLessEqual(len(self.ids(out)), 3)

    def test_replan_validation(self):
        s = self.srv()
        _, first = s.post("/api/tour", self.BASE)
        for body in ({}, {"itinerary": first["itinerary"], "hour": 14},
                     {"itinerary": first["itinerary"], "reason": "rain", "hour": 14},
                     {"itinerary": {"stops": [{"poi_id": "P99"}], "request": {}},
                      "reason": "late", "hour": 14},
                     {"itinerary": first["itinerary"], "reason": "late", "hour": 14,
                      "current_poi_id": "P99"}):
            code, out = s.post("/api/tour/replan", body)
            self.assertEqual(code, 400, body)


class SidewalkRefTests(unittest.TestCase):
    def test_sum_matches_file_and_endpoint(self):
        import csv
        path = os.path.join(PACK, "external", "bma_sidewalk_cctv_2568.csv")
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        s = Server()
        self.addCleanup(s.close)
        out = s.get("/api/reference/sidewalk")
        self.assertEqual(out["total_offenders"], sum(int(r["Offenders"]) for r in rows))
        self.assertEqual(out["points"], len(rows))
        self.assertEqual(out["districts"], len(set(r["District"] for r in rows)))
        self.assertEqual(out["data_label"], "open_data")
        self.assertEqual([r["offenders"] for r in out["samphanthawong"]], [685])
        self.assertIn("ไม่ใช่จำนวนคนที่ไม่ซ้ำกัน", out["caveat"])
        self.assertEqual(out["source"]["license"], "not specified")


class FootbridgeRefTests(unittest.TestCase):
    def test_in_bbox_matches_file(self):
        import csv
        with open(os.path.join(PACK, "external", "bma_footbridges.csv"),
                  newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        want = sorted(r["footbridge_ID"] for r in rows
                      if 13.730 <= float(r["lat"]) <= 13.752
                      and 100.495 <= float(r["long"]) <= 100.520)
        s = Server()
        self.addCleanup(s.close)
        out = s.get("/api/reference/footbridges?bbox=default")
        self.assertEqual(out["total_in_dataset"], len(rows))
        self.assertEqual(out["total_in_dataset"], 691)
        self.assertEqual(sorted(x["footbridge_id"] for x in out["footbridges"]), want)
        self.assertEqual(out["count_in_bbox"], len(want))
        self.assertIn("BR700", want)
        self.assertEqual(out["data_label"], "open_data")
        self.assertIn("ผู้ใช้วีลแชร์ควรตรวจก่อน", out["note_th"])
        self.assertIn("OCR", out["caveat"])
        with self.assertRaises(urllib.error.HTTPError) as cm:
            s.get("/api/reference/footbridges?bbox=1,2,3,4")
        self.assertEqual(cm.exception.code, 400)


class InclusiveAccessTests(unittest.TestCase):
    """step_free ห้ามผ่านขั้นบันได, blocked, senior, Vision เจอขั้นบันได (ข้อมูลจำลองทั้งหมด)"""

    def setUp(self):
        self.s = Server()
        self.addCleanup(self.s.close)

    def routes(self, q=""):
        return {r["profile"]: r for r in self.s.get("/api/routes?hour=14" + q)["routes"]}

    def test_step_free_has_no_step_edge_and_fastest_has(self):
        rs = self.routes()
        edges = self.s.state.pack.edges
        for name in ("step_free", "step_free_gentle"):
            self.assertEqual(rs[name]["status"], "ok")
            self.assertFalse([e for e in rs[name]["edge_ids"] if edges[e]["has_steps"]])
            self.assertEqual(rs[name]["step_edges_on_route"], [])
        self.assertEqual(len(rs["fastest"]["step_edges_on_route"]), 2)
        self.assertEqual(rs["step_free"]["steps_avoided"], 2)
        self.assertIn("เลี่ยงขั้นบันได 2 จุด", rs["step_free"]["impact_th"])
        self.assertIn("รายงานว่าไม่มีขั้นบันได (ข้อมูลจำลอง)", rs["step_free"]["impact_th"])
        self.assertGreater(rs["step_free"]["extra_minutes_vs_fastest"], 0)
        text = " ".join([rs[k].get("impact_th", "") + rs[k].get("warning", "")
                         for k in ("step_free", "step_free_gentle", "senior")])
        for bad in ("เข้าถึงได้ 100%", "ปลอดภัยที่สุด", "รับประกัน"):
            self.assertNotIn(bad, text)

    def test_segments_and_pack_expose_access(self):
        rs = self.routes()
        seg = {x["edge_id"]: x for x in rs["fastest"]["segments"]}
        self.assertTrue(seg["E-SS-02"]["has_steps"] and seg["E-SS-02"]["rough"])
        pack = self.s.get("/api/pack")
        acc = pack["edges"][0]["access"]
        self.assertEqual(acc["data_label"], "mock")
        self.assertEqual(acc["source"], "mock_estimate")
        self.assertIn("obstruction_score", pack["edges"][0])

    def test_blocked_when_every_path_needs_steps(self):
        # ใส่ขั้นให้ทุก edge ที่เข้า N21 ใน pack ของ test นี้ (ข้อมูลจำลอง)
        edges = self.s.state.pack.edges
        for e in edges.values():
            if "N21" in (e["from_node"], e["to_node"]):
                e["has_steps"] = True
        rs = self.routes()
        b = rs["step_free"]
        self.assertEqual(b["status"], "blocked")
        self.assertEqual(b["edge_ids"], [])
        self.assertTrue(b["blocking_edges"])
        self.assertTrue(all(edges[x["edge_id"]]["has_steps"] for x in b["blocking_edges"]))
        self.assertIn("ช่วงที่ติด", b["message_th"])
        self.assertEqual(rs["fastest"]["status"], "ok")

    def test_senior_speed_rest_points_and_user_speed_override(self):
        rs = self.routes()
        sr = rs["senior"]
        self.assertEqual(sr["walk_speed_mps"], 0.8)
        self.assertAlmostEqual(sr["duration_min"], sr["length_m"] / 0.8 / 60, places=1)
        self.assertIn("count", sr["rest_points"])
        self.assertGreaterEqual(sr["rest_points"]["count"], rs["fastest"]["rest_points"]["count"])
        self.assertNotIn("senior", self.s.get("/api/routes?hour=14")["recommended_profile"])
        fast = self.routes("&speed=1.5")["senior"]
        self.assertEqual(fast["walk_speed_mps"], 1.5)

    def test_vision_steps_fixture_changes_edge_and_reroutes_step_free(self):
        before = self.routes()["step_free"]
        self.assertIn("E-CP-01", before["edge_ids"])
        st, out = self.s.post("/api/vision", {"fixture": "day_steps_detected.json"})
        self.assertEqual(st, 200)
        self.assertEqual(out["source"], "fixture")
        self.assertEqual(out["raw"]["data_label"], "mock")
        fields = dict((c["field"], c["new"]) for c in out["access_changes"])
        self.assertIs(fields["has_steps"], True)
        self.assertEqual(fields["surface_condition"], "poor")
        self.assertTrue(out["step_free_rerouted"])
        rs = self.routes()
        self.assertNotIn("E-CP-01", rs["step_free"]["edge_ids"])
        self.assertNotEqual(rs["step_free"]["nodes"], before["nodes"])
        self.assertTrue(self.s.state.working_edges(14)[0]["E-CP-01"]["has_steps"])
        self.assertEqual(self.s.state.working_edges(14)[0]["E-CP-01"]["acc_data_label"], "mock")

    def test_vision_rejects_bad_access_fields(self):
        from comfort_router import vision as V
        good = json.loads(open(os.path.join(PACK, "vision_fixtures", "day_steps_detected.json"),
                                 encoding="utf-8").read())
        for k, v in (("steps_detected", "yes"), ("surface_condition", "bumpy")):
            bad = dict(good)
            bad[k] = v
            with self.assertRaises(V.VisionError):
                V.validate_vision(bad)

    def test_vision_prompt_asks_for_access_fields(self):
        from comfort_router import llm
        for k in ("steps_detected", "ramp_detected", "surface_condition", "sidewalk_blocked"):
            self.assertIn(k, llm.VISION_PROMPT)


class WeatherTests(unittest.TestCase):
    """อากาศสดจาก Open-Meteo ทดสอบด้วย fetch ปลอม ไม่ต่อเน็ต"""
    CUR = {"current": {"time": "2026-11-30T13:45", "temperature_2m": 33.0, "apparent_temperature": 42.0,
                       "relative_humidity_2m": 60, "precipitation": 0.0, "uv_index": 9.0, "weather_code": 1}}

    def svc(self, fetch, clock):
        from comfort_router.weather import WeatherService  # noqa: PLC0415
        return WeatherService(13.738, 100.511, fetch=fetch, clock=clock)

    def setUp(self):
        self._env = os.environ.pop("COMFORT_OFFLINE", None)

    def tearDown(self):
        if self._env is not None:
            os.environ["COMFORT_OFFLINE"] = self._env

    def test_live_values_and_advice(self):
        calls = []
        def fetch(url, params):
            calls.append(url)
            return {"current": {"pm2_5": 48.0}} if "air-quality" in url else self.CUR
        w = self.svc(fetch, lambda: 1000.0).current()
        self.assertTrue(w["live"])
        self.assertEqual(w["source"], "open-meteo")
        self.assertEqual(w["temperature_c"], 33.0)
        self.assertEqual(w["pm2_5_level_th"], "เริ่มมีผลต่อสุขภาพ")
        self.assertFalse(w["used_for_routing"])
        self.assertTrue(any("ร้อนจัด" in a for a in w["advice_th"]))
        self.assertTrue(any("UV" in a for a in w["advice_th"]))
        self.assertEqual(len(calls), 2)

    def test_cache_then_stale_then_unavailable(self):
        t = [1000.0]
        state = {"ok": True}
        def fetch(url, params):
            if not state["ok"]:
                raise OSError("network down")
            return {"current": {"pm2_5": 10.0}} if "air-quality" in url else self.CUR
        s = self.svc(fetch, lambda: t[0])
        self.assertFalse(s.current()["stale"])
        state["ok"] = False
        t[0] += 60                       # ภายใน TTL ใช้ cache ไม่เรียกเน็ต
        self.assertFalse(s.current()["stale"])
        t[0] += 700                      # หมด TTL เน็ตล่ม -> ค่าเก่า stale
        w = s.current()
        self.assertTrue(w["live"] and w["stale"])
        t[0] += 4 * 3600                 # เก่าเกินไป -> บอกว่าไม่มีข้อมูล ไม่โกหกด้วยค่าเก่า
        w = s.current()
        self.assertFalse(w["live"])
        self.assertEqual(w["source"], "unavailable")

    def test_offline_env_never_calls_network(self):
        def fetch(url, params):
            raise AssertionError("must not fetch when offline")
        os.environ["COMFORT_OFFLINE"] = "1"
        try:
            w = self.svc(fetch, lambda: 0.0).current()
        finally:
            del os.environ["COMFORT_OFFLINE"]
        self.assertFalse(w["live"])
        self.assertEqual(w["source"], "offline")

    def test_endpoint_offline(self):
        os.environ["COMFORT_OFFLINE"] = "1"
        try:
            s = Server()
            try:
                out = s.get("/api/weather")
            finally:
                s.close()
        finally:
            del os.environ["COMFORT_OFFLINE"]
        self.assertFalse(out["live"])


class OsmGeometryTests(unittest.TestCase):
    """เส้นของ edge มาจากทางเดินจริงใน OSM และต่อกันได้ตามลำดับการเดิน"""

    def test_pack_edges_follow_osm_and_touch_their_nodes(self):
        s = Server()
        try:
            pack = s.get("/api/pack")
        finally:
            s.close()
        nodes = dict((n["id"], n) for n in pack["nodes"])
        for e in pack["edges"]:
            self.assertEqual(e["geometry_source"], "osm_shortest_walk", e["id"])
            g = e["geometry"]
            self.assertGreaterEqual(len(g), 2, e["id"])
            a, b = nodes[e["from"]], nodes[e["to"]]
            self.assertEqual(g[0], [round(a["lat"], 6), round(a["lon"], 6)], e["id"])
            self.assertEqual(g[-1], [round(b["lat"], 6), round(b["lon"], 6)], e["id"])
        self.assertTrue(all(n["coord_source"].startswith("osm_") for n in pack["nodes"]))

    def test_route_path_is_continuous(self):
        st = DemoState(PACK, WEB)
        r = st.routes_payload(14)["routes"][0]
        pts = st.pack.path_coords(r["nodes"], r["edge_ids"])
        first, last = st.pack.nodes[r["nodes"][0]], st.pack.nodes[r["nodes"][-1]]
        self.assertEqual(pts[0], [round(first["lat"], 6), round(first["lon"], 6)])
        self.assertEqual(pts[-1], [round(last["lat"], 6), round(last["lon"], 6)])
        for i, (n, eid) in enumerate(zip(r["nodes"], r["edge_ids"])):
            self.assertEqual(st.pack.edge_coords(eid, from_node=n)[-1],
                             [round(st.pack.nodes[r["nodes"][i + 1]]["lat"], 6),
                              round(st.pack.nodes[r["nodes"][i + 1]]["lon"], 6)])


if __name__ == "__main__":
    unittest.main(verbosity=1)
