# -*- coding: utf-8 -*-
"""เวลาเปิด-ปิดของ POI (ข้อมูลจำลอง mock) และตัวช่วยตอบ "เปิดอยู่ไหม"

รูปแบบข้อความ  (หลายช่วงคั่นด้วย ;)
    daily 08:00-17:00
    Mon-Sat 10:00-18:00;Sun closed
    Tue,Thu 09:00-12:00,13:00-17:00
    17:00-24:00                      (ไม่ระบุวัน = ทุกวัน)
    Fri-Sat 18:00-02:00              (ข้ามเที่ยงคืนได้ ช่วงที่เลยเที่ยงคืนนับเป็นของวันถัดไป)

weekday: 0 = จันทร์ ... 6 = อาทิตย์ (เหมือน datetime.weekday())
นาที: นับจาก 00:00 ของวันนั้น 0-1439

ฟิลด์ว่างหรืออ่านไม่ได้ = unknown ไม่เดาเอง
shortcut: ไม่รองรับวันหยุดนักขัตฤกษ์ ถ้าต้องใช้ให้เพิ่มรายการวันที่ยกเว้น
"""

import re

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_IDX = dict((d.lower(), i) for i, d in enumerate(DAYS))
DAY_MIN = 1440
WEEK_MIN = 7 * DAY_MIN
CLOSING_SOON_MIN = 30

_TIME = re.compile(r"^(\d{1,2}):(\d{2})$")


class HoursError(ValueError):
    pass


def _t(s):
    m = _TIME.match(s.strip())
    if not m:
        raise HoursError("เวลาไม่ถูกต้อง: %r" % s)
    h, mi = int(m.group(1)), int(m.group(2))
    if not (0 <= h <= 24 and 0 <= mi <= 59) or (h == 24 and mi):
        raise HoursError("เวลาไม่ถูกต้อง: %r" % s)
    return h * 60 + mi


def _days(spec):
    spec = spec.strip().lower()
    if spec == "daily":
        return list(range(7))
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            if a not in DAY_IDX or b not in DAY_IDX:
                raise HoursError("ชื่อวันไม่ถูกต้อง: %r" % part)
            i, j = DAY_IDX[a], DAY_IDX[b]
            while True:
                out.append(i)
                if i == j:
                    break
                i = (i + 1) % 7
        elif part in DAY_IDX:
            out.append(DAY_IDX[part])
        else:
            raise HoursError("ชื่อวันไม่ถูกต้อง: %r" % part)
    return out


def parse_hours(text):
    """คืน list ช่วงเปิดเป็นนาทีนับจากจันทร์ 00:00 [(start, end)] เรียงแล้ว
    คืน None ถ้าว่าง (unknown) โยน HoursError ถ้ารูปแบบผิด"""
    if text is None or not str(text).strip():
        return None
    spans = []
    for seg in str(text).split(";"):
        seg = seg.strip()
        if not seg:
            continue
        m = re.match(r"^([A-Za-z,\-]+)\s+(.+)$", seg)
        if m:
            days, rest = _days(m.group(1)), m.group(2).strip()
        else:
            days, rest = list(range(7)), seg
        if rest.lower() == "closed":
            continue
        for rng in rest.split(","):
            a, b = rng.split("-", 1)
            s, e = _t(a), _t(b)
            if e <= s:
                e += DAY_MIN   # ข้ามเที่ยงคืน
            for d in days:
                spans.append((d * DAY_MIN + s, d * DAY_MIN + e))
    spans.sort()
    return spans


def _hours_of(poi_or_text):
    t = poi_or_text.get("opening_hours") if isinstance(poi_or_text, dict) else poi_or_text
    try:
        return parse_hours(t)
    except HoursError:
        return None


def _pos(weekday, minutes):
    return (weekday % 7) * DAY_MIN + int(minutes)


def _covering(spans, p):
    """ช่วงที่ครอบ p (ตรวจทั้งสัปดาห์แบบวนรอบ) คืนปลายช่วงเป็นนาทีนับจากจันทร์ ที่ >= p"""
    for s, e in spans:
        for off in (0, -WEEK_MIN):
            if s + off <= p < e + off:
                return e + off
    return None


def is_open(poi, weekday, minutes):
    """True/False หรือ None เมื่อไม่มีข้อมูลเวลา"""
    spans = _hours_of(poi)
    if spans is None:
        return None
    return _covering(spans, _pos(weekday, minutes)) is not None


def closes_in(poi, weekday, minutes):
    """นาทีที่เหลือก่อนปิด (ถ้ากำลังเปิด) ไม่งั้น None
    ถ้าเปิดต่อเนื่องข้ามวัน (เช่น 24 ชม. ทุกวัน) นับถึงจุดที่ว่างจริง
    ถ้าเปิดทั้งสัปดาห์ไม่เคยปิด คืน None"""
    spans = _hours_of(poi)
    if not spans:
        return None
    p = _pos(weekday, minutes)
    end = _covering(spans, p)
    if end is None:
        return None
    # ต่อช่วงที่ติดกัน (เช่น 00:00-24:00 ทุกวัน)
    cur = end
    for _ in range(14):
        q = cur % WEEK_MIN
        nxt = _covering(spans, q)
        if nxt is None:
            break
        cur = cur - q + nxt
        if cur - p >= WEEK_MIN:
            return None
    return cur - p


def opens_in(poi, weekday, minutes):
    """นาทีที่เหลือก่อนเปิด (ถ้าปิดอยู่) ไม่งั้น None (เปิดอยู่ หรือไม่มีข้อมูล หรือไม่เคยเปิด)"""
    spans = _hours_of(poi)
    if not spans:
        return None
    p = _pos(weekday, minutes)
    if _covering(spans, p) is not None:
        return None
    best = None
    for s, _e in spans:
        d = (s - p) % WEEK_MIN
        if best is None or d < best:
            best = d
    return best


def fmt_time(total_min):
    t = int(total_min) % DAY_MIN
    return "%02d:%02d" % (t // 60, t % 60)


def status(poi, weekday, minutes):
    """สถานะสำหรับ API: open | closing_soon | closed | unknown พร้อมเวลาเปลี่ยนสถานะถัดไป"""
    spans = _hours_of(poi)
    out = {"status": "unknown", "closes_in_min": None, "opens_in_min": None,
           "next_change": None}
    if spans is None:
        return out
    p = _pos(weekday, minutes)
    c = closes_in(poi, weekday, minutes) if is_open(poi, weekday, minutes) else None
    if is_open(poi, weekday, minutes):
        if c is None:   # เปิดตลอดสัปดาห์
            out["status"] = "open"
            return out
        out["status"] = "closing_soon" if c <= CLOSING_SOON_MIN else "open"
        out["closes_in_min"] = c
        d = c
        typ = "close"
    else:
        o = opens_in(poi, weekday, minutes)
        if o is None:   # ไม่มีช่วงเปิดเลย
            out["status"] = "closed"
            return out
        out["status"] = "closed"
        out["opens_in_min"] = o
        d = o
        typ = "open"
    q = p + d
    out["next_change"] = {"type": typ, "weekday": (q // DAY_MIN) % 7,
                          "weekday_name": DAYS[(q // DAY_MIN) % 7],
                          "time": fmt_time(q), "in_min": d}
    return out
