# -*- coding: utf-8 -*-
"""สภาพอากาศและฝุ่นตอนนี้ของพื้นที่นำร่อง จาก Open-Meteo (ฟรี ไม่ต้องใช้ key)

- อากาศ: https://api.open-meteo.com/v1/forecast (ค่า current อัปเดตทุก 15 นาที)
- PM2.5: https://air-quality-api.open-meteo.com/v1/air-quality
  เป็นค่าจากแบบจำลอง CAMS ไม่ใช่สถานีวัดของกรมควบคุมมลพิษ
- ข้อมูล: Open-Meteo.com, CC BY 4.0

ยังไม่ได้ใช้ปรับคะแนนเส้นทาง แสดงให้ผู้ใช้เห็นอย่างเดียว
เน็ตล่มหรือ API ล่ม: ส่งค่าเดิมที่ cache ไว้ (stale=true) ถ้าไม่มีก็ส่ง live=false ระบบเส้นทางทำงานต่อได้ตามปกติ
ตั้ง env COMFORT_OFFLINE=1 เพื่อไม่เรียกเน็ตเลย (ใช้ตอนซ้อมหรือทดสอบ)
"""
import json
import os
import threading
import time
import urllib.parse
import urllib.request

from .net import https_context

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TTL_S = 600          # ไม่เรียกซ้ำภายใน 10 นาที
STALE_MAX_S = 3 * 3600
TIMEOUT_S = 4
ATTRIBUTION = "ข้อมูลอากาศ: Open-Meteo.com (CC BY 4.0)"

WMO_TH = {0: "ฟ้าโปร่ง", 1: "แจ่มใสเป็นส่วนใหญ่", 2: "มีเมฆบางส่วน", 3: "เมฆมาก",
          45: "หมอก", 48: "หมอก", 51: "ฝนปรอย", 53: "ฝนปรอย", 55: "ฝนปรอยหนา",
          61: "ฝนตกเล็กน้อย", 63: "ฝนตกปานกลาง", 65: "ฝนตกหนัก",
          80: "ฝนตกเป็นช่วง", 81: "ฝนตกเป็นช่วง", 82: "ฝนตกหนักเป็นช่วง",
          95: "พายุฝนฟ้าคะนอง", 96: "พายุฝนฟ้าคะนอง", 99: "พายุฝนฟ้าคะนอง"}

# เกณฑ์ PM2.5 ของกรมควบคุมมลพิษ (µg/m³, ค่าเฉลี่ย 24 ชม.) ใช้เทียบค่าตอนนี้แบบคร่าว ๆ
PM25_TH = ((15.0, "ดีมาก"), (25.0, "ดี"), (37.5, "ปานกลาง"), (75.0, "เริ่มมีผลต่อสุขภาพ"))


def pm25_level(v):
    if v is None:
        return ""
    for limit, label in PM25_TH:
        if v <= limit:
            return label
    return "มีผลต่อสุขภาพ"


def advice(cur):
    out = []
    feel, uv, rain, pm = (cur.get("apparent_c"), cur.get("uv_index"),
                          cur.get("precip_mm"), cur.get("pm2_5"))
    if feel is not None and feel >= 41:
        out.append("ร้อนจัด รู้สึกเหมือน %.0f°C พักในร่มบ่อย ๆ และดื่มน้ำ" % feel)
    elif feel is not None and feel >= 33:
        out.append("ร้อน รู้สึกเหมือน %.0f°C เลือกเส้นที่ร่มกว่า" % feel)
    if uv is not None and uv >= 8:
        out.append("UV สูงมาก (%.0f) ใส่หมวกหรือกางร่ม" % uv)
    if rain:
        out.append("มีฝน %.1f มม. ทางเท้าอาจลื่น" % rain)
    if pm is not None and pm > 37.5:
        out.append("PM2.5 %.0f µg/m³ ควรใส่หน้ากาก" % pm)
    return out


def _get_json(url, params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "BangkokComfortRouter/0.1"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S, context=https_context()) as r:
        return json.load(r)


class WeatherService(object):
    def __init__(self, lat, lon, fetch=_get_json, clock=time.time):
        self.lat, self.lon = round(lat, 4), round(lon, 4)
        self._fetch, self._clock = fetch, clock
        self._lock = threading.Lock()
        self._last, self._last_at = None, 0.0

    def offline(self):
        return os.environ.get("COMFORT_OFFLINE", "") not in ("", "0")

    def _load(self):
        base = {"latitude": self.lat, "longitude": self.lon, "timezone": "Asia/Bangkok"}
        w = self._fetch(FORECAST_URL, dict(base, current="temperature_2m,apparent_temperature,"
                                                        "relative_humidity_2m,precipitation,"
                                                        "uv_index,weather_code"))["current"]
        cur = {"observed_at": w.get("time", ""),
               "temperature_c": w.get("temperature_2m"),
               "apparent_c": w.get("apparent_temperature"),
               "humidity_pct": w.get("relative_humidity_2m"),
               "precip_mm": w.get("precipitation"),
               "uv_index": w.get("uv_index"),
               "weather_code": w.get("weather_code"),
               "summary_th": WMO_TH.get(w.get("weather_code"), "")}
        try:
            a = self._fetch(AIR_URL, dict(base, current="pm2_5"))["current"]
            cur["pm2_5"] = a.get("pm2_5")
        except Exception:  # noqa: BLE001 - ไม่มีค่าฝุ่นก็ยังแสดงอากาศได้
            cur["pm2_5"] = None
        cur["pm2_5_level_th"] = pm25_level(cur["pm2_5"])
        cur["pm2_5_source"] = "แบบจำลอง CAMS ผ่าน Open-Meteo ไม่ใช่สถานีวัด"
        cur["advice_th"] = advice(cur)
        return cur

    def current(self):
        now = self._clock()
        meta = {"location": {"lat": self.lat, "lon": self.lon},
                "attribution": ATTRIBUTION, "used_for_routing": False}
        if self.offline():
            return dict(meta, live=False, source="offline",
                        message_th="ปิดการดึงข้อมูลอากาศ (COMFORT_OFFLINE)")
        with self._lock:
            if self._last and now - self._last_at < TTL_S:
                return dict(meta, live=True, stale=False, source="open-meteo",
                            fetched_at=self._last_at, **self._last)
            try:
                self._last, self._last_at = self._load(), now
                return dict(meta, live=True, stale=False, source="open-meteo",
                            fetched_at=now, **self._last)
            except Exception as exc:  # noqa: BLE001 - เน็ตล่มต้องไม่ทำให้ระบบล่ม
                err = exc.__class__.__name__
                if self._last and now - self._last_at < STALE_MAX_S:
                    return dict(meta, live=True, stale=True, source="open-meteo",
                                fetched_at=self._last_at, error=err, **self._last)
                return dict(meta, live=False, source="unavailable", error=err,
                            message_th="ดึงข้อมูลอากาศไม่ได้ตอนนี้")
