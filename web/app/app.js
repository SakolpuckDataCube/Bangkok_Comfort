/* Comfort Router platform UI, served at /app/.
   All route, tour, vision and open-data numbers come from the live demo API (docs/API_CONTRACT.md).
   Map: OpenStreetMap data via OpenFreeMap vector tiles; falls back to OSM raster, then to an offline
   background with only the demo walking network, so the stage demo still works without internet.
   Login and merchant consent are demo-only and stay in this browser (the API has no auth). */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const rad = d => d * Math.PI / 180;
const pad2 = n => String(n).padStart(2, "0");
const store = {
  get: (k, d) => { try { const v = localStorage.getItem("bcr." + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set: (k, v) => { try { localStorage.setItem("bcr." + k, JSON.stringify(v)); } catch {} },
  clear: () => { try { Object.keys(localStorage).filter(k => k.startsWith("bcr.")).forEach(k => localStorage.removeItem(k)); } catch {} }
};

/* ---------- API ---------- */
const api = {
  async req(path, opts){
    let r;
    try { r = await fetch(path, opts); } catch { throw new Error("ติดต่อเซิร์ฟเวอร์ไม่ได้"); }
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || "เซิร์ฟเวอร์ตอบ " + r.status);
    return j;
  },
  get(path){ return this.req(path); },
  post(path, body){ return this.req(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); }
};
const cache = new Map();
const cached = (key, fn) => { if (!cache.has(key)) cache.set(key, fn().catch(e => { cache.delete(key); throw e; })); return cache.get(key); };
const dropRoutes = () => { for (const k of [...cache.keys()]) if (k.startsWith("r|")) cache.delete(k); };
const SPEED = {normal: null, slow: 0.8, vslow: 0.5};

function slimRoute(r){
  return Object.assign({}, r, {
    nodes: r.nodes || [], edge_ids: r.edge_ids || [], streets: r.streets || [], notes: r.notes || [],
    step_edges_on_route: r.step_edges_on_route || [], rest_points: r.rest_points || {count: 0, edge_ids: []},
    scores: Object.fromEntries(Object.entries(r.scores || {}).map(([k, v]) => [k, typeof v === "object" ? v.value : v])),
    rough: (r.segments || []).filter(s => s.rough).map(s => s.edge_id)
  });
}
function slimRoutes(j){
  return {sun: {alt: j.sun.sun_altitude_deg, az: j.sun.sun_azimuth_deg, mode: j.sun.mode_th}, rec: j.recommended_profile,
    routes: j.routes.map(slimRoute), sponsored: (j.sponsored || {}).all || [], date: j.date, start: j.start, goal: j.goal,
    vision_log: j.vision_log || []};
}
function routesFor(h, start = S.start, goal = S.goal){
  const sp = SPEED[S.prefs.speed];
  const q = `hour=${h}&start=${encodeURIComponent(start)}&goal=${encodeURIComponent(goal)}` + (sp ? `&speed=${sp}` : "");
  return cached(`r|${q}`, async () => slimRoutes(await api.get("/api/routes?" + q)));
}
const placesFor = (h, wd = null) => cached(`p|${h}|${wd}`, async () => (await api.get(`/api/places?hour=${h}` + (wd == null ? "" : `&weekday=${wd}`))).places);
function slimTour(t){
  const it = t.itinerary || {};
  return Object.assign({}, t, {start: it.start, stops: it.stops || [], end_time: it.end_time, total_min: it.total_min,
    within_duration: it.within_duration, _it: it});
}

/* ---------- icons ---------- */
const I = {
  route: '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h7"/>',
  tour: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  data: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  shop: '<path d="M4 9h16l-1-5H5z"/><path d="M5 9v11h14V9"/><path d="M9 20v-6h6v6"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  bell: '<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>',
  logout: '<path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10"/>',
  a11y: '<circle cx="12" cy="4.5" r="1.8"/><path d="M5 8l7 1.5L19 8M12 9.5V14l-3 7M12 14l3 7"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  swap: '<path d="M7 4v16M3 8l4-4 4 4M17 20V4M21 16l-4 4-4-4"/>',
  speaker: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>',
  share: '<path d="M12 3v12M8 7l4-4 4 4"/><path d="M5 12v8h14v-8"/>',
  train: '<rect x="5" y="3" width="14" height="14" rx="3"/><path d="M5 11h14M9 21l1.5-4M15 21l-1.5-4"/>',
  cup: '<path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M16 10h1.5a2.5 2.5 0 0 1 0 5H16M8 3v3M11 3v3"/>',
  pin: '<path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/>',
  bridge: '<path d="M3 17h18M5 17v-5M19 17v-5M3 12h18M7 12V8h10v4"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 16v4h16v-4"/>',
  check: '<path d="M5 12l5 5 9-10"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  warn: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.5"/>',
  wheelchair: '<circle cx="12" cy="4.5" r="1.8"/><path d="M12 7.5v6h5l2 5"/><path d="M9 10.5a6 6 0 1 0 6.7 8"/>',
  elder: '<circle cx="11" cy="4.5" r="1.8"/><path d="M11 7v6l-2 7M11 13l3 7M8 10l3-2 3 3M17 11v10"/>',
  child: '<circle cx="12" cy="6" r="3"/><path d="M8 21v-6l-2-3M16 21v-6l2-3M8 12h8"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/><path d="M4 4l16 16"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5"/>',
  walk: '<circle cx="13" cy="4" r="2"/><path d="M10 21l2-6 3 3v3M9 11l3-3 3 3 3 1M12 8l-2 7"/>',
  food: '<path d="M7 3v8a2 2 0 0 0 4 0V3M9 11v10M17 3c-2 0-3 2-3 5s1 4 3 4v9"/>',
  temple: '<path d="M12 2 7 7h10zM5 10h14M6 10v10M18 10v10M10 20v-5h4v5M3 20h18"/>',
  star: '<path d="m12 3 2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z"/>',
  arrow: '<path d="M4 12h13M13 6l6 6-6 6"/>',
  umbrella: '<path d="M3 12a9 9 0 0 1 18 0z"/><path d="M12 12v6a2 2 0 0 0 4 0"/>',
  lamp: '<path d="M9 3h6l-1 4h-4z"/><path d="M12 7v14M8 21h8"/>',
  survey: '<path d="M9 4h6v3H9z"/><path d="M7 5H5v16h14V5h-2"/><path d="M9 12l2 2 4-4"/>',
  chev: '<path d="M9 6l6 6-6 6"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/>'
};
const ic = (n, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${I[n] || ""}</svg>`;
const PROFILE_IC = {auto: "sun", fastest: "arrow", day_comfort: "umbrella", night_experience: "lamp", step_free_gentle: "walk", step_free: "wheelchair", senior: "elder"};
const CAT_IC = {temple: "temple", shrine: "temple", market: "food", street_food: "food", cafe: "cup", drinks: "cup", heritage: "temple", photo_spot: "camera", transit: "train"};

/* ---------- state ---------- */
let PACK, STATUS, NODE = {}, EDGE = {}, POI = {}, SUN = {}, DATE = "";
const HOURS = Array.from({length: 18}, (_, i) => i + 6);
const ll = id => [NODE[id].lon, NODE[id].lat];
const phaseOf = mode => mode.includes("กลางวัน") ? "day" : mode.includes("เปลี่ยน") ? "dusk" : "night";
const shortName = s => { const m = String(s).match(/^(.*?)\s(ทางออก.*)$/); return m ? [m[1], m[2]] : [s, ""]; };
const dateTh = () => new Date(DATE + "T12:00:00Z").toLocaleDateString("th-TH", {weekday: "long", day: "numeric", month: "short"});
const nodeName = id => (NODE[id] || {}).name_th || id;

const ROLES = {
  traveler: {th: "ผู้เดินทาง", name: "มะลิ ใจดี", init: "มล", home: "route", ic: "walk", desc: "วางเส้นทาง ทริป และส่งรายงานถนน"},
  merchant: {th: "ร้านค้า", name: "คาเฟ่ทรงวาด", init: "คท", home: "merchant", ic: "shop", desc: "ดูสถานะร้านแนะนำและให้ความยินยอม"},
  surveyor: {th: "ทีมสำรวจ", name: "ทีมสำรวจภาคสนาม", init: "สร", home: "report", ic: "survey", desc: "ส่งภาพถนนและดูข้อมูลเปิดที่ใช้อ้างอิง"},
  guest: {th: "ผู้เยี่ยมชม", name: "ผู้เยี่ยมชม", init: "ผช", home: "route", ic: "user", desc: ""}
};
const S = {
  user: store.get("user", null),
  hour: 14, start: "N01", goal: "N21", startPoi: null, goalPoi: null, profile: "auto", ask: null,
  tour: {hour: 14, start: "P01", duration: 120, needs: [], ints: [], weekday: null, replan: null},
  report: {last: null, file: null, edge: "E-TNA-01", period: "night"},
  prefs: Object.assign({fs: 16, hc: false, speed: "normal", voice: false}, store.get("prefs", {})),
  consent: store.get("consent", "not_requested"),
  page: null
};
const QS = new URLSearchParams(location.search), qh = +QS.get("h"), qas = QS.get("as");
if (HOURS.includes(qh)) S.hour = S.tour.hour = qh;
if (ROLES[qas] && !S.user) S.user = {role: qas, name: ROLES[qas].name};

/* ---------- light ---------- */
function applyLight(){
  const sun = SUN[S.hour]; if (!sun) return;
  const ph = phaseOf(sun.mode), st = document.body.style;
  if (ph === "night"){ st.setProperty("--sx", "0px"); st.setProperty("--sy", "10px"); st.setProperty("--sb", "30px"); }
  else {
    const L = clamp(7 / Math.tan(rad(Math.max(sun.alt, 2))), 3, 22);
    st.setProperty("--sx", (-Math.sin(rad(sun.az)) * L).toFixed(1) + "px");
    st.setProperty("--sy", (Math.cos(rad(sun.az)) * L + 2).toFixed(1) + "px");
    st.setProperty("--sb", (L * 1.5 + 8).toFixed(0) + "px");
  }
  document.body.dataset.phase = ph; MAP.phase(ph); MAP.light(sun, ph); MAP.shadows();
  const tc = $("#timechip"); if (tc) tc.innerHTML = timeChip();
}
function applyPrefs(){
  document.documentElement.style.fontSize = S.prefs.fs + "px";
  document.body.dataset.contrast = S.prefs.hc ? "high" : "";
  store.set("prefs", S.prefs);
}

/* =====================================================================
   MAP
   ===================================================================== */
const STYLE_URL = "https://tiles.openfreemap.org/styles/liberty";
const OSM_TILE = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const RASTER = {version: 8, sources: {osm: {type: "raster", tiles: [OSM_TILE], tileSize: 256, maxzoom: 19,
  attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}}, layers: [{id: "osm", type: "raster", source: "osm"}]};
const OFFLINE = {version: 8, sources: {}, layers: [{id: "bg", type: "background", paint: {"background-color": "#E7DFD1"}}]};
const PAL = {
  day:   {route: "#C4432A", cas: "#FFFFFF", glow: "rgba(196,67,42,0)",   alt: "#1E1A15", altOp: .34, net: "#5A5146", netOp: .14, hl: "#C77700", shade: "#1C2742", shadeOp: .36},
  dusk:  {route: "#B8361E", cas: "#FFF4E6", glow: "rgba(255,140,60,.25)", alt: "#2A1E14", altOp: .34, net: "#5A4636", netOp: .14, hl: "#B86A00", shade: "#33284A", shadeOp: .38},
  night: {route: "#FF7A4F", cas: "#0B0E15", glow: "rgba(255,122,79,.6)", alt: "#EDE7DB", altOp: .38, net: "#C9C1B2", netOp: .22, hl: "#F2A33A", shade: "#000", shadeOp: 0}
};
const OWN = ["shadows", "net", "alt", "route-glow", "route-case", "route-line", "hl"];
const timeout = ms => { const c = new AbortController(); setTimeout(() => c.abort(), ms); return c.signal; };
const MAP = {
  m: null, ready: false, mode: "offline", orig: null, applied: "day", cur: "day", markers: [], spin: 0, fitKey: "", pending: null,
  async init(){
    if (!window.maplibregl) return;
    let style = OFFLINE;
    try { const r = await fetch(STYLE_URL, {signal: timeout(6000)}); if (!r.ok) throw 0; style = await r.json(); this.mode = "vector"; }
    catch {
      try { const r = await fetch(OSM_TILE.replace("{z}/{x}/{y}", "15/25649/15127"), {signal: timeout(4000)}); if (!r.ok) throw 0; style = RASTER; this.mode = "raster"; }
      catch { this.mode = "offline"; }
    }
    const m = this.m = new maplibregl.Map({container: "map", style, center: [100.5116, 13.7382], zoom: 16, pitch: 56, bearing: -28,
      maxPitch: 70, attributionControl: false, antialias: true});
    m.addControl(new maplibregl.NavigationControl({visualizePitch: true}), "bottom-right");
    m.addControl(new maplibregl.AttributionControl({compact: false, customAttribution: "เส้นทางเดิน: © OpenStreetMap contributors (ODbL) · คะแนนเป็นข้อมูลจำลอง"}), "bottom-right");
    m.on("load", () => {
      this.setup(); this.ready = true;
      this.phase(document.body.dataset.phase); if (SUN[S.hour]) this.light(SUN[S.hour], document.body.dataset.phase);
      if (this.pending) this.pending(); this.shadows();
      $$(".mapmode").forEach(el => el.innerHTML = mapModeText());
    });
    const sched = () => { clearTimeout(this.st); this.st = setTimeout(() => this.shadows(), 180); };
    m.on("moveend", sched);
    m.on("sourcedata", e => { if (e.sourceId === "openmaptiles" && e.isSourceLoaded) sched(); });
  },
  setup(){
    const m = this.m, layers = m.getStyle().layers;
    const firstSym = (layers.find(l => l.type === "symbol") || {}).id;
    const ground = m.getLayer("building") ? "building" : firstSym;
    for (const l of layers) if (l.type === "symbol" && l.layout && l.layout["text-field"] && /name/.test(JSON.stringify(l.layout["text-field"]))){
      try { m.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", "name:th"], ["get", "name"], ["get", "name:latin"]]); } catch {}
    }
    if (m.getLayer("building-3d")){ m.setPaintProperty("building-3d", "fill-extrusion-opacity", .92); m.setPaintProperty("building-3d", "fill-extrusion-vertical-gradient", true); }
    const fc = {type: "FeatureCollection", features: []};
    for (const id of ["shadows", "net", "alt", "route", "hl"]) m.addSource(id, {type: "geojson", data: fc});
    const P = PAL.day, w = (a, b) => ["interpolate", ["linear"], ["zoom"], 14, a, 17, b];
    m.addLayer({id: "shadows", type: "fill", source: "shadows", paint: {"fill-color": P.shade, "fill-opacity": P.shadeOp, "fill-antialias": false}}, ground);
    m.addLayer({id: "net", type: "line", source: "net", layout: {"line-cap": "round"}, paint: {"line-color": P.net, "line-opacity": this.mode === "offline" ? .45 : P.netOp, "line-width": w(1, 3)}});
    m.addLayer({id: "alt", type: "line", source: "alt", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": P.alt, "line-opacity": P.altOp, "line-width": 2.5, "line-dasharray": [0.6, 2.2]}});
    m.addLayer({id: "route-glow", type: "line", source: "route", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": P.glow, "line-width": 22, "line-blur": 12}});
    m.addLayer({id: "route-case", type: "line", source: "route", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": P.cas, "line-width": w(6, 13)}});
    m.addLayer({id: "route-line", type: "line", source: "route", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": P.route, "line-width": w(3, 7)}});
    m.addLayer({id: "hl", type: "line", source: "hl", layout: {"line-join": "round"}, paint: {"line-color": P.hl, "line-width": w(5, 11), "line-dasharray": [1.2, 0.8]}});
  },
  phase(ph){
    this.cur = ph; if (!this.ready || this.applied === ph) return;
    const m = this.m, layers = m.getStyle().layers;
    if (!this.orig){
      this.orig = {};
      for (const l of layers){
        const keys = {background: ["background-color"], fill: ["fill-color"], line: ["line-color"], "fill-extrusion": ["fill-extrusion-color"],
          symbol: ["text-color", "text-halo-color"], raster: ["raster-brightness-max", "raster-saturation"]}[l.type] || [];
        this.orig[l.id] = Object.fromEntries(keys.map(k => [k, m.getPaintProperty(l.id, k)]));
      }
    }
    const NIGHT = l => {
      const id = l.id;
      if (l.type === "background") return {"background-color": "#0E121A"};
      if (l.type === "fill") return {"fill-color": /water/.test(id) ? "#0A1524" : /park|grass|wood|forest|landcover|green|cemetery|pitch/.test(id) ? "#111A1A" : /building/.test(id) ? "#1A1F2A" : "#11151E"};
      if (l.type === "line") return {"line-color": /water|river|canal/.test(id) ? "#0D2036" : /casing/.test(id) ? "#0B0E15" : /boundary/.test(id) ? "#2E3442" : "#2A3243"};
      if (l.type === "fill-extrusion") return {"fill-extrusion-color": "#1D2330"};
      if (l.type === "symbol") return l.layout && l.layout["text-field"] ? {"text-color": "#A9B0BF", "text-halo-color": "#0B0E15"} : {};
      if (l.type === "raster") return {"raster-brightness-max": .28, "raster-saturation": -.6};
      return {};
    };
    for (const l of layers){
      if (OWN.includes(l.id)) continue;
      const props = ph === "night" ? NIGHT(l) : this.orig[l.id] || {};
      for (const k in props) if (props[k] !== undefined) try { m.setPaintProperty(l.id, k, props[k]); } catch {}
    }
    const p = PAL[ph];
    m.setPaintProperty("shadows", "fill-color", p.shade); m.setPaintProperty("shadows", "fill-opacity", p.shadeOp);
    m.setPaintProperty("net", "line-color", p.net);
    m.setPaintProperty("alt", "line-color", p.alt); m.setPaintProperty("alt", "line-opacity", p.altOp);
    m.setPaintProperty("route-glow", "line-color", p.glow); m.setPaintProperty("route-case", "line-color", p.cas);
    m.setPaintProperty("route-line", "line-color", p.route); m.setPaintProperty("hl", "line-color", p.hl);
    this.applied = ph;
  },
  light(sun, ph){
    if (!this.ready) return;
    const polar = ph === "night" ? 40 : clamp(90 - sun.alt, 12, 86);
    try { this.m.setLight({anchor: "map", position: [1.5, sun.az, polar], color: {day: "#FFF7E8", dusk: "#FFC08A", night: "#8C9AD0"}[ph], intensity: {day: .42, dusk: .55, night: .2}[ph]}); } catch {}
  },
  /* ground shadows of OSM buildings from the API sun position (visual only; routing uses sunshade.py) */
  shadows(){
    if (!this.ready || this.mode !== "vector" || !SUN[S.hour]) return;
    const src = this.m.getSource("shadows"), sun = SUN[S.hour];
    if (sun.alt <= 1 || this.m.getZoom() < 14.5){ src.setData({type: "FeatureCollection", features: []}); return; }
    let feats; try { feats = this.m.querySourceFeatures("openmaptiles", {sourceLayer: "building"}); } catch { return; }
    const t = Math.tan(rad(sun.alt)), sx = -Math.sin(rad(sun.az)), sy = -Math.cos(rad(sun.az)), out = [], seen = new Set();
    for (const f of feats){
      if (out.length > 6000) break;
      const g = f.geometry, h = +(f.properties.render_height || f.properties.height || 9), L = Math.min(h / t, 220);
      const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
      for (const poly of polys){
        const ring = poly[0]; if (!ring || ring.length < 3) continue;
        const key = ring[0][0].toFixed(6) + "," + ring[0][1].toFixed(6) + "," + ring.length; if (seen.has(key)) continue; seen.add(key);
        const dLon = sx * L / (111320 * Math.cos(rad(ring[0][1]))), dLat = sy * L / 110540;
        out.push({type: "Feature", properties: {}, geometry: {type: "Polygon", coordinates: [hull(ring.concat(ring.map(([x, y]) => [x + dLon, y + dLat])))]}});
      }
    }
    src.setData({type: "FeatureCollection", features: out});
  },
  set(id, features){ if (this.ready) this.m.getSource(id).setData({type: "FeatureCollection", features}); },
  clear(){ for (const id of ["net", "alt", "route", "hl"]) this.set(id, []); this.markers.forEach(mk => mk.remove()); this.markers = []; },
  marker(lngLat, html, cls = ""){
    if (!this.ready) return;
    const el = document.createElement("div"); el.className = "mk " + cls; el.innerHTML = html + '<div class="stem"></div><div class="base"></div>';
    this.markers.push(new maplibregl.Marker({element: el, anchor: "bottom"}).setLngLat(lngLat).addTo(this.m));
  },
  fit(coords, key, opts = {}){
    if (!this.ready || !coords.length || key === this.fitKey) return; this.fitKey = key;
    const b = coords.reduce((bb, c) => bb.extend(c), new maplibregl.LngLatBounds(coords[0], coords[0]));
    const mobile = innerWidth < 900;
    this.m.fitBounds(b, Object.assign({padding: mobile ? {top: 120, bottom: innerHeight * .6, left: 30, right: 30} : {top: 150, bottom: 70, left: 500, right: 90},
      pitch: 56, bearing: -28, duration: 1400, maxZoom: 17}, opts));
  },
  scene(fn){ this.pending = () => { this.clear(); this.m.setPadding({left: 0, right: 0, top: 0, bottom: 0}); fn(); }; if (this.ready) this.pending(); },
  startSpin(){ cancelAnimationFrame(this.spin); const step = () => { if (this.ready && !this.m.isMoving()) this.m.setBearing(this.m.getBearing() + 0.025); this.spin = requestAnimationFrame(step); }; this.spin = requestAnimationFrame(step); },
  stopSpin(){ cancelAnimationFrame(this.spin); this.spin = 0; }
};
function hull(P){
  const p = P.map(x => [x[0], x[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = [];
  for (const q of p){ while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (let i = p.length - 1; i >= 0; i--){ const q = p[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  const h = lo.slice(0, -1).concat(up.slice(0, -1)); h.push(h[0]); return h;
}
const line = coords => ({type: "Feature", properties: {}, geometry: {type: "LineString", coordinates: coords}});
// เส้นของ edge ตามทางเดินจริงใน OSM ([lat, lon] จาก API -> [lon, lat] ของ MapLibre) ไม่มีก็ใช้เส้นตรง
const edgeCoords = (id, from) => { const e = EDGE[id], g = e.geometry && e.geometry.length > 1 ? e.geometry.map(([la, lo]) => [lo, la]) : [ll(e.from), ll(e.to)];
  return from === e.to ? g.slice().reverse() : g; };
const edgeLine = id => line(edgeCoords(id));
const edgeMid = id => { const g = edgeCoords(id); return g[Math.floor(g.length / 2)]; };
// เส้นทางทั้งเส้น: ต่อ edge ตามลำดับการเดิน nodes[i] -> nodes[i+1]
const routeCoords = r => { const out = []; (r.edge_ids || []).forEach((id, i) => { const g = edgeCoords(id, r.nodes[i]); out.push(...(out.length ? g.slice(1) : g)); });
  return out.length ? out : (r.nodes || []).map(ll); };
const packCenter = () => { const xs = PACK.nodes.map(n => n.lon), ys = PACK.nodes.map(n => n.lat); return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2]; };
const netFeatures = () => PACK.edges.map(e => edgeLine(e.id));
function mapModeText(){
  return {vector: "แผนที่ฐาน OpenStreetMap ผ่าน OpenFreeMap · เงาอาคารคำนวณในเบราว์เซอร์จากความสูงอาคารใน OSM",
    raster: "แผนที่ฐาน OpenStreetMap (ไม่มีอาคาร 3 มิติ)",
    offline: '<span class="offline">' + ic("warn") + "ออฟไลน์</span> โหลดแผนที่ฐานไม่ได้ แสดงเฉพาะโครงข่ายทางเดินของ demo"}[MAP.mode]
    + " · เส้นทางลากตามทางเดินจริงใน OpenStreetMap บางจุดเชื่อมต่อเป็นค่าประมาณ (ดู coord_source ใน nodes.csv)";
}

/* =====================================================================
   SHELL
   ===================================================================== */
const NAV = [
  {id: "route", th: "เส้นทาง", ic: "route"}, {id: "tour", th: "ทริปเที่ยว", ic: "tour"},
  {id: "report", th: "รายงานถนน", ic: "camera"}, {id: "data", th: "ข้อมูลเปิด", ic: "data"},
  {id: "merchant", th: "ร้านของฉัน", ic: "shop", role: "merchant"}
];
const logo = () => '<svg viewBox="0 0 34 34" aria-hidden="true"><circle cx="17" cy="17" r="15" fill="#F0B13C"/><path d="M17 2a15 15 0 0 1 0 30z" fill="#34415A"/><circle cx="17" cy="17" r="15" fill="none" stroke="rgba(0,0,0,.15)"/></svg>';
function timeChip(){
  const sun = SUN[S.hour], ph = phaseOf(sun.mode);
  const g = ph === "night" ? '<circle cx="12" cy="12" r="7" fill="#F3E6C8"/><circle cx="15" cy="9.5" r="6" fill="var(--raised)"/>'
    : `<circle cx="12" cy="12" r="6" fill="var(--sun)"/>${ph === "dusk" ? '<rect x="2" y="13" width="20" height="9" fill="var(--raised)"/>' : ""}`;
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${g}</svg><span class="num"><b>${pad2(S.hour)}:00</b> · ${esc(sun.mode)}</span>`;
}
function renderNav(){
  const nav = $("#nav"), u = S.user, R = ROLES[u.role], ai = STATUS.assistant || STATUS.vision;
  nav.innerHTML = `
    <button class="iconbtn burger" id="burger" aria-label="เมนู" aria-expanded="false">${ic("menu")}</button>
    <a class="brand" href="#/${R.home}">${logo()}<b>Comfort Router</b></a>
    <nav class="navlinks" id="navlinks" aria-label="เมนูหลัก">
      ${NAV.filter(n => !n.role || n.role === u.role).map(n => `<a href="#/${n.id}" data-nav="${n.id}">${ic(n.ic)}<span>${n.th}</span></a>`).join("")}
    </nav>
    <div class="navright">
      <span class="aibadge ${ai ? "live" : ""}" title="${esc(STATUS.note)}"><i></i><span>${ai ? "AI จริง" : "โหมดสำรอง · ไม่ได้เรียก AI"}</span></span>
      <button class="timechip" id="timechip" aria-label="เวลาที่ใช้คำนวณ เปลี่ยนได้ในหน้าเส้นทาง">${timeChip()}</button>
      <button class="iconbtn" id="bellBtn" aria-label="การแจ้งเตือน" aria-expanded="false">${ic("bell")}<span class="dot"></span></button>
      <button class="avatar" id="meBtn" aria-label="บัญชี ${esc(u.name)}" aria-expanded="false">
        <span class="face">${esc(R.init)}</span><span class="who"><b>${esc(u.name)}</b><span>${esc(R.th)} · demo</span></span></button>
    </div>`;
  $("#burger").onclick = e => { const o = $("#navlinks").classList.toggle("open"); e.currentTarget.setAttribute("aria-expanded", o); };
  $("#timechip").onclick = () => { location.hash = "#/route"; setTimeout(() => $("#hour")?.focus(), 80); };
  $("#bellBtn").onclick = e => toggleMenu("bell", e.currentTarget);
  $("#meBtn").onclick = e => toggleMenu("me", e.currentTarget);
}
function closeMenus(){ const h = $("#menus"); h.innerHTML = ""; h.dataset.open = ""; $$("#nav [aria-expanded]").forEach(b => b.id !== "burger" && b.setAttribute("aria-expanded", "false")); }
async function toggleMenu(which, btn){
  const host = $("#menus"), open = host.dataset.open === which; closeMenus(); if (open) return;
  host.dataset.open = which; btn.setAttribute("aria-expanded", "true");
  const u = S.user, R = ROLES[u.role];
  if (which === "me"){
    host.innerHTML = `<div class="menu lift-2" role="menu">
      <div class="mh"><b>${esc(u.name)}</b><span class="small muted">${esc(R.th)}${u.phone ? " · " + esc(u.phone) : ""} · บัญชี demo</span></div>
      <a href="#/account" role="menuitem">${ic("user")}บัญชีและการตั้งค่า</a>
      <a href="#/account" role="menuitem" data-jump="a11y">${ic("a11y")}การเข้าถึง</a><hr>
      ${Object.entries(ROLES).filter(([k]) => k !== "guest" && k !== u.role).map(([k, r]) => `<button class="mi" role="menuitem" data-role="${k}">${ic(r.ic)}สลับเป็น${r.th} (demo)</button>`).join("")}
      <hr><button class="mi" role="menuitem" id="logout">${ic("logout")}ออกจากระบบ</button></div>`;
    $$("[data-role]", host).forEach(b => b.onclick = () => login(b.dataset.role));
    $("#logout").onclick = logout;
    $$("a", host).forEach(a => a.addEventListener("click", () => { closeMenus(); if (a.dataset.jump) setTimeout(() => $("#" + a.dataset.jump)?.scrollIntoView({behavior: "smooth"}), 120); }));
    return;
  }
  host.innerHTML = `<div class="menu notif lift-2"><div class="mh"><b>การแจ้งเตือน</b></div><ul><li class="muted">กำลังโหลด…</li></ul></div>`;
  try {
    const [places, rr] = await Promise.all([placesFor(S.hour), routesFor(S.hour)]);
    const items = places.filter(p => p.category !== "transit" && p.status === "closing_soon").map(p => [`${p.name_th} ใกล้ปิด`, `ปิด ${p.next_change.time} · เวลาเปิดจำลอง`])
      .concat(places.filter(p => p.category !== "transit" && p.status === "open" && p.next_change && p.next_change.in_min <= 120).slice(0, 2).map(p => [`${p.name_th} ปิด ${p.next_change.time}`, `อีก ${p.next_change.in_min} นาที · เวลาเปิดจำลอง`]))
      .concat(rr.vision_log.length ? [[`มีรายงานถนนที่ใช้อยู่ ${rr.vision_log.length} รายการ`, "เส้นทางคิดจากรายงานเหล่านี้แล้ว"]] : []);
    if (host.dataset.open === "bell") $("ul", host).innerHTML = (items.length ? items : [["ไม่มีการแจ้งเตือน", `ช่วง ${pad2(S.hour)}:00`]]).map(([a, b]) => `<li>${esc(a)}<small>${esc(b)}</small></li>`).join("");
  } catch (e) { if (host.dataset.open === "bell") $("ul", host).innerHTML = `<li>${esc(e.message)}</li>`; }
}
document.addEventListener("click", e => { if ($("#menus").dataset.open && !e.target.closest(".menu,#meBtn,#bellBtn")) closeMenus(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closeMenus(); });
function login(role, extra = {}){
  const R = ROLES[role]; S.user = Object.assign({role, name: R.name}, extra); store.set("user", S.user); closeMenus();
  if (location.hash === "#/" + R.home) route(); else location.hash = "#/" + R.home;
  toast(`เข้าสู่ระบบแบบ demo เป็น${R.th}`);
}
function logout(){ S.user = null; store.set("user", null); closeMenus(); location.hash = "#/login"; }

const PAGES = {login: pageLogin, route: pageRoute, tour: pageTour, report: pageReport, data: pageData, merchant: pageMerchant, account: pageAccount};
function route(){
  let id = (location.hash.match(/^#\/(\w+)/) || [])[1] || "";
  if (!S.user) id = "login"; else if (!PAGES[id] || id === "login") id = ROLES[S.user.role].home;
  if ("#/" + id !== location.hash) history.replaceState(null, "", location.pathname + location.search + "#/" + id);
  S.page = id;
  const v = $("#view"), isLogin = id === "login", noMap = id === "merchant" || id === "account";
  $("#nav").hidden = isLogin; $("#veil").hidden = !isLogin;
  $("#mapwrap").style.visibility = noMap ? "hidden" : "visible";
  if (!isLogin){ renderNav(); $$("#navlinks a").forEach(a => a.dataset.nav === id ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")); }
  stopWalk(false); MAP.fitKey = ""; MAP.stopSpin(); v.innerHTML = "";
  PAGES[id](v); applyLight();
  document.title = (isLogin ? "เข้าสู่ระบบ" : (NAV.find(n => n.id === id) || {th: "บัญชี"}).th) + " · Comfort Router";
  v.focus({preventScroll: true});
}
addEventListener("hashchange", route);
function toast(msg){ const t = $("#toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3200); }
const fail = e => toast(e && e.message ? e.message : "เกิดข้อผิดพลาด");
function speak(text){
  if (!("speechSynthesis" in window)) return toast("เบราว์เซอร์นี้อ่านออกเสียงไม่ได้");
  speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = "th-TH"; u.rate = .95; speechSynthesis.speak(u);
}
const poiOptions = (sel, key = "node") => PACK.pois.map(p => `<option value="${esc(p[key])}" ${p[key] === sel ? "selected" : ""}>${esc(p.name_th)}</option>`).join("");
// ตัวเลือกต้นทาง/ปลายทางใช้ POI id เป็นค่า จำ POI ที่เลือกไว้ ถ้า node เปลี่ยนจากทางอื่น (เช่นพิมพ์ถาม) ใช้ POI แรกของ node นั้น
const pickPoi = (poiId, node) => POI[poiId] && POI[poiId].node === node ? poiId : (PACK.pois.find(p => p.node === node) || {}).id;
const pointOptions = (poiId, node) => { const sel = pickPoi(poiId, node);
  return PACK.pois.map(p => `<option value="${esc(p.id)}" ${p.id === sel ? "selected" : ""}>${esc(p.name_th)}</option>`).join("") + (sel ? "" : `<option value="" selected>${esc(nodeName(node))}</option>`); };

/* =====================================================================
   LOGIN
   ===================================================================== */
function pageLogin(v){
  v.innerHTML = `<div class="login">
    <section class="hero">
      <div class="brand">${logo()}<b>Comfort Router</b></div>
      <h1>เดินจากรถไฟฟ้าถึงร้าน โดยเลือกฝั่งที่มีร่ม</h1>
      <p>ระบบคำนวณเงาตึกจากตำแหน่งดวงอาทิตย์ทุกชั่วโมง แล้วเลือกทางเดินที่ร่ม สว่าง หรือไม่มีขั้นบันได ตามคนที่เดินด้วย</p>
      <div class="facts" id="facts"></div>
    </section>
    <section class="auth lift-2" aria-labelledby="authH">
      <h2 id="authH">เข้าสู่ระบบ</h2>
      <p class="small muted" style="margin:0 0 18px">บัญชีทดลองสำหรับ demo ไม่มีการส่ง SMS และไม่เก็บข้อมูลออกนอกเครื่องนี้</p>
      <form id="phoneForm" autocomplete="off">
        <label class="field"><span>เบอร์โทรศัพท์</span><input class="input num" id="phone" inputmode="tel" placeholder="08x-xxx-xxxx" maxlength="12" required></label>
        <div id="otpBox" hidden style="margin-top:14px">
          <span class="small" style="display:block;font-weight:600;margin-bottom:6px">รหัส 6 หลัก</span>
          <div class="otp">${Array.from({length: 6}, (_, i) => `<input class="input num" inputmode="numeric" maxlength="1" aria-label="รหัสหลักที่ ${i + 1}">`).join("")}</div>
          <p class="small muted" style="margin:8px 0 0">โหมด demo ใส่ตัวเลขอะไรก็ได้ 6 หลัก</p>
        </div>
        <button class="btn primary lg block" id="phoneBtn" style="margin-top:14px">ขอรหัสยืนยัน</button>
      </form>
      <div class="or">หรือเข้าด้วยบัญชีตัวอย่าง</div>
      <div class="roles">${["traveler", "merchant", "surveyor"].map(k => { const R = ROLES[k]; return `<button class="role" data-role="${k}"><span class="ic">${ic(R.ic)}</span><span><b>${R.th}</b><span>${R.desc}</span></span>${ic("chev", "arr")}</button>`; }).join("")}</div>
      <button class="btn quiet block" id="guest" style="margin-top:12px">ลองใช้โดยไม่ลงชื่อ</button>
      <div class="qrcard" id="qrCard" aria-labelledby="qrH"></div>
    </section></div>`;
  if (window.mountLoginQR) mountLoginQR($("#qrCard"));
  const otp = $$(".otp input");
  $("#phone").addEventListener("input", e => { const d = e.target.value.replace(/\D/g, "").slice(0, 10); e.target.value = d.replace(/^(\d{3})(\d{0,3})(\d{0,4}).*/, (m, a, b, c) => [a, b, c].filter(Boolean).join("-")); });
  otp.forEach((el, i) => {
    el.addEventListener("input", () => { el.value = el.value.replace(/\D/g, ""); if (el.value && otp[i + 1]) otp[i + 1].focus(); });
    el.addEventListener("keydown", e => { if (e.key === "Backspace" && !el.value && otp[i - 1]) otp[i - 1].focus(); });
  });
  $("#phoneForm").onsubmit = e => {
    e.preventDefault();
    const ph = $("#phone").value.replace(/\D/g, "");
    if (!/^0\d{8,9}$/.test(ph)) return toast("ใส่เบอร์โทร 9-10 หลัก ขึ้นต้นด้วย 0");
    if ($("#otpBox").hidden){ $("#otpBox").hidden = false; $("#phoneBtn").textContent = "ยืนยันและเข้าสู่ระบบ"; otp[0].focus(); return; }
    if (otp.map(o => o.value).join("").length !== 6) return toast("ใส่รหัสให้ครบ 6 หลัก");
    login("traveler", {phone: ph.replace(/^(\d{3})\d+(\d{2})$/, "$1-xxx-xx$2")});
  };
  $$(".role").forEach(b => b.onclick = () => login(b.dataset.role));
  $("#guest").onclick = () => login("guest");
  routesFor(S.hour).then(rr => {
    const r = rr.routes[0];
    $("#facts").innerHTML = `<span class="lift num">${Math.round(r.length_m)} ม. · ${Math.round(r.duration_min)} นาที จาก ${esc(shortName(rr.start.name)[0])}</span>
      <span class="lift num">ร่มเงา ${r.scores.shade}/100 ตอน ${pad2(S.hour)}:00</span><span class="lift">พื้นที่นำร่อง เยาวราช ถึง ตลาดน้อย</span>`;
    MAP.scene(() => {
      MAP.set("route", [line(routeCoords(r))]); MAP.set("net", netFeatures());
      MAP.marker(ll(r.nodes[0]), `<div class="puck">${ic("train")}</div>`); MAP.marker(ll(r.nodes.at(-1)), `<div class="puck">${ic("cup")}</div>`, "goal");
      const mobile = innerWidth < 900;
      MAP.m.jumpTo({center: packCenter(), zoom: mobile ? 15.6 : 16.3, pitch: 60, bearing: -40});
      if (!mobile) MAP.m.setPadding({left: Math.min(innerWidth * .35, 520), right: 470, top: 0, bottom: 0});
      MAP.startSpin();
    });
  }).catch(fail);
}

/* =====================================================================
   ROUTE
   ===================================================================== */
const SC_LABEL = {shade: "ร่มเงา", walkability: "ความน่าเดิน", lighting: "แสงสว่าง", activity: "กิจกรรม", obstruction: "ความโปร่งของทาง"};
function routeGroups(rs){
  const out = [];
  for (const r of rs){ const key = r.status === "blocked" ? "blocked:" + r.profile : r.nodes.join(">"); let g = out.find(x => x.key === key); if (!g){ g = {key, routes: []}; out.push(g); } g.routes.push(r); }
  return out;
}
function headline(r, ph){
  if (r.status === "blocked") return "ไม่พบทางที่ไม่มีขั้นบันได";
  const sh = r.scores.shade, li = r.scores.lighting;
  if (ph === "night") return li >= 72 ? "ไฟสว่างเกือบตลอดทาง" : li >= 58 ? "สว่างเป็นส่วนใหญ่ มีตรอกมืดบ้าง" : "หลายช่วงค่อนข้างมืด";
  if (ph === "dusk") return sh >= 80 ? "แดดอ่อน ตึกบังเกือบทั้งทาง" : "แดดเฉียง มีร่มตึกเป็นช่วงๆ";
  return sh >= 90 ? "ร่มเกือบตลอดทาง" : sh >= 75 ? "ร่มเป็นส่วนใหญ่" : sh >= 60 ? "มีบางช่วงต้องเดินกลางแดด" : "แดดค่อนข้างแรง";
}
const DIR = ["เหนือ", "ตะวันออกเฉียงเหนือ", "ตะวันออก", "ตะวันออกเฉียงใต้", "ใต้", "ตะวันตกเฉียงใต้", "ตะวันตก", "ตะวันตกเฉียงเหนือ"];
function compassSVG(sun){
  let s = '<svg viewBox="-32 -32 64 64" aria-hidden="true"><circle r="28" fill="var(--sunk)" stroke="var(--line-2)"/>';
  for (let i = 0; i < 8; i++){ const a = rad(i * 45); s += `<line x1="${Math.sin(a) * 24}" y1="${-Math.cos(a) * 24}" x2="${Math.sin(a) * 28}" y2="${-Math.cos(a) * 28}" stroke="var(--muted)" stroke-width="${i % 2 ? 1 : 1.6}"/>`; }
  s += '<text x="0" y="-14" text-anchor="middle" font-size="9" font-weight="700" fill="var(--ink-2)" font-family="var(--font)">N</text>';
  const x = Math.sin(rad(sun.az)), y = -Math.cos(rad(sun.az));
  if (sun.alt > 0){ const L = clamp(8 / Math.tan(rad(sun.alt)), 4, 22);
    s += `<line x1="0" y1="0" x2="${-x * L}" y2="${-y * L}" stroke="var(--shade-ink)" stroke-width="5" stroke-linecap="round" opacity=".55"/><rect x="-3.5" y="-3.5" width="7" height="7" rx="1.5" fill="var(--ink)"/><circle cx="${x * 26}" cy="${y * 26}" r="6" fill="var(--sun)" stroke="var(--raised)" stroke-width="2"/>`;
  } else s += '<circle r="7" fill="#F3E6C8"/><circle cx="3.5" cy="-2.5" r="6" fill="var(--sunk)"/>';
  return s + "</svg>";
}
const sunText = sun => sun.alt > 0 ? [`แดดมาจากทิศ${DIR[Math.round(sun.az / 45) % 8]}`, `${phaseOf(sun.mode) === "dusk" ? "แดดเฉียงต่ำ ตึกบังได้มาก · " : ""}สูง ${Math.round(sun.alt)}° เหนือขอบฟ้า`] : ["ดวงอาทิตย์ตกแล้ว", "เลือกทางที่มีไฟถนนและมีคนเดินแทนทางร่ม"];
function dialSVG(el, hour){
  const w = el.clientWidth || 390, H = 74, hz = 50, th = 12;
  const X = h => th + (w - 2 * th) * (h - HOURS[0]) / (HOURS.at(-1) - HOURS[0]), Y = a => clamp(hz - a * .78, 5, H - 4);
  const d = "M" + HOURS.map(h => [X(h), Y(SUN[h].alt)].map(n => n.toFixed(1)).join(" ")).join("L"), sun = SUN[hour], cx = X(hour), cy = Y(sun.alt);
  el.setAttribute("viewBox", `0 0 ${w} ${H}`);
  el.innerHTML = `<defs><clipPath id="ab"><rect width="${w}" height="${hz}"/></clipPath><clipPath id="be"><rect y="${hz}" width="${w}" height="${H}"/></clipPath></defs>
    <path d="${d}L${X(HOURS.at(-1))} ${hz}L${X(HOURS[0])} ${hz}Z" fill="var(--sun)" opacity=".14" clip-path="url(#ab)"/>
    <line x1="0" x2="${w}" y1="${hz}" y2="${hz}" stroke="var(--line-2)" stroke-dasharray="3 4"/>
    <path d="${d}" fill="none" stroke="var(--shade-ink)" stroke-width="2" stroke-dasharray="2 4" opacity=".7" clip-path="url(#be)"/>
    <path d="${d}" fill="none" stroke="var(--sun)" stroke-width="2.5" clip-path="url(#ab)"/>
    <text x="${w - 2}" y="${hz - 5}" text-anchor="end" font-size="10" fill="var(--muted)" font-family="var(--font)">ขอบฟ้า</text>
    <line x1="${cx}" x2="${cx}" y1="${cy}" y2="${H}" stroke="var(--ink)" opacity=".25"/>
    ${sun.alt > 0 ? `<circle cx="${cx}" cy="${cy}" r="13" fill="var(--sun)" opacity=".22"/><circle cx="${cx}" cy="${cy}" r="7" fill="var(--sun)" stroke="var(--raised)" stroke-width="2"/>` : `<circle cx="${cx}" cy="${cy}" r="6" fill="var(--shade-ink)" stroke="var(--raised)" stroke-width="2"/>`}`;
}
function placeStatus(p){
  if (p.status === "open") return ["ok", p.next_change ? `เปิดถึง ${p.next_change.time}` : "เปิดอยู่"];
  if (p.status === "closing_soon") return ["warn", `ใกล้ปิด ${p.next_change.time}`];
  if (p.status === "closed") return ["off", p.next_change ? `ปิด · เปิด ${p.next_change.time}` : "ปิด"];
  return ["off", "ไม่ทราบเวลา"];
}

let playTimer = null;
function pageRoute(v){
  v.innerHTML = `
  <aside class="sheet lift-2" aria-label="วางแผนเส้นทาง"><div class="scroll" id="rs"></div>
    <div class="foot"><div style="display:grid;grid-template-columns:1fr auto auto;gap:8px">
      <button class="btn primary lg" id="goBtn">เริ่มเดินเส้นนี้</button>
      <button class="btn lg" id="sayBtn" aria-label="ฟังเส้นทาง">${ic("speaker")}</button>
      <button class="btn lg" id="shareBtn" aria-label="คัดลอกเส้นทางเป็นข้อความ">${ic("share")}</button></div></div></aside>
  <div class="floater lift sunpill" id="sunpill" aria-live="polite"></div>
  <div class="floater lift mapnote mapmode">${mapModeText()}</div>`;
  $("#goBtn").onclick = async () => { try { startWalk(await curRoute()); } catch (e) { fail(e); } };
  $("#sayBtn").onclick = async () => { const r = await curRoute(); speak(`${headline(r, phaseOf(SUN[S.hour].mode))}. ใช้เวลา ${Math.round(r.duration_min)} นาที. ผ่าน ${r.streets.join(" แล้ว ")}`); };
  $("#shareBtn").onclick = async () => {
    const r = await curRoute(), t = `${pad2(S.hour)}:00 ${r.label_th}: ${r.streets.join(" → ")} (${Math.round(r.duration_min)} นาที, ${Math.round(r.length_m)} ม.)`;
    try { await navigator.clipboard.writeText(t); toast("คัดลอกแล้ว"); } catch { toast(t); }
  };
  renderRoute();
}
/* อากาศตอนนี้ (Open-Meteo) cache ฝั่งเบราว์เซอร์ 10 นาที เซิร์ฟเวอร์ก็ cache อีกชั้น */
const weatherNow = () => cached("wx|" + Math.floor(Date.now() / 600000), () => api.get("/api/weather"));
async function renderWeather(){
  let w; try { w = await weatherNow(); } catch { w = null; }
  const el = $("#wx"); if (!el) return;
  if (!w || !w.live){
    el.hidden = false;
    el.innerHTML = `<p class="small muted wxoff" style="margin:0">${ic("warn")} ${esc((w && w.message_th) || "ดึงข้อมูลอากาศไม่ได้ตอนนี้")} · เส้นทางยังใช้งานได้ตามปกติ${w && w.error ? ` <span class="small muted">(${esc(w.error)})</span>` : ""} <button type="button" class="linkbtn" id="wxRetry">ลองอีกครั้ง</button></p>`;
    $("#wxRetry").onclick = () => { for (const k of [...cache.keys()]) if (k.startsWith("wx|")) cache.delete(k); renderWeather(); };
    return;
  }
  const at = (w.observed_at || "").slice(11, 16), f1 = v => v == null ? "-" : Number(v).toFixed(0);
  const bits = [`${f1(w.temperature_c)}°C รู้สึกเหมือน ${f1(w.apparent_c)}°C`, w.summary_th, `UV ${f1(w.uv_index)}`,
    w.pm2_5 != null ? `PM2.5 ${f1(w.pm2_5)} µg/m³ (${w.pm2_5_level_th})` : ""].filter(Boolean);
  el.hidden = false;
  el.innerHTML = `<p class="eyebrow">อากาศตอนนี้ ${at ? at + " น." : ""} <span class="tag ${w.stale ? "warn" : "ok"}">${w.stale ? "ข้อมูลเก่า ต่อเน็ตไม่ได้" : "ข้อมูลจริง"}</span></p>
    <p class="num" style="margin:0;color:var(--ink-2)">${bits.map(esc).join(" · ")}</p>
    ${(w.advice_th || []).length ? `<ul class="caveats" style="margin-top:8px">${w.advice_th.map(a => `<li>${esc(a)}</li>`).join("")}</ul>` : ""}
    <p class="small muted" style="margin:6px 0 0">${esc(w.attribution)} · PM2.5 จากแบบจำลอง ไม่ใช่สถานีวัด · ยังไม่ได้ใช้ปรับคะแนนเส้นทาง</p>`;
}
/* ===================== โหมดเดินดูเส้นทาง (มุมมองระดับสายตา 3 มิติ) =====================
   กล้องเดินตามเส้นทางจริงใน OSM หันตามทิศถนนข้างหน้า อาคาร 3 มิติและเงามาจากแผนที่ฐาน
   ไม่ใช่ภาพถ่ายถนนจริง (ไม่ใช้ Google Street View) */
const WALK = {on: false, raf: 0, d: 0, playing: false, mult: 10, last: 0, seg: -1, segs: [], pts: [], cum: [], total: 0, r: null, bearing: null};
const hav = (a, b) => { const R = 6371008.8, r = Math.PI / 180, dl = (b[1] - a[1]) * r, dn = (b[0] - a[0]) * r;
  const h = Math.sin(dl / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dn / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };
const bearingOf = (a, b) => { const r = Math.PI / 180, y = Math.sin((b[0] - a[0]) * r) * Math.cos(b[1] * r),
  x = Math.cos(a[1] * r) * Math.sin(b[1] * r) - Math.sin(a[1] * r) * Math.cos(b[1] * r) * Math.cos((b[0] - a[0]) * r); return (Math.atan2(y, x) / r + 360) % 360; };
const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
function walkAt(d){
  const {pts, cum} = WALK; d = clamp(d, 0, WALK.total);
  let i = 1; while (i < cum.length - 1 && cum[i] < d) i++;
  const t = cum[i] === cum[i - 1] ? 0 : (d - cum[i - 1]) / (cum[i] - cum[i - 1]), a = pts[i - 1], b = pts[i];
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
}
/* plan = {legs: [{nodes, edge_ids, stop?: {order, name, arrive, depart, lngLat}}], speed (ม./วินาที),
           rough/rest: Set ของ edge_id, goal: {lngLat, icon, label}, back: ฟังก์ชันตอนออก}
   หน้าเส้นทาง = 1 ช่วง ไม่มีจุดแวะ · หน้าทริป = 1 ช่วงต่อจุดแวะ หยุดเองเมื่อถึงแต่ละจุด */
const edgeRough = id => { const a = (EDGE[id] || {}).access || {}; return !!(a.has_steps || a.permanent_obstruction || a.no_sidewalk || a.surface_condition === "poor"); };
const edgeRest = id => !!((EDGE[id] || {}).access || {}).rest_point;
function startWalk(r){
  if (!r || r.status === "blocked" || !r.edge_ids.length) return toast("เส้นนี้เดินไม่ได้ เลือกเส้นอื่นก่อน");
  const end = r.nodes.at(-1);
  walkPlan({legs: [{nodes: r.nodes, edge_ids: r.edge_ids}], speed: r.length_m / Math.max(r.duration_min * 60, 1),
    rough: new Set(r.rough), rest: new Set(r.rest_points.edge_ids),
    goal: {lngLat: ll(end), icon: NODE[end].transit ? "train" : "cup", label: shortName(nodeName(end))[0]},
    back: () => { if (S.page === "route"){ MAP.fitKey = ""; renderRoute(); const b = $("#goBtn"); if (b) b.focus(); } }});
}
async function startTourWalk(){
  const {t} = await tourNow();
  const legs = t.stops.filter(s => s.leg && (s.leg.edge_ids || []).length).map(s => ({nodes: s.leg.nodes, edge_ids: s.leg.edge_ids,
    stop: {order: s.order, name: s.name_th, arrive: s.arrive, depart: s.depart, lngLat: [s.lon, s.lat]}}));
  if (!legs.length) return toast("ทริปนี้ยังไม่มีช่วงที่ต้องเดิน เลือกเวลาหรือจุดเริ่มใหม่");
  const ids = legs.flatMap(l => l.edge_ids), last = t.stops.at(-1);
  walkPlan({legs, speed: (t.constraints && t.constraints.speed_mps) || 1.15,
    rough: new Set(ids.filter(edgeRough)), rest: new Set(ids.filter(edgeRest)),
    goal: {lngLat: [last.lon, last.lat], icon: CAT_IC[(POI[last.poi_id] || {}).category] || "pin", label: last.name_th},
    back: () => { if (S.page === "tour"){ MAP.fitKey = ""; renderTour(); const b = $("#startTour"); if (b) b.focus(); } }});
}
function walkPlan(plan){
  if (!MAP.ready) return toast("แผนที่ยังโหลดไม่เสร็จ");
  stopWalk(false);
  const pts = [], segs = [], stops = [];
  plan.legs.forEach(leg => {
    leg.edge_ids.forEach((id, i) => { const g = edgeCoords(id, leg.nodes[i]);
      segs.push({id, from: pts.length ? pts.length - 1 : 0, street: EDGE[id].street_th, rough: plan.rough.has(id),
        steps: !!(EDGE[id].access || {}).has_steps, rest: plan.rest.has(id)});
      pts.push(...(pts.length ? g.slice(1) : g)); });
    if (leg.stop) stops.push(Object.assign({pt: pts.length - 1}, leg.stop));
  });
  const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + hav(pts[i - 1], pts[i]));
  segs.forEach(sg => { sg.d0 = cum[sg.from]; }); segs.forEach((sg, i) => { sg.d1 = i + 1 < segs.length ? segs[i + 1].d0 : cum.at(-1); });
  stops.forEach(st => { st.d = cum[st.pt]; });
  Object.assign(WALK, {on: true, plan, pts, cum, segs, stops, total: cum.at(-1), d: 0, seg: -1, bearing: null, playing: !reduceMotion(),
    last: 0, speed: plan.speed, at: null, said: false});
  document.body.classList.add("walking"); MAP.stopSpin(); MAP.m.setMaxPitch(85); MAP.m.setPadding({left: 0, right: 0, top: 0, bottom: 0});
  const hud = document.createElement("div"); hud.id = "walkhud"; hud.className = "lift-2"; hud.setAttribute("role", "region");
  hud.setAttribute("aria-label", stops.length ? "เดินตามทริป" : "เดินดูเส้นทาง");
  hud.innerHTML = `<div class="wtop"><div><p class="eyebrow" style="margin:0" id="wEyebrow">กำลังเดินบน</p><h2 class="h2" id="wStreet" aria-live="polite"></h2></div>
      <button class="iconbtn" id="wExit" aria-label="ออกจากโหมดเดิน (Esc)">✕</button></div>
    <div class="wbar" aria-hidden="true"><i id="wFill"></i>${stops.map(st => `<b style="left:${(100 * st.d / Math.max(cum.at(-1), 1)).toFixed(1)}%"></b>`).join("")}</div>
    <p class="num small" id="wMeta" style="margin:6px 0 0"></p><div id="wNote" aria-live="polite"></div>
    <div class="wctl">
      <button class="btn sm" id="wPrev" aria-label="ช่วงก่อนหน้า">⏮</button>
      <button class="btn primary sm" id="wPlay"></button>
      <button class="btn sm" id="wNext" aria-label="ช่วงถัดไป">⏭</button>
      <label class="small muted">ความเร็ว <select class="input sm" id="wMult">${[1, 5, 10, 30].map(m => `<option value="${m}" ${m === WALK.mult ? "selected" : ""}>×${m}</option>`).join("")}</select></label>
    </div>
    <p class="small muted" style="margin:8px 0 0">มุมมอง 3 มิติจากแผนที่ OpenStreetMap ไม่ใช่ภาพถ่ายถนนจริง · คะแนนแต่ละช่วงเป็นข้อมูลจำลอง${stops.length ? " · เวลาเปิดร้านจำลอง" : ""}</p>`;
  document.body.appendChild(hud);
  MAP.set("net", []); MAP.set("alt", []); MAP.set("hl", [...plan.rough].map(edgeLine)); MAP.set("route", [line(pts)]);
  MAP.markers.forEach(mk => mk.remove()); MAP.markers = [];
  const el = document.createElement("div"); el.className = "walker"; el.setAttribute("aria-hidden", "true");
  WALK.mk = new maplibregl.Marker({element: el}).setLngLat(pts[0]).addTo(MAP.m);
  for (const st of stops) MAP.marker(st.lngLat, `<div class="puck num">${st.order}</div><div class="lab">${esc(st.name)}</div>`, "stop");
  if (!stops.length) MAP.marker(plan.goal.lngLat, `<div class="puck">${ic(plan.goal.icon)}</div><div class="lab">${esc(plan.goal.label)}</div>`, "goal");
  $("#wExit").onclick = () => stopWalk(true);
  $("#wPlay").onclick = () => { if (WALK.d >= WALK.total){ WALK.d = 0; WALK.at = null; } WALK.playing = !WALK.playing; if (WALK.playing) WALK.at = null; WALK.last = 0; walkFrame(); loopWalk(); };
  $("#wPrev").onclick = () => jumpSeg(-1); $("#wNext").onclick = () => jumpSeg(1);
  $("#wMult").onchange = e => { WALK.mult = +e.target.value; };
  addEventListener("keydown", walkKeys);
  walkFrame(); loopWalk(); $("#wPlay").focus();
}
function walkKeys(e){
  if (!WALK.on || /input|select|textarea/i.test(e.target.tagName)) return;
  if (e.key === "Escape") stopWalk(true);
  else if (e.key === " ") { e.preventDefault(); $("#wPlay").click(); }
  else if (e.key === "ArrowRight") jumpSeg(1); else if (e.key === "ArrowLeft") jumpSeg(-1);
}
function jumpSeg(dir){
  const i = Math.max(0, WALK.segs.findIndex(sg => WALK.d < sg.d1 - 0.5));
  const j = clamp((WALK.d - WALK.segs[i].d0 > 5 && dir < 0) ? i : i + dir, 0, WALK.segs.length - 1);
  WALK.d = WALK.segs[j].d0 + 0.01; WALK.bearing = null; WALK.playing = false; WALK.at = null; walkFrame();
}
function loopWalk(){
  cancelAnimationFrame(WALK.raf);
  if (!WALK.on || !WALK.playing) return;
  const step = ts => {
    if (!WALK.on || !WALK.playing) return;
    const dt = WALK.last ? Math.min((ts - WALK.last) / 1000, .1) : 0; WALK.last = ts;
    const prev = WALK.d; WALK.d += dt * WALK.speed * WALK.mult;
    // ถึงจุดแวะของทริป: หยุดให้ดูก่อน กดเดินเพื่อไปต่อ
    const st = WALK.stops.find(x => prev < x.d && WALK.d >= x.d && x.d < WALK.total - 0.5);
    if (st){ WALK.d = st.d; WALK.playing = false; WALK.at = st; }
    if (WALK.d >= WALK.total){ WALK.d = WALK.total; WALK.playing = false; }
    walkFrame(); if (WALK.playing) WALK.raf = requestAnimationFrame(step);
  };
  WALK.raf = requestAnimationFrame(step);
}
function walkFrame(){
  const here = walkAt(WALK.d), ahead = walkAt(WALK.d + 25), back = walkAt(Math.max(WALK.d - 5, 0));
  const target = hav(here, ahead) > 1 ? bearingOf(here, ahead) : bearingOf(back, here);
  // หันกล้องนุ่ม ๆ ไม่สะบัดตามทุกหักมุมของเส้น
  if (WALK.bearing == null) WALK.bearing = target;
  else { const diff = ((target - WALK.bearing + 540) % 360) - 180; WALK.bearing = (WALK.bearing + diff * (WALK.playing ? .12 : 1) + 360) % 360; }
  MAP.m.jumpTo({center: here, bearing: WALK.bearing, pitch: 80, zoom: 19.2});
  WALK.mk.setLngLat(here);
  const done = WALK.d >= WALK.total, i = done ? WALK.segs.length - 1 : Math.max(0, WALK.segs.findIndex(sg => WALK.d < sg.d1 - 0.01)), sg = WALK.segs[i];
  const left = WALK.total - WALK.d, nextStop = WALK.stops.find(x => x.d > WALK.d + 0.5), lastStop = WALK.stops.at(-1);
  const mins = m => Math.max(1, Math.round(m / WALK.speed / 60));
  $("#wFill").style.width = (100 * WALK.d / Math.max(WALK.total, 1)).toFixed(1) + "%";
  let meta;
  if (done) meta = `ถึงแล้ว · ${lastStop ? `${lastStop.order}. ${lastStop.name}` : WALK.plan.goal.label}`;
  else if (WALK.at) meta = `ถึงจุดที่ ${WALK.at.order}: ${WALK.at.name} · แวะ ${WALK.at.arrive}–${WALK.at.depart} · กดเดินเพื่อไปต่อ`;
  else if (nextStop) meta = `ถัดไป ${nextStop.order}. ${nextStop.name} อีก ${Math.round(nextStop.d - WALK.d)} ม. (~${mins(nextStop.d - WALK.d)} นาที) · รวมเหลือ ${Math.round(left)} ม.`;
  else meta = `เหลือ ${Math.round(left)} ม. · ประมาณ ${mins(left)} นาที · ช่วง ${i + 1}/${WALK.segs.length}`;
  $("#wMeta").textContent = meta;
  $("#wPlay").textContent = WALK.playing ? "⏸ หยุด" : done ? "↺ เดินใหม่" : WALK.at ? "▶ ไปต่อ" : "▶ เดิน";
  const key = WALK.at ? "stop" + WALK.at.order : done ? "done" : "seg" + i;
  if (WALK.seg !== key){
    WALK.seg = key;
    if (WALK.at || done){
      const st = WALK.at || lastStop;
      $("#wEyebrow").textContent = st ? `จุดแวะที่ ${st.order}` : "ถึงปลายทาง"; $("#wStreet").textContent = st ? st.name : WALK.plan.goal.label;
      $("#wNote").innerHTML = st ? `<div class="callout" style="margin-top:8px"><b>${ic("pin")} แวะ ${esc(st.arrive)}–${esc(st.depart)}</b>${done ? "จบทริปแล้ว" : "ดูรอบ ๆ ได้ แล้วกดไปต่อ"}</div>` : "";
      if (S.prefs.voice) speak(st ? `ถึง ${st.name}` : "ถึงแล้ว");
    } else {
      $("#wEyebrow").textContent = "กำลังเดินบน"; $("#wStreet").textContent = sg.street;
      const notes = [sg.steps ? "มีขั้นบันได" : "", sg.rough && !sg.steps ? "ทางขรุขระหรือมีของกีดขวาง" : "", sg.rest ? "มีจุดพัก" : ""].filter(Boolean);
      $("#wNote").innerHTML = notes.length ? `<div class="callout ${sg.rough ? "warn" : ""}" style="margin-top:8px"><b>${ic(sg.rough ? "warn" : "walk")} ${esc(notes.join(" · "))}</b></div>` : "";
      if (S.prefs.voice) speak(sg.street + (notes.length ? " " + notes.join(" ") : ""));
    }
  }
}
function stopWalk(rerender){
  if (!WALK.on) return;
  WALK.on = false; WALK.playing = false; cancelAnimationFrame(WALK.raf);
  removeEventListener("keydown", walkKeys);
  if (WALK.mk) WALK.mk.remove();
  const hud = $("#walkhud"); if (hud) hud.remove();
  document.body.classList.remove("walking");
  if (MAP.m){ MAP.m.setPitch(56); MAP.m.setMaxPitch(70); }
  if (rerender && WALK.plan && WALK.plan.back) WALK.plan.back();
}
async function curRoute(){ const rr = await routesFor(S.hour); return rr.routes.find(r => r.profile === S.profile) || rr.routes[0]; }
async function renderRoute(){
  const box = $("#rs"); if (!box) return;
  const tok = renderRoute.tok = (renderRoute.tok || 0) + 1;
  box.classList.add("busy");
  let H, places;
  try { [H, places] = await Promise.all([routesFor(S.hour), placesFor(S.hour)]); }
  catch (e) { box.classList.remove("busy"); if (!box.innerHTML) box.innerHTML = `<div class="callout warn"><b>${ic("warn")} โหลดเส้นทางไม่ได้</b>${esc(e.message)}</div>`; return fail(e); }
  if (tok !== renderRoute.tok || !$("#rs")) return;
  box.classList.remove("busy");
  const sun = SUN[S.hour], ph = phaseOf(sun.mode), r = H.routes.find(x => x.profile === S.profile) || H.routes[0];
  const fastest = H.routes.find(x => x.profile === "fastest") || H.routes[0], groups = routeGroups(H.routes);
  const ok = r.status !== "blocked", rest = new Set(ok ? r.rest_points.edge_ids : []), rough = new Set(r.rough);
  const sp = H.sponsored.find(s => ok && r.nodes.includes(s.poi_node) && s.decision === "eligible");
  const onRoute = new Set(ok ? r.nodes : []), along = places.filter(p => p.category !== "transit" && onRoute.has(p.node));
  const key = ph === "night" ? "lighting" : "shade", ask = S.ask;
  box.innerHTML = `
    <div class="sec">
      <div class="picker">
        <span class="d"></span><select class="input" id="selA" aria-label="จุดเริ่มต้น">${pointOptions(S.startPoi, S.start)}</select>
        <button class="iconbtn swap" id="swapBtn" aria-label="สลับต้นทางและปลายทาง">${ic("swap")}</button>
        <span class="d g"></span><select class="input" id="selB" aria-label="จุดหมาย">${pointOptions(S.goalPoi, S.goal)}</select>
      </div>
      <button class="btn quiet sm" id="askToggle" style="margin-top:10px" aria-expanded="${!!ask}">${ic("chat")}พิมพ์บอกเองว่าจะไปไหน</button>
      <form class="askbox" id="askForm" ${ask ? "" : "hidden"}>
        <label class="sr" for="askText">คำขอเป็นภาษาไทย</label>
        <textarea class="input" id="askText" maxlength="500" placeholder="เช่น อยากเดินจาก MRT วัดมังกร ไปตรอกอิสรานุภาพ ตอนบ่ายสอง ชอบของกิน">${esc(ask ? ask.text : "")}</textarea>
        <button class="btn primary" id="askBtn">ถาม</button>
      </form>
      ${ask && ask.res ? `<div class="callout" style="margin-top:10px"><b>${ask.res.source === "api" ? "AI อ่านคำขอแล้ว" : "อ่านคำขอด้วยกฎ ไม่ได้เรียก AI"}</b>
        ${esc(nodeName(ask.res.parsed.start.node))} → ${esc(nodeName(ask.res.parsed.goal.node))} · ${pad2(ask.res.parsed.hour)}:00${ask.res.parsed.interests.length ? " · สนใจ " + ask.res.parsed.interests.map(esc).join(", ") : ""}
        ${ask.res.fallback_reason ? `<div class="small muted" style="margin-top:4px">${esc(ask.res.fallback_reason)}</div>` : ""}</div>` : ""}
    </div>
    <div class="sec" id="wx" aria-live="polite" hidden></div>
    <div class="sec">
      <div class="timehead">
        <div><div class="clock num">${pad2(S.hour)}:00</div><div class="small muted" style="margin-top:6px">${dateTh()} · ${esc(sun.mode)}</div></div>
        <button class="btn sm" id="playBtn" aria-pressed="${!!playTimer}">${playTimer ? "หยุด" : "▶ ดูทั้งวัน"}</button>
      </div>
      <svg id="dial" aria-hidden="true"></svg>
      <label class="sr" for="hour">เวลาออกเดินทาง</label>
      <input type="range" id="hour" min="${HOURS[0]}" max="${HOURS.at(-1)}" step="1" value="${S.hour}" aria-valuetext="${S.hour} นาฬิกา ${esc(sun.mode)}">
      <div class="ticks num" aria-hidden="true"><span>06</span><span>09</span><span>12</span><span>15</span><span>18</span><span>21</span><span>23</span></div>
    </div>
    <div class="sec" aria-live="polite">
      <h1 class="h1">${esc(headline(r, ph))}</h1>
      ${ok ? `<p class="num" style="margin:6px 0 0;color:var(--ink-2)">${Math.round(r.duration_min)} นาที · ${(r.length_m / 1000).toFixed(2)} กม. · เดินต่อถึงรถไฟฟ้า ${r.transit_access_min} นาที</p>
      <div class="strip" aria-hidden="true">${r.edge_ids.map(id => `<i class="${rough.has(id) ? "rough" : ""} ${rest.has(id) ? "rest" : ""}" style="flex-grow:${EDGE[id].length_m}" title="${esc(EDGE[id].street_th)}"></i>`).join("")}</div>
      <div class="legend"><span><i style="background:var(--jade);opacity:.7"></i>เดินสะดวก</span><span><i style="background:repeating-linear-gradient(135deg,var(--warn) 0 3px,transparent 3px 6px)"></i>มีขั้นบันไดหรือขรุขระ</span><span><i style="background:var(--raised);border:1px solid var(--line-2);width:8px;height:8px;border-radius:50%"></i>มีจุดพัก ${r.rest_points.count} จุด</span><span class="tag">ข้อมูลจำลอง</span></div>`
      : `<div class="callout warn" style="margin-top:10px"><b>${ic("warn")} ${esc(r.message_th)}</b></div>`}
      ${H.vision_log.length ? `<p class="small muted" style="margin:10px 0 0">คิดจากรายงานถนนที่ใช้อยู่ ${H.vision_log.length} รายการ · <a href="#/report">ดูหรือล้างรายงาน</a></p>` : ""}
    </div>
    <div class="sec"><p class="eyebrow">เลือกเส้นทาง</p>
      <div class="opts" role="radiogroup" aria-label="เส้นทาง">${groups.map(g => optHTML(g, r, fastest, H.rec, key)).join("")}</div></div>
    ${ok && (r.impact_th || r.rough.length) ? `<div class="sec">
      ${r.impact_th ? `<div class="callout"><b>${ic(PROFILE_IC[r.profile] || "walk")} ${esc(r.label_th)}</b>${esc(r.impact_th)}</div>` : ""}
      ${r.rough.length ? `<div class="callout warn" style="margin-top:8px"><b>${ic("warn")} ระวัง ${r.rough.length} ช่วง</b>${r.rough.map(id => esc(EDGE[id].street_th) + ((EDGE[id].access || {}).has_steps ? " มีขั้นบันได" : " ทางขรุขระหรือมีของกีดขวาง")).join(" · ")} <span class="tag">ข้อมูลจำลอง</span></div>` : ""}
    </div>` : ""}
    ${ok ? `<div class="sec"><p class="eyebrow">คะแนนความสบาย <span class="tag">ข้อมูลจำลอง</span></p>
      <div class="score"><div class="big num">${r.comfort_score}<small>จาก 100</small></div>
        <div class="bars num">${Object.entries(r.scores).map(([k, val]) => `<span>${SC_LABEL[k] || k}</span><span class="t"><i style="width:${val}%"></i></span><span class="v">${val}</span>`).join("")}</div></div>
      <p style="margin:12px 0 0;font-size:.88rem;color:var(--ink-2)">${esc(r.reason)}</p>
      <div class="streets">${r.streets.map(s => `<span>${esc(s)}</span>`).join("<i class='muted'>→</i>")}</div></div>` : ""}
    ${sp ? `<div class="sec"><p class="eyebrow">ร้านระหว่างทาง ${S.consent === "granted" ? '<span class="tag">Sponsored</span>' : ""}</p>
      <div class="spon lift"><span class="ic">${ic("cup")}</span><div><b>${esc(sp.display_name)}</b>
        <div class="small muted">${esc(sp.user_facing_text)} · เพิ่ม ${sp.added_min} นาที</div>
        ${S.consent !== "granted" ? '<div class="small muted" style="margin-top:4px">ยังไม่ขึ้นป้าย Sponsored เพราะร้านยังไม่ได้ให้ความยินยอม</div>' : ""}</div></div></div>` : ""}
    ${along.length ? `<div class="sec"><p class="eyebrow">ผ่านระหว่างทาง <span class="tag">เวลาเปิดจำลอง</span></p>
      <ul class="list">${along.map(p => { const [c, t] = placeStatus(p); return `<li><span>${esc(p.name_th)}</span><span class="tag ${c}">${esc(t)}</span></li>`; }).join("")}</ul></div>` : ""}
    ${r.assistant ? `<div class="sec"><p class="eyebrow">คำอธิบาย <span class="tag ai">${r.assistant.source === "llm" ? "เขียนโดย AI" : "ข้อความจาก template ไม่ได้เรียก AI"}</span></p>
      <p style="margin:0;font-size:.88rem;color:var(--ink-2)">${esc(r.assistant.explanation)}</p>
      ${(r.assistant.caveats || []).length ? `<ul class="caveats" style="margin-top:10px">${r.assistant.caveats.map(c => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</div>` : ""}
    <div class="sec"><p class="small muted" style="margin:0">${esc(r.notes.join(" · "))}</p></div>`;

  dialSVG($("#dial"), S.hour);
  renderWeather();
  $("#hour").oninput = e => { S.hour = +e.target.value; applyLight(); renderRoute(); };
  $("#playBtn").onclick = () => {
    if (playTimer){ clearInterval(playTimer); playTimer = null; renderRoute(); return; }
    if (S.hour >= HOURS.at(-1)) S.hour = HOURS[0];
    playTimer = setInterval(() => {
      if (S.page !== "route" || S.hour >= HOURS.at(-1)){ clearInterval(playTimer); playTimer = null; if (S.page === "route") renderRoute(); return; }
      S.hour++; applyLight(); renderRoute();
    }, 1200);
    renderRoute();
  };
  // a, b = POI id
  const setPair = (a, b) => {
    if (!POI[a] || !POI[b]) { toast("เลือกต้นทางและปลายทางจากรายการ"); return renderRoute(); }
    const na = POI[a].node, nb = POI[b].node;
    if (a === b) { toast("ต้นทางกับปลายทางต้องไม่ใช่ที่เดียวกัน"); return renderRoute(); }
    if (na === nb) { toast(`${POI[a].name_th} กับ ${POI[b].name_th} อยู่จุดเดียวกันในข้อมูลนำร่อง เลือกที่อื่นแทน`); return renderRoute(); }
    S.start = na; S.goal = nb; S.startPoi = a; S.goalPoi = b; S.ask = null; MAP.fitKey = ""; renderRoute();
  };
  const curA = () => pickPoi(S.startPoi, S.start), curB = () => pickPoi(S.goalPoi, S.goal);
  $("#selA").onchange = e => setPair(e.target.value, curB());
  $("#selB").onchange = e => setPair(curA(), e.target.value);
  $("#swapBtn").onclick = () => setPair(curB(), curA());
  $("#askToggle").onclick = () => { const f = $("#askForm"); f.hidden = !f.hidden; $("#askToggle").setAttribute("aria-expanded", !f.hidden); if (!f.hidden) $("#askText").focus(); };
  $("#askForm").onsubmit = async e => {
    e.preventDefault();
    const text = $("#askText").value.trim(); if (!text) return toast("พิมพ์คำขอก่อน");
    const btn = $("#askBtn"); btn.disabled = true; btn.textContent = "กำลังอ่าน…";
    try {
      const res = await api.post("/api/ask", {text});
      S.start = res.parsed.start.node; S.goal = res.parsed.goal.node; S.hour = clamp(res.parsed.hour, HOURS[0], HOURS.at(-1)); S.profile = "auto";
      if (res.parsed.hour !== S.hour) toast(`แถบเวลารองรับ 06:00-23:00 จึงแสดงที่ ${pad2(S.hour)}:00`);
      if (res.parsed.hour === S.hour && !SPEED[S.prefs.speed]) cache.set(`r|hour=${S.hour}&start=${encodeURIComponent(S.start)}&goal=${encodeURIComponent(S.goal)}`, Promise.resolve(slimRoutes(res.routes)));
      S.ask = {text, res}; MAP.fitKey = ""; applyLight(); renderRoute();
    } catch (err) { fail(err); btn.disabled = false; btn.textContent = "ถาม"; }
  };
  $$('input[name="route"]').forEach(i => i.onchange = () => { S.profile = i.value; renderRoute(); });
  const [t1, t2] = sunText(sun);
  $("#sunpill").innerHTML = `${compassSVG(sun)}<div><b>${t1}</b><span>${t2}</span></div>`;
  if (S.prefs.voice && renderRoute.lastSaid !== `${S.hour}|${r.profile}|${S.start}|${S.goal}`){ renderRoute.lastSaid = `${S.hour}|${r.profile}|${S.start}|${S.goal}`; speak(`${headline(r, ph)}. ${Math.round(r.duration_min)} นาที`); }

  MAP.scene(() => {
    MAP.set("net", netFeatures());
    MAP.set("alt", groups.filter(g => !g.key.startsWith("blocked") && g.key !== (ok ? r.nodes.join(">") : "")).map(g => line(routeCoords(g.routes[0]))));
    if (ok){ MAP.set("route", [line(routeCoords(r))]); MAP.set("hl", r.rough.map(edgeLine)); }
    else MAP.set("hl", (r.blocking_edges || []).map(b => edgeLine(b.edge_id)));
    MAP.marker(ll(S.start), `<div class="puck">${ic(NODE[S.start].transit ? "train" : "pin")}</div><div class="lab">${esc(shortName(nodeName(S.start))[0])}</div>`);
    MAP.marker(ll(S.goal), `<div class="puck">${ic(NODE[S.goal].transit ? "train" : "cup")}</div><div class="lab">${esc(shortName(nodeName(S.goal))[0])}</div>`, "goal");
    if (sp) MAP.marker(ll(sp.poi_node), `<div class="puck">${ic("cup")}</div>`, "small");
    for (const id of ok ? r.rough : []) MAP.marker(edgeMid(id), `<div class="puck" style="color:var(--warn)">${ic("warn")}</div>`, "small");
    const all = H.routes.filter(x => x.nodes.length).flatMap(routeCoords);
    MAP.fit(all.length ? all : [ll(S.start), ll(S.goal)], `route:${S.start}>${S.goal}`);
  });
}
function optHTML(g, sel, fastest, rec, key){
  const lead = g.routes[0], checked = g.routes.includes(sel), has = p => g.routes.some(x => x.profile === p);
  if (lead.status === "blocked") return `<div class="opt blocked"><span class="ic">${ic(PROFILE_IC[lead.profile])}</span><span><span class="nm">${esc(lead.label_th)}</span><span class="meta">${esc(lead.message_th)}</span></span><span></span></div>`;
  let meta;
  if (has("fastest")) meta = "ทางสั้นที่สุด" + (lead.step_edges_on_route.length ? ` · มีขั้นบันได ${lead.step_edges_on_route.length} จุด` : "");
  else { const dm = lead.duration_min - fastest.duration_min, dv = lead.scores[key] - fastest.scores[key];
    meta = (dm < .5 ? "แทบไม่เพิ่มเวลา" : `+${Math.round(dm)} นาที`) + (dv > 0 ? ` · ${key === "lighting" ? "สว่าง" : "ร่ม"}กว่า ${dv}` : "") + (lead.steps_avoided ? ` · เลี่ยงบันได ${lead.steps_avoided} จุด` : ""); }
  return `<label class="opt"><input class="sr" type="radio" name="route" value="${checked ? sel.profile : lead.profile}" ${checked ? "checked" : ""}>
    <span class="ic">${ic(PROFILE_IC[lead.profile] || "route")}</span>
    <span><span class="nm">${esc(lead.label_th)}${has(rec) ? ' <span class="tag ok">แนะนำตอนนี้</span>' : ""}</span>
      <span class="meta num">${Math.round(lead.duration_min)} นาที · ${Math.round(lead.length_m)} ม. · ${esc(meta)}</span>
      ${g.routes.length > 1 ? `<span class="meta">เส้นเดียวกับ ${g.routes.slice(1).map(x => esc(x.label_th)).join(", ")}</span>` : ""}</span>
    <span class="sc num"><b>${lead.comfort_score}</b><span>ความสบาย</span></span></label>`;
}

/* =====================================================================
   TOUR
   ===================================================================== */
const NEEDS = [["wheelchair", "วีลแชร์", "wheelchair"], ["elder", "ผู้สูงอายุ", "elder"], ["child", "เด็กเล็ก รถเข็นเด็ก", "child"], ["low_vision", "สายตาเลือนราง", "eye"], ["heat_sensitive", "ไม่ทนร้อน", "sun"]];
// ค่าที่ส่งเป็น interests ของ API (tour.py INTEREST_ALIASES หรือชื่อหมวดตรง ๆ)
const INTERESTS = [["street_food", "อาหารริมทาง", "food"], ["market", "ตลาด", "shop"], ["temple", "วัดและศาลเจ้า", "temple"],
  ["heritage", "อาคารเก่า", "pin"], ["cafe", "คาเฟ่และเครื่องดื่ม", "cup"], ["photo", "จุดถ่ายภาพ", "camera"]];
const ALL_INTERESTS = INTERESTS.map(x => x[0]);
// หมวดของ POI ที่แต่ละความสนใจครอบคลุม (ตรงกับ INTEREST_ALIASES ใน tour.py)
const INTEREST_CATS = {street_food: ["street_food"], market: ["market"], temple: ["temple", "shrine"], heritage: ["heritage"], cafe: ["cafe", "drinks"], photo: ["photo_spot"]};
const matchesInterest = poiId => !S.tour.ints.length || S.tour.ints.some(k => (INTEREST_CATS[k] || []).includes((POI[poiId] || {}).category));
const WEEKDAYS = ["จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส.", "อา."], WEEKDAYS_FULL = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"];
const demoWeekday = () => (new Date(DATE + "T12:00:00Z").getUTCDay() + 6) % 7;   // 0 = จันทร์ เหมือน Python
const tourWeekday = () => S.tour.weekday == null ? demoWeekday() : S.tour.weekday;
const toggle = (arr, k) => arr.includes(k) ? arr.filter(x => x !== k) : arr.concat(k);
const REPLAN = [["closed", "ร้านถัดไปปิด"], ["too_hot", "ร้อนเกินไป"], ["late", "ช้ากว่าแผน"]];
const tourKey = () => JSON.stringify([S.tour.hour, S.tour.start, S.tour.duration, S.tour.needs, S.tour.ints, tourWeekday()]);
function tourBase(){
  const T = S.tour;
  return cached("t|" + tourKey(), async () => slimTour(await api.post("/api/tour", {hour: T.hour, start: T.start, duration_min: T.duration,
    needs: T.needs, interests: T.ints.length ? T.ints : ALL_INTERESTS, weekday: tourWeekday()})));
}
async function tourNow(){
  const base = await tourBase(), why = S.tour.replan;
  if (!why || !base.stops.length) return {base, t: base};
  const first = base.stops[0], [hh, mm] = first.depart.split(":").map(Number);
  const body = {itinerary: base._it, reason: why, hour: hh, minute: mm, current_poi_id: first.poi_id};
  if (why === "closed" && base.stops[1]) body.closed_poi_id = base.stops[1].poi_id;
  const t = await cached("tr|" + tourKey() + why, async () => slimTour(await api.post("/api/tour/replan", body)));
  return {base, t};
}
function pageTour(v){
  v.innerHTML = `<aside class="sheet lift-2" aria-label="วางทริป"><div class="scroll" id="ts"></div>
    <div class="foot"><div style="display:grid;grid-template-columns:1fr auto;gap:8px"><button class="btn primary lg" id="startTour">เริ่มทริปนี้</button>
    <button class="btn lg" id="sayTour" aria-label="ฟังแผน">${ic("speaker")}</button></div></div></aside>
    <div class="floater lift mapnote">ตัวเลขบนหมุดคือลำดับจุดแวะ (ชี้เพื่อดูชื่อ) · หมุดสีเทาคือที่ปิดในช่วงเวลานี้ (เวลาเปิดจำลอง)</div>`;
  S.hour = S.tour.hour;
  $("#startTour").onclick = async () => { try { await startTourWalk(); } catch (e) { fail(e); } };
  $("#sayTour").onclick = async () => { const {t} = await tourNow(); speak((t.summary || "") + ". " + t.stops.map(s => `${s.order}. ${s.name_th} ถึง ${s.arrive}`).join(". ")); };
  renderTour();
}
async function renderTour(){
  const box = $("#ts"); if (!box) return;
  const tok = renderTour.tok = (renderTour.tok || 0) + 1, T = S.tour;
  box.innerHTML = `
    <div class="sec"><h1 class="h1">วางทริปเดินเที่ยว</h1><p class="muted" style="margin:6px 0 0;font-size:.9rem">เลือกว่าใครเดินด้วยและสนใจอะไร ระบบเลือกเฉพาะที่เปิดอยู่ แล้วคิดเวลาเดินแต่ละช่วงให้</p></div>
    <div class="sec"><p class="eyebrow">ใครเดินด้วย <span class="small muted" style="text-transform:none;letter-spacing:0">เลือกได้หลายข้อ</span></p><div class="chips">
      <button class="chip" data-need="" aria-pressed="${!T.needs.length}">${ic("walk")}ไม่มีข้อจำกัด</button>${NEEDS.map(([k, th, i]) => `<button class="chip" data-need="${k}" aria-pressed="${T.needs.includes(k)}">${ic(i)}${th}</button>`).join("")}</div></div>
    <div class="sec"><p class="eyebrow">สนใจอะไร <span class="small muted" style="text-transform:none;letter-spacing:0">เลือกได้หลายข้อ</span></p><div class="chips">
      <button class="chip" data-int="" aria-pressed="${!T.ints.length}">${ic("star")}ทุกอย่าง</button>${INTERESTS.map(([k, th, i]) => `<button class="chip" data-int="${k}" aria-pressed="${T.ints.includes(k)}">${ic(i)}${th}</button>`).join("")}</div></div>
    <div class="sec"><div class="row2">
      <label class="field"><span>เริ่มที่</span><select class="input" id="tStart">${poiOptions(T.start, "id")}</select></label>
      <label class="field"><span>เริ่มกี่โมง</span><select class="input" id="tHour">${HOURS.slice(0, -1).map(h => `<option value="${h}" ${h === T.hour ? "selected" : ""}>${pad2(h)}:00</option>`).join("")}</select></label></div>
      <div style="margin-top:10px;display:flex;justify-content:space-between;align-items:center;gap:10px"><span class="small muted">เวลาเที่ยว</span>
      <div class="seg" role="group" aria-label="เวลาเที่ยว">${[[60, "1 ชม."], [120, "2 ชม."], [180, "3 ชม."], [240, "4 ชม."]].map(([m, th]) => `<button data-dur="${m}" aria-pressed="${T.duration === m}">${th}</button>`).join("")}</div></div></div>
    <div class="sec"><p class="eyebrow">วันไหน <span class="small muted" style="text-transform:none;letter-spacing:0">บางที่ปิดบางวัน (เวลาเปิดจำลอง)</span></p>
      <div class="seg" role="group" aria-label="วันในสัปดาห์">${WEEKDAYS.map((d, i) => `<button data-wd="${i}" aria-pressed="${tourWeekday() === i}" aria-label="วัน${WEEKDAYS_FULL[i]}">${d}</button>`).join("")}</div></div>
    <div class="sec busy" id="tres" aria-live="polite" style="min-height:120px"></div>`;
  $$("[data-need]", box).forEach(b => b.onclick = () => { T.needs = b.dataset.need ? toggle(T.needs, b.dataset.need) : []; T.replan = null; renderTour(); });
  $$("[data-int]", box).forEach(b => b.onclick = () => { T.ints = b.dataset.int ? toggle(T.ints, b.dataset.int) : [];
    if (T.ints.length === ALL_INTERESTS.length) T.ints = []; T.replan = null; renderTour(); });
  $$("[data-wd]", box).forEach(b => b.onclick = () => { T.weekday = +b.dataset.wd; T.replan = null; renderTour(); });
  $$("[data-dur]", box).forEach(b => b.onclick = () => { T.duration = +b.dataset.dur; T.replan = null; renderTour(); });
  $("#tStart").onchange = e => { T.start = e.target.value; T.replan = null; renderTour(); };
  $("#tHour").onchange = e => { T.hour = S.hour = +e.target.value; T.replan = null; applyLight(); renderTour(); };
  let base, t;
  try { ({base, t} = await tourNow()); } catch (e) { if (tok === renderTour.tok && $("#tres")){ $("#tres").classList.remove("busy"); $("#tres").innerHTML = `<div class="callout warn">${esc(e.message)}</div>`; } return; }
  if (tok !== renderTour.tok || !$("#tres")) return;
  const res = $("#tres"); res.classList.remove("busy");
  const name = id => POI[id] ? POI[id].name_th : id, rp = t.replan;
  const src = t.source === "api" ? '<span class="tag ok">AI เลือกจุดแวะ ระบบตรวจซ้ำ</span>' : '<span class="tag ai">planner แบบกฎ ไม่ใช่ AI</span>';
  res.innerHTML = `
    <p class="eyebrow">${rp ? "แผนใหม่" : "แผนที่ได้"} ${src} <span class="tag">เวลาเปิดจำลอง</span></p>
    ${t.source !== "api" && t.fallback_reason ? `<p class="small muted" style="margin:-4px 0 8px">${esc(t.fallback_reason)}</p>` : ""}
    <h2 class="h2">${esc(t.summary || "")}</h2>
    ${t.constraints ? `<p class="small muted" style="margin:4px 0 14px">${esc(t.constraints.profile_label_th)} · ความเร็วเดิน ${t.constraints.speed_mps} ม./วินาที (ค่าสมมติ) · ช่วงละไม่เกิน ${t.constraints.max_leg_min} นาที</p>` : ""}
    ${rp ? `<div class="callout" style="margin-bottom:14px"><b>ปรับจากแผนเดิม</b>
      ${rp.kept.length ? `คงไว้: ${rp.kept.map(name).map(esc).join(", ")}<br>` : ""}${rp.removed.length ? `ตัดออก: ${rp.removed.map(name).map(esc).join(", ")}<br>` : ""}${rp.added.length ? `เพิ่ม: ${rp.added.map(name).map(esc).join(", ")}` : ""}${!rp.removed.length && !rp.added.length ? "ลำดับเดิมยังทันเวลา ไม่ต้องเปลี่ยนจุดแวะ" : ""}</div>` : ""}
    ${t.stops.length ? `<ol class="tl">
      <li><span class="n s">${ic(rp ? "walk" : "train")}</span><div class="card"><div class="row"><b>${esc(shortName((t.start || {}).name_th || "")[0])}</b><span class="time num">${esc((t.start || {}).time || "")}</span></div><div class="why">${rp ? "ตอนนี้อยู่ที่นี่" : "จุดเริ่ม"}</div></div></li>
      ${t.stops.map(s => `<li><span class="n">${s.order}</span><div>
        <div class="leg num">เดิน ${s.leg.minutes} นาที · ${esc(s.leg.note || "")}</div>
        <div class="card lift"><div class="row"><b>${esc(s.name_th)}</b><span class="time num">${esc(s.arrive)}–${esc(s.depart)}</span></div>
        <div class="why">${esc(s.reason)}</div>
        <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap">${s.status_at_arrival === "open" ? `<span class="tag ok">เปิดตอนไปถึง${s.closes_in_min != null ? ` · ปิดในอีก ${s.closes_in_min} นาที` : ""}</span>` : `<span class="tag warn">${esc(s.status_at_arrival)}</span>`}
        ${s.chosen_by === "llm" ? '<span class="tag ok">AI เลือก</span>' : '<span class="tag">ระบบเลือก</span>'}${matchesInterest(s.poi_id) ? "" : '<span class="tag">ไม่ตรงที่เลือก เติมให้ครบ 3 จุด</span>'}${s.warning ? `<span class="tag warn">${esc(s.warning)}</span>` : ""}</div></div></div></li>`).join("")}
    </ol><p class="small muted num" style="margin:2px 0 0">จบราว ${esc(t.end_time)} · รวม ${Math.round(t.total_min)} นาที${t.within_duration === false ? " · เกินเวลาที่ตั้งไว้" : ""}</p>`
    : `<div class="callout warn">${esc((t.warnings || []).join(" · ") || "ช่วงเวลานี้ไม่มีที่เปิดตรงกับที่เลือก")}</div>`}
    ${(t.warnings || []).length && t.stops.length ? `<div class="callout warn" style="margin-top:10px">${t.warnings.map(esc).join("<br>")}</div>` : ""}
    ${base.stops.length ? `<div style="margin-top:16px"><p class="eyebrow">ถึงที่แรกแล้ว มีอะไรเปลี่ยนไหม</p>
      <div class="chips">${REPLAN.map(([k, th]) => `<button class="chip" data-rp="${k}" aria-pressed="${S.tour.replan === k}">${th}</button>`).join("")}${S.tour.replan ? '<button class="chip" data-rp="">กลับแผนเดิม</button>' : ""}</div></div>` : ""}
    <div style="margin-top:14px">
      ${t.excluded && t.excluded.length ? `<details class="more"><summary>ที่ตัดออก (${t.excluded.length})</summary><ul class="list" style="margin-top:10px">${t.excluded.map(x => `<li><span>${esc(x.name_th)}</span><span class="small muted" style="text-align:right">${esc(x.reason)}</span></li>`).join("")}</ul></details>` : ""}
      ${t.corrections && t.corrections.length ? `<details class="more"><summary>ระบบแก้สิ่งที่ AI เสนอ (${t.corrections.length})</summary><ul class="list" style="margin-top:10px">${t.corrections.map(c => `<li><span>${esc(name(c.poi_id))}</span><span class="small muted" style="text-align:right">${esc(c.detail)}</span></li>`).join("")}</ul></details>` : ""}
      ${(t.caveats || []).length ? `<ul class="caveats" style="margin-top:12px">${t.caveats.map(c => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}
    </div>`;
  $$("[data-rp]", res).forEach(b => b.onclick = () => { S.tour.replan = b.dataset.rp || null; renderTour(); });
  const places = await placesFor(T.hour, tourWeekday()).catch(() => []);
  MAP.scene(() => {
    MAP.set("net", netFeatures());
    if (S.tour.replan && base.stops.length) MAP.set("alt", [line(base.stops.flatMap(s => s.leg.geometry.map(([la, lo]) => [lo, la])))]);
    const coords = t.stops.flatMap(s => s.leg.geometry.map(([la, lo]) => [lo, la]));
    MAP.set("route", coords.length > 1 ? [line(coords)] : []);
    if (t.start && t.start.node) MAP.marker(ll(t.start.node), `<div class="puck">${ic(rp ? "walk" : "train")}</div>`);
    for (const s of t.stops) MAP.marker([s.lon, s.lat], `<div class="puck num">${s.order}</div><div class="lab">${esc(s.name_th)}</div>`, "stop");
    const shown = new Set(t.stops.map(s => s.poi_id));
    for (const x of t.excluded || []){ const p = places.find(q => q.poi_id === x.poi_id); if (p && !shown.has(p.poi_id) && p.status === "closed") MAP.marker([p.lon, p.lat], `<div class="puck">${ic(CAT_IC[p.category] || "x")}</div>`, "small closed"); }
    const all = coords.concat(t.stops.map(s => [s.lon, s.lat])).concat(t.start && t.start.node ? [ll(t.start.node)] : []);
    MAP.fit(all.length > 1 ? all : PACK.nodes.map(n => [n.lon, n.lat]), "tour:" + tourKey() + S.tour.replan);
  });
}

/* =====================================================================
   REPORT (vision)
   ===================================================================== */
const FX_TH = {"day_awning_removed.json": ["กันสาดถูกรื้อ", "กลางวัน"], "day_steps_detected.json": ["พบขั้นบันไดบนทางเท้า", "กลางวัน"],
  "night_bright_ok.json": ["ไฟถนนสว่างดี", "กลางคืน"], "night_dark_alley.json": ["ตรอกมืด มีของกีดขวาง", "กลางคืน"]};
const FIELD_TH = {has_steps: "มีขั้นบันได", kerb_type: "ขอบทาง", ramp_detected: "พบทางลาด", surface_condition: "สภาพพื้นผิว", obstruction_score: "สิ่งกีดขวาง"};
const VAL_TH = v => v === true ? "ใช่" : v === false ? "ไม่" : v == null ? "ไม่ทราบ" : ({flush: "เรียบ", low: "ต่ำ", high: "สูง", none: "ไม่มี", good: "ดี", fair: "พอใช้", poor: "แย่"}[v] || v);
function pageReport(v){
  const edges = PACK.edges.slice().sort((a, b) => a.street_th.localeCompare(b.street_th, "th"));
  v.innerHTML = `<aside class="sheet lift-2" aria-label="รายงานสภาพถนน"><div class="scroll">
    <div class="sec"><h1 class="h1">รายงานสภาพถนน</h1><p class="muted" style="margin:6px 0 0;font-size:.9rem">ถ่ายรูปช่วงที่เดินลำบาก ระบบอ่านภาพแล้วปรับคะแนนช่วงถนนนั้น เส้นทางของคนถัดไปจะเลี่ยงให้</p></div>
    <div class="sec">
      <label class="drop" id="drop">${ic("upload")}<b id="dropT">เลือกรูปหรือวางไฟล์ที่นี่</b><span class="small muted" id="dropS">JPG, PNG หรือ WebP ไม่เกิน 5 MB</span>
        <input type="file" id="file" accept="image/jpeg,image/png,image/webp" aria-label="เลือกรูปถนน"></label>
      <div style="display:grid;grid-template-columns:1fr auto;gap:10px;margin-top:12px;align-items:end">
        <label class="field"><span>ช่วงถนน</span><select class="input" id="edgeSel">${edges.map(e => `<option value="${e.id}" ${e.id === S.report.edge ? "selected" : ""}>${esc(e.street_th)} · ${e.id}</option>`).join("")}</select></label>
        <div class="seg" role="group" aria-label="ช่วงเวลาของภาพ"><button data-per="day" aria-pressed="${S.report.period === "day"}">กลางวัน</button><button data-per="night" aria-pressed="${S.report.period === "night"}">กลางคืน</button></div>
      </div>
      <button class="btn primary lg block" id="sendBtn" style="margin-top:12px" disabled>ส่งรายงาน</button>
      ${!STATUS.vision ? '<p class="small muted" style="margin:8px 0 0">ตอนนี้ระบบยังไม่ได้ต่อโมเดลอ่านภาพ ผลที่ได้จะเป็นตัวอย่างจำลอง</p>' : ""}
    </div>
    <div class="sec"><p class="eyebrow">หรือดูตัวอย่างที่เตรียมไว้ <span class="tag">ตัวอย่างจำลอง</span></p>
      <div class="fx">${PACK.fixtures.map(k => `<button data-fx="${esc(k)}" aria-pressed="false"><b>${esc((FX_TH[k] || [k])[0])}</b>${esc((FX_TH[k] || ["", ""])[1])}</button>`).join("")}</div></div>
    <div id="vres" aria-live="polite"></div>
    <div class="sec"><button class="btn quiet block" id="resetBtn">ล้างผลรายงานทั้งหมดบนเซิร์ฟเวอร์ demo</button>
      <p class="small muted" style="margin:6px 0 0">รายงานมีผลกับทุกคนที่ใช้เซิร์ฟเวอร์นี้จนกว่าจะล้าง</p></div></div></aside>
    <div class="floater lift mapnote">เส้นประสีส้มคือช่วงถนนที่ถูกรายงาน · เส้นจางคือเส้นทางเดิมก่อนรับรายงาน</div>`;
  const file = $("#file"), drop = $("#drop");
  const take = f => {
    if (!f) return;
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) return toast("รองรับเฉพาะ JPG, PNG, WebP");
    if (f.size > 5 * 1024 * 1024) return toast("ไฟล์ใหญ่เกิน 5 MB");
    S.report.file = f; drop.querySelector("svg")?.remove();
    $("#dropT").textContent = f.name; $("#dropS").textContent = (f.size / 1024 / 1024).toFixed(1) + " MB · กดเพื่อเปลี่ยนรูป";
    let img = drop.querySelector("img"); if (!img){ img = document.createElement("img"); img.alt = "รูปที่เลือก"; drop.prepend(img); }
    img.src = URL.createObjectURL(f); $("#sendBtn").disabled = false;
  };
  file.onchange = () => take(file.files[0]);
  ["dragover", "dragenter"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); if (ev === "drop") take(e.dataTransfer.files[0]); }));
  $("#edgeSel").onchange = e => { S.report.edge = e.target.value; if (!S.report.last) reportMap(); };
  $$("[data-per]").forEach(b => b.onclick = () => { S.report.period = b.dataset.per; $$("[data-per]").forEach(x => x.setAttribute("aria-pressed", x === b)); });
  const run = async (btn, call) => {
    btn.disabled = true; btn.classList.add("busy");
    try {
      const hour = S.report.period === "night" ? 20 : 14;
      dropRoutes(); const before = await routesFor(hour);
      const r = await call(hour);
      dropRoutes(); const after = await routesFor(r.hour_evaluated || hour);
      S.report.last = {r, before: before.routes[0].nodes, after: after.routes[0].nodes, rerouteHour: r.hour_evaluated || hour, fromUser: !!r.note || r.source === "api"};
      S.hour = S.report.last.rerouteHour; applyLight(); showVision();
    } catch (e) { fail(e); }
    btn.disabled = false; btn.classList.remove("busy");
  };
  $("#sendBtn").onclick = e => run(e.currentTarget, async hour => {
    const b64 = await new Promise((ok, no) => { const fr = new FileReader(); fr.onload = () => ok(String(fr.result).split(",")[1]); fr.onerror = () => no(new Error("อ่านไฟล์ไม่ได้")); fr.readAsDataURL(S.report.file); });
    const r = await api.post("/api/vision/upload", {image_base64: b64, filename: S.report.file.name, edge_id: S.report.edge, period: S.report.period, hour, start: S.start, goal: S.goal});
    r.fromUpload = true; return r;
  });
  $$("[data-fx]").forEach(b => b.onclick = () => run(b, async () => {
    const r = await api.post("/api/vision", {fixture: b.dataset.fx, start: S.start, goal: S.goal});
    S.report.period = r.period; $$("[data-fx]").forEach(x => x.setAttribute("aria-pressed", x === b)); return r;
  }));
  $("#resetBtn").onclick = async () => { try { await api.post("/api/reset", {}); dropRoutes(); S.report.last = null; $("#vres").innerHTML = ""; reportMap(); toast("ล้างผลรายงานแล้ว"); } catch (e) { fail(e); } };
  if (S.report.last) showVision(); else reportMap();
}
function showVision(){
  const {r, fromUser} = S.report.last, box = $("#vres"); if (!box) return;
  const changes = (r.access_changes || []).filter(c => c.old !== c.new), street = (EDGE[r.edge_id] || {}).street_th || r.edge_id;
  const mismatch = r.fromUpload && r.edge_id !== S.report.edge;
  box.innerHTML = `<div class="sec">
    ${r.fromUpload && r.source !== "api" ? `<div class="callout warn" style="margin-bottom:12px"><b>${ic("warn")} ผลนี้ไม่ได้อ่านจากรูปของคุณ</b>${esc(r.note || "ระบบใช้ตัวอย่างจำลองแทน")}${mismatch ? ` · ใช้ช่วงถนนของตัวอย่าง (${esc(street)}) ไม่ใช่ช่วงที่เลือก` : ""}</div>` : ""}
    <p class="eyebrow">ผลอ่านภาพ <span class="tag ai">${r.source === "api" ? "AI อ่านจากรูป" : "ตัวอย่างจำลอง"} · ${esc(r.model)}</span><span class="tag">ความมั่นใจ ${Math.round(r.confidence * 100)}%</span></p>
    <h2 class="h2">${esc(street)} · ${r.period === "night" ? "กลางคืน" : "กลางวัน"} ${pad2(r.hour_evaluated)}:00</h2>
    <ul class="caveats" style="color:var(--ink-2);font-size:.86rem;margin:10px 0 0">${(r.observations || []).map(o => `<li>${esc(o)}</li>`).join("")}</ul>
    ${changes.length ? `<table class="diff" style="margin-top:14px"><thead><tr><th>ข้อมูลทางเท้า</th><th>เดิม</th><th>ใหม่</th></tr></thead><tbody>
      ${changes.map(c => `<tr><td>${FIELD_TH[c.field] || esc(c.field)}</td><td><s>${esc(VAL_TH(c.old))}</s></td><td><b>${esc(VAL_TH(c.new))}</b></td></tr>`).join("")}</tbody></table>` : ""}
  </div>
  <div class="sec"><p class="eyebrow">ผลต่อเส้นทางแนะนำ</p>
    <div class="compare num"><div class="bx"><b>${r.comfort_before}</b><span>ก่อนรายงาน · ${r.minutes_before} นาที</span></div><span class="muted">→</span>
      <div class="bx"><b>${r.comfort_after_reroute}</b><span>หลังรายงาน · ${r.minutes_after} นาที</span></div></div>
    <ul class="list" style="margin-top:12px">
      <li><span>เส้นทางแนะนำ</span><span class="tag ${r.rerouted ? "warn" : ""}">${r.rerouted ? "เปลี่ยนเส้นแล้ว" : "เส้นเดิม"}</span></li>
      <li><span>เส้นทางไม่มีขั้นบันได</span><span class="tag ${r.step_free_rerouted ? "warn" : ""}">${r.step_free_rerouted ? "เปลี่ยนเส้นแล้ว" : "เส้นเดิม"}</span></li></ul>
    <p class="small muted" style="margin:10px 0 0">ผลนี้ถูกใช้กับเส้นทางในหน้าเส้นทางแล้ว · ${fromUser ? "" : ""}กดล้างด้านล่างเพื่อกลับค่าเดิม</p></div>`;
  reportMap();
}
function reportMap(){
  const last = S.report.last, edge = last ? last.r.edge_id : S.report.edge;
  MAP.scene(() => {
    MAP.set("net", netFeatures()); if (EDGE[edge]) MAP.set("hl", [edgeLine(edge)]);
    if (last){
      MAP.set("alt", last.r.rerouted ? [line(last.before.map(ll))] : []);
      MAP.set("route", [line(last.after.map(ll))]);
      MAP.marker(ll(last.after[0]), `<div class="puck">${ic("train")}</div>`); MAP.marker(ll(last.after.at(-1)), `<div class="puck">${ic("cup")}</div>`, "goal");
    }
    if (EDGE[edge]) MAP.marker(edgeMid(edge), `<div class="puck" style="color:var(--warn)">${ic("camera")}</div><div class="lab">${esc(EDGE[edge].street_th)}</div>`, "small");
    const e = EDGE[edge] || EDGE[PACK.edges[0].id], pts = [ll(e.from), ll(e.to)].concat(last ? last.after.map(ll) : [ll(S.start), ll(S.goal)]);
    MAP.fit(pts, "rep:" + edge + (last ? last.rerouteHour : ""));
  });
}

/* =====================================================================
   OPEN DATA
   ===================================================================== */
async function pageData(v){
  v.innerHTML = `<aside class="sheet lift-2" aria-label="ข้อมูลเปิด"><div class="scroll busy" id="ds" style="min-height:200px"></div></aside>`;
  let sw, fb;
  try { [sw, fb] = await Promise.all([cached("ref|sw", () => api.get("/api/reference/sidewalk")), cached("ref|fb", () => api.get("/api/reference/footbridges?bbox=default"))]); }
  catch (e) { $("#ds").classList.remove("busy"); $("#ds").innerHTML = `<div class="callout warn">${esc(e.message)}</div>`; return; }
  const box = $("#ds"); if (!box) return; box.classList.remove("busy");
  box.innerHTML = `
    <div class="sec"><h1 class="h1">ข้อมูลเปิดที่ใช้อ้างอิง</h1><p class="muted" style="margin:6px 0 0;font-size:.9rem">ข้อมูลจริงจาก กทม. ใช้อธิบายปัญหา ยังไม่ได้ใช้คิดคะแนนเส้นทาง</p></div>
    <div class="sec"><p class="eyebrow">ขับขี่บนทางเท้า <span class="tag ok">ข้อมูลเปิด</span></p>
      <div class="stat"><b class="num">${sw.total_offenders.toLocaleString("th-TH")}</b><span>ครั้งที่กล้องตรวจพบ (detections) จาก ${sw.points} จุด ใน ${sw.districts} เขต</span></div>
      <div class="callout" style="margin-top:12px;font-size:.8rem">${esc(sw.caveat)}</div>
      ${sw.samphanthawong.length ? `<p class="eyebrow" style="margin-top:14px">ในเขตสัมพันธวงศ์</p><ul class="list">${sw.samphanthawong.map(p => `<li><span>${esc(p.installation_point)}</span><span class="num">${p.offenders.toLocaleString("th-TH")} ครั้ง</span></li>`).join("")}</ul>` : ""}
      <p class="small muted" style="margin:12px 0 0">${esc(sw.source.publisher)} · ชุดข้อมูล ${esc(sw.source.dataset)} · สัญญาอนุญาต: ${esc(sw.source.license)}</p></div>
    <div class="sec"><p class="eyebrow">สะพานคนเดินข้าม <span class="tag ok">ข้อมูลเปิด</span></p>
      <div class="stat"><b class="num">${fb.count_in_bbox}</b><span>จุดในกรอบพื้นที่นำร่อง จากทั้งหมด ${fb.total_in_dataset.toLocaleString("th-TH")} จุดในชุดข้อมูล</span></div>
      <div class="callout warn" style="margin-top:12px;font-size:.84rem"><b>${ic("wheelchair")} ${esc(fb.note_th)}</b></div>
      <ul class="list" style="margin-top:12px">${fb.footbridges.map(b => `<li><button class="btn quiet sm" data-fb="${esc(b.footbridge_id)}" style="text-align:left;justify-content:flex-start;flex:1">${esc(b.name)}</button><span class="small muted">${esc(b.district)}</span></li>`).join("")}</ul>
      <p class="small muted" style="margin:12px 0 0">${esc(fb.caveat)}</p>
      <p class="small muted" style="margin:6px 0 0">${esc(fb.source.publisher)} · ชุดข้อมูล ${esc(fb.source.dataset)} · สัญญาอนุญาต: ${esc(fb.source.license)}</p></div>`;
  $$("[data-fb]").forEach(b => b.onclick = () => { const f = fb.footbridges.find(x => x.footbridge_id === b.dataset.fb); if (MAP.ready) MAP.m.flyTo({center: [f.lon, f.lat], zoom: 17.2, pitch: 60, duration: 1400}); });
  MAP.scene(() => {
    MAP.set("net", netFeatures());
    for (const b of fb.footbridges) MAP.marker([b.lon, b.lat], `<div class="puck">${ic("bridge")}</div>`, "small bridge");
    const bb = fb.bbox; MAP.fit([[bb.lon_min, bb.lat_min], [bb.lon_max, bb.lat_max]], "data", {pitch: 45, maxZoom: 15.4});
  });
}

/* =====================================================================
   MERCHANT (consent is demo-only, kept in this browser)
   ===================================================================== */
async function pageMerchant(v){
  if (S.user.role !== "merchant"){
    v.innerHTML = `<div class="page"><div class="card lift-2" style="max-width:560px"><h1 class="h2">หน้านี้สำหรับบัญชีร้านค้า</h1>
      <p class="muted">สลับบทบาทจากเมนูบัญชีมุมขวาบนเพื่อดูหน้านี้</p><button class="btn primary" id="asM">สลับเป็นร้านค้า (demo)</button></div></div>`;
    $("#asM").onclick = () => login("merchant"); return;
  }
  v.innerHTML = `<div class="page"><p class="muted">กำลังโหลด…</p></div>`;
  let rr; try { rr = await routesFor(14, "N01", "N21"); } catch (e) { v.innerHTML = `<div class="page"><div class="callout warn">${esc(e.message)}</div></div>`; return; }
  const sp = rr.sponsored[0];
  if (!sp){ v.innerHTML = `<div class="page"><div class="card lift-2"><h1 class="h2">ยังไม่มีร้านในระบบแนะนำ</h1></div></div>`; return; }
  const render = () => {
    const granted = S.consent === "granted", n = rr.sponsored.length;
    const rules = [["เวลาเดินเพิ่มไม่เกิน 6 นาที", `เพิ่ม ${sp.added_min} นาที`, sp.added_min <= 6], ["คะแนนความสบายลดไม่เกิน 8", `เปลี่ยน ${sp.comfort_delta >= 0 ? "+" : ""}${sp.comfort_delta}`, sp.comfort_delta >= -8],
      ["ร้านให้ความยินยอมก่อนขึ้นป้าย Sponsored", granted ? "ยินยอมแล้ว (เก็บในเครื่องนี้)" : "ยังไม่ได้ขอ", granted], ["ไม่เกิน 3 ร้านต่อหนึ่งเส้นทาง", `${n} ร้าน`, n <= 3]];
    v.innerHTML = `<div class="page">
      <div class="page-head"><div><p class="eyebrow">ร้านของฉัน <span class="tag">ข้อมูลจำลอง</span></p><h1 class="h1">${esc(sp.display_name)}</h1>
        <p class="muted" style="margin:4px 0 0">${esc(sp.poi_name)} · อยู่บนเส้นทาง${esc((rr.routes.find(r => r.profile === sp.profile) || {}).label_th || "")} ช่วง 14:00</p></div>
        <button class="btn ${granted ? "" : "accent"} lg" id="consentBtn">${granted ? "ถอนความยินยอม" : "ยินยอมให้ขึ้นป้าย Sponsored"}</button></div>
      <div class="grid g-3">
        <div class="card lift-2"><p class="eyebrow">ผลจากระบบตรวจนโยบาย</p>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px"><span class="tag ${sp.decision === "eligible" ? "ok" : "warn"}">${sp.decision === "eligible" ? "ผ่านเกณฑ์" : esc(sp.decision)}</span>
          <span class="tag ${granted ? "ok" : ""}">${granted ? "ยินยอมแล้ว" : "ยังไม่ยินยอม"}</span><span class="tag ${granted ? "ok" : "off"}">${granted ? "ป้ายแสดงอยู่" : "ป้ายซ่อนอยู่"}</span></div>
          <p style="margin:0">${esc(sp.reason)}</p></div>
        <div class="card lift-2 stat"><p class="eyebrow">เวลาที่ผู้เดินเสียเพิ่ม</p><b class="num">${sp.added_min} นาที</b><span>${sp.added_m} ม. จากเส้นทางเดิม</span></div>
        <div class="card lift-2 stat"><p class="eyebrow">คะแนนความสบายของเส้นทาง</p><b class="num">${sp.comfort_before} → ${sp.comfort_after}</b><span>ระบบไม่ยอมให้ร้านทำให้ทางแย่ลงเกินเกณฑ์</span></div>
      </div>
      <div class="grid g-2" style="margin-top:18px">
        <div class="card lift-2"><p class="eyebrow">กฎที่ระบบบังคับใช้</p><ol class="rules">
          ${rules.map(([a, b, ok]) => `<li><span><b style="display:block;font-weight:600">${a}</b><span class="small muted">${esc(b)}</span></span><span class="tag ${ok ? "ok" : "off"}">${ok ? ic("check") + " ผ่าน" : "ยังไม่ผ่าน"}</span></li>`).join("")}</ol>
          <p class="small muted" style="margin:10px 0 0">เกณฑ์เวลาและคะแนนมาจาก policy engine ใน sponsor.py · ความยินยอมในหน้านี้เป็น demo ยังไม่ได้ส่งไปเซิร์ฟเวอร์</p></div>
        <div class="card lift-2"><p class="eyebrow">ผู้เดินทางจะเห็นแบบนี้</p>
          <div class="preview"><div class="spon lift"><span class="ic">${ic("cup")}</span><div><b>${esc(sp.display_name)} ${granted ? '<span class="tag">Sponsored</span>' : ""}</b>
            <div class="small muted">${esc(sp.user_facing_text)} · เพิ่ม ${sp.added_min} นาที</div></div></div></div>
          <p class="small muted" style="margin:12px 0 0">${granted ? "ป้าย Sponsored แสดงเพราะผ่านเกณฑ์และร้านยินยอมแล้ว" : "ตอนนี้ร้านแสดงเป็นจุดแวะธรรมดา ป้าย Sponsored จะขึ้นหลังร้านยินยอม"}</p></div>
      </div></div>`;
    $("#consentBtn").onclick = () => { S.consent = granted ? "not_requested" : "granted"; store.set("consent", S.consent); toast(granted ? "ถอนความยินยอมแล้ว" : "บันทึกความยินยอมในเครื่องนี้แล้ว"); render(); };
  };
  render();
}

/* =====================================================================
   ACCOUNT
   ===================================================================== */
function pageAccount(v){
  const u = S.user, R = ROLES[u.role], P = S.prefs;
  const seg = (name, opts, cur) => `<div class="seg" role="group">${opts.map(([val, th]) => `<button data-${name}="${val}" aria-pressed="${String(cur) === String(val)}">${th}</button>`).join("")}</div>`;
  const sw = (id, on) => `<label class="switch"><input type="checkbox" id="${id}" ${on ? "checked" : ""}><i></i></label>`;
  v.innerHTML = `<div class="page"><div class="page-head"><div><p class="eyebrow">บัญชี</p><h1 class="h1">การตั้งค่า</h1></div></div>
    <div class="grid g-3">
      <div class="card lift-2">
        <div style="display:flex;gap:14px;align-items:center"><span class="face" style="width:56px;height:56px;border-radius:16px;font-size:1.1rem;display:grid;place-items:center;font-weight:700;color:#fff;background:linear-gradient(145deg,#C4432A,#8E2C19)">${esc(R.init)}</span>
          <div><b style="font-size:1.1rem">${esc(u.name)}</b><div class="small muted">${esc(R.th)} · บัญชี demo${u.phone ? " · " + esc(u.phone) : ""}</div></div></div>
        <p class="small muted" style="margin:16px 0 0">บัญชีนี้อยู่ในเบราว์เซอร์เท่านั้น เซิร์ฟเวอร์ demo ยังไม่มีระบบยืนยันตัวตน</p>
        <div style="margin-top:16px"><button class="btn" id="out">${ic("logout")}ออกจากระบบ</button></div></div>
      <div class="card lift-2" id="a11y"><p class="eyebrow">การเข้าถึง</p>
        <div class="toggle"><div class="tx"><b>ขนาดตัวอักษร</b><span>ทั้งแพลตฟอร์ม</span></div>${seg("fs", [[16, "ก"], [19, "ก+"], [22, "ก++"]], P.fs)}</div>
        <div class="toggle"><div class="tx"><b>คอนทราสต์สูง</b><span>พื้นขาว ตัวอักษรดำ ไม่มีเงา</span></div>${sw("hc", P.hc)}</div>
        <div class="toggle"><div class="tx"><b>อ่านออกเสียงอัตโนมัติ</b><span>อ่านสรุปเมื่อเส้นทางเปลี่ยน</span></div>${sw("voice", P.voice)}</div></div>
      <div class="card lift-2"><p class="eyebrow">การเดิน</p>
        <div class="toggle"><div class="tx"><b>ความเร็วเดิน</b><span>ส่งให้ระบบคิดเวลาเดินใหม่</span></div>${seg("sp", [["normal", "ปกติ"], ["slow", "ช้า"], ["vslow", "ช้ามาก"]], P.speed)}</div>
        <p class="small muted" style="margin:8px 0 0">ช้า = 0.8 ม./วินาที · ช้ามาก = 0.5 ม./วินาที (ค่าสมมติ)</p></div>
    </div>
    <div class="grid g-2" style="margin-top:18px">
      <div class="card lift-2"><p class="eyebrow">ข้อมูลและความเป็นส่วนตัว</p>
        <p style="margin:0 0 12px">รูปที่ส่งในหน้ารายงานถนนจะถูกส่งไปที่เซิร์ฟเวอร์ demo เพื่ออ่านภาพ บัญชี ค่าที่ตั้ง และความยินยอมของร้านเก็บในเบราว์เซอร์นี้</p>
        <button class="btn" id="wipe">ล้างข้อมูล demo ในเครื่องนี้</button></div>
      <div class="card lift-2"><p class="eyebrow">สถานะ AI ของระบบ</p>
        <ul class="list"><li><span>ผู้ช่วยข้อความ</span><span class="tag ${STATUS.assistant ? "ok" : "off"}">${STATUS.assistant ? "ต่อแล้ว" : "ไม่ได้ต่อ"}</span></li>
        <li><span>อ่านภาพ (Vision)</span><span class="tag ${STATUS.vision ? "ok" : "off"}">${STATUS.vision ? "ต่อแล้ว" : "ไม่ได้ต่อ"}</span></li></ul>
        <p class="small muted" style="margin:10px 0 0">${esc(STATUS.note)}</p></div>
    </div></div>`;
  $$("[data-fs]").forEach(b => b.onclick = () => { P.fs = +b.dataset.fs; applyPrefs(); pageAccount(v); });
  $$("[data-sp]").forEach(b => b.onclick = () => { P.speed = b.dataset.sp; applyPrefs(); pageAccount(v); toast("ความเร็วเดินใหม่จะใช้ในหน้าเส้นทาง"); });
  $("#hc").onchange = e => { P.hc = e.target.checked; applyPrefs(); };
  $("#voice").onchange = e => { P.voice = e.target.checked; applyPrefs(); };
  $("#out").onclick = logout;
  $("#wipe").onclick = () => { store.clear(); S.prefs = {fs: 16, hc: false, speed: "normal", voice: false}; S.consent = "not_requested"; S.user = null; applyPrefs(); toast("ล้างแล้ว"); location.hash = "#/login"; };
}

/* ---------- boot ---------- */
async function boot(){
  applyPrefs();
  MAP.init();
  try {
    const [pack, st] = await Promise.all([api.get("/api/pack"), api.get("/api/status")]);
    PACK = pack; STATUS = st.ai;
    NODE = Object.fromEntries(pack.nodes.map(n => [n.id, n])); EDGE = Object.fromEntries(pack.edges.map(e => [e.id, e])); POI = Object.fromEntries(pack.pois.map(p => [p.id, p]));
    const all = await Promise.all(HOURS.map(h => routesFor(h)));
    HOURS.forEach((h, i) => { SUN[h] = all[i].sun; });
    DATE = all[0].date; S.start = all[0].start.node; S.goal = all[0].goal.node;
  } catch (e) {
    $("#view").innerHTML = `<div class="page"><div class="card lift-2" style="max-width:560px"><h1 class="h2">เชื่อมต่อเซิร์ฟเวอร์ไม่ได้</h1><p class="muted">${esc(e.message)}</p><p class="small muted">เปิดเซิร์ฟเวอร์ด้วย <code>python serve.py</code> แล้วเข้า /app/ อีกครั้ง</p></div></div>`;
    return;
  }
  addEventListener("resize", () => { const d = $("#dial"); if (d) dialSVG(d, S.hour); });
  route();
}
boot();
