#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""วางกราฟเดินเท้าของ demo ลงบนถนนจริงจาก OpenStreetMap

    python3 tools/apply_osm_geometry.py            # ใช้ cache ใน data/demo_pack/osm/ (ไม่ต่อเน็ต)
    python3 tools/apply_osm_geometry.py --fetch    # ดาวน์โหลดจาก Overpass ใหม่ก่อน (ต้องต่อเน็ต)

ทำอะไร
  1. ปักหมุด node N01-N30 บนตำแหน่งจริง
       osm_poi           ตรงกับสถานที่ใน OSM (ทางออก MRT, วัด, ร้าน)
       osm_intersection  จุดตัดของถนน 2 สายตามชื่อใน OSM
       osm_midpoint      กึ่งกลางทางเดินจริงระหว่าง node 2 จุด บนถนนสายเดียวกัน
       osm_estimate      ไม่มีจุดอ้างอิงตรง ๆ ใช้ affine fit จากผัง schematic แล้ว snap ลงทางเดิน
     ทุกแบบ snap ลง node ของโครงข่ายทางเดิน OSM ที่เชื่อมถึงกัน
  2. เส้นของแต่ละ edge = ทางเดินสั้นสุดบนโครงข่าย OSM ระหว่าง node ปลายทั้งสอง
     เขียนลง edge_geometry.json และใช้ความยาวจริงแทน length_m เดิม
  3. อัปเดตพิกัด POI ที่มีตำแหน่งจริงใน OSM

ไม่แตะคะแนน (edge_scores.csv) คะแนนยังเป็น mock จนกว่าจะลงสำรวจ data_label จึงยังเป็น mock
ข้อมูล OSM ใช้สัญญาอนุญาต ODbL ต้องแสดง "© OpenStreetMap contributors"
"""
import csv
import heapq
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACK = os.path.join(ROOT, "data", "demo_pack")
CACHE = os.path.join(PACK, "osm")
WAYS_CACHE = os.path.join(CACHE, "walk_ways.json")
ANCHORS_CACHE = os.path.join(CACHE, "anchors.json")
GEOM_OUT = os.path.join(PACK, "edge_geometry.json")
sys.path.insert(0, os.path.join(ROOT, "src"))
from comfort_router.net import https_context  # noqa: E402

OVERPASS = "https://overpass-api.de/api/interpreter"
BBOX = "13.7290,100.5030,13.7465,100.5225"
WALK_HIGHWAY = ("footway|pedestrian|path|steps|living_street|residential|service|unclassified|"
                "tertiary|tertiary_link|secondary|secondary_link|primary|primary_link|corridor|track")

# ชื่อถนนใน OSM (สะกดตาม OSM) ที่ใช้หาจุดตัด
STREETS = {
    "CK": {"ถนนเจริญกรุง"},
    "YW": {"ถนนเยาวราช"},
    "TI": {"ซอยเจริญกรุง 16", "ซอยเยาวราช 6", "ซอยเยาวราช 11"},  # ตรอกอิสรานุภาพ ใน OSM
    "PD": {"ถนนผดุงด้าว"},
    "SS": {"ถนนทรงสวัสดิ์"},
    "SP": {"ซอยวานิช 1"},
    "SW": {"ถนนทรงวาด"},
    "W2": {"ซอยวาณิช 2"},
}

# สถานที่จริงใน OSM: anchor key -> (osm type, osm id)
ANCHOR_IDS = {
    "mrt_wat_mangkon_exit1": ("node", 12712575273),
    "wat_mangkon_kamalawat": ("way", 301157259),
    "mrt_hua_lamphong_exit1": ("node", 358536242),
    "coffee_talad_noi": ("node", 6734162786),
    "hong_sieng_kong": ("node", 9329112618),
    "so_heng_tai": ("node", 9321020617),
    "rong_kueak_shrine": ("way", 1157161871),
}

# วิธีวางแต่ละ node
NODE_PLAN = {
    "N01": ("osm_poi", "mrt_wat_mangkon_exit1"),
    "N22": ("osm_poi", "wat_mangkon_kamalawat"),
    "N30": ("osm_poi", "mrt_hua_lamphong_exit1"),
    "N21": ("osm_poi", "coffee_talad_noi"),
    "N26": ("osm_poi", "hong_sieng_kong"),
    "N19": ("osm_poi", "so_heng_tai"),
    "N20": ("osm_poi", "rong_kueak_shrine"),
    "N02": ("osm_intersection", ("CK", "TI")),
    "N03": ("osm_intersection", ("CK", "PD")),
    "N04": ("osm_intersection", ("CK", "SS")),
    "N07": ("osm_intersection", ("YW", "TI")),
    "N08": ("osm_intersection", ("YW", "PD")),
    "N09": ("osm_intersection", ("YW", "SS")),
    "N11": ("osm_intersection", ("SP", "TI")),
    "N13": ("osm_intersection", ("SP", "SS")),
    "N15": ("osm_intersection", ("SW", "TI")),
    "N16": ("osm_intersection", ("SW", "SS")),
    "N17": ("osm_intersection", ("SW", "W2")),
    "N12": ("osm_midpoint", ("N11", "N13")),
    "N23": ("osm_midpoint", ("N08", "N09")),
    "N18": ("osm_midpoint", ("N16", "N17")),
    # ไม่มีจุดอ้างอิงตรงใน OSM: ประมาณจากผัง แล้ว snap ลงถนนที่ระบุ (None = ทางเดินที่ใกล้ที่สุด)
    "N05": ("osm_estimate", "CK"),
    "N06": ("osm_estimate", "CK"),
    "N10": ("osm_estimate", "YW"),
    "N14": ("osm_estimate", None),
    "N24": ("osm_estimate", "W2"),
    "N25": ("osm_estimate", None),
    "N27": ("osm_estimate", None),
    "N28": ("osm_estimate", None),
    "N29": ("osm_estimate", None),
}

# POI ที่มีตำแหน่งจริงใน OSM (ที่เหลือใช้พิกัดของ node ที่ผูกอยู่)
POI_ANCHOR = {
    "P01": "mrt_wat_mangkon_exit1",
    "P02": "wat_mangkon_kamalawat",
    "P09": "so_heng_tai",
    "P10": "hong_sieng_kong",
    "P11": "coffee_talad_noi",
    "P12": "rong_kueak_shrine",
    "P14": "mrt_hua_lamphong_exit1",
}


# -- download ---------------------------------------------------------------
def _overpass(query, tries=4):
    req = urllib.request.Request(
        OVERPASS, data=urllib.parse.urlencode({"data": query}).encode(),
        headers={"User-Agent": "BangkokComfortRouter/0.1 (build-time cache)",
                 "Accept": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=200, context=https_context()) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            # Overpass ตอบ 429/502/504 ตอนคนใช้เยอะ รอแล้วลองใหม่
            if e.code not in (429, 502, 503, 504) or i == tries - 1:
                raise
            wait = 15 * (i + 1)
            print("  Overpass HTTP %d, retry in %d s ..." % (e.code, wait))
            time.sleep(wait)


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    print("  downloading walkable ways from Overpass (about 40 s) ...")
    d = _overpass('[out:json][timeout:150];way["highway"~"^(%s)$"]["access"!~"^(private|no)$"]'
                  '["foot"!~"^no$"](%s);out geom;' % (WALK_HIGHWAY, BBOX))
    ways = [{"id": w["id"], "highway": w["tags"].get("highway", ""),
             "name": w["tags"].get("name", ""), "nodes": w["nodes"],
             "coords": [[g["lat"], g["lon"]] for g in w["geometry"]]}
            for w in d["elements"] if w["type"] == "way"]
    meta = {"source": "OpenStreetMap via Overpass API", "license": "ODbL 1.0",
            "attribution": "© OpenStreetMap contributors",
            "osm_timestamp": d.get("osm3s", {}).get("timestamp_osm_base", ""), "bbox": BBOX}
    with open(WAYS_CACHE, "w", encoding="utf-8") as f:
        json.dump(dict(meta, ways=ways), f, ensure_ascii=False, separators=(",", ":"))
    print("  downloading anchors ...")
    parts = "".join('%s(%d);' % (t, i) for t, i in ANCHOR_IDS.values())
    a = _overpass("[out:json][timeout:60];(%s);out center tags;" % parts)
    by = dict(((e["type"], e["id"]), e) for e in a["elements"])
    anchors = {}
    for key, ref in ANCHOR_IDS.items():
        e = by[ref]
        c = e.get("center") or {"lat": e["lat"], "lon": e["lon"]}
        anchors[key] = {"osm": "%s/%d" % ref, "name": e.get("tags", {}).get("name", ""),
                        "lat": c["lat"], "lon": c["lon"]}
    with open(ANCHORS_CACHE, "w", encoding="utf-8") as f:
        json.dump(dict(meta, anchors=anchors), f, ensure_ascii=False, indent=1)
    print("  cached %d ways, %d anchors -> %s" % (len(ways), len(anchors), CACHE))


# -- graph ------------------------------------------------------------------
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


class WalkGraph(object):
    def __init__(self, ways):
        self.coord, self.adj, self.street = {}, {}, {}
        for w in ways:
            for nid, c in zip(w["nodes"], w["coords"]):
                self.coord[nid] = (c[0], c[1])
                self.street.setdefault(nid, set()).add(w["name"])
            for a, b in zip(w["nodes"], w["nodes"][1:]):
                d = hav(self.coord[a], self.coord[b])
                self.adj.setdefault(a, {})[b] = d
                self.adj.setdefault(b, {})[a] = d
        # เก็บเฉพาะ component ที่ใหญ่ที่สุด กัน snap ไปลงเกาะทางเดินที่เดินออกไม่ได้
        seen, best = set(), set()
        for s in self.adj:
            if s in seen:
                continue
            comp, stack = {s}, [s]
            while stack:
                for v in self.adj[stack.pop()]:
                    if v not in comp:
                        comp.add(v)
                        stack.append(v)
            seen |= comp
            if len(comp) > len(best):
                best = comp
        self.main = best

    def on_street(self, key):
        names = STREETS[key]
        return set(n for n in self.main if self.street.get(n, set()) & names)

    def nearest(self, ll, among=None, exclude=()):
        pool = among if among else self.main
        return min((n for n in pool if n not in exclude), key=lambda n: hav(ll, self.coord[n]))

    def path(self, a, b):
        dist, prev, pq = {a: 0.0}, {}, [(0.0, a)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == b:
                break
            if d > dist[u]:
                continue
            for v, w in self.adj[u].items():
                nd = d + w
                if nd < dist.get(v, float("inf")):
                    dist[v], prev[v] = nd, u
                    heapq.heappush(pq, (nd, v))
        if b not in dist:
            raise ValueError("no OSM walking path %s -> %s" % (a, b))
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out[::-1], dist[b]


def affine_fit(pairs):
    """least squares: (x, y) -> lat และ (x, y) -> lon ด้วย [x, y, 1]"""
    def solve(rows, ys):
        # normal equations 3x3
        m = [[sum(r[i] * r[j] for r in rows) for j in range(3)] for i in range(3)]
        v = [sum(r[i] * y for r, y in zip(rows, ys)) for i in range(3)]
        for c in range(3):
            p = max(range(c, 3), key=lambda r: abs(m[r][c]))
            m[c], m[p], v[c], v[p] = m[p], m[c], v[p], v[c]
            for r in range(3):
                if r != c:
                    f = m[r][c] / m[c][c]
                    m[r] = [a - f * b for a, b in zip(m[r], m[c])]
                    v[r] -= f * v[c]
        return [v[i] / m[i][i] for i in range(3)]
    rows = [(x, y, 1.0) for (x, y), _ in pairs]
    ca = solve(rows, [ll[0] for _, ll in pairs])
    co = solve(rows, [ll[1] for _, ll in pairs])
    return lambda x, y: (ca[0] * x + ca[1] * y + ca[2], co[0] * x + co[1] * y + co[2])


# -- csv helpers --------------------------------------------------------------
def read_csv(name):
    with open(os.path.join(PACK, name), newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write_csv(name, fields, rows):
    with open(os.path.join(PACK, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# -- main ---------------------------------------------------------------------
def apply(verbose=True):
    log = print if verbose else (lambda *a, **k: None)
    if not (os.path.exists(WAYS_CACHE) and os.path.exists(ANCHORS_CACHE)):
        raise IOError("ไม่พบ cache OSM ใน %s - รันด้วย --fetch ก่อน (ต้องต่อเน็ต)" % CACHE)
    with open(WAYS_CACHE, encoding="utf-8") as f:
        osm = json.load(f)
    with open(ANCHORS_CACHE, encoding="utf-8") as f:
        anchors = json.load(f)["anchors"]
    G = WalkGraph(osm["ways"])
    log("  OSM %s · %d ways · walk network %d nodes" % (osm["osm_timestamp"], len(osm["ways"]), len(G.main)))

    nfields, nodes = read_csv("nodes.csv")
    efields, edges = read_csv("edges.csv")
    pfields, pois = read_csv("demo_pois.csv")
    N = dict((r["node_id"], r) for r in nodes)
    missing = set(N) - set(NODE_PLAN)
    if missing:
        raise ValueError("NODE_PLAN ไม่มีวิธีวาง node: %s" % sorted(missing))

    osm_of, used = {}, set()

    def place(nid, osm_id, how, note):
        if osm_id in used:
            raise ValueError("%s snap ซ้ำกับ node อื่นที่ OSM %s" % (nid, osm_id))
        used.add(osm_id)
        osm_of[nid] = (osm_id, how, note)

    order = ("osm_poi", "osm_intersection", "osm_midpoint", "osm_estimate")
    for how in order:
        for nid in sorted(n for n, p in NODE_PLAN.items() if p[0] == how):
            arg = NODE_PLAN[nid][1]
            if how == "osm_poi":
                a = anchors[arg]
                place(nid, G.nearest((a["lat"], a["lon"]), exclude=used), how,
                      "%s (%s)" % (a["name"], a["osm"]))
            elif how == "osm_intersection":
                common = G.on_street(arg[0]) & G.on_street(arg[1])
                if not common:
                    raise ValueError("%s: ไม่พบจุดตัด %s x %s ใน OSM" % (nid, arg[0], arg[1]))
                # หลายจุด (เช่นถนนคู่) ใช้จุดที่ใกล้ node ข้างเคียงที่วางแล้ว ถ้าไม่มีใช้ id น้อยสุด
                place(nid, sorted(common)[0], how, "%s x %s" % arg)
            elif how == "osm_midpoint":
                p, length = G.path(osm_of[arg[0]][0], osm_of[arg[1]][0])
                acc, mid = 0.0, p[len(p) // 2]
                for u, v in zip(p, p[1:]):
                    acc += G.adj[u][v]
                    if acc >= length / 2:
                        mid = v
                        break
                place(nid, mid if mid not in used else G.nearest(G.coord[mid], exclude=used),
                      how, "กึ่งกลาง %s-%s" % arg)
    # affine จากผัง schematic -> พิกัดจริง ใช้ node ที่วางแล้วเป็นจุดอ้างอิง
    pairs = [((float(N[n]["local_x_m"]), float(N[n]["local_y_m"])), G.coord[o[0]])
             for n, o in osm_of.items()]
    to_ll = affine_fit(pairs)
    resid = [hav(to_ll(*xy), ll) for xy, ll in pairs]
    log("  affine fit from %d anchors: median residual %.0f m, max %.0f m"
        % (len(resid), sorted(resid)[len(resid) // 2], max(resid)))
    for nid in sorted(n for n, p in NODE_PLAN.items() if p[0] == "osm_estimate"):
        street = NODE_PLAN[nid][1]
        guess = to_ll(float(N[nid]["local_x_m"]), float(N[nid]["local_y_m"]))
        pool = G.on_street(street) if street else None
        place(nid, G.nearest(guess, among=pool, exclude=used), "osm_estimate",
              "ประมาณจากผัง snap ลง %s" % (street or "ทางเดินที่ใกล้สุด"))

    for nid, r in N.items():
        o, how, note = osm_of[nid]
        lat, lon = G.coord[o]
        moved = hav((float(r["lat"]), float(r["lon"])), (lat, lon)) if r["coord_source"] == "synthetic_schematic" else None
        r["lat"], r["lon"] = "%.6f" % lat, "%.6f" % lon
        r["coord_source"] = how
        if moved is not None:
            log("    %s %-17s %-40s moved %4.0f m" % (nid, how, note[:40], moved))
    write_csv("nodes.csv", nfields, nodes)

    geom, long_edges = {}, []
    for r in edges:
        a, b = osm_of[r["from_node"]][0], osm_of[r["to_node"]][0]
        p, length = G.path(a, b)
        old = float(r["length_m"])
        straight = hav(G.coord[a], G.coord[b])
        if straight > 0 and length / straight > 1.8:
            long_edges.append((r["edge_id"], round(length), round(straight)))
        geom[r["edge_id"]] = {"from": r["from_node"], "to": r["to_node"],
                              "length_m": round(length, 1),
                              "coords": [[round(G.coord[n][0], 6), round(G.coord[n][1], 6)] for n in p]}
        r["length_m"] = "%.1f" % length
        r["geometry_source"] = "osm_shortest_walk"
        log("    %-9s %-30s %6.1f -> %6.1f m" % (r["edge_id"], r["street_name_en"][:30], old, length))
    write_csv("edges.csv", efields, edges)
    with open(GEOM_OUT, "w", encoding="utf-8") as f:
        json.dump({"source": osm["source"], "license": osm["license"], "attribution": osm["attribution"],
                   "osm_timestamp": osm["osm_timestamp"],
                   "method": "shortest walking path on the OSM network between the two snapped end nodes",
                   "edges": geom}, f, ensure_ascii=False, separators=(",", ":"))
    if long_edges:
        log("  edges whose real path is > 1.8x the straight line (ผังเดิมอาจไม่มีทางตรงจริง): %s" % long_edges)

    for r in pois:
        key = POI_ANCHOR.get(r["poi_id"])
        if key:
            r["lat"], r["lon"] = "%.6f" % anchors[key]["lat"], "%.6f" % anchors[key]["lon"]
        else:
            r["lat"], r["lon"] = N[r["nearest_node"]]["lat"], N[r["nearest_node"]]["lon"]
    write_csv("demo_pois.csv", pfields, pois)

    att = os.path.join(PACK, "ATTRIBUTION.md")
    mark = "<!-- osm-geometry -->"
    text = open(att, encoding="utf-8").read() if os.path.exists(att) else ""
    if mark not in text:
        with open(att, "a", encoding="utf-8") as f:
            f.write("\n%s\n## พิกัดและเส้นทางเดินจาก OpenStreetMap\n\n"
                    "พิกัด node, POI และเส้นของ edge มาจาก OpenStreetMap (%s) "
                    "© OpenStreetMap contributors สัญญาอนุญาต ODbL 1.0 "
                    "https://www.openstreetmap.org/copyright\n"
                    "สร้างด้วย tools/apply_osm_geometry.py · คะแนนของแต่ละช่วงยังเป็นข้อมูลจำลอง\n"
                    % (mark, osm["osm_timestamp"]))
    log("  wrote nodes.csv, edges.csv, demo_pois.csv, edge_geometry.json")


if __name__ == "__main__":
    print("Bangkok Comfort Router - apply OSM geometry")
    if "--fetch" in sys.argv:
        fetch()
    apply()
