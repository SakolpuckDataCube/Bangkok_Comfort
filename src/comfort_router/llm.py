# -*- coding: utf-8 -*-
"""ตัวเชื่อมโมเดลจริง — Amazon Bedrock และแบบทั่วไป

ไฟล์นี้เป็นไฟล์เดียวที่ต้องแตะเมื่อจะต่อโมเดลจริง
ส่วนที่เหลือของระบบรับฟังก์ชันเข้าไป จึงไม่ต้องแก้อะไรอีก

    from comfort_router.llm import make_vision_caller, make_assistant_caller

    # Vision
    caller = make_vision_caller(edge_id="E-TNA-01", period="night")
    result, source = vision.analyze(pack, "assets/photos/PH08.jpg",
                                    call_api=caller,
                                    fixture="night_dark_alley.json")

    # Assistant  (ใน server.py)
    state.call_llm = make_assistant_caller()

ถ้า boto3 ไม่ได้ติดตั้ง ไม่มี credential หรือเรียกไม่สำเร็จ ฟังก์ชันจะโยน error
แล้ว analyze() กับ explain() จะ fallback เองตามที่ออกแบบไว้ ไม่ต้องดักเอง

ทำไมแยกเป็นไฟล์นี้
  - demo บนเวทีรันได้โดยไม่ต้องมี boto3 และไม่ต้องต่อเน็ต
  - core engine ไม่มี import ที่พาเน็ตเข้ามา (gate G6a ตรวจข้อนี้)
  - เปลี่ยนผู้ให้บริการโมเดลได้โดยแตะไฟล์เดียว
"""

import base64
import json
import os
import re

# ค่าตั้งต้น เปลี่ยนได้ด้วย environment variable ไม่ต้องแก้โค้ด
#
# Bedrock รุ่น Claude ใหม่ ๆ เรียกด้วย model id ตรง ๆ ไม่ได้ ต้องใช้ "inference profile"
# ที่ขึ้นต้นด้วยกลุ่มภูมิภาค (us. / eu. / apac.) เช่น us.anthropic.claude-sonnet-4-5-...
# ค่าตั้งต้นด้านล่างเลือก prefix ตาม AWS_REGION ถ้าบัญชีของทีมเปิดโมเดลอื่นไว้
# ให้ตั้ง COMFORT_VISION_MODEL / COMFORT_TEXT_MODEL เป็น id หรือ profile ARN ที่ใช้ได้จริง
# (ดูรายการจริงด้วย: aws bedrock list-inference-profiles --region <region>)
# ยังไม่ได้ทดสอบกับ AWS จริงในเครื่องนี้ (ไม่มี credential)
DEFAULT_REGION = os.environ.get("AWS_REGION") or os.environ.get(
    "AWS_DEFAULT_REGION") or "us-east-1"


def _profile_prefix(region):
    if region.startswith("eu-"):
        return "eu"
    if region.startswith("ap-"):
        return "apac"
    return "us"


_PFX = _profile_prefix(DEFAULT_REGION)
DEFAULT_VISION_MODEL = os.environ.get(
    "COMFORT_VISION_MODEL", _PFX + ".anthropic.claude-sonnet-4-5-20250929-v1:0")
DEFAULT_TEXT_MODEL = os.environ.get(
    "COMFORT_TEXT_MODEL", _PFX + ".anthropic.claude-haiku-4-5-20251001-v1:0")

MEDIA_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
               ".gif": "image/gif", ".webp": "image/webp"}


class LLMError(RuntimeError):
    """เรียกโมเดลไม่สำเร็จ ผู้เรียกจะ fallback ต่อเอง"""


# ---------------------------------------------------------------------------
# การดึง JSON ออกจากคำตอบของโมเดล
# ---------------------------------------------------------------------------

_FENCE = re.compile(r"```(?:json)?\s*(.+?)\s*```", re.S)


def extract_json(text):
    """ดึง JSON object ออกจากคำตอบของโมเดล

    โมเดลมักห่อ JSON ด้วย ```json หรือเขียนคำอธิบายนำหน้า แม้จะสั่งว่าอย่าทำ
    ฟังก์ชันนี้จึงพยายาม 3 ชั้นก่อนยอมแพ้

    1. parse ทั้งก้อนตรง ๆ
    2. หาเนื้อใน code fence
    3. จับคู่วงเล็บปีกกาแรกถึงตัวที่ปิดสมดุล โดยข้ามวงเล็บที่อยู่ในสตริง
    """
    if isinstance(text, dict):
        return text
    if not isinstance(text, str) or not text.strip():
        raise LLMError("โมเดลคืนค่าว่าง")

    s = text.strip()
    try:
        return json.loads(s)
    except ValueError:
        pass

    m = _FENCE.search(s)
    if m:
        try:
            return json.loads(m.group(1))
        except ValueError:
            s = m.group(1)

    start = s.find("{")
    if start < 0:
        raise LLMError("ไม่พบ JSON ในคำตอบของโมเดล: %r" % s[:160])

    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(s)):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(s[start:i + 1])
                except ValueError as exc:
                    raise LLMError("JSON ในคำตอบ parse ไม่ผ่าน: %s" % exc)
    raise LLMError("JSON ในคำตอบปิดวงเล็บไม่ครบ")


# ---------------------------------------------------------------------------
# Amazon Bedrock
# ---------------------------------------------------------------------------

def _bedrock_client(region=None):
    try:
        import boto3  # noqa: PLC0415 - import ช้า ๆ เพื่อให้ demo รันได้โดยไม่ต้องมี boto3
    except ImportError:
        raise LLMError("ยังไม่ได้ติดตั้ง boto3 — pip install boto3")
    try:
        return boto3.client("bedrock-runtime", region_name=region or DEFAULT_REGION)
    except Exception as exc:  # noqa: BLE001
        raise LLMError("สร้าง Bedrock client ไม่ได้: %s" % exc)


def _invoke_bedrock(client, model_id, content_blocks, max_tokens=1200,
                    temperature=0.2):
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [{"role": "user", "content": content_blocks}],
    }
    try:
        resp = client.invoke_model(modelId=model_id,
                                   body=json.dumps(body).encode("utf-8"))
        payload = json.loads(resp["body"].read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise LLMError("เรียก Bedrock ไม่สำเร็จ: %s" % exc)

    try:
        parts = [b.get("text", "") for b in payload.get("content", [])
                 if b.get("type") == "text"]
        text = "".join(parts)
    except Exception as exc:  # noqa: BLE001
        raise LLMError("อ่านคำตอบจาก Bedrock ไม่ได้: %s" % exc)
    if not text.strip():
        raise LLMError("Bedrock คืนข้อความว่าง")
    return text


def _encode_image(photo_path):
    if not photo_path or not os.path.isfile(photo_path):
        raise LLMError("ไม่พบไฟล์ภาพ %r" % photo_path)
    ext = os.path.splitext(photo_path)[1].lower()
    media = MEDIA_TYPES.get(ext)
    if media is None:
        raise LLMError("ชนิดภาพที่ไม่รองรับ: %s" % ext)
    size = os.path.getsize(photo_path)
    if size > 4.5 * 1024 * 1024:
        raise LLMError("ภาพใหญ่เกิน 4.5 MB (%d bytes) ให้ย่อก่อนส่ง" % size)
    with open(photo_path, "rb") as f:
        return media, base64.b64encode(f.read()).decode("ascii")


# ---------------------------------------------------------------------------
# Vision
# ---------------------------------------------------------------------------

VISION_PROMPT = """วิเคราะห์ภาพถนนนี้ แล้วคืน JSON เท่านั้น ไม่ต้องมีข้อความอื่น

ประเมินค่า 0.00-1.00 เฉพาะฟิลด์ที่ภาพบอกได้จริง
  shade_score_day       สัดส่วนทางเดินที่อยู่ในร่ม (กันสาด ต้นไม้ อาคารบัง)
  lighting_score_night  ความสว่างของทางเดิน (ไฟถนน ไฟหน้าร้าน)
  activity_score_night  ร้านที่เปิด คน กิจกรรม
  obstruction_score     สิ่งกีดขวางทางเดิน สูง = กีดขวางมาก
  walkability_score     คุณภาพทางเดิน พื้นผิว ความกว้างที่เดินได้จริง

ฟิลด์การเข้าถึง (ระดับบนสุดของ JSON ไม่ใช่ใน scores) ใส่เฉพาะที่เห็นชัดในภาพ
  steps_detected     true ถ้าเห็นขั้นบันได หรือขอบทางสูงที่ล้อรถเข็นข้ามไม่ได้
  ramp_detected      true ถ้าเห็นทางลาด
  surface_condition  "good" | "fair" | "poor" สภาพพื้นผิวทางเดิน (แตก ขรุขระ เป็นหลุม = poor)
  sidewalk_blocked   true ถ้าทางเท้าถูกกีดขวางจนเดินผ่านไม่ได้

กฎ
- ภาพกลางวันห้ามให้คะแนน lighting_score_night หรือ activity_score_night
- ภาพกลางคืนห้ามให้คะแนน shade_score_day
- ใส่เฉพาะฟิลด์ที่มั่นใจ ไม่ต้องใส่ครบทุกฟิลด์ รวมฟิลด์การเข้าถึงด้วย
- ถ้าไม่เห็นขั้นบันได อย่าใส่ steps_detected=false ถ้าภาพไม่ชัดพอจะยืนยัน ให้ละไว้
- observations: 1-3 ข้อ สิ่งที่เห็นในภาพที่ทำให้ให้คะแนนแบบนั้น เป็นภาษาไทย
- confidence: ความมั่นใจของคุณเอง ถ้าภาพมืด เบลอ หรือเห็นทางเดินไม่ชัด ให้ต่ำ
  อย่าให้ค่าสูงโดยอัตโนมัติ ค่านี้ถูกนำไปใช้ถ่วงน้ำหนักในการตัดสินใจจริง

{{"edge_id":"{edge_id}","captured_period":"{period}","scores":{{}},
  "observations":[],"confidence":0.0,"model":"{model_id}",
  "analyzed_at":"{now}","data_label":"vision_derived"}}
"""


def make_vision_caller(edge_id, period, model_id=None, region=None,
                       prompt=None, now=None):
    """คืนฟังก์ชันสำหรับส่งให้ vision.analyze(call_api=...)

    edge_id กับ period ต้องผูกไว้ตั้งแต่ตอนสร้าง เพราะโมเดลไม่รู้เอง
    และเราไม่ปล่อยให้โมเดลเดา edge_id เด็ดขาด
    """
    if period not in ("day", "night"):
        raise ValueError("period ต้องเป็น day หรือ night")
    model_id = model_id or DEFAULT_VISION_MODEL

    def call_api(photo_path):
        media, b64 = _encode_image(photo_path)
        stamp = now or _now_iso()
        text_prompt = (prompt or VISION_PROMPT).format(
            edge_id=edge_id, period=period, model_id=model_id, now=stamp)
        client = _bedrock_client(region)
        raw = _invoke_bedrock(client, model_id, [
            {"type": "image", "source": {"type": "base64",
                                         "media_type": media, "data": b64}},
            {"type": "text", "text": text_prompt},
        ])
        out = extract_json(raw)
        # บังคับค่าที่ระบบเป็นเจ้าของ ไม่ให้โมเดลเขียนทับ
        out["edge_id"] = edge_id
        out["captured_period"] = period
        out["model"] = model_id
        out.setdefault("analyzed_at", stamp)
        out["data_label"] = "vision_derived"
        return out

    return call_api


# ---------------------------------------------------------------------------
# Assistant
# ---------------------------------------------------------------------------

def make_assistant_caller(model_id=None, region=None, max_tokens=900):
    """คืนฟังก์ชันสำหรับ server.DemoState.call_llm หรือ assistant.explain"""
    model_id = model_id or DEFAULT_TEXT_MODEL

    def call_llm(prompt):
        client = _bedrock_client(region)
        raw = _invoke_bedrock(client, model_id, [{"type": "text", "text": prompt}],
                              max_tokens=max_tokens, temperature=0.4)
        return extract_json(raw)

    return call_llm


# ---------------------------------------------------------------------------
# แบบทั่วไป สำหรับผู้ให้บริการอื่นที่เป็น HTTP + JSON
# ---------------------------------------------------------------------------

def make_http_caller(send):
    """ห่อฟังก์ชันส่ง HTTP ของทีมให้เข้ารูปแบบที่ระบบต้องการ

    send รับ prompt (str) คืนข้อความดิบจากโมเดล (str)
    ใช้เมื่อไม่ได้ใช้ Bedrock เช่นต่อ API ของผู้ให้บริการอื่น

        def send(prompt):
            r = requests.post(URL, json={...}, timeout=20)
            return r.json()["output"]

        state.call_llm = make_http_caller(send)
    """
    def call_llm(prompt):
        try:
            raw = send(prompt)
        except Exception as exc:  # noqa: BLE001
            raise LLMError("เรียกโมเดลไม่สำเร็จ: %s" % exc)
        return extract_json(raw)
    return call_llm


def _now_iso():
    import datetime  # noqa: PLC0415
    tz = datetime.timezone(datetime.timedelta(hours=7))
    return datetime.datetime.now(tz).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# ตรวจความพร้อมก่อนขึ้นเวที
# ---------------------------------------------------------------------------

def readiness():
    """บอกว่าตอนนี้ต่อโมเดลจริงได้หรือยัง ใช้โชว์สถานะบน UI ได้"""
    out = {"boto3": False, "credentials": False, "region": DEFAULT_REGION,
           "vision_model": DEFAULT_VISION_MODEL, "text_model": DEFAULT_TEXT_MODEL,
           "ready": False, "note": ""}
    try:
        import boto3  # noqa: PLC0415
        out["boto3"] = True
    except ImportError:
        out["note"] = "ยังไม่ได้ติดตั้ง boto3 — ระบบจะใช้ fixture และ template"
        return out
    try:
        sess = boto3.Session()
        out["credentials"] = sess.get_credentials() is not None
    except Exception as exc:  # noqa: BLE001
        out["note"] = "อ่าน credential ไม่ได้: %s" % exc
        return out
    out["ready"] = out["boto3"] and out["credentials"]
    out["note"] = ("พร้อมเรียกโมเดลจริง" if out["ready"]
                   else "ยังไม่มี AWS credential — ระบบจะใช้ fixture และ template")
    return out
