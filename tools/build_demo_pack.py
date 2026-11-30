#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
สร้าง demo pack สำหรับ Bangkok Comfort Router (pilot corridor วัดมังกร -> ตลาดน้อย)

รันครั้งเดียวเพื่อสร้างไฟล์ใน data/demo_pack/ ทั้งหมด ไม่ต้องต่อเน็ต ไม่เรียก OSM/Overpass

    python3 tools/build_demo_pack.py

pipeline ของข้อมูล
-----------------
  1. สคริปต์นี้สร้างฐาน schematic (mock) จากพิกัดที่ฮาร์ดโค้ดไว้ข้างล่าง
  2. tools/add_accessibility.py เติมคอลัมน์ accessibility (mock)
  3. tools/import_osm.py แทนพิกัด เส้นทาง คะแนน และ POI ด้วยข้อมูลจริงจาก OpenStreetMap
     (data_label = osm_derived) โดยคง ID ทุกตัวไว้ อ่านจาก data/raw ไม่ต่อเน็ต
  สคริปต์นี้เรียกขั้น 2-3 ต่อให้เองเมื่อมี data/raw/osm_ways.json ใช้ --schematic-only เพื่อได้ฐาน schematic ล้วน
  คำเตือน: สคริปต์นี้ยังเขียน profiles.json และ vision_schema.json แบบเก่าทับของที่ commit ไว้
  (ไม่มี step_free_gentle, hard_avoid_steps) หลังรันให้ `git checkout data/demo_pack/profiles.json data/demo_pack/vision_schema.json`

ข้อสำคัญเรื่องความถูกต้องของข้อมูล
--------------------------------
พิกัดในไฟล์นี้เป็น "schematic" (ในฐาน ก่อน import_osm.py) ที่วางให้รูปร่างถนนใกล้เคียงของจริง แต่ยัง
ไม่ได้ตรวจกับ OpenStreetMap ทุกแถวจึงมี coord_source = synthetic_schematic
และ data_label = mock จนกว่าทีมจะลงสำรวจจริงแล้วแก้เป็น pilot_assessed

ก่อนขึ้นเวที ต้องทำ 2 อย่าง
  1. แทนพิกัด node ด้วยพิกัดจริงจาก OSM (ดู docs/03_DATA_DICTIONARY.md)
  2. เดินสำรวจ corridor แล้วกรอกคะแนนจริงลง data/demo_pack/survey_template.csv
     แล้วรัน tools/apply_survey.py (หรือแก้ edge_scores.csv ตรง ๆ)
"""

import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "demo_pack")
FIXTURES = os.path.join(OUT, "vision_fixtures")

# จุดอ้างอิง: ปากทางออก 1 MRT วัดมังกร (ประมาณ ต้องยืนยันกับ OSM)
ORIGIN_LAT = 13.7418
ORIGIN_LON = 100.5105
M_PER_DEG_LAT = 111320.0
M_PER_DEG_LON = 111320.0 * math.cos(math.radians(ORIGIN_LAT))

# ---------------------------------------------------------------------------
# NODES: node_id -> (x_meters_east, y_meters_north, ชื่อไทย, ชื่ออังกฤษ, is_transit_entrance)
# ---------------------------------------------------------------------------
NODES = {
    "N01": (0, 0, "MRT วัดมังกร ทางออก 1", "Wat Mangkon MRT Exit 1", 1),
    "N02": (110, -40, "เจริญกรุง ตัด ตรอกอิสรานุภาพ", "Charoen Krung x Trok Issaranuphap", 0),
    "N03": (270, -100, "เจริญกรุง ตัด ซอยผดุงด้าว", "Charoen Krung x Soi Phadung Dao", 0),
    "N04": (430, -160, "เจริญกรุง ตัด ทรงสวัสดิ์", "Charoen Krung x Song Sawat", 0),
    "N05": (590, -220, "เจริญกรุง ตัด ซอยวานิช 2", "Charoen Krung x Soi Wanit 2", 0),
    "N06": (760, -285, "เจริญกรุง ตัด ซอยโยธา", "Charoen Krung x Soi Yotha", 0),
    "N07": (160, -175, "เยาวราช ตัด ตรอกอิสรานุภาพ", "Yaowarat x Trok Issaranuphap", 0),
    "N08": (340, -245, "เยาวราช ตัด ซอยผดุงด้าว", "Yaowarat x Soi Phadung Dao", 0),
    "N09": (520, -315, "เยาวราช ตัด ทรงสวัสดิ์", "Yaowarat x Song Sawat", 0),
    "N10": (700, -385, "เยาวราช ฝั่งตะวันออก", "Yaowarat east end", 0),
    "N11": (190, -305, "สำเพ็ง ฝั่งตะวันตก", "Sampeng west", 0),
    "N12": (375, -370, "สำเพ็ง กลางซอย", "Sampeng mid", 0),
    "N13": (560, -430, "สำเพ็ง ฝั่งตะวันออก", "Sampeng east", 0),
    "N14": (700, -470, "สำเพ็ง ตัด ซอยวานิช 2", "Sampeng x Soi Wanit 2", 0),
    "N15": (240, -415, "ทรงวาด ฝั่งตะวันตก", "Song Wat west", 0),
    "N16": (430, -485, "ทรงวาด ตัด ทรงสวัสดิ์", "Song Wat x Song Sawat", 0),
    "N17": (740, -580, "ทรงวาด ตัด ซอยวานิช 2", "Song Wat x Soi Wanit 2", 0),
    "N18": (620, -530, "ทรงวาด กลางถนน", "Song Wat mid-east", 0),
    "N19": (790, -670, "ตรอกตลาดน้อย ด้านเหนือ", "Talat Noi lane north", 0),
    "N20": (860, -730, "ตรอกตลาดน้อย ด้านใต้", "Talat Noi lane south", 0),
    "N21": (830, -620, "Coffee Talad Noi", "Coffee Talad Noi", 0),
    "N22": (-70, 80, "วัดมังกรกมลาวาส", "Wat Mangkon Kamalawat", 0),
    "N23": (430, -280, "เยาวราช ตัด ซอยเยาวราช 6", "Yaowarat x Soi Yaowarat 6", 0),
    "N24": (660, -370, "ซอยวานิช 2 ด้านเหนือ", "Soi Wanit 2 north", 0),
    "N25": (700, -640, "ทางเชื่อมตลาดน้อย", "Talat Noi link", 0),
    "N26": (900, -700, "ฮงเซียงกง", "Hong Sieng Kong", 0),
    "N27": (800, -450, "ทางเชื่อมเจริญกรุงใต้", "Charoen Krung south link", 0),
    "N28": (390, -340, "ตรอกมีหลังคา ฝั่งตะวันตก", "Covered arcade west", 0),
    "N29": (545, -400, "ตรอกมีหลังคา ฝั่งตะวันออก", "Covered arcade east", 0),
    "N30": (1000, -745, "MRT หัวลำโพง ทางออก 1", "Hua Lamphong MRT Exit 1", 1),
}

# ---------------------------------------------------------------------------
# STREETS: ถนน/ตรอก แต่ละสายคือ polyline ของ node
#
# แต่ละ tuple:
#   (street_id, ชื่อไทย, ชื่ออังกฤษ, kind, [nodes], sinuosity,
#    shade_day, lighting_night, activity_night, obstruction, walkability, confidence)
#
# sinuosity = ตัวคูณความคดเคี้ยว ระยะเดินจริง / ระยะเส้นตรง
#   ถนนใหญ่ ~1.03  ตรอกตลาด ~1.12  ตรอกตลาดน้อย ~1.25
#
# คะแนนทั้งหมด 0.00-1.00 ความหมายดู docs/03_DATA_DICTIONARY.md
#   shade_day        สูง = ร่มเงามาก (กันสาด ต้นไม้ อาคารบัง)
#   lighting_night   สูง = สว่างมากตอนกลางคืน
#   activity_night   สูง = มีร้านเปิด มีคน มีกิจกรรมตอนกลางคืน
#   obstruction      สูง = มีสิ่งกีดขวางมาก (ของวางขาย มอเตอร์ไซค์ ก่อสร้าง)
#   walkability      สูง = ทางเดินดี รถรบกวนน้อย
# ---------------------------------------------------------------------------
STREETS = [
    ("CK", "ถนนเจริญกรุง", "Charoen Krung Rd", "arterial",
     ["N01", "N02", "N03", "N04", "N05", "N06"], 1.03,
     0.45, 0.80, 0.45, 0.30, 0.40, 0.75),

    ("YW", "ถนนเยาวราช", "Yaowarat Rd", "arterial",
     ["N07", "N08", "N23", "N09", "N10"], 1.03,
     0.33, 0.95, 0.95, 0.55, 0.35, 0.80),

    ("SP", "ซอยวานิช 1 (สำเพ็ง)", "Soi Wanit 1 (Sampeng Lane)", "market_alley",
     ["N11", "N12", "N13", "N14"], 1.12,
     0.90, 0.30, 0.15, 0.60, 0.90, 0.70),

    ("SW", "ถนนทรงวาด", "Song Wat Rd", "local_street",
     ["N15", "N16", "N18", "N17"], 1.05,
     0.55, 0.55, 0.40, 0.25, 0.55, 0.70),

    ("TI", "ตรอกอิสรานุภาพ", "Trok Issaranuphap", "market_alley",
     ["N02", "N07", "N11"], 1.10,
     0.88, 0.35, 0.30, 0.50, 0.85, 0.70),

    ("PD", "ซอยผดุงด้าว", "Soi Phadung Dao", "local_street",
     ["N03", "N08"], 1.05,
     0.50, 0.85, 0.80, 0.45, 0.60, 0.70),

    ("PD2", "ซอยผดุงด้าว ช่วงใต้", "Soi Phadung Dao south", "alley",
     ["N08", "N12"], 1.08,
     0.55, 0.70, 0.60, 0.40, 0.70, 0.55),

    ("SS", "ถนนทรงสวัสดิ์", "Song Sawat Rd", "local_street",
     ["N04", "N09", "N13", "N16"], 1.05,
     0.40, 0.60, 0.30, 0.30, 0.50, 0.65),

    ("W2", "ซอยวานิช 2", "Soi Wanit 2", "local_street",
     ["N05", "N24", "N14", "N17"], 1.08,
     0.65, 0.50, 0.45, 0.40, 0.80, 0.70),

    ("AR", "ตรอกมีหลังคา", "Covered arcade", "arcade",
     ["N12", "N28", "N29", "N13"], 1.06,
     0.80, 0.40, 0.25, 0.35, 0.85, 0.55),

    ("TNA", "ตรอกตลาดน้อย สายตรง", "Talat Noi direct lane", "lane",
     ["N17", "N21"], 1.30,
     0.70, 0.45, 0.50, 0.35, 0.85, 0.60),

    ("TNB", "ซอยวานิช 2 ช่วงตลาดน้อย", "Soi Wanit 2 Talat Noi loop", "lane",
     ["N17", "N25", "N19", "N21"], 1.12,
     0.68, 0.72, 0.62, 0.28, 0.88, 0.65),

    ("TNC", "ตรอกโรงถ่าน", "Trok Rong Than", "lane",
     ["N19", "N20", "N26"], 1.15,
     0.66, 0.60, 0.55, 0.30, 0.85, 0.60),

    ("TND", "ทางเชื่อม Coffee Talad Noi", "Coffee Talad Noi connector", "lane",
     ["N20", "N21"], 1.15,
     0.65, 0.58, 0.50, 0.30, 0.85, 0.55),

    ("CP", "ซอยเจริญพาณิชย์", "Charoen Phanit", "local_street",
     ["N11", "N15"], 1.06,
     0.60, 0.50, 0.35, 0.28, 0.70, 0.60),

    ("Y6", "ซอยเยาวราช 6", "Soi Yaowarat 6", "alley",
     ["N23", "N12"], 1.08,
     0.72, 0.55, 0.40, 0.40, 0.80, 0.55),

    ("WM", "ทางเดินเข้าวัดมังกร", "Wat Mangkon approach", "footway",
     ["N22", "N01"], 1.05,
     0.75, 0.70, 0.55, 0.20, 0.95, 0.70),

    ("WM2", "ทางเชื่อมวัดมังกร-เจริญกรุง", "Wat Mangkon to Charoen Krung", "footway",
     ["N22", "N02"], 1.08,
     0.60, 0.65, 0.45, 0.25, 0.80, 0.55),

    ("CKL", "ทางเชื่อมเจริญกรุงใต้", "Charoen Krung south link", "local_street",
     ["N06", "N27", "N17"], 1.06,
     0.50, 0.60, 0.30, 0.30, 0.55, 0.50),

    ("YE", "ซอยเชื่อมเยาวราช-วานิช", "Yaowarat to Wanit link", "alley",
     ["N10", "N14"], 1.10,
     0.62, 0.60, 0.50, 0.40, 0.70, 0.55),

    ("SE", "ซอยเชื่อมทรงสวัสดิ์-ทรงวาด", "Song Sawat to Song Wat link", "alley",
     ["N13", "N18"], 1.06,
     0.58, 0.55, 0.35, 0.30, 0.70, 0.55),

    ("SP2", "ตรอกเชื่อมสำเพ็ง-ทรงวาด", "Sampeng to Song Wat link", "alley",
     ["N15", "N12"], 1.08,
     0.65, 0.50, 0.35, 0.35, 0.80, 0.50),

    ("W2B", "ทางเชื่อมวานิช 2 ตะวันออก", "Soi Wanit 2 east link", "alley",
     ["N24", "N27"], 1.05,
     0.55, 0.55, 0.35, 0.30, 0.60, 0.50),

    ("TNE", "ตรอกเชื่อมฮงเซียงกง", "Hong Sieng Kong link", "lane",
     ["N25", "N26"], 1.12,
     0.64, 0.62, 0.52, 0.30, 0.85, 0.55),

    ("CKE", "ทางเชื่อมเจริญกรุง-เยาวราชตะวันออก", "Charoen Krung to Yaowarat east", "alley",
     ["N05", "N10"], 1.06,
     0.55, 0.65, 0.50, 0.35, 0.65, 0.50),

    ("HL", "ทางเดินไป MRT หัวลำโพง", "Walk to Hua Lamphong MRT", "footway",
     ["N26", "N30"], 1.08,
     0.50, 0.75, 0.40, 0.25, 0.70, 0.65),
]

MOCK_HOURS = {
    "P01": "daily 05:30-24:00", "P02": "daily 08:00-17:00",
    "P03": "Mon-Sat 07:00-17:00;Sun closed", "P04": "daily 17:00-24:00",
    "P05": "Tue-Sun 17:00-24:00;Mon closed", "P06": "daily 08:00-18:00",
    "P07": "daily 00:00-24:00", "P08": "Tue-Sun 09:00-18:00;Mon closed",
    "P09": "Mon-Sat 10:00-16:00;Sun closed", "P10": "Tue-Sun 10:00-21:00;Mon closed",
    "P11": "daily 08:00-17:00", "P12": "daily 08:00-17:00",
    "P13": "daily 00:00-24:00", "P14": "daily 05:30-24:00",
    "P15": "daily 16:00-24:00",
}

# ---------------------------------------------------------------------------
# POI: 14 จุดบน corridor
# (poi_id, ชื่อไทย, ชื่ออังกฤษ, category, nearest_node, corridor)
# opening_hours เป็นค่าจำลอง (mock_estimate) ต้องตรวจจากแหล่งสาธารณะก่อนใช้จริง
# รูปแบบอ่านโดย src/comfort_router/hours.py
# ---------------------------------------------------------------------------
POIS = [
    ("P01", "MRT วัดมังกร ทางออก 1", "Wat Mangkon MRT Exit 1", "transit", "N01", "all"),
    ("P02", "วัดมังกรกมลาวาส (วัดเล่งเน่ยยี่)", "Wat Mangkon Kamalawat", "temple", "N22", "food"),
    ("P03", "ตรอกอิสรานุภาพ", "Trok Issaranuphap market", "market", "N07", "food"),
    ("P04", "ถนนเยาวราช ช่วงร้านอาหารกลางคืน", "Yaowarat night food strip", "street_food", "N08", "food"),
    ("P05", "ซอยผดุงด้าว", "Soi Phadung Dao seafood", "street_food", "N08", "food"),
    ("P06", "ตลาดสำเพ็ง", "Sampeng Market", "market", "N12", "food"),
    ("P07", "ถนนทรงวาด ช่วงอาคารเก่า", "Song Wat heritage shophouses", "heritage", "N16", "song_wat"),
    ("P08", "คาเฟ่ย่านทรงวาด (ตัวอย่าง)", "Song Wat cafe cluster", "cafe", "N16", "song_wat"),
    ("P09", "บ้านโซวเฮงไถ่", "So Heng Tai Mansion", "heritage", "N19", "talat_noi"),
    ("P10", "ฮงเซียงกง", "Hong Sieng Kong", "cafe", "N26", "talat_noi"),
    ("P11", "Coffee Talad Noi", "Coffee Talad Noi", "cafe", "N21", "talat_noi"),
    ("P12", "ศาลเจ้าโรงเกือก", "Rong Kueak Shrine", "shrine", "N20", "talat_noi"),
    ("P13", "จุดถ่ายภาพริมน้ำตลาดน้อย", "Talat Noi riverside photo spot", "photo_spot", "N26", "talat_noi"),
    ("P14", "MRT หัวลำโพง ทางออก 1", "Hua Lamphong MRT Exit 1", "transit", "N30", "all"),
    ("P15", "ร้านเครื่องดื่มตรอกตลาดน้อย (ตัวอย่าง)", "Talat Noi drinks stop", "drinks", "N25", "talat_noi"),
]

# ---------------------------------------------------------------------------
# Sponsored Stop ตัวอย่าง 3 ร้าน
# consent_status = not_requested ทุกแถว ยังไม่ได้ขอความยินยอมจากร้าน
# ห้ามขึ้นป้าย Sponsored บนร้านจริงบนเวทีจนกว่าจะเป็น granted
# ---------------------------------------------------------------------------
# ทุกร้านต้องอยู่ "นอก" เส้นทางที่ optimal เพื่อให้เวลาที่เพิ่มขึ้นมีจริงและโชว์ได้
SPONSORS = [
    ("S01", "P08", "คาเฟ่ทรงวาด (ตัวอย่าง)", "cafe", "day_comfort", 2),
    ("S02", "P10", "ฮงเซียงกง (ตัวอย่าง)", "cafe", "night_experience", 4),
    ("S03", "P15", "ร้านเครื่องดื่มตรอกตลาดน้อย (ตัวอย่าง)", "drinks", "night_experience", 3),
]


def to_latlon(x, y):
    return (
        round(ORIGIN_LAT + y / M_PER_DEG_LAT, 6),
        round(ORIGIN_LON + x / M_PER_DEG_LON, 6),
    )


def euclid(a, b):
    ax, ay = NODES[a][0], NODES[a][1]
    bx, by = NODES[b][0], NODES[b][1]
    return math.hypot(bx - ax, by - ay)


def build_edges():
    edges = []
    for (sid, th, en, kind, nodes, sinu,
         shade, light, act, obstr, walk, conf) in STREETS:
        for i in range(len(nodes) - 1):
            a, b = nodes[i], nodes[i + 1]
            length = round(euclid(a, b) * sinu, 1)
            edges.append({
                "edge_id": "E-%s-%02d" % (sid, i + 1),
                "street_id": sid,
                "street_name_th": th,
                "street_name_en": en,
                "kind": kind,
                "from_node": a,
                "to_node": b,
                "length_m": length,
                "oneway_walk": 0,
                "geometry_source": "synthetic_schematic",
                "scores": (shade, light, act, obstr, walk, conf),
            })
    return edges


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("  wrote %-34s %3d rows" % (os.path.basename(path), len(rows)))


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(FIXTURES, exist_ok=True)
    edges = build_edges()

    print("Bangkok Comfort Router - build demo pack")
    print("  nodes: %d   edges: %d   streets: %d" % (len(NODES), len(edges), len(STREETS)))
    if not (40 <= len(edges) <= 60):
        print("  !! WARNING: edge count %d is outside the locked 40-60 range" % len(edges))

    # nodes.csv
    rows = []
    for nid in sorted(NODES):
        x, y, th, en, transit = NODES[nid]
        lat, lon = to_latlon(x, y)
        rows.append([nid, th, en, lat, lon, x, y, transit,
                     "synthetic_schematic", "", "mock"])
    write_csv(os.path.join(OUT, "nodes.csv"),
              ["node_id", "name_th", "name_en", "lat", "lon",
               "local_x_m", "local_y_m", "is_transit_entrance",
               "coord_source", "last_verified_at", "data_label"], rows)

    # edges.csv
    # h_over_w และ awning_cover ป้อนให้ชัดในไฟล์ เพื่อให้ sunshade.py คำนวณร่มเงาได้
    # ค่าตั้งต้นมาจากประเภททาง ทีมแก้ทีละ segment ได้เมื่อลงสำรวจจริง
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from comfort_router.sunshade import DEFAULT_H_OVER_W, DEFAULT_AWNING
    rows = [[e["edge_id"], e["street_id"], e["street_name_th"], e["street_name_en"],
             e["kind"], e["from_node"], e["to_node"], e["length_m"],
             e["oneway_walk"],
             DEFAULT_H_OVER_W.get(e["kind"], 1.2),
             DEFAULT_AWNING.get(e["kind"], 0.2),
             e["geometry_source"], "mock"] for e in edges]
    write_csv(os.path.join(OUT, "edges.csv"),
              ["edge_id", "street_id", "street_name_th", "street_name_en", "kind",
               "from_node", "to_node", "length_m", "oneway_walk",
               "h_over_w", "awning_cover",
               "geometry_source", "data_label"], rows)

    # edge_scores.csv
    rows = []
    for e in edges:
        shade, light, act, obstr, walk, conf = e["scores"]
        rows.append([e["edge_id"], shade, light, act, obstr, walk, conf,
                     "team_estimate", "", "mock"])
    write_csv(os.path.join(OUT, "edge_scores.csv"),
              ["edge_id", "shade_score_day", "lighting_score_night",
               "activity_score_night", "obstruction_score", "walkability_score",
               "confidence", "source", "last_verified_at", "data_label"], rows)

    # survey_template.csv - แบบฟอร์มให้ทีมกรอกตอนลงพื้นที่
    rows = [[e["edge_id"], e["street_name_th"], e["from_node"], e["to_node"],
             e["length_m"], "", "", "", "", "", "", "", ""] for e in edges]
    write_csv(os.path.join(OUT, "survey_template.csv"),
              ["edge_id", "street_name_th", "from_node", "to_node", "length_m",
               "shade_score_day", "lighting_score_night", "activity_score_night",
               "obstruction_score", "walkability_score", "surveyor",
               "surveyed_at", "notes"], rows)

    # demo_pois.csv
    rows = []
    for pid, th, en, cat, node, corridor in POIS:
        lat, lon = to_latlon(NODES[node][0], NODES[node][1])
        rows.append([pid, th, en, cat, corridor, node, lat, lon,
                     MOCK_HOURS.get(pid, ""), "mock_estimate", "mock"])
    write_csv(os.path.join(OUT, "demo_pois.csv"),
              ["poi_id", "name_th", "name_en", "category", "corridor",
               "nearest_node", "lat", "lon", "opening_hours",
               "opening_hours_source", "data_label"], rows)

    # sponsor_candidates.csv
    rows = [[s[0], s[1], s[2], s[3], s[4], s[5],
             "not_requested", "mock",
             "ต้องได้ความยินยอมเป็นลายลักษณ์อักษรก่อนแสดงป้าย Sponsored บนร้านจริง"]
            for s in SPONSORS]
    write_csv(os.path.join(OUT, "sponsor_candidates.csv"),
              ["sponsor_id", "poi_id", "display_name", "category",
               "preferred_profile", "detour_added_minutes", "consent_status",
               "data_label", "notes"], rows)

    # photo_manifest.csv - 12 แถวว่าง ผูกกับ edge ที่ต้องมีภาพ
    photo_targets = [
        ("PH01", "E-SP-01", "shade_heavy", "ตรอกมีกันสาดคลุม กลางวัน"),
        ("PH02", "E-SP-02", "shade_heavy", "ตรอกตลาด กลางวัน"),
        ("PH03", "E-YW-01", "full_sun", "ถนนใหญ่เปิดโล่ง กลางวัน"),
        ("PH04", "E-YW-02", "bright_night", "ถนนเยาวราช กลางคืน ไฟสว่าง"),
        ("PH05", "E-YW-03", "high_activity", "ร้านอาหารริมถนน กลางคืน"),
        ("PH06", "E-CK-02", "moderate_shade", "ทางเท้าถนนใหญ่ กลางวัน"),
        ("PH07", "E-TI-01", "obstruction", "ของวางขายกีดขวางทางเดิน"),
        ("PH08", "E-TNA-01", "dark_night", "ตรอกไฟน้อย กลางคืน"),
        ("PH09", "E-TNB-02", "bright_night", "ตรอกมีไฟ กลางคืน"),
        ("PH10", "E-SW-02", "moderate_shade", "ถนนทรงวาด กลางวัน"),
        ("PH11", "E-AR-02", "shade_heavy", "ตรอกมีหลังคา กลางวัน"),
        ("PH12", "E-W2-02", "obstruction", "มอเตอร์ไซค์จอดกีดขวาง"),
    ]
    rows = [[pid, "", eid, tag, "", "", "", "", "pending", note]
            for pid, eid, tag, note in photo_targets]
    write_csv(os.path.join(OUT, "photo_manifest.csv"),
              ["photo_id", "filename", "edge_id", "condition_tag", "license",
               "attribution_text", "source_url", "captured_at",
               "status", "notes"], rows)

    # profiles.json - น้ำหนักของ comfort_cost แยกตามโปรไฟล์เวลา
    profiles = {
        "_readme": [
            "น้ำหนักของ comfort_cost ปรับได้ที่ไฟล์นี้ ไม่ต้องแก้โค้ด",
            "comfort_cost = length_m * multiplier",
            "multiplier = 1 + shade*(1-shade_day) + lighting*(1-lighting_night)",
            "            + activity*activity_night + obstruction*obstruction_score",
            "            + walkability*(1-walkability_score)",
            "น้ำหนักติดลบคือโบนัส เช่น activity -0.6 หมายถึงยิ่งมีกิจกรรมยิ่งถูกลง",
            "ส่วนเบี่ยงจาก 1.0 จะถูกหดตามค่า confidence ของ edge",
        ],
        "walk_speed_mps": 1.15,
        "confidence_floor": 0.4,
        "profiles": {
            "fastest": {
                "label_th": "เร็วที่สุด",
                "label_en": "Fastest",
                "active_hours": "any",
                "weights": {"shade": 0.0, "lighting": 0.0, "activity": 0.0,
                            "obstruction": 0.0, "walkability": 0.0},
            },
            "day_comfort": {
                "label_th": "สบายกลางวัน",
                "label_en": "Day Comfort",
                "active_hours": "06:00-17:00",
                "weights": {"shade": 1.4, "lighting": 0.0, "activity": 0.0,
                            "obstruction": 0.8, "walkability": 0.5},
            },
            "night_experience": {
                "label_th": "กลางคืนมีชีวิต",
                "label_en": "Night Experience",
                "active_hours": "17:00-24:00",
                "weights": {"shade": 0.0, "lighting": 1.6, "activity": -0.6,
                            "obstruction": 1.0, "walkability": 0.4},
            },
        },
        "comfort_score_mix": {
            "day_comfort": {"shade_score_day": 0.55, "inv_obstruction_score": 0.25,
                            "walkability_score": 0.20},
            "night_experience": {"lighting_score_night": 0.45, "activity_score_night": 0.30,
                                 "inv_obstruction_score": 0.15, "walkability_score": 0.10},
            "fastest": {"shade_score_day": 0.55, "inv_obstruction_score": 0.25,
                        "walkability_score": 0.20},
        },
    }
    with open(os.path.join(OUT, "profiles.json"), "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)
    print("  wrote profiles.json")

    # vision_schema.json
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Comfort Router vision analysis result",
        "type": "object",
        "required": ["edge_id", "captured_period", "scores", "confidence", "model"],
        "additionalProperties": False,
        "properties": {
            "edge_id": {"type": "string", "pattern": "^E-[A-Z0-9]+-[0-9]{2}$"},
            "photo_id": {"type": "string"},
            "captured_period": {"enum": ["day", "night"]},
            "scores": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "shade_score_day": {"type": "number", "minimum": 0, "maximum": 1},
                    "lighting_score_night": {"type": "number", "minimum": 0, "maximum": 1},
                    "activity_score_night": {"type": "number", "minimum": 0, "maximum": 1},
                    "obstruction_score": {"type": "number", "minimum": 0, "maximum": 1},
                    "walkability_score": {"type": "number", "minimum": 0, "maximum": 1},
                },
            },
            "observations": {"type": "array", "items": {"type": "string"}, "maxItems": 6},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "model": {"type": "string"},
            "analyzed_at": {"type": "string"},
            "data_label": {"enum": ["vision_derived", "mock"]},
        },
    }
    with open(os.path.join(OUT, "vision_schema.json"), "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)
    print("  wrote vision_schema.json")

    # vision fixtures - ใช้ตอน API ล่มหรือเน็ตล่ม
    fx = [
        ("night_dark_alley.json", {
            "edge_id": "E-TNA-01", "photo_id": "PH08", "captured_period": "night",
            "scores": {"lighting_score_night": 0.08, "activity_score_night": 0.20,
                       "obstruction_score": 0.90, "walkability_score": 0.55},
            "observations": ["ไม่พบโคมไฟถนนในเฟรม",
                             "มีวัสดุก่อสร้างกองกีดขวางทางเดิน",
                             "ไม่มีหน้าร้านที่เปิดไฟ"],
            "confidence": 0.74, "model": "fixture/offline",
            "analyzed_at": "2026-11-29T20:10:00+07:00", "data_label": "mock",
        }),
        ("day_awning_removed.json", {
            "edge_id": "E-SP-02", "photo_id": "PH02", "captured_period": "day",
            "scores": {"shade_score_day": 0.30, "obstruction_score": 0.95,
                       "walkability_score": 0.45},
            "observations": ["กันสาดถูกรื้อ เปิดรับแดดเต็มช่วง",
                             "ของวางขายล้นออกมาเหลือทางเดินแคบ"],
            "confidence": 0.81, "model": "fixture/offline",
            "analyzed_at": "2026-11-29T14:05:00+07:00", "data_label": "mock",
        }),
        ("night_bright_ok.json", {
            "edge_id": "E-YW-02", "photo_id": "PH04", "captured_period": "night",
            "scores": {"lighting_score_night": 0.96, "activity_score_night": 0.93,
                       "obstruction_score": 0.50, "walkability_score": 0.40},
            "observations": ["ไฟหน้าร้านและไฟถนนสว่างต่อเนื่อง",
                             "มีแผงอาหารและคนเดินหนาแน่น"],
            "confidence": 0.88, "model": "fixture/offline",
            "analyzed_at": "2026-11-29T20:12:00+07:00", "data_label": "mock",
        }),
    ]
    for name, payload in fx:
        with open(os.path.join(FIXTURES, name), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    print("  wrote %d vision fixtures" % len(fx))

    # attribution
    attribution = """# Attribution และสิทธิ์การใช้งาน

## โครงข่ายถนนและ POI
ข้อมูลโครงข่ายถนนและ POI ตั้งต้นมาจาก OpenStreetMap
ต้องแสดงข้อความนี้บนหน้าแผนที่ทุกหน้า

    (c) OpenStreetMap contributors

สัญญาอนุญาต Open Database License (ODbL) 1.0
https://www.openstreetmap.org/copyright

## สถานะพิกัดในเวอร์ชันนี้
พิกัด node ในโฟลเดอร์นี้ยังเป็น synthetic_schematic ไม่ได้ดึงจาก OSM จริง
ยังไม่ต้องอ้าง OSM เป็นแหล่งพิกัด จนกว่าจะแทนด้วยพิกัดจาก OSM แล้ว
เมื่อแทนแล้วให้แก้ coord_source เป็น osm และกรอก last_verified_at

## ภาพถนน
ทุกภาพต้องกรอก license, attribution_text และ source_url ใน photo_manifest.csv
ก่อนนำขึ้น demo ภาพที่ยัง status = pending ห้ามแสดงบนเวที

แหล่งภาพที่ใช้ได้
  - ภาพที่ทีมถ่ายเอง  license = team_owned  ระบุชื่อผู้ถ่าย
  - Wikimedia Commons ที่เป็น CC BY / CC BY-SA / public domain
  - Mapillary ที่เป็น CC BY-SA

ห้ามใช้
  - ภาพจาก Google Street View หรือ Google Maps
  - ภาพจากโซเชียลมีเดียที่ไม่ได้ระบุสัญญาอนุญาตชัดเจน
  - ภาพที่เห็นใบหน้าบุคคลชัดเจนโดยไม่ได้รับความยินยอม ให้เบลอใบหน้าและป้ายทะเบียน
"""
    with open(os.path.join(OUT, "ATTRIBUTION.md"), "w", encoding="utf-8") as f:
        f.write(attribution)
    print("  wrote ATTRIBUTION.md")
    print("done ->", OUT)


if __name__ == "__main__":
    main()
    if "--schematic-only" not in sys.argv[1:] and \
            os.path.exists(os.path.join(ROOT, "data", "raw", "osm_ways.json")):
        import subprocess
        print("พบ data/raw -> เติม accessibility แล้ว import ข้อมูลจริงจาก OSM (ข้ามด้วย --schematic-only)")
        for step in ("add_accessibility.py", "import_osm.py"):
            subprocess.check_call([sys.executable, os.path.join(HERE, step)])
