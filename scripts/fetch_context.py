#!/usr/bin/env python3
"""Download context data once into data/raw/ (run manually; never during the demo).

Writes:
  osm_context.json         Overpass: trees, buildings, shops, amenities, lit ways, covered ways, marketplaces
  weather_openmeteo.json   Open-Meteo archive, last 30 complete days, hourly (+ 30-day means at 14:00 and 20:00)
  commons_photos.json      Wikimedia Commons geosearch near the demo segments + imageinfo/licence metadata

Standard library only. Map data © OpenStreetMap contributors (ODbL).
Weather: Open-Meteo (CC BY 4.0). Photos: each has its own licence.
"""
from __future__ import annotations

import json
import math
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEG = ROOT / "data" / "demo_pack" / "segments.geojson"
UA = "Bangkok_Comfort-POC/0.1"
BBOX = (13.7310, 100.5045, 13.7445, 100.5165)  # S, W, N, E
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]


def http(url, data=None, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # noqa: BLE001 - retry any network error
            last = e
            wait = 5 * (i + 1)
            if getattr(e, "code", None) == 429:  # rate limited: honour Retry-After, else back off hard
                wait = max(int(e.headers.get("Retry-After", 0) or 0), 30 * (i + 1))
            time.sleep(wait)
    raise SystemExit(f"request failed: {url[:80]} ({last})")


def overpass():
    b = ",".join(map(str, BBOX))
    q = f"""[out:json][timeout:120][bbox:{b}];
(
  node[natural=tree];
  way[natural=tree_row];
  way[building];
  nwr[shop];
  nwr[amenity][opening_hours];
  nwr[amenity~"^(restaurant|cafe|bar|fast_food|pub|marketplace|nightclub)$"];
  way[highway][lit];
  way[covered=yes];
  way[highway][tunnel=building_passage];
  way[highway][arcade];
  way[arcade];
  way[highway][covered];
  nwr[amenity=marketplace];
);
out geom tags;"""
    body = urllib.parse.urlencode({"data": q}).encode()
    for url in OVERPASS:
        try:
            d = http(url, body, tries=2)
            return d
        except SystemExit:
            continue
    raise SystemExit("all Overpass endpoints failed")


def weather():
    end = date.today() - timedelta(days=1)  # last complete day
    start = end - timedelta(days=29)
    params = {
        "latitude": 13.737, "longitude": 100.512,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "hourly": "apparent_temperature,temperature_2m,uv_index,shortwave_radiation",
        "timezone": "Asia/Bangkok",
    }
    d = http("https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(params))
    h = d["hourly"]
    have_uv = any(v is not None for v in h.get("uv_index", []))
    means = {}
    for hour in ("14", "20"):
        idx = [i for i, t in enumerate(h["time"]) if t[11:13] == hour]
        m = {}
        for k in ("apparent_temperature", "temperature_2m", "uv_index", "shortwave_radiation"):
            vals = [h[k][i] for i in idx if h.get(k) and h[k][i] is not None]
            m[k] = round(sum(vals) / len(vals), 2) if vals else None
        means[f"{hour}:00"] = m
    return {
        "source": "Open-Meteo (CC BY 4.0)", "api": "archive-api.open-meteo.com",
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "uv_index_available": have_uv,
        "mean_30d": means, "response": d,
    }


def seg_points(step_m=150.0):
    g = json.loads(SEG.read_text())
    pts = []
    for f in g["features"]:
        c = f["geometry"]["coordinates"]
        acc = step_m  # sample the first vertex too
        pts.append((c[0][1], c[0][0]))
        for a, b in zip(c, c[1:]):
            d = hav((a[1], a[0]), (b[1], b[0]))
            pos = 0.0
            while acc <= d - pos:
                pos += acc
                t = pos / d
                pts.append((a[1] + (b[1] - a[1]) * t, a[0] + (b[0] - a[0]) * t))
                acc = step_m
            acc -= d - pos
        pts.append((c[-1][1], c[-1][0]))
    # drop points closer than 60 m to an already-kept one
    kept = []
    for p in pts:
        if all(hav(p, q) > 60 for q in kept):
            kept.append(p)
    return kept


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


API = "https://commons.wikimedia.org/w/api.php"


def commons():
    pts = seg_points()
    found = {}
    for lat, lon in pts:
        q = {"action": "query", "list": "geosearch", "gsnamespace": 6, "gsradius": 150,
             "gscoord": f"{lat}|{lon}", "gslimit": 50, "format": "json"}
        d = http(API + "?" + urllib.parse.urlencode(q))
        for r in d.get("query", {}).get("geosearch", []):
            found[r["pageid"]] = {"title": r["title"], "lat": r["lat"], "lon": r["lon"]}
        time.sleep(1.0)
    items = []
    ids = list(found)
    for i in range(0, len(ids), 50):
        batch = ids[i:i + 50]
        q = {"action": "query", "pageids": "|".join(map(str, batch)), "prop": "imageinfo",
             "iiprop": "url|extmetadata|mime", "iiurlwidth": 800,
             "iiextmetadatafilter": "LicenseShortName|Artist|Credit|DateTimeOriginal|ImageDescription",
             "format": "json"}
        d = http(API + "?" + urllib.parse.urlencode(q))
        for pid, p in d.get("query", {}).get("pages", {}).items():
            ii = (p.get("imageinfo") or [{}])[0]
            em = {k: v.get("value", "") for k, v in ii.get("extmetadata", {}).items()}
            f = found[int(pid)]
            items.append({
                "pageid": int(pid), "title": p.get("title", f["title"]), "lat": f["lat"], "lon": f["lon"],
                "mime": ii.get("mime", ""), "url": ii.get("url", ""), "thumburl": ii.get("thumburl", ""),
                "descriptionurl": ii.get("descriptionurl", ""), "extmetadata": em,
            })
        time.sleep(2.0)
    return {"fetched": date.today().isoformat(), "sample_points": len(pts), "radius_m": 150,
            "source": "Wikimedia Commons API", "items": items}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    # Skip files that already exist (run once); delete a file to refetch it.
    if not (RAW / "osm_context.json").exists():
        d = overpass()
        d["_fetched"] = date.today().isoformat()
        (RAW / "osm_context.json").write_text(json.dumps(d, ensure_ascii=False))
        print("osm_context:", len(d["elements"]), "elements; base", d.get("osm3s", {}).get("timestamp_osm_base"))
    if not (RAW / "weather_openmeteo.json").exists():
        w = weather()
        (RAW / "weather_openmeteo.json").write_text(json.dumps(w, ensure_ascii=False))
        print("weather:", w["start_date"], "..", w["end_date"], "uv:", w["uv_index_available"], w["mean_30d"])
    c = commons()
    (RAW / "commons_photos.json").write_text(json.dumps(c, ensure_ascii=False, indent=1))
    print("commons:", len(c["items"]), "files from", c["sample_points"], "points")


if __name__ == "__main__":
    main()
