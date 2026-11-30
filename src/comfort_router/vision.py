# -*- coding: utf-8 -*-
"""Vision-to-Reroute

หน้าที่ของโมดูลนี้
  1. ตรวจ JSON ที่ได้จาก Vision API ตาม data/demo_pack/vision_schema.json
     ตรวจเองด้วย stdlib ไม่ต้องลง jsonschema
  2. ถ้า API ล่มหรือเน็ตล่ม โหลด fixture จาก vision_fixtures/ มาใช้แทน
  3. เอาคะแนนที่ได้ไปทับคะแนนเดิมของ edge แล้วติดป้าย vision_derived

กฎที่ยึดไว้
  - ไม่เชื่อ JSON จาก API โดยไม่ตรวจ ค่าที่ผิดช่วงถือว่าใช้ไม่ได้ทั้งก้อน
  - ทุก edge ที่ถูกทับต้องมี vision_applied = True เพื่อให้ UI ขึ้นป้ายได้
  - confidence จาก Vision ไปมีผลต่อการหดค่าปรับใน cost.py โดยตรง
"""

import json
import os

SCORE_FIELDS = (
    "shade_score_day",
    "lighting_score_night",
    "activity_score_night",
    "obstruction_score",
    "walkability_score",
)

ACCESS_BOOLS = ("steps_detected", "ramp_detected", "sidewalk_blocked")
SURFACES = ("good", "fair", "poor")

REQUIRED = ("edge_id", "captured_period", "scores", "confidence", "model")


class VisionError(ValueError):
    """JSON ที่ได้มาใช้ไม่ได้ ผู้เรียกควร fallback ไป fixture"""


class VisionResult(object):
    def __init__(self, payload):
        self.edge_id = payload["edge_id"]
        self.photo_id = payload.get("photo_id", "")
        self.captured_period = payload["captured_period"]
        self.scores = dict(payload["scores"])
        self.observations = list(payload.get("observations", []))
        self.confidence = float(payload["confidence"])
        self.model = payload["model"]
        self.analyzed_at = payload.get("analyzed_at", "")
        self.data_label = payload.get("data_label", "vision_derived")
        # ฟิลด์ accessibility ทั้งหมดไม่บังคับ (None = ภาพไม่ได้บอก)
        self.access = dict((k, payload[k]) for k in ACCESS_BOOLS + ("surface_condition",)
                           if payload.get(k) is not None)
        self.raw = payload

    def __repr__(self):
        return "<VisionResult %s %s conf=%.2f>" % (
            self.edge_id, self.captured_period, self.confidence)

    def summary_th(self):
        lines = ["%s (%s)" % (self.edge_id, self.captured_period)]
        for k, v in sorted(self.scores.items()):
            lines.append("  %-24s %.2f" % (k, v))
        lines.append("  confidence %.2f  model %s" % (self.confidence, self.model))
        for o in self.observations:
            lines.append("  - %s" % o)
        return "\n".join(lines)


def validate_vision(payload, known_edge_ids=None):
    """ตรวจ payload แล้วคืน VisionResult โยน VisionError ถ้าไม่ผ่าน"""
    if not isinstance(payload, dict):
        raise VisionError("payload ต้องเป็น object")

    for key in REQUIRED:
        if key not in payload:
            raise VisionError("ขาดฟิลด์ที่ต้องมี: %s" % key)

    eid = payload["edge_id"]
    if not isinstance(eid, str) or not eid.startswith("E-"):
        raise VisionError("edge_id ผิดรูปแบบ: %r" % eid)
    if known_edge_ids is not None and eid not in known_edge_ids:
        raise VisionError("ไม่รู้จัก edge_id %s" % eid)

    if payload["captured_period"] not in ("day", "night"):
        raise VisionError("captured_period ต้องเป็น day หรือ night")

    scores = payload["scores"]
    if not isinstance(scores, dict) or not scores:
        raise VisionError("scores ต้องเป็น object และมีอย่างน้อย 1 ฟิลด์")
    for k, v in scores.items():
        if k not in SCORE_FIELDS:
            raise VisionError("ไม่รู้จักฟิลด์คะแนน %s" % k)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise VisionError("คะแนน %s ต้องเป็นตัวเลข" % k)
        if not (0.0 <= float(v) <= 1.0):
            raise VisionError("คะแนน %s = %r อยู่นอกช่วง 0-1" % (k, v))

    conf = payload["confidence"]
    if not isinstance(conf, (int, float)) or isinstance(conf, bool):
        raise VisionError("confidence ต้องเป็นตัวเลข")
    if not (0.0 <= float(conf) <= 1.0):
        raise VisionError("confidence = %r อยู่นอกช่วง 0-1" % conf)

    if not isinstance(payload["model"], str) or not payload["model"]:
        raise VisionError("model ต้องเป็นสตริงที่ไม่ว่าง")

    obs = payload.get("observations", [])
    if not isinstance(obs, list) or any(not isinstance(o, str) for o in obs):
        raise VisionError("observations ต้องเป็น list ของสตริง")

    for k in ACCESS_BOOLS:
        if k in payload and not isinstance(payload[k], bool):
            raise VisionError("%s ต้องเป็น true/false" % k)
    if "surface_condition" in payload and payload["surface_condition"] not in SURFACES:
        raise VisionError("surface_condition ต้องเป็น good, fair หรือ poor")

    return VisionResult(payload)


def load_fixture(pack, name):
    """โหลด fixture จาก data/demo_pack/vision_fixtures/<name>"""
    path = os.path.join(pack.pack_dir, "vision_fixtures", name)
    if not os.path.exists(path):
        raise IOError("ไม่พบ fixture %s" % path)
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    return validate_vision(payload, set(pack.edges.keys()))


def analyze(pack, photo_path=None, call_api=None, fixture=None):
    """จุดเดียวที่ UI ควรเรียก

    call_api เป็นฟังก์ชันที่รับ path ของภาพแล้วคืน dict
    ถ้า call_api เป็น None หรือพังหรือคืนข้อมูลที่ตรวจไม่ผ่าน จะ fallback ไป fixture

    คืน (VisionResult, source) โดย source เป็น "api" หรือ "fixture"
    """
    known = set(pack.edges.keys())
    if call_api is not None:
        try:
            payload = call_api(photo_path)
            return validate_vision(payload, known), "api"
        except Exception as exc:          # noqa: BLE001 - fallback ทุกกรณีโดยเจตนา
            last = exc
        if fixture is None:
            raise VisionError("Vision API ใช้ไม่ได้และไม่ได้ระบุ fixture: %s" % last)
    if fixture is None:
        raise VisionError("ไม่มีทั้ง call_api และ fixture")
    return load_fixture(pack, fixture), "fixture"


def apply_vision(edges, result, min_confidence=0.35):
    """ทับคะแนนของ edge ด้วยผลจาก Vision

    edges ควรเป็นสำเนา (pack.copy_edges()) ไม่ใช่ pack.edges ตัวจริง
    คืน dict สรุปว่าแก้อะไรไป ใช้โชว์บน UI ได้
    """
    if result.edge_id not in edges:
        raise VisionError("ไม่พบ edge %s ในกราฟที่ส่งมา" % result.edge_id)
    if result.confidence < min_confidence:
        return {
            "edge_id": result.edge_id, "applied": False,
            "reason": "confidence %.2f ต่ำกว่าเกณฑ์ %.2f"
                      % (result.confidence, min_confidence),
            "changes": [],
        }

    edge = edges[result.edge_id]
    changes = []
    for field, new in result.scores.items():
        old = float(edge.get(field, 0.5))
        edge[field] = float(new)
        changes.append({"field": field, "old": round(old, 2), "new": round(float(new), 2)})

    edge["confidence"] = result.confidence
    edge["source"] = "vision:" + result.model
    edge["last_verified_at"] = result.analyzed_at
    edge["score_data_label"] = result.data_label
    edge["vision_applied"] = True
    # บันทึกว่าฟิลด์ใดมาจาก Vision เพื่อไม่ให้ตัวคำนวณร่มเงาเขียนทับทีหลัง
    edge["vision_fields"] = sorted(set(edge.get("vision_fields", []))
                                   | set(result.scores.keys()))

    access_changes = []

    def _set(field, new):
        old = edge.get(field)
        edge[field] = new
        if old != new:
            access_changes.append({"field": field, "old": old, "new": new})

    a = result.access
    if "steps_detected" in a:
        _set("has_steps", a["steps_detected"])
        if a["steps_detected"] and not edge.get("kerb_type") in ("high",):
            _set("kerb_type", "high")
    if "ramp_detected" in a:
        _set("ramp_detected", a["ramp_detected"])
    if "surface_condition" in a:
        _set("surface_condition", a["surface_condition"])
    if a.get("sidewalk_blocked"):
        _set("obstruction_score", max(float(edge.get("obstruction_score", 0.5)), 0.9))
    if a:
        edge["acc_source"] = "vision:" + result.model
        edge["acc_confidence"] = result.confidence
        edge["acc_last_verified_at"] = result.analyzed_at
        edge["acc_data_label"] = result.data_label
        if a.get("sidewalk_blocked") and "obstruction_score" not in result.scores:
            edge["vision_fields"] = sorted(set(edge["vision_fields"]) | {"obstruction_score"})

    return {
        "edge_id": result.edge_id,
        "access_changes": access_changes,
        "applied": True,
        "street": edge["street_name_th"],
        "confidence": result.confidence,
        "observations": result.observations,
        "changes": changes,
    }
