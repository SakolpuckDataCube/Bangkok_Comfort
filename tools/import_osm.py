#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
import_osm.py - แทนข้อมูล schematic (mock) ใน data/demo_pack ด้วยข้อมูลจริงจาก OpenStreetMap
ที่ cache ไว้ใน data/raw (ไม่ต่อเน็ต ไม่เรียก Overpass, stdlib อย่างเดียว, deterministic)

pipeline
    python3 tools/build_demo_pack.py   # ฐาน schematic (mock) - สคริปต์นี้ถูกเรียกต่อให้อัตโนมัติ
    python3 tools/import_osm.py        # ข้อมูลจริงจาก OSM ทับลงใน data/demo_pack

สิ่งที่คงไว้: ทุก ID (N01..N30, E-XX-NN, P01..P15, S01..S03, PH01..) และทุกคอลัมน์ที่โค้ดอ่าน
สิ่งที่เปลี่ยน: พิกัด, ความยาว, geometry, คะแนน 5 ตัว, h_over_w, awning_cover, has_steps,
              พิกัด/เวลาเปิดของ POI, ช่องภาพใน photo_manifest.csv, weather.json, ATTRIBUTION.md
ป้ายข้อมูลใหม่ osm_derived = "คำนวณจาก OpenStreetMap ไม่ได้สำรวจจริง" (ไม่ใช่ pilot_assessed)

ข้อจำกัดที่ต้องรู้ (รายละเอียดใน docs/osm_mapping.md)
  - กราฟของทีมเป็น schematic โทโพโลยีจึงไม่ตรงกับถนนจริงทุกจุด node ที่ชื่อไม่มีใน OSM
    ถูกจับคู่ด้วยวิธี approx/uncertain และรายงานไว้
  - edge ทุกเส้น = เส้นทางเดินสั้นสุดบนกราฟ OSM จริง ที่ให้ราคาถูกกว่าถ้าอยู่บนถนนชื่อเดียวกัน
"""
import argparse
import csv
import heapq
import html
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "data", "raw")
PACK = os.path.join(ROOT, "data", "demo_pack")
DOCS = os.path.join(ROOT, "docs")

QUERY_BBOX = "13.7300,100.5040,13.7460,100.5160"  # S,W,N,E ของ query ใน osm_ways.json / osm_pois.json

# ---------------------------------------------------------------------------
# 1) ตารางจับคู่ node ของทีม -> node จริงใน OSM
#    (node_id, วิธี, ข้อมูลจับคู่, คุณภาพ, คำอธิบาย)
#    วิธี  "node"  = ระบุ OSM node id ตรง ๆ  ข้อมูล = (osm_id, [ชื่อถนนที่ต้องมาบรรจบ])
#          "poi"   = node เดินได้ที่ใกล้ feature ของ OSM ที่สุด  ข้อมูล = (type, id)
#    คุณภาพ exact = จุดตัดของถนนชื่อเดียวกับที่ทีมตั้งชื่อ (สคริปต์ตรวจชื่อให้)
#           approx = เลือกจุดที่ใกล้เคียงที่สุดตามเหตุผลที่เขียนไว้
#           uncertain = ไม่มีของจริงที่ตรงชื่อ ใช้จุดแทน ต้องให้คนตรวจ
# ---------------------------------------------------------------------------
MAPPING = [
    ("N01", "node", (12712575273, []), "exact",
     "MRT วัดมังกร ทางออก 1 (railway=subway_entrance ref=1) ตามที่กำหนด"),
    ("N02", "node", (280294778, ["Soi Charoen Krung 16", "Charoen Krung Road"]), "exact",
     "ตรอกอิสรานุภาพ = ชื่อเก่า (old_name) ของ ซอยเจริญกรุง 16 / ซอยเยาวราช 6 / ซอยเยาวราช 11 ใน OSM"
     " ปลายเหนือของตรอกชนถนนเจริญกรุง"),
    ("N03", "node", (332068277, ["Phadung Dao Road", "Charoen Krung Road"]), "exact",
     "ถนนเจริญกรุง x ถนนผดุงด้าว"),
    ("N04", "node", (280751206, ["Song Sawat Road", "Charoen Krung Road"]), "exact",
     "ถนนเจริญกรุง x ถนนทรงสวัสดิ์"),
    ("N05", "node", (11917933237, ["Song Wat Road", "Charoen Krung Road"]), "approx",
     "ใน OSM ซอยวานิช 2 ไม่ชนถนนเจริญกรุงโดยตรง (วิ่งขนานฝั่งตะวันตก) เลือกจุดบนเจริญกรุงที่ตรงกับ"
     " ปลายเหนือของซอยวานิช 2 คือจุดตัดกับถนนทรงวาด"),
    ("N06", "node", (11465359615, ["Yotha Road", "Charoen Krung Road"]), "exact",
     "ถนนเจริญกรุง x ถนนโยธา (ทีมเรียกซอยโยธา)"),
    ("N07", "node", (3096838144, ["Yaowarat Road", "Soi Yaowarat 6"]), "exact",
     "ถนนเยาวราช x ตรอกอิสรานุภาพ (= ซอยเยาวราช 6 / 11)"),
    ("N08", "node", (332068276, ["Phadung Dao Road", "Yaowarat Road"]), "exact",
     "ถนนเยาวราช x ถนนผดุงด้าว"),
    ("N09", "node", (268267248, ["Song Sawat Road", "Yaowarat Road"]), "exact",
     "ถนนเยาวราช x ถนนทรงสวัสดิ์"),
    ("N10", "node", (1699503333, ["Yaowarat Road", "Charoen Krung Road"]), "approx",
     "ปลายตะวันออกของถนนเยาวราช = จุดตัดกับถนนเจริญกรุง (ชื่อ 'east end' ไม่ใช่จุดตัดที่ระบุชัด)"),
    ("N11", "node", (280293671, ["Soi Wanit 1", "Soi Yaowarat 11"]), "exact",
     "สำเพ็ง (ซอยวานิช 1) x ตรอกอิสรานุภาพ (ซอยเยาวราช 11)"),
    ("N12", "node", (280293663, ["Soi Wanit 1", "Yaowaphanit Road"]), "approx",
     "'กลางซอยสำเพ็ง' เลือกจุดตัดบนสำเพ็งที่อยู่ระหว่าง N11 กับ N13"),
    ("N13", "node", (280293667, ["Soi Wanit 1", "Song Sawat Road"]), "approx",
     "ปลายตะวันออกของสำเพ็ง = จุดตัดกับถนนทรงสวัสดิ์"),
    ("N14", "node", (1800231966, ["Soi Wanit 2"]), "uncertain",
     "ใน OSM สำเพ็ง (ซอยวานิช 1) กับซอยวานิช 2 ไม่ตัดกัน ใช้จุดบนซอยวานิช 2 ใกล้ปลายเหนือ"
     " (ซอยภานุรังษี) แทน"),
    ("N15", "node", (280294037, ["Song Wat Road", "Soi Yaowarat 11"]), "approx",
     "ปลายตะวันตกของทรงวาดในพื้นที่นี้ = จุดที่ตรอกอิสรานุภาพ (ซอยเยาวราช 11) ชนทรงวาด"),
    ("N16", "node", (2496804685, ["Song Wat Road", "Song Sawat Road"]), "exact",
     "ถนนทรงวาด x ถนนทรงสวัสดิ์ (ถนนคู่ one-way มี 2 node เลือกฝั่งตะวันออก)"),
    ("N17", "node", (11799179640, ["Song Wat Road", "Soi Wanit 2"]), "exact",
     "ถนนทรงวาด x ซอยวานิช 2"),
    ("N18", "node", (280294059, ["Song Wat Road", "Tri Mit Road"]), "approx",
     "'ทรงวาดกลางถนน' เลือกจุดบนทรงวาดระหว่าง N16 กับ N17 (ตัดถนนไตรมิตร)"),
    ("N19", "poi", ("node", 9321020617), "approx",
     "ตรอกตลาดน้อยด้านเหนือ ผูกกับบ้านโซวเฮงไถ่ (P09) ใช้ node เดินได้ที่ใกล้ที่สุด"),
    ("N20", "node", (3265831709, ["Soi Wanit 2", "Tranok Sanchao Rong'gneak"]), "approx",
     "ตรอกตลาดน้อยด้านใต้ ผูกกับศาลเจ้าโรงเกือก (P12) = จุดที่ตรอกศาลเจ้าโรงเกือกชนซอยวานิช 2"),
    ("N21", "poi", ("node", 6734162786), "exact",
     "Coffee Talad Noi (amenity=cafe) ใช้ node เดินได้ที่ใกล้ร้านที่สุด"),
    ("N22", "poi", ("way", 301157259), "approx",
     "วัดมังกรกมลาวาส (place_of_worship) ใช้ node เดินได้ที่ใกล้ศูนย์กลางพื้นที่วัดที่สุด"),
    ("N23", "node", (6652606336, ["Yaowarat Road"]), "approx",
     "ชื่อ 'เยาวราช x ซอยเยาวราช 6' ซ้ำกับ N07 ใน OSM จึงใช้จุดกลางเยาวราชระหว่าง N08 กับ N09 แทน"),
    ("N24", "node", (3265831747, ["Soi Wanit 2", "Soi Chow Su Kong"]), "uncertain",
     "ซอยวานิช 2 ด้านเหนือ ใช้จุดตัดกับซอยเจ้าซือกง (ชื่อทีมไม่ระบุจุดตัด)"),
    ("N25", "node", (3969167546, ["Soi Wanit 2", "Soi Sanchao Siang Kong"]), "uncertain",
     "ทางเชื่อมตลาดน้อย ใช้จุดตัดซอยวานิช 2 กับซอยศาลเจ้าเซียงกง (ชื่อทีมไม่ระบุจุดตัด)"),
    ("N26", "poi", ("node", 9329112618), "exact",
     "ฮงเซียงกง (amenity=cafe) ใช้ node เดินได้ที่ใกล้ที่สุด"),
    ("N27", "node", (888040457, ["Soi Charoen Krung 20", "Charoen Krung Road"]), "approx",
     "ทางเชื่อมเจริญกรุงใต้ ใช้จุดตัดเจริญกรุงกับซอยเจริญกรุง 20 (ระหว่าง N05 กับ N06)"),
    ("N28", "node", (280293664, ["Soi Wanit 1"]), "uncertain",
     "ตรอกมีหลังคาฝั่งตะวันตก: OSM มีทางมีหลังคาในพื้นที่เป็นช่วงสั้น ๆ ไม่ใช่ตรอกยาว ใช้จุดบนสำเพ็งแทน"),
    ("N29", "node", (3578835673, ["Soi Wanit 1"]), "uncertain",
     "ตรอกมีหลังคาฝั่งตะวันออก ใช้จุดบนสำเพ็งใกล้ N13 แทน (เหตุผลเดียวกับ N28)"),
    ("N30", "poi", ("way", 434839896), "uncertain",
     "ไม่มี MRT หัวลำโพงใน cache (นอก bbox) ใช้ node เดินได้ใกล้ท่าเรือหัวลำโพง (building=yes name=Hua Lamphong Pier)"
     " เป็นตัวแทนทิศทาง ไม่ใช่ตำแหน่งสถานี ป้ายข้อมูลยังเป็น mock"),
]
PROXY_NODES = {"N30"}      # ตำแหน่งตัวแทน ไม่ใช่ของจริง -> data_label ยังเป็น mock

# ชื่อถนน OSM ที่ตรงกับ street_id ของทีม (None = ทีมตั้งชื่อเอง ไม่มีใน OSM จึงใช้ทางสั้นสุด)
STREET_OSM_NAMES = {
    "CK": {"Charoen Krung Road"}, "YW": {"Yaowarat Road"}, "SP": {"Soi Wanit 1"},
    "SW": {"Song Wat Road"}, "TI": {"Soi Charoen Krung 16", "Soi Yaowarat 6", "Soi Yaowarat 11"},
    "PD": {"Phadung Dao Road"}, "PD2": {"Phadung Dao Road"}, "SS": {"Song Sawat Road"},
    "W2": {"Soi Wanit 2"}, "AR": {"Soi Wanit 1"}, "TNB": {"Soi Wanit 2"},
    "CP": {"Soi Charoen Phanit"}, "Y6": {"Soi Yaowarat 6"}, "CKL": {"Charoen Krung Road"},
    "W2B": {"Soi Wanit 2"},
}
NAMED_PREFERENCE = 2.0      # ทางนอกถนนชื่อเดียวกันแพงขึ้น 2 เท่า
STEPS_PENALTY = 4.0         # เลี่ยง highway=steps ถ้ามีทางอื่น

WALKABLE = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
            "service", "pedestrian", "footway", "path", "steps", "corridor"}
EXCLUDED_SERVICE = {"parking_aisle", "drive-through"}
# walkability_score: proxy จากประเภทถนน OSM (ไม่ใช่คุณภาพทางเท้า) ดู docs/data-derivation.md
WALK_CLASS = {"pedestrian": 1.0, "footway": 0.9, "path": 0.8, "corridor": 0.8, "living_street": 0.8,
              "residential": 0.7, "service": 0.6, "unclassified": 0.6, "tertiary": 0.45,
              "secondary": 0.3, "primary": 0.25, "steps": 0.3}
ROAD_CLASS = {"primary": 1.0, "secondary": 2 / 3, "tertiary": 1 / 3}

# ---------------------------------------------------------------------------
# เรขาคณิต
# ---------------------------------------------------------------------------
LAT0, LON0 = 13.737, 100.512
KX = 111320 * math.cos(math.radians(LAT0))
KY = 110540.0


def haversine(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def xy(lat, lon):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def point_seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def dist_polyline(p, poly):
    if len(poly) == 1:
        return math.hypot(p[0] - poly[0][0], p[1] - poly[0][1])
    return min(point_seg_dist(p, a, b) for a, b in zip(poly, poly[1:]))


def in_poly(p, poly):
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def dist_area(p, poly):
    return 0.0 if len(poly) >= 3 and in_poly(p, poly) else dist_polyline(p, poly + poly[:1])


def polyline_len(poly):
    return sum(math.dist(a, b) for a, b in zip(poly, poly[1:]))


def walk_along(poly, s):
    """จุดและ tangent หน่วย ที่ระยะ s ตามเส้น"""
    for a, b in zip(poly, poly[1:]):
        d = math.dist(a, b)
        if d == 0:
            continue
        if s <= d:
            t = s / d
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        s -= d
    a, b = [(p, q) for p, q in zip(poly, poly[1:]) if math.dist(p, q) > 0][-1]
    d = math.dist(a, b)
    return b, ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


MIN_LEN, STEP = 30.0, 10.0
ENCL_R = 10.0
TREE_R, TREE_TARGET = 12.0, 3.0
POI_R, SHOP_R, MARKET_R, COVER_R = 30.0, 15.0, 30.0, 4.0
UNKNOWN_HOURS_WEIGHT = 0.3
FOOD_NIGHT = {"restaurant", "cafe", "bar", "fast_food", "pub", "nightclub", "marketplace"}
EVAL_DAY, EVAL_MIN = 5, 20 * 60          # เสาร์ 20:00 (Mo=0)
DEFAULT_LEVELS, LEVEL_H = 3, 3.0         # ตึกที่ไม่มี building:levels ใช้ 3 ชั้น (มัธยฐานของตึกที่มีค่า) x 3 m
RAY_MAX = 25.0
HW_MIN_SAMPLES_FRAC = 0.3


def effective_line(poly):
    L = polyline_len(poly)
    if L >= MIN_LEN:
        return poly, L
    mid, tan = walk_along(poly, L / 2) if L > 0 else (poly[0], (1.0, 0.0))
    h = MIN_LEN / 2
    return [(mid[0] - tan[0] * h, mid[1] - tan[1] * h), (mid[0] + tan[0] * h, mid[1] + tan[1] * h)], MIN_LEN


def samples(poly, L):
    n = max(1, round(L / STEP))
    return [walk_along(poly, (i + 0.5) * L / n) for i in range(n)]


class Grid(object):
    def __init__(self, cell=40.0):
        self.cell, self.d = cell, defaultdict(list)

    def add(self, obj, poly):
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for i in range(int(min(xs) // self.cell), int(max(xs) // self.cell) + 1):
            for j in range(int(min(ys) // self.cell), int(max(ys) // self.cell) + 1):
                self.d[(i, j)].append(obj)

    def near(self, p):
        return self.d.get((int(p[0] // self.cell), int(p[1] // self.cell)), [])


# ---------------------------------------------------------------------------
# opening_hours ของ OSM (ชุดย่อย) - ตรรกะเดียวกับ scripts/build_demo_pack.py ของ data repo
# ---------------------------------------------------------------------------
OSM_DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
TEAM_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _tm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _days(spec):
    out = set()
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            if a not in OSM_DAYS or b not in OSM_DAYS:
                return None
            i, j = OSM_DAYS.index(a), OSM_DAYS.index(b)
            out.update({(i + k) % 7 for k in range(((j - i) % 7) + 1)})
        elif part in OSM_DAYS:
            out.add(OSM_DAYS.index(part))
        elif part == "PH":
            continue
        else:
            return None
    return out


def parse_osm_hours(oh):
    """{day: [(start, end)]} หรือ None ถ้านอกชุดย่อยที่รองรับ"""
    oh = (oh or "").strip()
    if oh == "24/7":
        return dict((d, [(0, 1440)]) for d in range(7))
    table = {}
    for rule in [r.strip() for r in oh.split(";") if r.strip()]:
        m = re.match(r"^([A-Za-z][A-Za-z ,\-]*?)?\s*((?:\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}(?:\s*,\s*)?)+|off|24/7)?$", rule)
        if not m or not (m.group(1) or m.group(2)):
            return None
        days = set(range(7)) if not m.group(1) else _days(m.group(1))
        if days is None:
            return None
        body = (m.group(2) or "").strip()
        if not body:
            return None
        if m.group(1) and m.group(1).strip() == "PH" and body == "off":
            continue
        if body == "off":
            rngs = []
        elif body == "24/7":
            rngs = [(0, 1440)]
        else:
            rngs = [(_tm(a), _tm(b)) for a, b in re.findall(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", body)]
        for d in days:
            table[d] = rngs
    return table or None


def open_at(oh, day=EVAL_DAY, minute=EVAL_MIN):
    t = parse_osm_hours(oh) if oh else None
    if t is None:
        return None
    for a, b in t.get(day, []):
        if (a < b and a <= minute < b) or (a > b and minute >= a) or (a == b and a == 0):
            return True
    for a, b in t.get((day - 1) % 7, []):
        if a > b and minute < b:
            return True
    return False


def osm_hours_to_team(oh):
    """แปลง opening_hours ของ OSM เป็นรูปแบบของ hours.py (Mon-Sat 10:00-18:00;Sun closed)
    คืน None ถ้าแปลงไม่ได้อย่างปลอดภัย (ไม่เดา)"""
    t = parse_osm_hours(oh)
    if t is None:
        return None
    parts = []
    # จัดกลุ่มวันที่ช่วงเวลาเหมือนกัน เรียงตามวัน
    groups = []
    for d in range(7):
        rngs = t.get(d, [])        # ตามกติกา OSM: เมื่อมี rule ที่ระบุวัน วันที่ไม่ได้ระบุ = ปิด
        if groups and groups[-1][1] == rngs and groups[-1][0][-1] == d - 1:
            groups[-1][0].append(d)
        else:
            groups.append(([d], rngs))
    for days, rngs in groups:
        dn = TEAM_DAYS[days[0]] if len(days) == 1 else "%s-%s" % (TEAM_DAYS[days[0]], TEAM_DAYS[days[-1]])
        if not rngs:
            parts.append("%s closed" % dn)
        else:
            parts.append("%s %s" % (dn, ",".join("%02d:%02d-%02d:%02d" % (a // 60, a % 60, b // 60, b % 60)
                                                 for a, b in rngs)))
    out = ";".join(parts)
    if all(len(g[0]) == 7 for g in groups) and len(groups) == 1:
        out = out.replace("Mon-Sun", "daily", 1)
    return out


def self_test_hours():
    cases = [("24/7", True), ("Mo-Su 10:00-22:00", True), ("Mo-Su 18:00-03:00", True),
             ("Mo-Fr 08:30-16:00; PH off", False), ("Fr 20:00-02:00", False), ("Mo-Su 09:00-18:00", False),
             ("Th-Su", None), ("", None), ("Mo-Su 07:00-24:00", True)]
    for oh, want in cases:
        assert open_at(oh) == want, (oh, open_at(oh), want)
    assert osm_hours_to_team("Tu-Su 10:00-18:00") == "Mon closed;Tue-Sun 10:00-18:00"
    assert osm_hours_to_team("Mo-Su 09:00-18:00") == "daily 09:00-18:00"


# ---------------------------------------------------------------------------
# โหลดข้อมูลดิบ
# ---------------------------------------------------------------------------
def load_json(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return json.load(f)


def read_csv(name):
    with open(os.path.join(PACK, name), newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r), list(r.fieldnames)


def write_csv(name, header, rows):
    with open(os.path.join(PACK, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


class Osm(object):
    """กราฟเดินของ OSM (ทุกเส้นเดินได้สองทาง oneway ของรถไม่นำมาใช้กับคนเดิน)"""

    def __init__(self):
        ways_doc = load_json("osm_ways.json")
        self.ts_ways = ways_doc["osm3s"]["timestamp_osm_base"]
        self.ways = {}
        self.coord = {}
        self.node_ways = defaultdict(set)
        self.adj = defaultdict(list)
        for w in ways_doc["elements"]:
            t = w.get("tags", {})
            if t.get("highway") not in WALKABLE:
                continue
            if t.get("access") in ("private", "no") or t.get("foot") == "no":
                continue
            if t.get("highway") == "service" and t.get("service") in EXCLUDED_SERVICE:
                continue
            if t.get("area") == "yes":
                continue
            self.ways[w["id"]] = w
            for n, g in zip(w["nodes"], w["geometry"]):
                self.coord[n] = (g["lat"], g["lon"])
                self.node_ways[n].add(w["id"])
        for wid, w in self.ways.items():
            for a, b in zip(w["nodes"], w["nodes"][1:]):
                d = haversine(self.coord[a], self.coord[b])
                self.adj[a].append((b, d, wid))
                self.adj[b].append((a, d, wid))

    def name(self, wid):
        t = self.ways[wid]["tags"]
        return t.get("name:en") or t.get("name") or ""

    def names_at(self, node):
        out = set()
        for wid in self.node_ways.get(node, ()):
            t = self.ways[wid]["tags"]
            for k in ("name:en", "name", "old_name", "alt_name"):
                if t.get(k):
                    out.add(t[k])
            out.add(self.name(wid))
        return out

    def way_names_en(self, node):
        return {self.name(w) for w in self.node_ways.get(node, ())}

    def nearest_node(self, lat, lon, exclude=()):
        best = min((n for n in self.adj if n not in exclude), key=lambda n: (haversine(self.coord[n], (lat, lon)), n))
        return best, haversine(self.coord[best], (lat, lon))

    def shortest(self, src, dst, streets):
        """Dijkstra: ถูกลงถ้าอยู่บนถนนชื่อเดียวกับ streets (set) แพงขึ้นถ้าเป็นขั้นบันได
        คืน (nodes, [(way_id, length_m)]) หรือ None"""
        def w(wid, d):
            tags = self.ways[wid]["tags"]
            m = 1.0
            if streets and self.name(wid) not in streets:
                m *= NAMED_PREFERENCE
            if tags.get("highway") == "steps":
                m *= STEPS_PENALTY
            return d * m
        dist = {src: 0.0}
        prev = {}
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == dst:
                break
            if d > dist.get(u, math.inf):
                continue
            for v, ln, wid in self.adj[u]:
                nd = d + w(wid, ln)
                if nd < dist.get(v, math.inf):
                    dist[v] = nd
                    prev[v] = (u, wid, ln)
                    heapq.heappush(pq, (nd, v))
        if dst not in dist:
            return None
        nodes, segs, cur = [dst], [], dst
        while cur != src:
            u, wid, ln = prev[cur]
            segs.append((wid, ln))
            nodes.append(u)
            cur = u
        nodes.reverse()
        segs.reverse()
        return nodes, segs


class Context(object):
    """ต้นไม้ อาคาร ทางมีหลังคา ตลาด POI ที่เปิด จาก osm_context.json + osm_pois.json"""

    def __init__(self):
        ctx = load_json("osm_context.json")
        self.ts = ctx["osm3s"]["timestamp_osm_base"]
        pois_doc = load_json("osm_pois.json")
        self.ts_pois = pois_doc["osm3s"]["timestamp_osm_base"]
        self.trees, self.covered, self.markets = [], [], []
        self.lit_by_way = {}
        self.bgrid = Grid()
        self.n_buildings = 0
        pois = {}
        for e in ctx["elements"]:
            t = e.get("tags", {})
            geom = [xy(g["lat"], g["lon"]) for g in (e.get("geometry") or []) if g]
            if t.get("natural") == "tree" and "lat" in e:
                self.trees.append(xy(e["lat"], e["lon"]))
            elif t.get("natural") == "tree_row" and len(geom) > 1:
                L = polyline_len(geom)
                for i in range(max(1, int(L // 6) + 1)):
                    self.trees.append(walk_along(geom, min(i * 6.0, L))[0])
            if t.get("building") and e["type"] == "way" and len(geom) >= 4:
                poly = geom[:-1] if geom[0] == geom[-1] else geom
                try:
                    lv = float(t.get("building:levels", ""))
                except ValueError:
                    lv = None
                h = float(t["height"]) if re.match(r"^\d+(\.\d+)?$", t.get("height", "")) else None
                height = h if h else (lv * LEVEL_H if lv else DEFAULT_LEVELS * LEVEL_H)
                self.bgrid.add((poly, height), poly)
                self.n_buildings += 1
            is_cov = t.get("covered") == "yes" or t.get("tunnel") == "building_passage" or \
                t.get("arcade") not in (None, "no")
            if is_cov and t.get("highway") and len(geom) > 1:
                self.covered.append(geom)
            if t.get("amenity") == "marketplace":
                if e["type"] == "node":
                    self.markets.append([xy(e["lat"], e["lon"])])
                elif e.get("bounds"):
                    b = e["bounds"]
                    self.markets.append([xy(b["minlat"], b["minlon"]), xy(b["minlat"], b["maxlon"]),
                                         xy(b["maxlat"], b["maxlon"]), xy(b["maxlat"], b["minlon"])])
            if "shop" in t or "amenity" in t or "opening_hours" in t:
                c = self._centre(e)
                if c:
                    pois[(e["type"], e["id"])] = {"xy": c, "tags": t}
        for e in pois_doc["elements"]:
            t = e.get("tags", {})
            key = (e["type"], e["id"])
            lat = e.get("lat", e.get("center", {}).get("lat"))
            lon = e.get("lon", e.get("center", {}).get("lon"))
            if key not in pois and lat is not None and ("shop" in t or "amenity" in t or "opening_hours" in t):
                pois[key] = {"xy": xy(lat, lon), "tags": t}
        self.pois = list(pois.values())
        for p in self.pois:
            oh = open_at(p["tags"].get("opening_hours", ""))
            if oh is True:
                p["w"] = 1.0
            elif oh is None and p["tags"].get("amenity") in FOOD_NIGHT:
                p["w"] = UNKNOWN_HOURS_WEIGHT
            else:
                p["w"] = 0.0

    @staticmethod
    def _centre(e):
        if "lat" in e:
            return xy(e["lat"], e["lon"])
        b = e.get("bounds")
        if b:
            return xy((b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2)
        g = [p for p in (e.get("geometry") or []) if p]
        return xy(sum(p["lat"] for p in g) / len(g), sum(p["lon"] for p in g) / len(g)) if g else None

    def building_hit(self, q):
        for poly, h in self.bgrid.near(q):
            if in_poly(q, poly):
                return h
        return None


def raw_features(pts_latlon, ctx):
    poly = [xy(la, lo) for la, lo in pts_latlon]
    line, L = effective_line(poly)
    ss = samples(line, L)
    enc = cov = mkt = 0
    hw = []
    for p, (tx, ty) in ss:
        sides = []
        hit_h = []
        hit_d = []
        for nx, ny in ((-ty, tx), (ty, -tx)):
            found = None
            d = 1.0
            while d <= RAY_MAX:
                h = ctx.building_hit((p[0] + nx * d, p[1] + ny * d))
                if h is not None:
                    found = (d, h)
                    break
                d += 1.0
            sides.append(found is not None and found[0] <= ENCL_R)
            if found:
                hit_d.append(found[0])
                hit_h.append(found[1])
        enc += all(sides)
        if len(hit_d) == 2:
            hw.append((sum(hit_h) / 2.0) / max(sum(hit_d), 2.0))
        cov += any(dist_polyline(p, c) <= COVER_R for c in ctx.covered)
        mkt += any(dist_area(p, m) <= MARKET_R for m in ctx.markets)
    n = len(ss)
    trees = sum(dist_polyline(t, line) <= TREE_R for t in ctx.trees)
    shops = sum(dist_polyline(p["xy"], line) <= SHOP_R for p in ctx.pois if "shop" in p["tags"])
    open_w = sum(p["w"] for p in ctx.pois if dist_polyline(p["xy"], line) <= POI_R)
    hw.sort()
    return {
        "enclosure": enc / n, "covered": cov / n, "market": mkt / n,
        "trees": trees, "trees_100": trees / L * 100,
        "shops_100": shops / L * 100, "open_100": open_w / L * 100, "open_w": open_w,
        "hw_median": hw[len(hw) // 2] if hw else None, "hw_frac": len(hw) / n,
    }


def winsor_norm(vals, q=0.95):
    s = sorted(vals)
    hi = s[min(len(s) - 1, math.ceil(q * (len(s) - 1)))]
    lo = s[0]
    if hi <= lo:
        return [0.0] * len(vals)
    return [round(min(max((min(v, hi) - lo) / (hi - lo), 0.0), 1.0), 2) for v in vals]


def bearing_axis(pts):
    """ทิศของเส้น (องศา 0-180, ถ่วงด้วยความยาวช่วง) ใช้คิดเงา - ไม่ใช่แค่ chord ระหว่างปลายทาง"""
    sx = sy = 0.0
    for a, b in zip(pts, pts[1:]):
        dx = (b[1] - a[1]) * KX
        dy = (b[0] - a[0]) * KY
        L = math.hypot(dx, dy)
        if L == 0:
            continue
        th = math.atan2(dx, dy)            # 0 = เหนือ
        sx += L * math.cos(2 * th)
        sy += L * math.sin(2 * th)
    if sx == 0 and sy == 0:
        return None
    return round((math.degrees(math.atan2(sy, sx)) / 2.0) % 180.0, 1)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def fmt_geom(pts):
    return ";".join("%.7f %.7f" % (lo, la) for la, lo in pts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report-only", action="store_true", help="พิมพ์ผลโดยไม่เขียนไฟล์")
    args = ap.parse_args()
    self_test_hours()

    nodes_rows, nodes_hdr = read_csv("nodes.csv")
    if any(r.get("coord_source") == "osm" for r in nodes_rows):
        sys.exit("data/demo_pack ถูก import จาก OSM แล้ว รัน python3 tools/build_demo_pack.py "
                 "(สร้างฐาน schematic ใหม่ แล้วจะเรียก import_osm ต่อให้) แทนการรันสคริปต์นี้ซ้ำ")
    edges_rows, edges_hdr = read_csv("edges.csv")
    scores_rows, scores_hdr = read_csv("edge_scores.csv")
    pois_rows, pois_hdr = read_csv("demo_pois.csv")
    photo_rows, photo_hdr = read_csv("photo_manifest.csv")

    osm = Osm()
    ctx = Context()
    print("OSM: ways base %s | context base %s | %d walkable ways | %d trees %d buildings %d POIs"
          % (osm.ts_ways, ctx.ts, len(osm.ways), len(ctx.trees), ctx.n_buildings, len(ctx.pois)))

    # ---- a) nodes ---------------------------------------------------------
    old_nodes = dict((r["node_id"], r) for r in nodes_rows)
    pois_doc = load_json("osm_pois.json")["elements"]
    ctx_doc = load_json("osm_context.json")["elements"]
    feat = {}
    for e in ctx_doc + pois_doc:        # รวม tag จากทั้งสองไฟล์ (osm_pois ทับ)
        k = (e["type"], e["id"])
        if k in feat:
            merged = dict(feat[k])
            merged["tags"] = dict(feat[k].get("tags", {}), **e.get("tags", {}))
            for kk, vv in e.items():
                if kk != "tags":
                    merged.setdefault(kk, vv)
            feat[k] = merged
        else:
            feat[k] = e

    def feat_centre(e):
        if "lat" in e:
            return e["lat"], e["lon"]
        if e.get("center"):
            return e["center"]["lat"], e["center"]["lon"]
        b = e["bounds"]
        return (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2

    mapping = {}
    used = {}
    for nid, method, spec, quality, note in MAPPING:
        if method == "node":
            osm_id, need = spec
            if osm_id not in osm.adj:
                sys.exit("%s: OSM node %s ไม่อยู่ในกราฟเดิน" % (nid, osm_id))
            names = osm.names_at(osm_id)
            missing = [s for s in need if not any(s in n for n in names)]
            if missing:
                quality = "uncertain"
                note += " [สคริปต์ตรวจแล้วไม่พบชื่อ %s ที่ node นี้ -> ลดเป็น uncertain]" % ",".join(missing)
            snap = None
            how = "intersection" if len(need) >= 2 else ("named street node" if need else "given OSM node")
        else:
            e = feat[spec]
            lat, lon = feat_centre(e)
            osm_id, snap = osm.nearest_node(lat, lon, exclude=set(used))
            how = "nearest walk node to feature %s/%d" % spec
        if osm_id in used:
            sys.exit("%s และ %s ถูกจับคู่กับ OSM node เดียวกัน %s" % (used[osm_id], nid, osm_id))
        used[osm_id] = nid
        la, lo = osm.coord[osm_id]
        old = old_nodes[nid]
        mapping[nid] = {
            "osm_id": osm_id, "lat": la, "lon": lo, "quality": quality, "note": note, "how": how,
            "snap_feature_m": snap,
            "snap_old_m": haversine((float(old["lat"]), float(old["lon"])), (la, lo)),
        }
    assert set(mapping) == set(old_nodes), "ตารางจับคู่ไม่ครบทุก node ของทีม"
    n0 = mapping["N01"]
    for r in nodes_rows:
        m = mapping[r["node_id"]]
        r["lat"], r["lon"] = "%.7f" % m["lat"], "%.7f" % m["lon"]
        r["local_x_m"] = round((m["lon"] - n0["lon"]) * KX, 1)
        r["local_y_m"] = round((m["lat"] - n0["lat"]) * KY, 1)
        proxy = r["node_id"] in PROXY_NODES
        r["coord_source"] = "osm_proxy" if proxy else "osm"
        r["data_label"] = "mock" if proxy else "osm_derived"
        r["osm_node_id"] = m["osm_id"]
        r["osm_match"] = m["quality"]
    nodes_hdr += ["osm_node_id", "osm_match"]

    # ---- b) edges: เส้นทางจริงระหว่าง node ที่จับคู่แล้ว -------------------
    old_len = {}
    edge_info = {}
    for r in edges_rows:
        eid = r["edge_id"]
        old_len[eid] = float(r["length_m"])
        a, b = mapping[r["from_node"]]["osm_id"], mapping[r["to_node"]]["osm_id"]
        streets = STREET_OSM_NAMES.get(r["street_id"])
        res = osm.shortest(a, b, streets)
        if res is None:
            sys.exit("%s: ไม่มีทางเดินจริงระหว่าง %s และ %s" % (eid, r["from_node"], r["to_node"]))
        nodes, segs = res
        pts = [osm.coord[n] for n in nodes]
        length = sum(ln for _, ln in segs)
        named_len = sum(ln for wid, ln in segs if streets and osm.name(wid) in streets)
        steps_len = sum(ln for wid, ln in segs if osm.ways[wid]["tags"].get("highway") == "steps")
        if not streets:
            match, pct = "no_named_street", None
        else:
            pct = named_len / length if length else 0.0
            match = "named_full" if pct >= 0.8 else ("named_partial" if pct >= 0.4 else "named_low")
        edge_info[eid] = {
            "pts": pts, "length": length, "segs": segs, "match": match, "pct": pct,
            "steps_len": steps_len, "way_ids": sorted({wid for wid, _ in segs}),
            "street_ids": r["street_id"],
        }
    # ---- c) คะแนน ---------------------------------------------------------
    feats = dict((eid, raw_features(i["pts"], ctx)) for eid, i in edge_info.items())
    order = [r["edge_id"] for r in edges_rows]
    poi_n = dict(zip(order, winsor_norm([feats[e]["open_100"] for e in order])))
    obs_n = dict(zip(order, winsor_norm([feats[e]["shops_100"] + 2 * feats[e]["market"] for e in order])))

    def tag_frac(eid, key, vals):
        """สัดส่วนความยาวที่ way มี tag key อยู่ในชุด vals, และสัดส่วนที่มี tag ใด ๆ"""
        info = edge_info[eid]
        tot = info["length"] or 1.0
        hit = sum(ln for wid, ln in info["segs"] if osm.ways[wid]["tags"].get(key) in vals)
        known = sum(ln for wid, ln in info["segs"] if key in osm.ways[wid]["tags"])
        return hit / tot, known / tot

    # ctx.lit_by_way: lit tag อยู่บน way ใน osm_ways.json อยู่แล้ว
    scores_by_id = dict((r["edge_id"], r) for r in scores_rows)
    edge_by_id = dict((r["edge_id"], r) for r in edges_rows)
    before = {}
    after = {}
    for eid in order:
        er, sr, f, info = edge_by_id[eid], scores_by_id[eid], feats[eid], edge_info[eid]
        before[eid] = dict((k, float(sr[k])) for k in ("shade_score_day", "lighting_score_night",
                                                       "activity_score_night", "obstruction_score",
                                                       "walkability_score"))
        before[eid]["length_m"] = old_len[eid]
        poi = poi_n[eid]
        shade = f["covered"] + (1 - f["covered"]) * (0.6 * f["enclosure"] + 0.4 * min(1.0, f["trees_100"] / TREE_TARGET))
        lit_yes, lit_known = tag_frac(eid, "lit", ("yes",))
        if lit_known >= 0.5:
            light, lsrc, lconf = lit_yes / lit_known, "OSM lit tag (%.0f%% of length tagged)" % (100 * lit_known), 0.6
        else:
            dom = max(info["segs"], key=lambda s: s[1])[0]
            hw_class = osm.ways[dom]["tags"]["highway"]
            light = 0.8 * poi + 0.2 * ROAD_CLASS.get(hw_class, 0.0)
            lsrc, lconf = "proxy: open POIs + road class", 0.3
        wk = sum(WALK_CLASS[osm.ways[wid]["tags"]["highway"]] * ln for wid, ln in info["segs"]) / (info["length"] or 1.0)
        conf = min(0.5, 0.5, lconf, 0.2)          # shade, activity, lighting, obstruction (กฎของ data repo)
        # h_over_w / awning_cover: ใช้ของจริงถ้ามี ไม่งั้นคงค่าทีมและบอกชัดว่าเป็นค่าทีม
        if f["hw_median"] is not None and f["hw_frac"] >= HW_MIN_SAMPLES_FRAC:
            hw_val, hw_src = round(min(max(f["hw_median"], 0.2), 4.0), 2), "osm_buildings"
        else:
            hw_val, hw_src = float(er["h_over_w"]), "team_mock_kept"
        if f["covered"] > 0:
            aw_val, aw_src = round(f["covered"], 2), "osm_covered"
        else:
            aw_val, aw_src = float(er["awning_cover"]), "team_mock_kept"
        sr["shade_score_day"] = round(min(1.0, shade), 2)
        sr["lighting_score_night"] = round(min(1.0, light), 2)
        sr["activity_score_night"] = poi
        sr["obstruction_score"] = obs_n[eid]
        sr["walkability_score"] = round(wk, 2)
        sr["confidence"] = conf
        sr["source"] = ("OSM derived: buildings, trees, covered ways, POIs+opening_hours@Sat 20:00, highway class; "
                        "lighting=%s; walkability=proxy from highway class; OSM base ways %s context %s"
                        % (lsrc, osm.ts_ways, ctx.ts))
        sr["last_verified_at"] = ""
        sr["data_label"] = "osm_derived"
        sr["open_poi_count_20h"] = round(f["open_w"], 1)
        sr["tree_count"] = f["trees"]
        sr["enclosure_ratio"] = round(f["enclosure"], 2)
        sr["lit_osm"] = "%.2f" % (lit_yes / lit_known) if lit_known else "unknown"
        # accessibility: has_steps จาก OSM จริง ที่เหลือยังเป็นค่าจำลองของทีม
        sr["has_steps"] = 1 if info["steps_len"] > 0 else 0
        if info["steps_len"] > 0:
            sr["acc_source"] = "mock_estimate+osm_has_steps(highway=steps ways %s)" % ",".join(
                str(w) for w in info["way_ids"] if osm.ways[w]["tags"].get("highway") == "steps")
        else:
            sr["acc_source"] = "mock_estimate+osm_has_steps(none on path)"
        sr["acc_data_label"] = "mock"       # kerb/กว้าง/พื้นผิว/สิ่งกีดขวางยังเป็นค่าจำลอง
        after[eid] = dict((k, float(sr[k])) for k in before[eid] if k != "length_m")
        after[eid]["length_m"] = round(info["length"], 1)
        # edges.csv
        er["length_m"] = round(info["length"], 1)
        er["h_over_w"] = hw_val
        er["awning_cover"] = aw_val
        er["geometry_source"] = "osm"
        er["data_label"] = "osm_derived"
        er["geometry"] = fmt_geom(info["pts"])
        er["osm_way_ids"] = ",".join(map(str, info["way_ids"]))
        er["osm_match"] = info["match"]
        er["named_street_pct"] = "" if info["pct"] is None else "%.2f" % info["pct"]
        er["h_over_w_source"] = hw_src
        er["awning_source"] = aw_src
        er["bearing_deg"] = bearing_axis(info["pts"]) if info["pts"] else ""
    edges_hdr += ["geometry", "osm_way_ids", "osm_match", "named_street_pct",
                  "h_over_w_source", "awning_source", "bearing_deg"]
    scores_hdr += ["open_poi_count_20h", "tree_count", "enclosure_ratio", "lit_osm"]

    # ---- d) POI -------------------------------------------------------------
    POI_FEATURES = {
        "P01": (("node", 12712575273), "osm_feature"),
        "P02": (("way", 301157259), "osm_feature"),
        "P09": (("node", 9321020617), "osm_feature"),
        "P10": (("node", 9329112618), "osm_feature"),
        "P11": (("node", 6734162786), "osm_feature"),
        "P12": (("way", 1157161871), "osm_feature"),
    }
    # POI ที่เป็นถนน/ย่าน ไม่มี feature จุดเดียวใน OSM -> ใช้พิกัดของ node ถนนที่จับคู่แล้ว
    STREET_POIS = {"P03": "N07", "P04": "N08", "P05": "N08", "P06": None, "P07": "N16"}
    poi_changes = []
    for r in pois_rows:
        pid = r["poi_id"]
        old = (r["lat"], r["lon"], r["nearest_node"], r["opening_hours"], r["opening_hours_source"], r["data_label"])
        loc_src = "node_proxy"
        label = "mock"
        if pid in POI_FEATURES:
            key, loc_src = POI_FEATURES[pid]
            e = feat[key]
            lat, lon = feat_centre(e)
            r["lat"], r["lon"] = "%.7f" % lat, "%.7f" % lon
            label = "osm_derived"
            best = min(mapping, key=lambda n: (haversine((mapping[n]["lat"], mapping[n]["lon"]), (lat, lon)), n))
            if pid == "P01":
                best = "N01"
            r["nearest_node"] = best
            oh = e.get("tags", {}).get("opening_hours")
            conv = osm_hours_to_team(oh) if oh else None
            if conv:
                r["opening_hours"] = conv
                r["opening_hours_source"] = "osm"
        elif pid == "P06":
            e = feat[("relation", 20440796)]
            lat, lon = feat_centre(e)
            r["lat"], r["lon"] = "%.7f" % lat, "%.7f" % lon
            loc_src, label = "osm_feature", "osm_derived"
            r["nearest_node"] = min(mapping, key=lambda n: (haversine((mapping[n]["lat"], mapping[n]["lon"]), (lat, lon)), n))
        elif pid in STREET_POIS:
            m = mapping[STREET_POIS[pid]]
            r["lat"], r["lon"] = "%.7f" % m["lat"], "%.7f" % m["lon"]
            loc_src, label = "osm_street_node", "osm_derived"
        else:
            m = mapping[r["nearest_node"]]       # P08, P13, P14, P15 = ตัวอย่าง/จุดสมมติ ใช้พิกัด node เป็นตัวแทน
            r["lat"], r["lon"] = "%.7f" % m["lat"], "%.7f" % m["lon"]
        # P14 อยู่ที่ N30 ซึ่งเป็นตัวแทน ไม่ใช่สถานี
        if r["nearest_node"] in PROXY_NODES and pid != "P01":
            label, loc_src = "mock", "node_proxy"
        r["data_label"] = label
        r["location_source"] = loc_src
        poi_changes.append((pid, old, r))
    pois_hdr += ["location_source"]

    # ---- e) photo_manifest ---------------------------------------------------
    photos = load_json("commons_photos.json")["items"]
    ok_lic = re.compile(r"^(CC0.*|Public domain.*|CC[ -]BY(-SA)? \d[\d.]*.*)$", re.I)

    def strip_html(x):
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()

    cand = []
    for it in photos:
        em = it.get("extmetadata", {})
        lic = em.get("LicenseShortName", "")
        if not ok_lic.match(lic) or it.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        cand.append(it)
    TAG_KEYWORDS = {
        "shade_heavy": ("market", "alley", "arcade", "covered", "awning", "lane", "ตลาด", "ตรอก"),
        "full_sun": ("road", "avenue", "street", "yaowarat", "ถนน"),
        "bright_night": ("night", "neon", "evening", "lights", "illuminated", "กลางคืน"),
        "high_activity": ("food", "stall", "vendor", "restaurant", "crowd", "seafood", "noodle", "soup"),
        "obstruction": ("motorcycle", "vendor", "parked", "stall", "market", "goods"),
        "dark_night": ("night", "dark", "alley"),
        "moderate_shade": ("street", "road", "building", "shophouse"),
    }
    used_photos = set()
    filled = []
    for r in photo_rows:
        pts = [xy(la, lo) for la, lo in edge_info[r["edge_id"]]["pts"]] if r["edge_id"] in edge_info else []
        best = None
        for it in cand:
            if it["pageid"] in used_photos or not pts:
                continue
            d = dist_polyline(xy(it["lat"], it["lon"]), pts)
            if d > 30.0:
                continue
            text = (it["title"] + " " + strip_html(it["extmetadata"].get("ImageDescription"))).lower()
            tagmatch = sum(k in text for k in TAG_KEYWORDS.get(r["condition_tag"], ()))
            key = (-tagmatch, d, it["pageid"])
            if best is None or key < best[0]:
                best = (key, it, d, tagmatch)
        if best is None:
            continue
        _, it, d, tm = best
        em = it["extmetadata"]
        title = it["title"].removeprefix("File:")
        artist = strip_html(em.get("Artist")) or "Unknown author"
        date = re.sub(r"\s*\(.*?\)", "", strip_html(em.get("DateTimeOriginal")))
        r["license"] = em.get("LicenseShortName", "")
        r["attribution_text"] = "%s by %s, %s, via Wikimedia Commons" % (title, artist, r["license"])
        r["source_url"] = it["descriptionurl"]
        r["captured_at"] = date
        r["status"] = "candidate_needs_review"
        used_photos.add(it["pageid"])
        filled.append((r["photo_id"], r["edge_id"], round(d, 1), tm, title))

    # ---- สรุป / เขียนไฟล์ ------------------------------------------------------
    tot_old = sum(old_len.values())
    tot_new = sum(after[e]["length_m"] for e in order)
    q = Counter(m["quality"] for m in mapping.values())
    print("\nnode mapping: exact %d / approx %d / uncertain %d" % (q["exact"], q["approx"], q["uncertain"]))
    print("edge length: schematic %.0f m -> real %.0f m (%+.0f%%)" % (tot_old, tot_new, 100 * (tot_new / tot_old - 1)))
    print("edge match: %s" % dict(Counter(edge_info[e]["match"] for e in order)))
    print("photos filled: %d / %d" % (len(filled), len(photo_rows)))
    print("\n%-9s %7s %7s | %-17s | %-17s | %-17s | %-17s | %-17s" % (
        "edge", "len_old", "len_new", "shade o>n", "light o>n", "activity o>n", "obstr o>n", "walk o>n"))
    for eid in order:
        b, a = before[eid], after[eid]
        print("%-9s %7.1f %7.1f | %5.2f > %5.2f     | %5.2f > %5.2f     | %5.2f > %5.2f     | %5.2f > %5.2f     | %5.2f > %5.2f" % (
            eid, b["length_m"], a["length_m"], b["shade_score_day"], a["shade_score_day"],
            b["lighting_score_night"], a["lighting_score_night"], b["activity_score_night"],
            a["activity_score_night"], b["obstruction_score"], a["obstruction_score"],
            b["walkability_score"], a["walkability_score"]))
    if args.report_only:
        return

    write_csv("nodes.csv", nodes_hdr, nodes_rows)
    write_csv("edges.csv", edges_hdr, edges_rows)
    write_csv("edge_scores.csv", scores_hdr, scores_rows)
    write_csv("demo_pois.csv", pois_hdr, pois_rows)
    write_csv("photo_manifest.csv", photo_hdr, photo_rows)
    write_weather()
    write_mapping_report(mapping, old_nodes, edges_rows, edge_info, before, after, osm, ctx, filled, poi_changes)
    write_attribution(photo_rows, osm, ctx)
    write_provenance(osm, ctx)
    print("\nwrote data/demo_pack (nodes, edges, edge_scores, demo_pois, photo_manifest, weather.json, ATTRIBUTION.md)"
          " and docs/osm_mapping.md")


def write_weather():
    w = load_json("weather_openmeteo.json")
    out = {
        "source": "Open-Meteo (CC BY 4.0)",
        "location": {"lat": 13.737, "lon": 100.512},
        "timezone": "Asia/Bangkok",
        "start_date": w["start_date"], "end_date": w["end_date"],
        "mean_30d": w["mean_30d"],
        "note": "ค่าเฉลี่ย 30 วันล่าสุดที่เวลาท้องถิ่นนั้น ๆ ยังไม่ถูกนำไปคิดคะแนนในโค้ดของทีม (sunshade.py คิดจากตำแหน่งดวงอาทิตย์)"
                " uv_index เป็น null เมื่อ archive ไม่มีให้ ใช้ shortwave_radiation (W/m2) เป็นตัวแทนความแรงของแดด",
        "data_label": "osm_derived" if False else "open_data_weather",
    }
    with open(os.path.join(PACK, "weather.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")


def md_escape(s):
    return str(s).replace("|", "\\|")


def write_mapping_report(mapping, old_nodes, edges_rows, edge_info, before, after, osm, ctx, filled, poi_changes):
    L = []
    q = Counter(m["quality"] for m in mapping.values())
    L.append("# การจับคู่ node ของทีมกับ OpenStreetMap (สร้างอัตโนมัติโดย tools/import_osm.py)\n")
    L.append("ข้อมูลฐาน: OSM base ways %s, context %s, bbox ของ query %s\n" % (osm.ts_ways, ctx.ts, QUERY_BBOX))
    L.append("ผลการจับคู่ node: **exact %d / approx %d / uncertain %d** (รวม %d)\n" % (
        q["exact"], q["approx"], q["uncertain"], len(mapping)))
    L.append("- `exact` = จุดตัดของถนนที่ชื่อตรงกับชื่อที่ทีมตั้ง (สคริปต์ตรวจชื่อถนนที่ node นั้นให้) หรือ feature ที่ระบุชื่อตรง")
    L.append("- `approx` = เลือกจุดใกล้เคียงตามเหตุผลที่เขียนไว้ ตำแหน่งจริงอาจต่างจากความตั้งใจของทีม")
    L.append("- `uncertain` = ไม่มีของจริงที่ตรงชื่อ ต้องให้คนตรวจและตัดสินใจ\n")
    L.append("**snap จากพิกัด schematic เดิม** วัดเป็นเมตร (ค่ามากหมายความว่ารูปทรง schematic เดิมไม่ตรงถนนจริง) ")
    L.append("ส่วน **snap จาก feature** ใช้เฉพาะ node ที่จับคู่ผ่าน POI\n")
    L.append("| node | ชื่อทีม | OSM node | snap จาก schematic เดิม (m) | snap จาก feature (m) | วิธี | คุณภาพ | หมายเหตุ |")
    L.append("| --- | --- | --- | ---: | ---: | --- | --- | --- |")
    for nid in sorted(mapping):
        m = mapping[nid]
        L.append("| %s | %s | [%d](https://www.openstreetmap.org/node/%d) | %.0f | %s | %s | %s | %s |" % (
            nid, md_escape(old_nodes[nid]["name_en"]), m["osm_id"], m["osm_id"], m["snap_old_m"],
            "-" if m["snap_feature_m"] is None else "%.0f" % m["snap_feature_m"], md_escape(m["how"]),
            m["quality"], md_escape(m["note"])))
    L.append("\n## ข้อสังเกตสำคัญ\n")
    L.append("- กราฟ schematic ของทีมวางรูปทรงไว้คร่าว ๆ พิกัดเดิมห่างถนนจริงหลายร้อยเมตร (ดูคอลัมน์ snap) "
             "จึงทุก edge ถูกคำนวณใหม่เป็นเส้นทางเดินจริงระหว่าง node ที่จับคู่แล้ว")
    L.append("- Coffee Talad Noi จริงอยู่ทางใต้ของทรงวาด (13.7338, 100.5138) ไม่ใช่ทางตะวันออกไกลอย่างใน schematic")
    L.append("- ไม่มีทางออก MRT หัวลำโพงใน cache (นอก bbox) N30 จึงเป็นตัวแทน และยังติดป้าย mock")
    L.append("- ทางออก 1 ของ MRT วัดมังกรใน OSM มี `highway=steps` (way 1372975394) ทุกเส้นทางที่เริ่มจาก N01 จึงผ่านขั้นบันได"
             " ทีมยังไม่มี node ของทางออก 2 (OSM node 12617978887)")
    L.append("\n## edge: เส้นทางจริงที่ใช้\n")
    L.append("| edge | street_id | จาก-ถึง | ยาวเดิม (m) | ยาวจริง (m) | match | % บนถนนชื่อเดียวกัน | มีขั้นบันได | h_over_w | awning | หมายเหตุ |")
    L.append("| --- | --- | --- | ---: | ---: | --- | ---: | --- | --- | --- | --- |")
    flagged = []
    for r in edges_rows:
        eid = r["edge_id"]
        i = edge_info[eid]
        note = ""
        if i["match"] in ("named_low", "no_named_street"):
            note = "ใช้ทางสั้นสุด" + (" (ทีมตั้งชื่อเองไม่มีใน OSM)" if i["match"] == "no_named_street" else " (ถนนชื่อนี้ไม่เชื่อมสอง node)")
            flagged.append(eid)
        elif i["match"] == "named_partial":
            note = "บางส่วนอยู่นอกถนนชื่อเดียวกัน"
            flagged.append(eid)
        ratio = i["length"] / before[eid]["length_m"]
        if ratio > 2.0 or ratio < 0.5:
            note = (note + "; " if note else "") + "ยาวต่างจาก schematic %.1fx" % ratio
        L.append("| %s | %s | %s-%s | %.1f | %.1f | %s | %s | %s | %s (%s) | %s (%s) | %s |" % (
            eid, r["street_id"], r["from_node"], r["to_node"], before[eid]["length_m"], i["length"],
            i["match"], "-" if i["pct"] is None else "%.0f%%" % (100 * i["pct"]),
            "ใช่" if i["steps_len"] > 0 else "ไม่", r["h_over_w"], r["h_over_w_source"],
            r["awning_cover"], r["awning_source"], note))
    L.append("\nedge ที่ต้องให้คนตรวจ (ไม่อยู่บนถนนชื่อเดียวกันครบ หรือยาวต่างมาก): %s\n" % ", ".join(
        sorted(set(flagged)) or ["ไม่มี"]))
    L.append("## ก่อน/หลัง ต่อ edge (schematic mock -> OSM derived)\n")
    L.append("| edge | ยาว (m) | shade | lighting | activity | obstruction | walkability |")
    L.append("| --- | --- | --- | --- | --- | --- | --- |")
    for r in edges_rows:
        b0, a0 = before[r["edge_id"]], after[r["edge_id"]]
        L.append("| %s | %.1f -> %.1f | %.2f -> %.2f | %.2f -> %.2f | %.2f -> %.2f | %.2f -> %.2f | %.2f -> %.2f |" % (
            r["edge_id"], b0["length_m"], a0["length_m"], b0["shade_score_day"], a0["shade_score_day"],
            b0["lighting_score_night"], a0["lighting_score_night"], b0["activity_score_night"],
            a0["activity_score_night"], b0["obstruction_score"], a0["obstruction_score"],
            b0["walkability_score"], a0["walkability_score"]))
    L.append("\n## POI (location / nearest_node / เวลาเปิด)\n")
    L.append("| poi | พิกัดเดิม | พิกัดใหม่ | nearest_node เดิม -> ใหม่ | เวลาเปิด | source ของเวลาเปิด | location_source | label |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for pid, old, r in poi_changes:
        L.append("| %s | %s,%s | %s,%s | %s -> %s | %s | %s | %s | %s |" % (
            pid, old[0], old[1], r["lat"], r["lon"], old[2], r["nearest_node"], md_escape(r["opening_hours"]),
            r["opening_hours_source"], r["location_source"], r["data_label"]))
    L.append("\n## รูปภาพ\n")
    L.append("ภาพจาก Wikimedia Commons ที่ license เปิด และอยู่ห่างจาก geometry ของ edge ไม่เกิน 30 m "
             "(เลือกภาพที่คำอธิบายตรงกับ condition_tag ก่อน แล้วเลือกใกล้สุด) ทุกแถวเป็น `candidate_needs_review` "
             "ยังไม่ได้ดูภาพจริง และไม่ได้ใส่ชื่อไฟล์ (`filename` ว่าง)\n")
    if filled:
        L.append("| photo | edge | ระยะ (m) | คำตรง tag | ไฟล์ |")
        L.append("| --- | --- | ---: | ---: | --- |")
        for pid, eid, d, tm, title in filled:
            L.append("| %s | %s | %.1f | %d | %s |" % (pid, eid, d, tm, md_escape(title)))
    else:
        L.append("ไม่พบภาพที่ตรงเงื่อนไข")
    with open(os.path.join(DOCS, "osm_mapping.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def write_attribution(photo_rows, osm, ctx):
    path = os.path.join(PACK, "ATTRIBUTION.md")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    marker = "## สถานะพิกัดในเวอร์ชันนี้"
    nxt = "## ภาพถนน"
    head, rest = text.split(marker, 1)
    tail = rest[rest.index(nxt):]
    status = """## สถานะข้อมูลในเวอร์ชันนี้ (import จาก OpenStreetMap)
พิกัด node, เส้นทาง (geometry) ของ edge และคะแนน 5 ตัว มาจาก OpenStreetMap ที่ cache ไว้ใน data/raw
(OSM base: ways %s, context %s) ผ่าน tools/import_osm.py
ป้าย `osm_derived` = คำนวณจาก OSM ไม่ได้สำรวจจริง ไม่ใช่ pilot_assessed
ค่าที่ยังเป็น mock: kerb_type, sidewalk_width_m, surface_condition, permanent_obstruction, no_sidewalk,
rest_point, เวลาเปิดของ POI ที่ OSM ไม่มี, และ node N30 (ไม่มี MRT หัวลำโพงใน cache)

## แหล่งข้อมูลและสัญญาอนุญาต
  - OpenStreetMap contributors, Open Database License (ODbL) 1.0
    https://www.openstreetmap.org/copyright  (ถนน อาคาร ต้นไม้ POI เวลาเปิด ทางมีหลังคา)
    ข้อมูลที่ได้ต่อยอดต้องแจกจ่ายภายใต้ ODbL เช่นกัน (share-alike)
  - Open-Meteo, CC BY 4.0, https://open-meteo.com/  (ค่าเฉลี่ยอากาศ 30 วัน ใน data/demo_pack/weather.json)
  - ภาพจาก Wikimedia Commons ตามตารางด้านล่าง (แต่ละภาพมี license ของตัวเอง)

""" % (osm.ts_ways, ctx.ts)
    rows = [r for r in photo_rows if r.get("source_url")]
    ph = ["### ภาพที่ผูกไว้ใน photo_manifest.csv (status = candidate_needs_review ยังไม่ผ่านการตรวจ ห้ามขึ้นเวที)"]
    if not rows:
        ph.append("(ยังไม่มี)")
    for r in rows:
        ph.append("  - %s -> %s: %s <%s>" % (r["photo_id"], r["edge_id"], r["attribution_text"], r["source_url"]))
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + status + tail.rstrip("\n") + "\n\n" + "\n".join(ph) + "\n")


def write_provenance(osm, ctx):
    wx = load_json("weather_openmeteo.json")
    cm = load_json("commons_photos.json")
    L = ["# data/raw: ที่มาของข้อมูลดิบ\n",
         "ไฟล์ในโฟลเดอร์นี้ดาวน์โหลดมาครั้งเดียว ห้ามแก้ด้วยมือ และห้ามเรียก API เหล่านี้ตอน demo\n",
         "| ไฟล์ | แหล่ง | เวลาของข้อมูล | หมายเหตุ |", "| --- | --- | --- | --- |",
         "| osm_ways.json | Overpass API (OpenStreetMap, ODbL) | OSM base %s | way ที่เดินได้ พร้อม geometry bbox S,W,N,E = %s |" % (osm.ts_ways, QUERY_BBOX),
         "| osm_pois.json | Overpass API (OpenStreetMap, ODbL) | OSM base %s | POI ใน bbox เดียวกัน |" % ctx.ts_pois,
         "| osm_context.json | Overpass API (OpenStreetMap, ODbL) | OSM base %s | ต้นไม้ อาคาร ร้าน amenity+opening_hours ทางมีหลังคา ตลาด; bbox S,W,N,E = 13.7310,100.5045,13.7445,100.5165 (scripts/fetch_context.py) |" % ctx.ts,
         "| weather_openmeteo.json | Open-Meteo archive API (CC BY 4.0) | %s ถึง %s | ค่าเฉลี่ย 30 วันที่ 14:00 และ 20:00 |" % (wx["start_date"], wx["end_date"]),
         "| commons_photos.json | Wikimedia Commons API | fetched %s | %d รายการ รัศมี %s m รอบจุดตัวอย่าง %s จุด พร้อมข้อมูล license |" % (cm["fetched"], len(cm["items"]), cm["radius_m"], cm["sample_points"]),
         "",
         "หมายเหตุ: เวลา OSM base ของ osm_context.json เก่ากว่า osm_ways.json (คนละรอบ query) ถ้าจะ refresh ให้ดึงใหม่ทั้งชุดด้วย",
         "scripts/fetch_context.py ถูกคัดลอกมาจาก data repo เพื่อการทำซ้ำ: สคริปต์นี้อ่าน data/demo_pack/segments.geojson "
         "(ไฟล์นี้ไม่มีใน repo ของทีม) เพื่อสร้างจุดตัวอย่างสำหรับ Commons ต้องปรับก่อนใช้ใน repo นี้",
         ""]
    with open(os.path.join(RAW, "PROVENANCE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    main()
