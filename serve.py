#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""เปิด demo server

    python3 serve.py
    python3 serve.py --port 8080
    HOST=0.0.0.0 PORT=8080 python3 serve.py     (สำหรับ deploy)

ถ้ามี boto3 และ AWS credential ระบบจะต่อ Assistant และ Vision จริงให้เอง
ใส่ --no-llm เพื่อบังคับใช้ template/fixture
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from comfort_router.server import serve  # noqa: E402
from comfort_router.llm import readiness  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int,
                    default=int(os.environ.get("PORT", "8000")))
    ap.add_argument("--start", default="N01", help="node เริ่มต้น")
    ap.add_argument("--goal", default="N21", help="node ปลายทาง")
    ap.add_argument("--no-llm", action="store_true",
                    help="ไม่ต้องต่อโมเดลจริง แม้มี credential (ใช้ตอนซ้อม demo)")
    a = ap.parse_args()

    # ต่อโมเดลจริงอัตโนมัติเมื่อพร้อม ไม่ต้องแก้โค้ด
    # ไม่พร้อมก็รันได้ตามปกติ แล้วระบบจะใช้ fixture กับ template และบอกตามจริง
    r = readiness()
    print("AI: %s" % r["note"])
    call_llm = None
    vision_factory = None
    if r["ready"] and not a.no_llm:
        from comfort_router.llm import make_assistant_caller, make_vision_caller
        call_llm = make_assistant_caller()
        vision_factory = make_vision_caller
        print("    Assistant ต่อ %s แล้ว" % r["text_model"])
        print("    Vision ต่อ %s แล้ว" % r["vision_model"])

    serve(os.path.join(ROOT, "data", "demo_pack"),
          os.path.join(ROOT, "web"),
          a.host, a.port, a.start, a.goal, call_llm=call_llm,
          make_vision_caller=vision_factory)
