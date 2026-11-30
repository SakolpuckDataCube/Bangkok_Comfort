# -*- coding: utf-8 -*-
"""Dijkstra บน comfort_cost + สรุปผลลัพธ์ของเส้นทาง"""

import heapq

from .cost import edge_cost, comfort_multiplier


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

    def to_dict(self):
        return {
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


def _dijkstra(graph, edges, start, goal, profile, confidence_floor):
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
    nodes, edge_ids, cost = _dijkstra(
        graph, edges, start, goal, profile, pack.confidence_floor)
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
