#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Snapshot the running demo API into data.js for the platform mockup.

    python serve.py --no-llm            (in another terminal)
    python mockup/platform/snapshot.py

Read-only except POST /api/vision, which is always followed by POST /api/reset.
Re-run after the backend changes so the mockup shows current behaviour.
"""
import json
import os
import sys
import urllib.request as U

BASE = os.environ.get("BCR_API", "http://127.0.0.1:8000")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.js")
HOURS = range(6, 24)
TOUR_HOURS = [10, 14, 17, 19]
NEEDS = ["none", "wheelchair", "elder", "child", "low_vision", "heat_sensitive"]
INTERESTS = {"all": ["food", "temple", "cafe", "heritage", "photo"], "food": ["food"],
             "culture": ["temple", "heritage"], "cafe": ["cafe"]}


def get(path):
    return json.load(U.urlopen(BASE + path, timeout=30))


def post(path, body):
    req = U.Request(BASE + path, json.dumps(body).encode("utf-8"), {"Content-Type": "application/json"})
    try:
        return json.load(U.urlopen(req, timeout=30))
    except U.HTTPError as e:
        return {"error": json.load(e).get("error", str(e))}


def slim_route(r):
    keep = ["profile", "label_th", "status", "nodes", "edge_ids", "length_m", "duration_min", "comfort_score",
            "reason", "streets", "transit_access_min", "notes", "steps_avoided", "step_edges_on_route",
            "extra_minutes_vs_fastest", "rest_points", "impact_th", "message_th", "blocking_edges", "warning"]
    o = {k: r[k] for k in keep if k in r}
    o["scores"] = {k: v["value"] for k, v in (r.get("scores") or {}).items()}
    o["rough"] = [s["edge_id"] for s in r.get("segments", []) if s.get("rough")]
    if r.get("assistant"):
        o["assistant"] = {k: r["assistant"].get(k) for k in ("source", "explanation", "highlights", "caveats")}
    return o


def slim_routes(j):
    return {"sun": {"alt": j["sun"]["sun_altitude_deg"], "az": j["sun"]["sun_azimuth_deg"], "mode": j["sun"]["mode_th"]},
            "rec": j["recommended_profile"], "routes": [slim_route(r) for r in j["routes"]],
            "sponsored": (j.get("sponsored") or {}).get("all", []), "date": j["date"]}


def slim_tour(t):
    if "error" in t:
        return t
    it = t.get("itinerary") or {}
    stops = []
    for s in it.get("stops", []):
        leg = s.get("leg") or {}
        stops.append({k: s.get(k) for k in ("order", "poi_id", "name_th", "category", "lat", "lon", "chosen_by", "reason",
                                             "arrive", "depart", "dwell_min", "status_at_arrival", "closes_in_min", "warning")}
                     | {"leg": {k: leg.get(k) for k in ("minutes", "length_m", "profile_label_th", "note", "geometry")}})
    return {"source": t["source"], "fallback_reason": t.get("fallback_reason"), "summary": t.get("summary"),
            "constraints": t.get("constraints"), "corrections": t.get("corrections", []),
            "excluded": t.get("excluded", []), "warnings": t.get("warnings", []), "caveats": t.get("caveats", []),
            "start": it.get("start"), "stops": stops, "end_time": it.get("end_time"), "total_min": it.get("total_min"),
            "within_duration": it.get("within_duration"), "replan": t.get("replan"), "_itinerary": it}


def main():
    status = get("/api/status")["ai"]
    pack = get("/api/pack")
    routes = {h: slim_routes(get("/api/routes?hour=%d" % h)) for h in HOURS}
    places = {h: get("/api/places?hour=%d" % h)["places"] for h in HOURS}

    tours = {}
    for h in TOUR_HOURS:
        for need in NEEDS:
            for ik, iv in INTERESTS.items():
                body = {"hour": h, "start": "P01", "needs": [] if need == "none" else [need], "interests": iv}
                t = slim_tour(post("/api/tour", body))
                it = t.pop("_itinerary", None) if "error" not in t else None
                if h == 14 and it and t["stops"]:
                    first = t["stops"][0]
                    hh, mm = map(int, first["depart"].split(":"))
                    t["replans"] = {}
                    for reason in ("closed", "too_hot", "late"):
                        rb = {"itinerary": it, "reason": reason, "hour": hh, "minute": mm, "current_poi_id": first["poi_id"]}
                        if reason == "closed" and len(t["stops"]) > 1:
                            rb["closed_poi_id"] = t["stops"][1]["poi_id"]
                        r = slim_tour(post("/api/tour/replan", rb))
                        r.pop("_itinerary", None)
                        t["replans"][reason] = r
                tours["%d|%s|%s" % (h, need, ik)] = t

    vision = {}
    for fx in pack["fixtures"]:
        v = post("/api/vision", {"fixture": fx})
        after = get("/api/routes?hour=%d" % v.get("hour_evaluated", 14))
        post("/api/reset", {})
        vision[fx] = {k: v.get(k) for k in ("source", "edge_id", "period", "hour_evaluated", "confidence", "model",
                                           "observations", "rerouted", "access_changes", "step_free_rerouted",
                                           "comfort_before", "comfort_if_unchanged", "comfort_after_reroute",
                                           "minutes_before", "minutes_after")}
        vision[fx]["street"] = (v.get("diff") or {}).get("street")
        vision[fx]["after"] = {r["profile"]: r.get("nodes", []) for r in after["routes"]}

    ref = {"footbridges": get("/api/reference/footbridges?bbox=default"), "sidewalk": get("/api/reference/sidewalk")}
    data = {"status": status, "pack": pack, "routes": routes, "places": places, "tours": tours,
            "tour_hours": TOUR_HOURS, "vision": vision, "ref": ref}
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// generated by snapshot.py from %s, do not edit\nwindow.BCR = %s;\n" % (BASE, s))
    print("wrote %s (%d KB): %d hours, %d tours, %d fixtures, AI=%s"
          % (OUT, len(s) // 1024, len(routes), len(tours), len(vision), status["assistant"]))


if __name__ == "__main__":
    sys.exit(main())
