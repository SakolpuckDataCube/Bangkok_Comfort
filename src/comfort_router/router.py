# -*- coding: utf-8 -*-
"""Dijkstra บน comfort_cost + สรุปผลลัพธ์ของเส้นทาง"""

import heapq

from .cost import edge_cost, comfort_multiplier


class NoStepFreeRoute(ValueError):
    """ไม่มีเส้นทางที่ไม่ผ่าน edge มีขั้นบันได blocking = edge ที่ติดบนเส้นทางที่ถ้ายอมให้ใช้ขั้น"""

    def __init__(self, message, blocking):
        ValueError.__init__(self, message)
        self.blocking = blocking          # list ของ edge_id


class RouteResult(object):
    def __init__(self, profile_name, profile, nodes, edge_ids, edges,
                 total_cost, length_m, duration_s):
        self.profile_name = profile_name
        self.profile = profile
        self.nodes = nodes
        self.edge_ids = edge_ids
        self.edges = edges            # list ของ dict เรียงตามเส้นทาง
        self.total_cost = total_cost
        self.length_m = length_m
        self.duration_s = duration_s
        self.scores = {}              # เติมโดย scoring.route_scores
        self.comfort_score = None
        self.transit_access_min = None
        self.notes = []

    @property
    def duration_min(self):
        return self.duration_s / 60.0

    @property
    def label_th(self):
        return self.profile.get("label_th", self.profile_name)

    @property
    def label_en(self):
        return self.profile.get("label_en", self.profile_name)

    def street_sequence(self):
        """ชื่อถนนเรียงตามทาง ตัดที่ซ้ำติดกันออก ใช้โชว์บน route card"""
        out = []
        for e in self.edges:
            name = e["street_name_th"]
            if not out or out[-1] != name:
                out.append(name)
        return out

    def signature(self):
        """ใช้เทียบว่าสองเส้นทางต่างกันจริงหรือไม่"""
        return tuple(self.nodes)

    def path(self):
        """เส้นทางจริงเป็น [[lat, lon], ...] ต่อ geometry ของแต่ละ edge ตามทิศที่เดิน
        edge ที่ไม่มี geometry (ฐาน schematic) ไม่ถูกใส่ ให้ผู้เรียกวาดเส้นตรงระหว่าง node"""
        out = []
        for i, e in enumerate(self.edges):
            g = e.get("geometry") or []
            if not g:
                return []
            if e["from_node"] != self.nodes[i]:
                g = g[::-1]
            out.extend(g if not out else g[1:])
        return out
    def to_dict(self):
        return {
            "path": self.path(),
            "profile": self.profile_name,
            "label_th": self.label_th,
            "label_en": self.label_en,
            "nodes": self.nodes,
            "edge_ids": self.edge_ids,
            "length_m": round(self.length_m, 1),
            "duration_min": round(self.duration_min, 1),
            "comfort_score": self.comfort_score,
            "scores": self.scores,
            "transit_access_min": self.transit_access_min,
            "streets": self.street_sequence(),
            "notes": self.notes,
        }


def _dijkstra(graph, edges, start, goal, profile, confidence_floor,
              avoid_steps=False):
    dist = {start: 0.0}
    prev = {}
    pq = [(0.0, start)]
    visited = set()

    while pq:
        d, node = heapq.heappop(pq)
        if node in visited:
            continue
        visited.add(node)
        if node == goal:
            break
        for nb, eid in graph.neighbours(node):
            if nb in visited:
                continue
            e = edges[eid]
            if avoid_steps and e.get("has_steps"):
                continue                  # ห้ามใช้เด็ดขาด ไม่ใช่แค่แพงขึ้น
            nd = d + edge_cost(e, profile, confidence_floor)
            if nd < dist.get(nb, float("inf")):
                dist[nb] = nd
                prev[nb] = (node, eid)
                heapq.heappush(pq, (nd, nb))

    if goal not in dist:
        return None, None, None

    nodes = [goal]
    edge_ids = []
    cur = goal
    while cur != start:
        p, eid = prev[cur]
        nodes.append(p)
        edge_ids.append(eid)
        cur = p
    nodes.reverse()
    edge_ids.reverse()
    return nodes, edge_ids, dist[goal]


def route(pack, graph, start, goal, profile_name, edges=None):
    """หาเส้นทางเดียวตาม profile ที่ระบุ

    edges ส่งเข้ามาได้เพื่อใช้คะแนนที่ถูก Vision แก้แล้ว
    ถ้าไม่ส่งจะใช้ pack.edges ตามเดิม
    """
    if edges is None:
        edges = pack.edges
    if start not in graph:
        raise ValueError("node เริ่มต้น %s ไม่อยู่ใน graph" % start)
    if goal not in graph:
        raise ValueError("node ปลายทาง %s ไม่อยู่ใน graph" % goal)

    profile = pack.profile(profile_name)
    avoid = bool(profile.get("hard_avoid_steps"))
    nodes, edge_ids, cost = _dijkstra(
        graph, edges, start, goal, profile, pack.confidence_floor, avoid)
    if nodes is None and avoid:
        n2, e2, _ = _dijkstra(graph, edges, start, goal, profile,
                              pack.confidence_floor, False)
        blocking = [e for e in (e2 or []) if edges[e].get("has_steps")]
        raise NoStepFreeRoute(
            "ไม่มีเส้นทางที่ไม่ผ่านขั้นบันได ช่วงที่ติด: %s" % ", ".join(blocking), blocking)
    if nodes is None:
        raise ValueError("เดินจาก %s ไป %s ไม่ได้ กราฟอาจขาด" % (start, goal))

    seq = [edges[e] for e in edge_ids]
    length_m = sum(e["length_m"] for e in seq)
    duration_s = length_m / pack.walk_speed_mps
    return RouteResult(profile_name, profile, nodes, edge_ids, seq,
                       cost, length_m, duration_s)


def route_via(pack, graph, start, waypoint, goal, profile_name, edges=None):
    """เส้นทางที่บังคับแวะ waypoint ใช้กับ Sponsored Stop

    คืน (route, added_minutes) โดย added_minutes เทียบกับเส้นทางที่ไม่แวะ
    """
    direct = route(pack, graph, start, goal, profile_name, edges)
    leg1 = route(pack, graph, start, waypoint, profile_name, edges)
    leg2 = route(pack, graph, waypoint, goal, profile_name, edges)

    merged = RouteResult(
        profile_name, pack.profile(profile_name),
        leg1.nodes + leg2.nodes[1:],
        leg1.edge_ids + leg2.edge_ids,
        leg1.edges + leg2.edges,
        leg1.total_cost + leg2.total_cost,
        leg1.length_m + leg2.length_m,
        (leg1.length_m + leg2.length_m) / pack.walk_speed_mps,
    )
    added_min = merged.duration_min - direct.duration_min
    return merged, added_min


def nearest_transit(pack, graph, from_node, edges=None):
    """เดินจาก from_node ไปสถานีรถไฟฟ้าที่ใกล้สุด คืน (node_id, นาที)

    ใช้ profile fastest เพราะเป็นการวัดระยะเดินจริง ไม่ใช่ความสบาย
    """
    if edges is None:
        edges = pack.edges
    entrances = [n for n in pack.transit_entrances() if n in graph and n != from_node]
    if not entrances:
        return None, None

    best_node, best_min = None, None
    for n in entrances:
        try:
            r = route(pack, graph, from_node, n, "fastest", edges)
        except ValueError:
            continue
        if best_min is None or r.duration_min < best_min:
            best_node, best_min = n, r.duration_min
    return best_node, (round(best_min, 1) if best_min is not None else None)


def route_cost_breakdown(pack, result, edges=None):
    """ต้นทุนรายเส้น ใช้ตอบว่าช่วงไหนของเส้นทางแพงที่สุด"""
    if edges is None:
        edges = pack.edges
    out = []
    for eid in result.edge_ids:
        e = edges[eid]
        m = comfort_multiplier(e, result.profile, pack.confidence_floor)
        out.append({
            "edge_id": eid,
            "street": e["street_name_th"],
            "length_m": e["length_m"],
            "multiplier": round(m, 3),
            "cost": round(e["length_m"] * m, 1),
            "vision_applied": e.get("vision_applied", False),
        })
    out.sort(key=lambda r: -r["cost"])
    return out


def rest_summary(result):
    """จุดพักตามเส้นทาง (ข้อมูลจำลอง) ตำแหน่งจุดพักนับที่กึ่งกลางของ edge

    every_200_300 = มีจุดพักและช่วงห่างสุดไม่เกิน 300 ม. (นับจากต้นทางและถึงปลายทางด้วย)
    """
    pos, rest_ids, points, acc = 0.0, [], [], 0.0
    for e in result.edges:
        if e.get("rest_point"):
            rest_ids.append(e["edge_id"])
            points.append(acc + e["length_m"] / 2.0)
        acc += e["length_m"]
    marks = [0.0] + points + [acc]
    max_gap = max(b - a for a, b in zip(marks, marks[1:])) if acc else 0.0
    return {"count": len(rest_ids), "max_gap_m": round(max_gap, 1),
            "every_200_300": bool(rest_ids) and max_gap <= 300.0,
            "edge_ids": rest_ids}


def segment_info(e):
    """ค่ารายช่วงสำหรับแผนที่ rough = มีขั้น พื้นไม่ดี หรือถูกกีดขวางมาก"""
    obs = float(e.get("obstruction_score", 0.5))
    rough = bool(e.get("has_steps")) or e.get("surface_condition") == "poor" or obs >= 0.7
    return {"edge_id": e["edge_id"], "street_th": e["street_name_th"],
            "length_m": round(e["length_m"], 1),
            "has_steps": bool(e.get("has_steps")),
            "surface_condition": e.get("surface_condition", ""),
            "kerb_type": e.get("kerb_type", ""),
            "obstruction_score": round(obs, 2),
            "walkability_score": round(float(e.get("walkability_score", 0.5)), 2),
            "rest_point": e.get("rest_point", ""),
            "rough": rough}
