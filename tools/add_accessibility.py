# -*- coding: utf-8 -*-
"""เติมคอลัมน์ accessibility (ข้อมูลจำลองทั้งหมด) ลง edge_scores.csv และ demo_pois.csv

รันซ้ำได้ ผลเหมือนเดิม ทุกค่าติดป้าย acc_data_label=mock, acc_source=mock_estimate
ไม่ใช่ผลสำรวจจริง ห้ามอ้างว่าเป็นข้อมูลที่ตรวจแล้ว

    python3 tools/add_accessibility.py

shortcut: ค่าตั้งต้นมาจากชนิดถนน + รายการ override ด้านล่าง
เมื่อทีมลงสำรวจจริงให้แก้ csv ตรง ๆ แล้วเปลี่ยน acc_data_label/acc_source
"""
import csv
import os

PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "demo_pack")

ACC_COLS = ["has_steps", "kerb_type", "sidewalk_width_m", "surface_condition",
            "permanent_obstruction", "no_sidewalk", "rest_point",
            "acc_confidence", "acc_source", "acc_last_verified_at", "acc_data_label"]

# ขั้นบันไดจำลอง 2 ช่วงบนเส้นทาง fastest ของ demo (N01 -> N21) มีทางเลี่ยงที่ไม่มีขั้น
STEPS = {"E-CK-03": "high", "E-SS-02": "high"}
POOR = {"E-SP-02", "E-TNB-02", "E-TNC-01", "E-YE-01"}
NO_SIDEWALK = {"E-TNA-01", "E-TNC-02"}
PERM_OBS = {"E-SP-02", "E-TNB-02"}
REST = {"E-CK-01": "bench", "E-CK-02": "bench", "E-TI-01": "seating_shop",
        "E-TI-02": "shade", "E-SP-01": "bench", "E-AR-02": "shade",
        "E-YW-02": "seating_shop", "E-YW-04": "bench", "E-SE-01": "bench",
        "E-SW-03": "shade", "E-W2-03": "toilet", "E-SS-01": "bench"}
POI_REST = {"P01": "bench", "P02": "shade", "P03": "seating_shop"}


def _rows(name):
    with open(os.path.join(PACK, name), newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def _write(name, fields, rows):
    with open(os.path.join(PACK, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    kinds = dict((r["edge_id"], r["kind"]) for r in _rows("edges.csv")[1])
    fields, rows = _rows("edge_scores.csv")
    fields = [c for c in fields if c not in ACC_COLS] + ACC_COLS
    for r in rows:
        eid = r["edge_id"]
        arterial = kinds.get(eid) == "arterial"
        r.update({
            "has_steps": "1" if eid in STEPS else "0",
            "kerb_type": STEPS.get(eid) or ("low" if arterial else "flush"),
            "sidewalk_width_m": "0" if eid in NO_SIDEWALK else ("2.0" if arterial else "1.2"),
            "surface_condition": "poor" if eid in POOR else ("good" if arterial else "fair"),
            "permanent_obstruction": "1" if eid in PERM_OBS else "0",
            "no_sidewalk": "1" if eid in NO_SIDEWALK else "0",
            "rest_point": REST.get(eid, ""),
            "acc_confidence": "0.5",
            "acc_source": "mock_estimate",
            "acc_last_verified_at": "",
            "acc_data_label": "mock",
        })
    _write("edge_scores.csv", fields, rows)

    fields, rows = _rows("demo_pois.csv")
    if "rest_point" not in fields:
        fields.append("rest_point")
    for r in rows:
        r["rest_point"] = POI_REST.get(r["poi_id"], "")
    _write("demo_pois.csv", fields, rows)
    print("ok: %d edges, %d with steps" % (len(rows) and len(_rows("edge_scores.csv")[1]), len(STEPS)))


if __name__ == "__main__":
    main()
