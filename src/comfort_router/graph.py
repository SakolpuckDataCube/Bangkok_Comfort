# -*- coding: utf-8 -*-
"""สร้าง graph สำหรับเดินจาก walkable segments"""


class Graph(object):
    """adjacency list: node_id -> [(neighbour_node, edge_id), ...]

    เดินได้สองทางทุก edge ยกเว้นที่ตั้ง oneway_walk = 1
    """

    def __init__(self, edges):
        self.edges = edges
        self.adj = {}
        for eid, e in edges.items():
            a, b = e["from_node"], e["to_node"]
            self.adj.setdefault(a, []).append((b, eid))
            if not e.get("oneway_walk"):
                self.adj.setdefault(b, []).append((a, eid))

    def __contains__(self, node_id):
        return node_id in self.adj

    def neighbours(self, node_id):
        return self.adj.get(node_id, [])

    def node_ids(self):
        return list(self.adj.keys())

    # -- การตรวจสุขภาพของ graph ------------------------------------------
    def connected_component(self, start):
        """คืนเซ็ตของ node ที่เดินถึงได้จาก start"""
        seen = set([start])
        stack = [start]
        while stack:
            cur = stack.pop()
            for nb, _ in self.neighbours(cur):
                if nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        return seen

    def health_report(self, all_node_ids=None):
        """ใช้ยืนยันว่า node/edge ที่ route ได้จริงมีกี่จุด

        รายงาน node โดดเดี่ยว และ node ที่ไม่อยู่ใน component ใหญ่สุด
        """
        nodes = self.node_ids()
        report = {
            "nodes_in_graph": len(nodes),
            "edges": len(self.edges),
            "orphan_nodes": [],
            "largest_component_size": 0,
            "unreachable_from_largest": [],
        }
        if all_node_ids:
            report["orphan_nodes"] = sorted(set(all_node_ids) - set(nodes))
        if not nodes:
            return report

        best = set()
        unvisited = set(nodes)
        while unvisited:
            comp = self.connected_component(next(iter(unvisited)))
            unvisited -= comp
            if len(comp) > len(best):
                best = comp
        report["largest_component_size"] = len(best)
        report["unreachable_from_largest"] = sorted(set(nodes) - best)
        return report
