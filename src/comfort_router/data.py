# -*- coding: utf-8 -*-
"""โหลด demo pack จาก CSV/JSON ที่ cache ไว้ใน repo

ไม่เรียก OSM หรือ Overpass ตอน runtime ตามข้อกำหนดของ demo
"""

import csv
import json
import os

SCORE_FIELDS = (
    "shade_score_day",
    "lighting_score_night",
    "activity_score_night",
    "obstruction_score",
    "walkability_score",
)


def access_dict(e):
    """ฟิลด์ accessibility ของ edge สำหรับ API (ข้อมูลจำลอง ดู docs/API_CONTRACT.md)"""
    return {
        "has_steps": bool(e.get("has_steps")),
        "kerb_type": e.get("kerb_type", ""),
        "sidewalk_width_m": e.get("sidewalk_width_m", 0.0),
        "surface_condition": e.get("surface_condition", ""),
        "permanent_obstruction": bool(e.get("permanent_obstruction")),
        "no_sidewalk": bool(e.get("no_sidewalk")),
        "rest_point": e.get("rest_point", ""),
        "confidence": e.get("acc_confidence", 0.5),
        "source": e.get("acc_source", ""),
        "last_verified_at": e.get("acc_last_verified_at", ""),
        "data_label": e.get("acc_data_label", "mock"),
    }


def _f(row, key, default=0.0):
    v = row.get(key, "")
    if v is None or str(v).strip() == "":
        return default
    return float(v)


class DemoPack(object):
    """ทุกอย่างที่ engine ต้องใช้ โหลดครั้งเดียวตอนบูท"""

    def __init__(self, nodes, edges, pois, sponsors, profiles, pack_dir):
        self.nodes = nodes          # node_id -> dict
        self.edges = edges          # edge_id -> dict (รวมคะแนนแล้ว)
        self.pois = pois            # poi_id -> dict
        self.sponsors = sponsors    # sponsor_id -> dict
        self.profiles = profiles    # profiles.json ที่ parse แล้ว
        self.pack_dir = pack_dir

    # -- helpers ------------------------------------------------------------
    def profile(self, name):
        try:
            return self.profiles["profiles"][name]
        except KeyError:
            raise KeyError("ไม่พบ profile '%s' ใน profiles.json" % name)

    def profile_names(self):
        return list(self.profiles["profiles"].keys())

    @property
    def walk_speed_mps(self):
        return float(self.profiles.get("walk_speed_mps", 1.15))

    @property
    def confidence_floor(self):
        return float(self.profiles.get("confidence_floor", 0.4))

    def node_name(self, node_id):
        n = self.nodes.get(node_id)
        return n["name_th"] if n else node_id

    def transit_entrances(self):
        return [n for n, d in self.nodes.items() if d.get("is_transit_entrance")]

    def poi_at_node(self, node_id):
        return [p for p in self.pois.values() if p["nearest_node"] == node_id]

    def mock_edge_count(self):
        return sum(1 for e in self.edges.values() if e.get("data_label") == "mock")

    def copy_edges(self):
        """คัดลอกแบบตื้นพอให้แก้คะแนนได้โดยไม่กระทบต้นฉบับ"""
        return dict((eid, dict(e)) for eid, e in self.edges.items())

    def edge_coords(self, edge_id, from_node=None):
        """[[lat, lon], ...] ของ edge ตามถนนจริง (ไม่มีไฟล์ geometry ใช้เส้นตรงระหว่าง node)
        from_node = node ที่เดินออก ถ้าเดินสวนทิศของ edge จะกลับลำดับให้"""
        e = self.edges[edge_id]
        pts = e.get("geometry") or [[self.nodes[n]["lat"], self.nodes[n]["lon"]]
                                    for n in (e["from_node"], e["to_node"])]
        return list(reversed(pts)) if from_node == e["to_node"] else list(pts)

    def path_coords(self, nodes, edge_ids):
        """ต่อเส้นของทุก edge ตามลำดับการเดิน nodes[i] -> nodes[i+1] ผ่าน edge_ids[i]"""
        out = []
        for n, eid in zip(nodes, edge_ids):
            pts = self.edge_coords(eid, from_node=n)
            out.extend(pts[1:] if out else pts)
        if not out and nodes:
            out = [[self.nodes[nodes[0]]["lat"], self.nodes[nodes[0]]["lon"]]]
        return out


def load_demo_pack(pack_dir):
    pack_dir = os.path.abspath(pack_dir)

    def path(name):
        p = os.path.join(pack_dir, name)
        if not os.path.exists(p):
            raise IOError("ไม่พบไฟล์ %s - รัน python3 tools/build_demo_pack.py ก่อน" % p)
        return p

    def rows(name):
        with open(path(name), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    nodes = {}
    for r in rows("nodes.csv"):
        nodes[r["node_id"]] = {
            "node_id": r["node_id"],
            "name_th": r["name_th"],
            "name_en": r["name_en"],
            "lat": _f(r, "lat"),
            "lon": _f(r, "lon"),
            "is_transit_entrance": r.get("is_transit_entrance") == "1",
            "coord_source": r.get("coord_source", ""),
            "last_verified_at": r.get("last_verified_at", ""),
            "data_label": r.get("data_label", "mock"),
        }

    scores = {}
    for r in rows("edge_scores.csv"):
        s = dict((k, _f(r, k, 0.5)) for k in SCORE_FIELDS)
        s["confidence"] = _f(r, "confidence", 0.5)
        s["source"] = r.get("source", "")
        s["last_verified_at"] = r.get("last_verified_at", "")
        s["score_data_label"] = r.get("data_label", "mock")
        # accessibility (ข้อมูลจำลอง) ค่าว่าง = ไม่ทราบ ไม่ใช่ "ไม่มีขั้น" ที่ยืนยันแล้ว
        s["has_steps"] = r.get("has_steps") == "1"
        s["kerb_type"] = r.get("kerb_type", "")
        s["sidewalk_width_m"] = _f(r, "sidewalk_width_m", 0.0)
        s["surface_condition"] = r.get("surface_condition", "") or "fair"
        s["permanent_obstruction"] = r.get("permanent_obstruction") == "1"
        s["no_sidewalk"] = r.get("no_sidewalk") == "1"
        s["rest_point"] = r.get("rest_point", "")
        s["acc_confidence"] = _f(r, "acc_confidence", 0.5)
        s["acc_source"] = r.get("acc_source", "mock_estimate")
        s["acc_last_verified_at"] = r.get("acc_last_verified_at", "")
        s["acc_data_label"] = r.get("acc_data_label", "mock")
        scores[r["edge_id"]] = s

    edges = {}
    missing_scores = []
    for r in rows("edges.csv"):
        eid = r["edge_id"]
        if eid not in scores:
            missing_scores.append(eid)
            continue
        e = {
            "edge_id": eid,
            "street_id": r["street_id"],
            "street_name_th": r["street_name_th"],
            "street_name_en": r["street_name_en"],
            "kind": r["kind"],
            "from_node": r["from_node"],
            "to_node": r["to_node"],
            "length_m": _f(r, "length_m"),
            "oneway_walk": r.get("oneway_walk") == "1",
            "h_over_w": _f(r, "h_over_w", 1.2),
            "awning_cover": _f(r, "awning_cover", 0.2),
            "geometry_source": r.get("geometry_source", ""),
            "data_label": r.get("data_label", "mock"),
            "vision_applied": False,
        }
        e.update(scores[eid])
        edges[eid] = e
    if missing_scores:
        raise ValueError("edge เหล่านี้ไม่มีคะแนนใน edge_scores.csv: %s"
                         % ", ".join(missing_scores[:10]))
    # เส้นถนนจริงจาก OSM (tools/apply_osm_geometry.py) ไม่มีไฟล์ก็ใช้เส้นตรงระหว่าง node ได้
    geom_file = os.path.join(pack_dir, "edge_geometry.json")
    if os.path.exists(geom_file):
        with open(geom_file, encoding="utf-8") as f:
            geom = json.load(f).get("edges", {})
        for eid, e in edges.items():
            g = geom.get(eid)
            # ใช้เฉพาะเมื่อปลายทั้งสองตรงกับ edges.csv กันไฟล์ค้างจากกราฟรุ่นเก่า
            if g and g.get("from") == e["from_node"] and g.get("to") == e["to_node"]:
                e["geometry"] = g["coords"]

    pois = {}
    for r in rows("demo_pois.csv"):
        pois[r["poi_id"]] = {
            "poi_id": r["poi_id"],
            "name_th": r["name_th"],
            "name_en": r["name_en"],
            "category": r["category"],
            "corridor": r.get("corridor", ""),
            "nearest_node": r["nearest_node"],
            "lat": _f(r, "lat"),
            "lon": _f(r, "lon"),
            "opening_hours": r.get("opening_hours", ""),
            "opening_hours_source": r.get("opening_hours_source", ""),
            "data_label": r.get("data_label", "mock"),
            "rest_point": r.get("rest_point", ""),
        }

    sponsors = {}
    for r in rows("sponsor_candidates.csv"):
        sponsors[r["sponsor_id"]] = {
            "sponsor_id": r["sponsor_id"],
            "poi_id": r["poi_id"],
            "display_name": r["display_name"],
            "category": r.get("category", ""),
            "preferred_profile": r.get("preferred_profile", ""),
            "detour_added_minutes": _f(r, "detour_added_minutes"),
            "consent_status": r.get("consent_status", "not_requested"),
            "data_label": r.get("data_label", "mock"),
        }

    with open(path("profiles.json"), encoding="utf-8") as f:
        profiles = json.load(f)

    return DemoPack(nodes, edges, pois, sponsors, profiles, pack_dir)
