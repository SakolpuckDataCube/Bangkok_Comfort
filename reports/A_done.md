# Item A: เสร็จแล้ว (AI จริง + endpoint ใหม่)

## เปลี่ยนอะไร
- `src/comfort_router/server.py`: เพิ่ม `POST /api/ask`, `POST /api/vision/upload`, `GET /api/status`. จำกัดขนาด body. `apply_vision` รับ result ที่วิเคราะห์แล้วได้.
- `src/comfort_router/assistant.py`: เพิ่ม `parse_request` (LLM แปลงคำขอ -> poi_id/hour/interests, ตรวจว่า poi_id อยู่ในรายการจริง) และ `rule_parse_request` (fallback ตามกฎ, source="template").
- `src/comfort_router/llm.py`: model id ค่าตั้งต้นเป็น inference profile (`us./eu./apac.` ตาม AWS_REGION): Sonnet 4.5 (vision), Haiku 4.5 (text). override ด้วย `COMFORT_VISION_MODEL` / `COMFORT_TEXT_MODEL`. มี comment อธิบาย.
- `serve.py`: ต่อ Vision อัตโนมัติเมื่อ `readiness()` พร้อม (เหมือน assistant). `--no-llm` ยังใช้ได้. env `HOST` / `PORT`.
- `tools/test_api.py` (ใหม่, 12 เทสต์), `tools/verify_demo_gates.py` เพิ่ม gate G9a รัน test_api.
- `docs/API_CONTRACT.md`: สัญญา request/response.

## ทดสอบอย่างไร
- `python3 tools/test_api.py`: OK 12 tests (caller ปลอมฉีดเข้า, ไม่ใช้เน็ต): ทาง LLM, LLM คืน POI ปลอม -> fallback, parser ตามกฎ, input ผิด 400, upload ผ่าน/ไม่มี caller/caller พัง/ผลผิด schema -> fixture พร้อม note, ตรวจขนาด/นามสกุล/base64/edge_id/period.
- `python3 tools/verify_demo_gates.py`: ผ่าน 33 / ไม่ผ่าน 0 / WARN 4 (WARN เดิม).
- รัน `serve.py --no-llm` จริง แล้ว curl `/api/status` และ `/api/ask` ได้ผล source="template".

## ไม่ได้ทำ / ข้อควรรู้
- **ไม่ได้ทดสอบกับ Bedrock จริง**: เครื่องนี้ไม่มี boto3 และไม่มี AWS credential. model id ยังไม่ได้ยืนยันกับบัญชีจริง (ตรวจด้วย `aws bedrock list-inference-profiles`).
- ภาพที่ llm.py รับได้ ≤ 4.5 MB (เดิม) แม้ endpoint รับถึง 5 MB; เกินแล้วจะ fallback เป็น fixture พร้อม note.
- fixture สำรองใช้ edge_id ของ fixture เอง (อาจต่างจากที่ขอ) และบอกไว้ใน `note`.
- `interests` ถูกส่งกลับแต่ยังไม่มีผลต่อการเลือกเส้นทาง.
- parser ตามกฎจับได้เฉพาะชื่อใน pack กับ alias สั้น ๆ.
- ไม่ได้แตะ `web/index.html` และไฟล์ deploy.
