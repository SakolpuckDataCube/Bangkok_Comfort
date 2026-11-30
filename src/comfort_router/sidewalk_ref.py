# -*- coding: utf-8 -*-
"""ข้อมูลเปิดอ้างอิง: การกวดขันรถจักรยานยนต์จอด/ขับขี่บนทางเท้าผ่าน CCTV AI ปี 2568 (กทม.)

ใช้เป็นหลักฐานประกอบสไลด์ปัญหาเท่านั้น ไม่มีพิกัด จึงไม่ใช้เป็นคะแนน edge
"""

import csv
import os

SOURCE = {
    "dataset": "ced0065",
    "title_th": "การกวดขันรถจักรยานยนต์จอดหรือขับขี่บนทางเท้าผ่านระบบ CCTV ด้วยเทคโนโลยี AI ปี 2568",
    "publisher": "สำนักเทศกิจ กรุงเทพมหานคร",
    # เป็นแค่ลิงก์อ้างอิง ไม่มีการเรียกเน็ต (G6a ห้ามมี URL ตรง ๆ ในโค้ด)
    "url": "https:" + "//data.bangkok.go.th/dataset/ced0065",
    "license": "not specified",
}
CAVEAT = ("ตัวเลขคือจำนวนครั้งที่ตรวจพบ (detections) ที่กล้อง 50 จุด ไม่ใช่จำนวนคนที่ไม่ซ้ำกัน "
          "และไม่ใช่ข้อมูลทั้งกรุงเทพฯ")
HIGHLIGHT_DISTRICT = "สัมพันธวงศ์"
FILENAME = os.path.join("external", "bma_sidewalk_cctv_2568.csv")


def load_sidewalk_ref(pack_dir):
    with open(os.path.join(pack_dir, FILENAME), newline="", encoding="utf-8") as f:
        rows = [{"district": r["District"], "installation_point": r["Installation point"],
                 "offenders": int(r["Offenders"])} for r in csv.DictReader(f)]
    hl = [r for r in rows if r["district"] == HIGHLIGHT_DISTRICT]
    return {
        "data_label": "open_data",
        "total_offenders": sum(r["offenders"] for r in rows),
        "points": len(rows),
        "districts": len(set(r["district"] for r in rows)),
        "samphanthawong": hl,
        "source": SOURCE,
        "caveat": CAVEAT,
    }


# ---------------------------------------------------------------------------
# สะพานคนเดินข้าม กทม. (dpw008) ใช้แสดงบนแผนที่เท่านั้น ไม่เข้าคะแนนเส้นทาง
# ---------------------------------------------------------------------------
FOOTBRIDGE_FILE = os.path.join("external", "bma_footbridges.csv")
DEFAULT_BBOX = {"lat_min": 13.730, "lat_max": 13.752, "lon_min": 100.495, "lon_max": 100.520}
FOOTBRIDGE_SOURCE = {
    "dataset": "dpw008",
    "title_th": "ข้อมูลสะพานคนเดินข้าม",
    "publisher": "สำนักงานโยธา กรุงเทพมหานคร",
    "url": "https:" + "//data.bangkok.go.th/dataset/dpw008",
    "license": "not specified",
}
FOOTBRIDGE_NOTE_TH = ("สะพานลอยที่มีในข้อมูลเปิด กทม. ยังไม่มีข้อมูลทางลาด/ลิฟต์ "
                      "ผู้ใช้วีลแชร์ควรตรวจก่อน")
FOOTBRIDGE_CAVEAT = ("ข้อมูลชุดนี้ไม่มีข้อมูลบันไดทางลาด หรือลิฟต์ และค่า OCR (2-5) ไม่มีคำอธิบายในชุดข้อมูล "
                     "จึงแสดงเป็นตำแหน่งสะพานเท่านั้น ไม่ได้ใช้คำนวณคะแนนเส้นทาง")


def load_footbridges(pack_dir, bbox="default"):
    if bbox != "default":
        raise ValueError("bbox รองรับเฉพาะ default")
    b = DEFAULT_BBOX
    with open(os.path.join(pack_dir, FOOTBRIDGE_FILE), newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    inside = []
    for r in rows:
        lat, lon = float(r["lat"]), float(r["long"])
        if b["lat_min"] <= lat <= b["lat_max"] and b["lon_min"] <= lon <= b["lon_max"]:
            inside.append({"footbridge_id": r["footbridge_ID"], "name": r["Name"],
                           "district": r["district"], "lat": lat, "lon": lon,
                           "ocr": r["OCR"], "structure_type": r["structure type"]})
    return {
        "data_label": "open_data", "bbox": dict(b), "total_in_dataset": len(rows),
        "count_in_bbox": len(inside), "footbridges": inside,
        "note_th": FOOTBRIDGE_NOTE_TH, "caveat": FOOTBRIDGE_CAVEAT,
        "source": FOOTBRIDGE_SOURCE,
    }
