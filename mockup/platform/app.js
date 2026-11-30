/* Comfort Router platform mockup.
   Every number shown comes from window.BCR (snapshot.py output of the real demo API).
   Map: OpenStreetMap data through OpenFreeMap vector tiles, rendered with MapLibre GL.
   Nothing here talks to the backend; login and consent are local to this browser. */
"use strict";

const B = window.BCR;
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
  bridge: '<path d="M3 17h18M5 17v-5M19 17v-5M3 12h18M7 12V8h10v4"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 16v4h16v-4"/>',
  check: '<path d="M5 12l5 5 9-10"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  warn: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.5"/>',
  bench: '<path d="M4 10h16M5 14h14M7 14v5M17 14v5M6 10V6h12v4"/>',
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
  phone: '<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/>',
  survey: '<path d="M9 4h6v3H9z"/><path d="M7 5H5v16h14V5h-2"/><path d="M9 12l2 2 4-4"/>',
  chev: '<path d="M9 6l6 6-6 6"/>'
};
const ic = (n, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${I[n] || ""}</svg>`;
const PROFILE_IC = {auto: "sun", fastest: "arrow", day_comfort: "umbrella", night_experience: "lamp", step_free_gentle: "walk", step_free: "wheelchair", senior: "elder"};
const CAT_IC = {temple: "temple", shrine: "temple", market: "food", street_food: "food", cafe: "cup", drinks: "cup", heritage: "temple", photo_spot: "camera", transit: "train"};

/* ---------- lookups ---------- */
const NODE = Object.fromEntries(B.pack.nodes.map(n => [n.id, n]));
const EDGE = Object.fromEntries(B.pack.edges.map(e => [e.id, e]));
const POI = Object.fromEntries(B.pack.pois.map(p => [p.id, p]));
const HOURS = Object.keys(B.routes).map(Number).sort((a, b) => a - b);
const DATE = B.routes[HOURS[0]].date;
const ll = id => [NODE[id].lon, NODE[id].lat];
const phaseOf = mode => mode.includes("กลางวัน") ? "day" : mode.includes("เปลี่ยน") ? "dusk" : "night";
const shortName = s => { const m = String(s).match(/^(.*?)\s(ทางออก.*)$/); return m ? [m[1], m[2]] : [s, ""]; };
const dateTh = () => new Date(DATE + "T12:00:00Z").toLocaleDateString("th-TH", {weekday: "long", day: "numeric", month: "short"});

/* ---------- state ---------- */
const ROLES = {
  traveler: {th: "ผู้เดินทาง", name: "มะลิ ใจดี", init: "มล", home: "route", ic: "walk", desc: "วางเส้นทาง ทริป และส่งรายงานถนน"},
  merchant: {th: "ร้านค้า", name: "คาเฟ่ทรงวาด", init: "คท", home: "merchant", ic: "shop", desc: "ดูสถานะร้านแนะนำและให้ความยินยอม"},
  surveyor: {th: "ทีมสำรวจ", name: "ทีมสำรวจภาคสนาม", init: "สร", home: "report", ic: "survey", desc: "ส่งภาพถนนและดูข้อมูลเปิดที่ใช้อ้างอิง"},
  guest: {th: "ผู้เยี่ยมชม", name: "ผู้เยี่ยมชม", init: "ผช", home: "route", ic: "user", desc: ""}
};
const S = {
  user: store.get("user", null),
  hour: 14, profile: "auto",
  tour: {hour: 14, need: "none", interest: "all", replan: null},
  report: {fx: null, file: null, edge: "E-TNA-01", period: "night", submitted: false},
  prefs: Object.assign({fs: 16, hc: false, speed: "normal", voice: false, loc: false}, store.get("prefs", {})),
  consent: store.get("consent", "not_requested"),
  page: null
};
// review helpers: ?h=20 opens at 20:00, ?as=merchant opens signed in as that role (not saved)
const QS = new URLSearchParams(location.search), qh = +QS.get("h"), qas = QS.get("as");
if (HOURS.includes(qh)) S.hour = S.tour.hour = qh;
if (ROLES[qas] && !S.user) S.user = {role: qas, name: ROLES[qas].name};

/* ---------- light: card shadows follow the real sun ---------- */
const sunAt = h => B.routes[h].sun;
function applyLight(){
  const sun = sunAt(S.hour), ph = phaseOf(sun.mode), st = document.body.style;
  if (ph === "night"){ st.setProperty("--sx", "0px"); st.setProperty("--sy", "10px"); st.setProperty("--sb", "30px"); }
  else {
    const L = clamp(7 / Math.tan(rad(Math.max(sun.alt, 2))), 3, 22);
    st.setProperty("--sx", (-Math.sin(rad(sun.az)) * L).toFixed(1) + "px");
    st.setProperty("--sy", (Math.cos(rad(sun.az)) * L + 2).toFixed(1) + "px");
    st.setProperty("--sb", (L * 1.5 + 8).toFixed(0) + "px");
  }
  document.body.dataset.phase = ph; MAP.phase(ph);
  MAP.light(sun, ph);
  MAP.shadows();
  const tc = $("#timechip"); if (tc) tc.innerHTML = timeChip();
}
function applyPrefs(){
  document.documentElement.style.fontSize = S.prefs.fs + "px";
  document.body.dataset.contrast = S.prefs.hc ? "high" : "";
  store.set("prefs", S.prefs);
}

/* =====================================================================
   MAP (MapLibre + OpenFreeMap / OpenStreetMap)
   ===================================================================== */
const STYLE_URL = "https://tiles.openfreemap.org/styles/liberty";
const RASTER = {version: 8, sources: {osm: {type: "raster", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"], tileSize: 256, maxzoom: 19,
  attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}}, layers: [{id: "osm", type: "raster", source: "osm"}]};
const PAL = {
  day:   {route: "#C4432A", cas: "#FFFFFF", glow: "rgba(196,67,42,0)",   alt: "#1E1A15", altOp: .34, net: "#5A5146", netOp: .14, hl: "#C77700", tour: "#C4432A", shade: "#1C2742", shadeOp: .36},
  dusk:  {route: "#B8361E", cas: "#FFF4E6", glow: "rgba(255,140,60,.25)", alt: "#2A1E14", altOp: .34, net: "#5A4636", netOp: .14, hl: "#B86A00", tour: "#B8361E", shade: "#33284A", shadeOp: .38},
  night: {route: "#FF7A4F", cas: "#0B0E15", glow: "rgba(255,122,79,.6)", alt: "#EDE7DB", altOp: .38, net: "#C9C1B2", netOp: .22, hl: "#F2A33A", tour: "#FF7A4F", shade: "#000", shadeOp: 0}
};
const MAP = {
  m: null, ready: false, vector: false, orig: null, cur: "day", applied: "day", markers: [], spin: 0, fitKey: "", pending: null,
  async init(){
    if (!window.maplibregl){ return this.fail("โหลดตัวแสดงแผนที่ไม่ได้ ต้องต่ออินเทอร์เน็ตเพื่อดึงแผนที่ OpenStreetMap"); }
    let style = RASTER;
    try {
      const r = await fetch(STYLE_URL, {signal: AbortSignal.timeout(8000)});
      if (!r.ok) throw 0; style = await r.json(); this.vector = true;
    } catch { this.vector = false; }
    const m = this.m = new maplibregl.Map({container: "map", style, center: [100.5143, 13.7388], zoom: 16, pitch: 56, bearing: -28,
      maxPitch: 70, attributionControl: false, antialias: true, dragRotate: true});
    m.addControl(new maplibregl.NavigationControl({visualizePitch: true}), "bottom-right");
    m.addControl(new maplibregl.AttributionControl({compact: false,
      customAttribution: "ข้อมูลเส้นทาง: Comfort Router demo (พิกัด schematic)"}), "bottom-right");
    m.on("error", e => { if (!this.ready && this.vector && /style|source/i.test(String(e?.error?.message))){ console.warn(e.error); } });
    m.on("load", () => {
      this.setup(); this.ready = true;
      this.phase(document.body.dataset.phase); this.light(sunAt(S.hour), document.body.dataset.phase);
      if (this.pending) this.pending(); this.shadows();
    });
    const sched = () => { clearTimeout(this.st); this.st = setTimeout(() => this.shadows(), 180); };
    m.on("moveend", sched);
    m.on("sourcedata", e => { if (e.sourceId === "openmaptiles" && e.isSourceLoaded) sched(); });
  },
  fail(msg){
    const d = document.createElement("div"); d.className = "maperr lift-2"; d.innerHTML = `<b>แผนที่ยังไม่แสดง</b><br>${esc(msg)}`; document.body.appendChild(d);
  },
  setup(){
    const m = this.m, layers = m.getStyle().layers;
    const firstSym = (layers.find(l => l.type === "symbol") || {}).id;
    const ground = m.getLayer("building") ? "building" : firstSym;
    // Thai first for labels when OSM has it
    for (const l of layers) if (l.type === "symbol" && l.layout && l.layout["text-field"] && /name/.test(JSON.stringify(l.layout["text-field"]))){
      try { m.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", "name:th"], ["get", "name"], ["get", "name:latin"]]); } catch {}
    }
    if (m.getLayer("building-3d")){
      m.setPaintProperty("building-3d", "fill-extrusion-opacity", .92);
      m.setPaintProperty("building-3d", "fill-extrusion-vertical-gradient", true);
    }
    const fc = () => ({type: "FeatureCollection", features: []});
    for (const id of ["shadows", "net", "alt", "route", "hl", "pts"]) m.addSource(id, {type: "geojson", data: fc()});
    m.addLayer({id: "shadows", type: "fill", source: "shadows", paint: {"fill-color": PAL.day.shade, "fill-opacity": PAL.day.shadeOp, "fill-antialias": false}}, ground);
    m.addLayer({id: "net", type: "line", source: "net", layout: {"line-cap": "round"}, paint: {"line-color": PAL.day.net, "line-opacity": PAL.day.netOp, "line-width": ["interpolate", ["linear"], ["zoom"], 14, 1, 17, 3]}});
    m.addLayer({id: "alt", type: "line", source: "alt", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": PAL.day.alt, "line-opacity": PAL.day.altOp, "line-width": 2.5, "line-dasharray": [0.6, 2.2]}});
    m.addLayer({id: "route-glow", type: "line", source: "route", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": PAL.day.glow, "line-width": 22, "line-blur": 12}});
    m.addLayer({id: "route-case", type: "line", source: "route", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": PAL.day.cas, "line-width": ["interpolate", ["linear"], ["zoom"], 14, 6, 17, 13]}});
    m.addLayer({id: "route-line", type: "line", source: "route", layout: {"line-cap": "round", "line-join": "round"}, paint: {"line-color": PAL.day.route, "line-width": ["interpolate", ["linear"], ["zoom"], 14, 3, 17, 7]}});
    m.addLayer({id: "hl", type: "line", source: "hl", layout: {"line-cap": "butt", "line-join": "round"}, paint: {"line-color": PAL.day.hl, "line-width": ["interpolate", ["linear"], ["zoom"], 14, 5, 17, 11], "line-dasharray": [1.2, 0.8]}});
    m.addLayer({id: "pts", type: "circle", source: "pts", paint: {"circle-radius": 5, "circle-color": ["get", "c"], "circle-stroke-color": "#fff", "circle-stroke-width": 2}});
  },
  /* repaint the base style for day / dusk / night without swapping styles */
  phase(ph){
    this.cur = ph; if (!this.ready || this.applied === ph) return;
    const m = this.m, layers = m.getStyle().layers;
    if (!this.orig){
      this.orig = {};
      for (const l of layers){
        const keys = {background: ["background-color"], fill: ["fill-color"], line: ["line-color"], "fill-extrusion": ["fill-extrusion-color"],
          symbol: ["text-color", "text-halo-color"], raster: ["raster-brightness-max", "raster-saturation"], hillshade: ["hillshade-shadow-color"]}[l.type] || [];
        this.orig[l.id] = Object.fromEntries(keys.map(k => [k, m.getPaintProperty(l.id, k)]));
      }
    }
    const NIGHT = (l) => {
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
      if (["shadows", "net", "alt", "route-glow", "route-case", "route-line", "hl", "pts"].includes(l.id)) continue;
      const props = ph === "night" ? NIGHT(l) : this.orig[l.id] || {};
      for (const k in props){ if (props[k] !== undefined) try { m.setPaintProperty(l.id, k, props[k]); } catch {} }
    }
    const p = PAL[ph];
    m.setPaintProperty("shadows", "fill-color", p.shade); m.setPaintProperty("shadows", "fill-opacity", p.shadeOp);
    m.setPaintProperty("net", "line-color", p.net); m.setPaintProperty("net", "line-opacity", p.netOp);
    m.setPaintProperty("alt", "line-color", p.alt); m.setPaintProperty("alt", "line-opacity", p.altOp);
    m.setPaintProperty("route-glow", "line-color", p.glow); m.setPaintProperty("route-case", "line-color", p.cas);
    m.setPaintProperty("route-line", "line-color", p.route); m.setPaintProperty("hl", "line-color", p.hl);
    this.applied = ph;
  },
  light(sun, ph){
    if (!this.ready) return;
    const polar = ph === "night" ? 40 : clamp(90 - sun.alt, 12, 86);
    const color = {day: "#FFF7E8", dusk: "#FFC08A", night: "#8C9AD0"}[ph], intensity = {day: .42, dusk: .55, night: .2}[ph];
    try { this.m.setLight({anchor: "map", position: [1.5, sun.az, polar], color, intensity}); } catch {}
  },
  /* ground shadows of real OSM buildings, cast from the demo's sun position */
  shadows(){
    if (!this.ready || !this.vector) return;
    const src = this.m.getSource("shadows"), sun = sunAt(S.hour);
    if (sun.alt <= 1 || this.m.getZoom() < 14.5){ src.setData({type: "FeatureCollection", features: []}); return; }
    let feats; try { feats = this.m.querySourceFeatures("openmaptiles", {sourceLayer: "building"}); } catch { return; }
    const t = Math.tan(rad(sun.alt)), sx = -Math.sin(rad(sun.az)), sy = -Math.cos(rad(sun.az));
    const out = [], seen = new Set();
    for (const f of feats){
      if (out.length > 6000) break;
      const g = f.geometry, h = +(f.properties.render_height || f.properties.height || 9);
      const L = Math.min(h / t, 220), polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
      for (const poly of polys){
        const ring = poly[0]; if (!ring || ring.length < 3) continue;
        const key = ring[0][0].toFixed(6) + "," + ring[0][1].toFixed(6) + "," + ring.length;
        if (seen.has(key)) continue; seen.add(key);
        const lat = ring[0][1], dLon = sx * L / (111320 * Math.cos(rad(lat))), dLat = sy * L / 110540;
        const pts = ring.concat(ring.map(([x, y]) => [x + dLon, y + dLat]));
        out.push({type: "Feature", properties: {}, geometry: {type: "Polygon", coordinates: [hull(pts)]}});
      }
    }
    src.setData({type: "FeatureCollection", features: out});
  },
  set(id, features){ if (this.ready) this.m.getSource(id).setData({type: "FeatureCollection", features}); },
  clear(){ for (const id of ["net", "alt", "route", "hl", "pts"]) this.set(id, []); this.markers.forEach(mk => mk.remove()); this.markers = []; },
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
  scene(fn){ this.pending = () => { this.clear(); fn(); }; if (this.ready) this.pending(); },
  startSpin(){
    cancelAnimationFrame(this.spin);
    const step = () => { if (this.ready && !this.m.isMoving()) this.m.setBearing(this.m.getBearing() + 0.025); this.spin = requestAnimationFrame(step); };
    this.spin = requestAnimationFrame(step);
  },
  stopSpin(){ cancelAnimationFrame(this.spin); this.spin = 0; }
};
function hull(P){
  const p = P.map(x => [x[0], x[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const q of p){ while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (let i = p.length - 1; i >= 0; i--){ const q = p[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  const h = lo.slice(0, -1).concat(up.slice(0, -1)); h.push(h[0]); return h;
}
const line = (coords, props = {}) => ({type: "Feature", properties: props, geometry: {type: "LineString", coordinates: coords}});
const edgeLine = id => { const e = EDGE[id]; return line([ll(e.from), ll(e.to)]); };
const netFeatures = () => B.pack.edges.map(e => edgeLine(e.id));

/* =====================================================================
   SHELL: nav, menus, router
   ===================================================================== */
const NAV = [
  {id: "route", th: "เส้นทาง", ic: "route"},
  {id: "tour", th: "ทริปเที่ยว", ic: "tour"},
  {id: "report", th: "รายงานถนน", ic: "camera"},
  {id: "data", th: "ข้อมูลเปิด", ic: "data"},
  {id: "merchant", th: "ร้านของฉัน", ic: "shop", role: "merchant"}
];
function timeChip(){
  const sun = sunAt(S.hour), ph = phaseOf(sun.mode);
  const g = ph === "night" ? '<circle cx="12" cy="12" r="7" fill="#F3E6C8"/><circle cx="15" cy="9.5" r="6" fill="var(--raised)"/>'
    : `<circle cx="12" cy="12" r="6" fill="var(--sun)"/>${ph === "dusk" ? '<rect x="2" y="13" width="20" height="9" fill="var(--raised)"/><path d="M3 13h18" stroke="var(--line-2)"/>' : ""}`;
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${g}</svg><span class="num"><b>${pad2(S.hour)}:00</b> · ${esc(sun.mode)}</span>`;
}
function renderNav(){
  const nav = $("#nav"), u = S.user, R = ROLES[u.role];
  const ai = B.status.assistant || B.status.vision;
  nav.innerHTML = `
    <button class="iconbtn burger" id="burger" aria-label="เมนู" aria-expanded="false">${ic("menu")}</button>
    <a class="brand" href="#/${R.home}">${logo()}<b>Comfort Router</b></a>
    <nav class="navlinks" id="navlinks" aria-label="เมนูหลัก">
      ${NAV.filter(n => !n.role || n.role === u.role).map(n => `<a href="#/${n.id}" data-nav="${n.id}">${ic(n.ic)}<span>${n.th}</span></a>`).join("")}
    </nav>
    <div class="navright">
      <span class="aibadge ${ai ? "live" : ""}" title="${esc(B.status.note)}"><i></i><span>${ai ? "AI จริง" : "โหมดสำรอง · ไม่ได้เรียก AI"}</span></span>
      <button class="timechip" id="timechip" aria-label="เวลาที่ใช้คำนวณ เปลี่ยนได้ในหน้าเส้นทาง">${timeChip()}</button>
      <button class="iconbtn" id="bellBtn" aria-label="การแจ้งเตือน" aria-expanded="false">${ic("bell")}<span class="dot"></span></button>
      <button class="avatar" id="meBtn" aria-label="บัญชี ${esc(u.name)}" aria-expanded="false">
        <span class="face">${esc(R.init)}</span><span class="who"><b>${esc(u.name)}</b><span>${esc(R.th)} · demo</span></span>
      </button>
    </div>`;
  $("#burger").onclick = e => { const o = $("#navlinks").classList.toggle("open"); e.currentTarget.setAttribute("aria-expanded", o); };
  $("#timechip").onclick = () => { location.hash = "#/route"; setTimeout(() => $("#hour")?.focus(), 60); };
  $("#bellBtn").onclick = e => toggleMenu("bell", e.currentTarget);
  $("#meBtn").onclick = e => toggleMenu("me", e.currentTarget);
}
function logo(){
  return '<svg viewBox="0 0 34 34" aria-hidden="true"><circle cx="17" cy="17" r="15" fill="#F0B13C"/><path d="M17 2a15 15 0 0 1 0 30z" fill="#34415A"/><circle cx="17" cy="17" r="15" fill="none" stroke="rgba(0,0,0,.15)"/></svg>';
}
function toggleMenu(which, btn){
  const host = $("#menus"), open = host.dataset.open === which;
  host.innerHTML = ""; host.dataset.open = ""; $$("#nav [aria-expanded]").forEach(b => b.id !== "burger" && b.setAttribute("aria-expanded", "false"));
  if (open) return;
  host.dataset.open = which; btn.setAttribute("aria-expanded", "true");
  const u = S.user, R = ROLES[u.role];
  if (which === "me"){
    host.innerHTML = `<div class="menu lift-2" role="menu">
      <div class="mh"><b>${esc(u.name)}</b><span class="small muted">${esc(R.th)}${u.phone ? " · " + esc(u.phone) : ""} · บัญชี demo</span></div>
      <a href="#/account" role="menuitem">${ic("user")}บัญชีและการตั้งค่า</a>
      <a href="#/account" role="menuitem" data-jump="a11y">${ic("a11y")}การเข้าถึง (ขนาดตัวอักษร คอนทราสต์)</a>
      <hr>
      ${Object.entries(ROLES).filter(([k]) => k !== "guest" && k !== u.role).map(([k, r]) => `<button class="mi" role="menuitem" data-role="${k}">${ic(r.ic)}สลับเป็น${r.th} (demo)</button>`).join("")}
      <hr>
      <button class="mi" role="menuitem" id="logout">${ic("logout")}ออกจากระบบ</button></div>`;
    $$("[data-role]", host).forEach(b => b.onclick = () => login(b.dataset.role));
    $("#logout").onclick = logout;
  } else {
    const p14 = B.places[S.hour] || [];
    const soon = p14.filter(p => p.status === "open" && p.next_change && p.next_change.in_min <= 180 && p.category !== "transit").slice(0, 1)[0];
    const items = [
      soon && [`${soon.name_th} ปิด ${soon.next_change.time}`, `อีก ${soon.next_change.in_min} นาที · เวลาเปิดจำลอง`],
      ["ตรอกตลาดน้อยมีรายงานว่ามืดตอนกลางคืน", "ตัวอย่างจำลอง · เส้นทางกลางคืนเลี่ยงช่วงนี้แล้ว"],
      ["ข้อมูลทางเท้าทั้งหมดยังเป็นค่าประมาณ", "ยังไม่ได้ลงสำรวจภาคสนาม"]
    ].filter(Boolean);
    host.innerHTML = `<div class="menu notif lift-2"><div class="mh"><b>การแจ้งเตือน</b><span class="small muted">ตัวอย่างในต้นแบบ</span></div>
      <ul>${items.map(([a, b]) => `<li>${esc(a)}<small>${esc(b)}</small></li>`).join("")}</ul></div>`;
  }
  $$("a", host).forEach(a => a.addEventListener("click", () => { host.innerHTML = ""; host.dataset.open = ""; if (a.dataset.jump) setTimeout(() => $("#" + a.dataset.jump)?.scrollIntoView({behavior: "smooth"}), 80); }));
}
document.addEventListener("click", e => {
  const host = $("#menus"); if (!host.dataset.open) return;
  if (!e.target.closest(".menu") && !e.target.closest("#meBtn") && !e.target.closest("#bellBtn")){ host.innerHTML = ""; host.dataset.open = ""; }
});
document.addEventListener("keydown", e => { if (e.key === "Escape" && $("#menus").dataset.open){ $("#menus").innerHTML = ""; $("#menus").dataset.open = ""; } });

function login(role, extra = {}){
  const R = ROLES[role];
  S.user = Object.assign({role, name: R.name}, extra); store.set("user", S.user);
  $("#menus").innerHTML = ""; $("#menus").dataset.open = "";
  if (location.hash === "#/" + R.home) route(); else location.hash = "#/" + R.home;
  toast(`เข้าสู่ระบบแบบ demo เป็น${R.th}`);
}
function logout(){ S.user = null; store.set("user", null); $("#menus").innerHTML = ""; location.hash = "#/login"; }

const PAGES = {login: pageLogin, route: pageRoute, tour: pageTour, report: pageReport, data: pageData, merchant: pageMerchant, account: pageAccount};
function route(){
  let id = (location.hash.match(/^#\/(\w+)/) || [])[1] || "";
  if (!S.user) id = "login"; else if (!PAGES[id] || id === "login") id = ROLES[S.user.role].home;
  if (("#/" + id) !== location.hash){ history.replaceState(null, "", location.pathname + location.search + "#/" + id); }
  S.page = id;
  const v = $("#view"), isLogin = id === "login", noMap = id === "merchant" || id === "account";
  $("#nav").hidden = isLogin; $("#veil").hidden = !isLogin;
  $("#mapwrap").style.visibility = noMap ? "hidden" : "visible";
  if (!isLogin){ renderNav(); $$("#navlinks a").forEach(a => a.dataset.nav === id ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")); }
  MAP.fitKey = ""; MAP.stopSpin();
  v.innerHTML = ""; PAGES[id](v);
  applyLight();
  document.title = (isLogin ? "เข้าสู่ระบบ" : (NAV.find(n => n.id === id) || {th: "บัญชี"}).th) + " · Comfort Router";
  v.focus({preventScroll: true});
}
addEventListener("hashchange", route);

function toast(msg){ const t = $("#toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 2800); }
function speak(text){
  if (!("speechSynthesis" in window)) return toast("เบราว์เซอร์นี้อ่านออกเสียงไม่ได้");
  speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = "th-TH"; u.rate = .95; speechSynthesis.speak(u);
}

/* =====================================================================
   LOGIN
   ===================================================================== */
function pageLogin(v){
  const r = B.routes[S.hour].routes[0];
  v.innerHTML = `<div class="login">
    <section class="hero">
      <div class="brand">${logo()}<b>Comfort Router</b></div>
      <h1>เดินจากรถไฟฟ้าถึงร้าน โดยเลือกฝั่งที่มีร่ม</h1>
      <p>ระบบคำนวณเงาตึกจากตำแหน่งดวงอาทิตย์ทุกชั่วโมง แล้วเลือกทางเดินที่ร่ม สว่าง หรือไม่มีขั้นบันได ตามคนที่เดินด้วย</p>
      <div class="facts">
        <span class="lift num">${r.length_m.toFixed(0)} ม. · ${Math.round(r.duration_min)} นาที จาก MRT วัดมังกร</span>
        <span class="lift num">ร่มเงา ${r.scores.shade}/100 ตอน ${pad2(S.hour)}:00</span>
        <span class="lift">พื้นที่นำร่อง เยาวราช ถึง ตลาดน้อย</span>
      </div>
    </section>
    <section class="auth lift-2" aria-labelledby="authH">
      <h2 id="authH">เข้าสู่ระบบ</h2>
      <p class="small muted" style="margin:0 0 18px">บัญชีทดลองสำหรับดูต้นแบบ ไม่มีการส่ง SMS และไม่เก็บข้อมูลออกนอกเครื่องนี้</p>
      <form id="phoneForm" autocomplete="off">
        <label class="field"><span>เบอร์โทรศัพท์</span>
          <input class="input num" id="phone" inputmode="tel" placeholder="08x-xxx-xxxx" maxlength="12" required></label>
        <div id="otpBox" hidden style="margin-top:14px">
          <span class="small" style="display:block;font-weight:600;margin-bottom:6px">รหัส 6 หลัก</span>
          <div class="otp">${Array.from({length: 6}, (_, i) => `<input class="input num" inputmode="numeric" maxlength="1" aria-label="รหัสหลักที่ ${i + 1}">`).join("")}</div>
          <p class="small muted" style="margin:8px 0 0">โหมด demo ใส่ตัวเลขอะไรก็ได้ 6 หลัก</p>
        </div>
        <button class="btn primary lg block" id="phoneBtn" style="margin-top:14px">ขอรหัสยืนยัน</button>
      </form>
      <div class="or">หรือเข้าด้วยบัญชีตัวอย่าง</div>
      <div class="roles">
        ${["traveler", "merchant", "surveyor"].map(k => { const R = ROLES[k]; return `<button class="role" data-role="${k}">
          <span class="ic">${ic(R.ic)}</span><span><b>${R.th}</b><span>${R.desc}</span></span>${ic("chev", "arr")}</button>`; }).join("")}
      </div>
      <button class="btn quiet block" id="guest" style="margin-top:12px">ลองใช้โดยไม่ลงชื่อ</button>
    </section></div>`;
  const form = $("#phoneForm"), otp = $$(".otp input");
  $("#phone").addEventListener("input", e => { const d = e.target.value.replace(/\D/g, "").slice(0, 10); e.target.value = d.replace(/^(\d{3})(\d{0,3})(\d{0,4}).*/, (m, a, b, c) => [a, b, c].filter(Boolean).join("-")); });
  otp.forEach((el, i) => {
    el.addEventListener("input", () => { el.value = el.value.replace(/\D/g, ""); if (el.value && otp[i + 1]) otp[i + 1].focus(); });
    el.addEventListener("keydown", e => { if (e.key === "Backspace" && !el.value && otp[i - 1]) otp[i - 1].focus(); });
  });
  form.onsubmit = e => {
    e.preventDefault();
    const ph = $("#phone").value.replace(/\D/g, "");
    if (!/^0\d{8,9}$/.test(ph)) return toast("ใส่เบอร์โทร 9-10 หลัก ขึ้นต้นด้วย 0");
    if ($("#otpBox").hidden){ $("#otpBox").hidden = false; $("#phoneBtn").textContent = "ยืนยันและเข้าสู่ระบบ"; otp[0].focus(); return; }
    if (otp.map(o => o.value).join("").length !== 6) return toast("ใส่รหัสให้ครบ 6 หลัก");
    login("traveler", {phone: ph.replace(/^(\d{3})\d+(\d{2})$/, "$1-xxx-xx$2")});
  };
  $$(".role").forEach(b => b.onclick = () => login(b.dataset.role));
  $("#guest").onclick = () => login("guest");
  MAP.scene(() => {
    MAP.set("route", [line(r.nodes.map(ll))]); MAP.set("net", netFeatures());
    MAP.marker(ll(r.nodes[0]), `<div class="puck">${ic("train")}</div>`, "start");
    MAP.marker(ll(r.nodes.at(-1)), `<div class="puck">${ic("cup")}</div>`, "goal");
    const mobile = innerWidth < 900;
    MAP.m.jumpTo({center: [100.5152, 13.7387], zoom: mobile ? 15.6 : 16.3, pitch: 60, bearing: -40});
    if (!mobile) MAP.m.setPadding({left: Math.min(innerWidth * .35, 520), right: 470, top: 0, bottom: 0});
    MAP.startSpin();
  });
}

/* =====================================================================
   ROUTE
   ===================================================================== */
const SC_LABEL = {shade: "ร่มเงา", walkability: "ความน่าเดิน", lighting: "แสงสว่าง", activity: "กิจกรรม", obstruction: "ความโปร่งของทาง"};
function routeGroups(rs){
  const out = [];
  for (const r of rs){
    const key = r.status === "blocked" ? "blocked:" + r.profile : r.nodes.join(">");
    let g = out.find(x => x.key === key); if (!g){ g = {key, routes: []}; out.push(g); } g.routes.push(r);
  }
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
  if (sun.alt > 0){
    const L = clamp(8 / Math.tan(rad(sun.alt)), 4, 22);
    s += `<line x1="0" y1="0" x2="${-x * L}" y2="${-y * L}" stroke="var(--shade-ink)" stroke-width="5" stroke-linecap="round" opacity=".55"/><rect x="-3.5" y="-3.5" width="7" height="7" rx="1.5" fill="var(--ink)"/>
      <circle cx="${x * 26}" cy="${y * 26}" r="6" fill="var(--sun)" stroke="var(--raised)" stroke-width="2"/>`;
  } else s += '<circle r="7" fill="#F3E6C8"/><circle cx="3.5" cy="-2.5" r="6" fill="var(--sunk)"/>';
  return s + "</svg>";
}
function sunText(sun){
  const ph = phaseOf(sun.mode);
  return sun.alt > 0
    ? [`แดดมาจากทิศ${DIR[Math.round(sun.az / 45) % 8]}`, `${ph === "dusk" ? "แดดเฉียงต่ำ ตึกบังได้มาก · " : ""}สูง ${Math.round(sun.alt)}° เหนือขอบฟ้า`]
    : ["ดวงอาทิตย์ตกแล้ว", "เลือกทางที่มีไฟถนนและมีคนเดินแทนทางร่ม"];
}
function dialSVG(el, hour){
  const w = el.clientWidth || 390, H = 74, hz = 50, th = 12;
  const X = h => th + (w - 2 * th) * (h - HOURS[0]) / (HOURS.at(-1) - HOURS[0]), Y = a => clamp(hz - a * .78, 5, H - 4);
  const pts = HOURS.map(h => [X(h), Y(sunAt(h).alt)]), d = "M" + pts.map(p => p.map(n => n.toFixed(1)).join(" ")).join("L");
  const sun = sunAt(hour), cx = X(hour), cy = Y(sun.alt);
  el.setAttribute("viewBox", `0 0 ${w} ${H}`);
  el.innerHTML = `<defs><clipPath id="ab"><rect width="${w}" height="${hz}"/></clipPath><clipPath id="be"><rect y="${hz}" width="${w}" height="${H}"/></clipPath></defs>
    <path d="${d}L${X(HOURS.at(-1))} ${hz}L${X(HOURS[0])} ${hz}Z" fill="var(--sun)" opacity=".14" clip-path="url(#ab)"/>
    <line x1="0" x2="${w}" y1="${hz}" y2="${hz}" stroke="var(--line-2)" stroke-dasharray="3 4"/>
    <path d="${d}" fill="none" stroke="var(--shade-ink)" stroke-width="2" stroke-dasharray="2 4" opacity=".7" clip-path="url(#be)"/>
    <path d="${d}" fill="none" stroke="var(--sun)" stroke-width="2.5" clip-path="url(#ab)"/>
    <text x="${w - 2}" y="${hz - 5}" text-anchor="end" font-size="10" fill="var(--muted)" font-family="var(--font)">ขอบฟ้า</text>
    <line x1="${cx}" x2="${cx}" y1="${cy}" y2="${H}" stroke="var(--ink)" opacity=".25"/>
    ${sun.alt > 0 ? `<circle cx="${cx}" cy="${cy}" r="13" fill="var(--sun)" opacity=".22"/><circle cx="${cx}" cy="${cy}" r="7" fill="var(--sun)" stroke="var(--raised)" stroke-width="2"/>`
      : `<circle cx="${cx}" cy="${cy}" r="6" fill="var(--shade-ink)" stroke="var(--raised)" stroke-width="2"/>`}`;
}
function placesOn(nodes, hour){
  const set = new Set(nodes);
  return (B.places[hour] || []).filter(p => p.category !== "transit" && set.has(p.node));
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
  <div class="floater lift mapnote">แผนที่ฐาน OpenStreetMap ผ่าน OpenFreeMap · เงาอาคารคำนวณในเบราว์เซอร์จากความสูงอาคารใน OSM · เส้นทางลากตามพิกัด schematic ของ demo จึงยังไม่ทับแนวถนนจริงทุกช่วง</div>`;
  $("#goBtn").onclick = () => toast("ต้นแบบ: ยังไม่มีโหมดนำทางทีละขั้น");
  $("#sayBtn").onclick = () => { const r = curRoute(); speak(`${headline(r, phaseOf(sunAt(S.hour).mode))}. ใช้เวลา ${Math.round(r.duration_min)} นาที. ผ่าน ${r.streets.join(" แล้ว ")}`); };
  $("#shareBtn").onclick = async () => {
    const r = curRoute(), t = `${pad2(S.hour)}:00 ${r.label_th}: ${r.streets.join(" → ")} (${Math.round(r.duration_min)} นาที, ${Math.round(r.length_m)} ม.)`;
    try { await navigator.clipboard.writeText(t); toast("คัดลอกแล้ว"); } catch { toast(t); }
  };
  renderRoute();
}
function curRoute(){
  const rs = B.routes[S.hour].routes;
  return rs.find(r => r.profile === S.profile) || rs[0];
}
function renderRoute(){
  const box = $("#rs"); if (!box) return;
  const H = B.routes[S.hour], sun = H.sun, ph = phaseOf(sun.mode), r = curRoute();
  const fastest = H.routes.find(x => x.profile === "fastest"), groups = routeGroups(H.routes);
  const A = NODE[H.routes[0].nodes[0]], Z = NODE[H.routes[0].nodes.at(-1)], [an, as] = shortName(A.name_th);
  const ok = r.status !== "blocked";
  const rest = new Set(ok ? r.rest_points.edge_ids : []), rough = new Set(r.rough || []);
  const sp = (H.sponsored || []).find(s => ok && r.nodes.includes(s.poi_node));
  const places = ok ? placesOn(r.nodes, S.hour) : [];
  const keyScore = ph === "night" ? "lighting" : "shade";
  box.innerHTML = `
    <div class="sec">
      <div class="trip">
        <span class="d"></span><div class="pl">${esc(an)}<small>${esc(as || "ต้นทาง")}</small></div>
        <button class="iconbtn swap" aria-label="สลับต้นทางปลายทาง (ยังไม่มีในต้นแบบ)" id="swapBtn">${ic("swap")}</button>
        <span class="rail"></span><span></span>
        <span class="d g"></span><div class="pl">${esc(Z.name_th)}<small>จุดหมาย</small></div>
      </div>
    </div>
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
    </div>
    <div class="sec">
      <p class="eyebrow">เลือกเส้นทาง</p>
      <div class="opts" role="radiogroup" aria-label="เส้นทาง">${groups.map(g => optHTML(g, r, fastest, H.rec, keyScore)).join("")}</div>
    </div>
    ${ok && (r.impact_th || r.rough.length) ? `<div class="sec">
      ${r.impact_th ? `<div class="callout"><b>${ic("wheelchair")} ${esc(r.label_th)}</b>${esc(r.impact_th)}</div>` : ""}
      ${r.rough.length ? `<div class="callout warn" style="margin-top:8px"><b>${ic("warn")} ระวัง ${r.rough.length} ช่วง</b>${r.rough.map(id => esc(EDGE[id].street_th) + (EDGE[id].access.has_steps ? " มีขั้นบันได" : " ทางขรุขระหรือมีของกีดขวาง")).join(" · ")} <span class="tag">ข้อมูลจำลอง</span></div>` : ""}
    </div>` : ""}
    ${ok ? `<div class="sec">
      <p class="eyebrow">คะแนนความสบาย <span class="tag">ข้อมูลจำลอง</span></p>
      <div class="score"><div class="big num">${r.comfort_score}<small>จาก 100</small></div>
        <div class="bars num">${Object.entries(r.scores).map(([k, val]) => `<span>${SC_LABEL[k] || k}</span><span class="t"><i style="width:${val}%"></i></span><span class="v">${val}</span>`).join("")}</div></div>
      <p style="margin:12px 0 0;font-size:.88rem;color:var(--ink-2)">${esc(r.reason)}</p>
      <div class="streets">${r.streets.map(s => `<span>${esc(s)}</span>`).join("<i class='muted'>→</i>")}</div>
    </div>` : ""}
    ${sp ? `<div class="sec">
      <p class="eyebrow">ร้านระหว่างทาง ${S.consent === "granted" ? '<span class="tag">Sponsored</span>' : ""}</p>
      <div class="spon lift"><span class="ic">${ic("cup")}</span><div><b>${esc(sp.display_name)}</b>
        <div class="small muted">${esc(sp.user_facing_text)} · เพิ่ม ${sp.added_min} นาที</div>
        ${S.consent !== "granted" ? '<div class="small muted" style="margin-top:4px">ยังไม่ขึ้นป้าย Sponsored เพราะร้านยังไม่ได้ให้ความยินยอม</div>' : ""}</div></div>
    </div>` : ""}
    ${places.length ? `<div class="sec"><p class="eyebrow">ผ่านระหว่างทาง <span class="tag">เวลาเปิดจำลอง</span></p>
      <ul class="list">${places.map(p => { const [c, t] = placeStatus(p); return `<li><span>${esc(p.name_th)}</span><span class="tag ${c}">${esc(t)}</span></li>`; }).join("")}</ul></div>` : ""}
    ${r.assistant ? `<div class="sec"><p class="eyebrow">คำอธิบาย <span class="tag ai">${r.assistant.source === "llm" ? "เขียนโดย AI" : "ข้อความจาก template ไม่ได้เรียก AI"}</span></p>
      <p style="margin:0;font-size:.88rem;color:var(--ink-2)">${esc(r.assistant.explanation)}</p>
      ${(r.assistant.caveats || []).length ? `<ul class="caveats" style="margin-top:10px">${r.assistant.caveats.map(c => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</div>` : ""}
    <div class="sec"><p class="small muted" style="margin:0">${esc((r.notes || []).join(" · "))}</p></div>`;

  dialSVG($("#dial"), S.hour);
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
  $("#swapBtn").onclick = () => toast("ต้นแบบนี้มีข้อมูลขาไป MRT วัดมังกร → Coffee Talad Noi เท่านั้น");
  $$('input[name="route"]').forEach(i => i.onchange = () => { S.profile = i.value; renderRoute(); });
  const [t1, t2] = sunText(sun);
  $("#sunpill").innerHTML = `${compassSVG(sun)}<div><b>${t1}</b><span>${t2}</span></div>`;

  MAP.scene(() => {
    MAP.m.setPadding({left: 0, right: 0, top: 0, bottom: 0});
    MAP.set("net", netFeatures());
    MAP.set("alt", groups.filter(g => !g.key.startsWith("blocked") && g.key !== (ok ? r.nodes.join(">") : "")).map(g => line(g.routes[0].nodes.map(ll))));
    if (ok){
      MAP.set("route", [line(r.nodes.map(ll))]);
      MAP.set("hl", r.rough.map(edgeLine));
    } else MAP.set("hl", (r.blocking_edges || []).map(b => edgeLine(b.edge_id)));
    const first = H.routes[0];
    MAP.marker(ll(first.nodes[0]), `<div class="puck">${ic("train")}</div><div class="lab">${esc(an)}</div>`, "start");
    MAP.marker(ll(first.nodes.at(-1)), `<div class="puck">${ic("cup")}</div><div class="lab">${esc(Z.name_th)}</div>`, "goal");
    if (sp) MAP.marker(ll(sp.poi_node), `<div class="puck">${ic("cup")}</div>`, "small");
    for (const id of ok ? r.rough : []) { const e = EDGE[id]; MAP.marker([(NODE[e.from].lon + NODE[e.to].lon) / 2, (NODE[e.from].lat + NODE[e.to].lat) / 2], `<div class="puck" style="color:var(--warn)">${ic("warn")}</div>`, "small"); }
    MAP.fit(first.nodes.map(ll), "route");
  });
}
function optHTML(g, sel, fastest, rec, key){
  const lead = g.routes[0], checked = g.routes.includes(sel), has = p => g.routes.some(x => x.profile === p);
  if (lead.status === "blocked") return `<div class="opt blocked"><span class="ic">${ic(PROFILE_IC[lead.profile])}</span><span><span class="nm">${esc(lead.label_th)}</span><span class="meta">${esc(lead.message_th)}</span></span><span></span></div>`;
  let meta;
  if (has("fastest")) meta = "ทางสั้นที่สุด" + (lead.step_edges_on_route.length ? ` · มีขั้นบันได ${lead.step_edges_on_route.length} จุด` : "");
  else {
    const dm = lead.duration_min - fastest.duration_min, dv = lead.scores[key] - fastest.scores[key];
    meta = (dm < .5 ? "แทบไม่เพิ่มเวลา" : `+${Math.round(dm)} นาที`) + (dv > 0 ? ` · ${key === "lighting" ? "สว่าง" : "ร่ม"}กว่า ${dv}` : "") + (lead.steps_avoided ? ` · เลี่ยงบันได ${lead.steps_avoided} จุด` : "");
  }
  const val = checked ? sel.profile : lead.profile;
  return `<label class="opt"><input class="sr" type="radio" name="route" value="${val}" ${checked ? "checked" : ""}>
    <span class="ic">${ic(PROFILE_IC[lead.profile] || "route")}</span>
    <span><span class="nm">${esc(lead.label_th)}${has(rec) ? ' <span class="tag ok">แนะนำตอนนี้</span>' : ""}</span>
      <span class="meta num">${Math.round(lead.duration_min)} นาที · ${Math.round(lead.length_m)} ม. · ${esc(meta)}</span>
      ${g.routes.length > 1 ? `<span class="meta">เส้นเดียวกับ ${g.routes.slice(1).map(x => esc(x.label_th)).join(", ")}</span>` : ""}</span>
    <span class="sc num"><b>${lead.comfort_score}</b><span>ความสบาย</span></span></label>`;
}

/* =====================================================================
   TOUR
   ===================================================================== */
const NEEDS = [["none", "ไม่มีข้อจำกัด", "walk"], ["wheelchair", "วีลแชร์", "wheelchair"], ["elder", "ผู้สูงอายุ", "elder"],
  ["child", "เด็กเล็ก รถเข็นเด็ก", "child"], ["low_vision", "สายตาเลือนราง", "eye"], ["heat_sensitive", "ไม่ทนร้อน", "sun"]];
const INTERESTS = [["all", "ทุกอย่าง", "star"], ["food", "ของกิน", "food"], ["culture", "วัดและอาคารเก่า", "temple"], ["cafe", "คาเฟ่", "cup"]];
const REPLAN = [["closed", "ร้านถัดไปปิด"], ["too_hot", "ร้อนเกินไป"], ["late", "ช้ากว่าแผน"]];
function pageTour(v){
  v.innerHTML = `<aside class="sheet lift-2" aria-label="วางทริป"><div class="scroll" id="ts"></div>
    <div class="foot"><div style="display:grid;grid-template-columns:1fr auto;gap:8px"><button class="btn primary lg" id="startTour">เริ่มทริปนี้</button>
    <button class="btn lg" id="sayTour" aria-label="ฟังแผน">${ic("speaker")}</button></div></div></aside>
    <div class="floater lift mapnote">ตัวเลขบนหมุดคือลำดับจุดแวะ · หมุดสีเทาคือที่ปิดในช่วงเวลานี้ (เวลาเปิดจำลอง)</div>`;
  if (!B.tour_hours.includes(S.tour.hour)) S.tour.hour = 14;
  S.hour = S.tour.hour;
  $("#startTour").onclick = () => toast("ต้นแบบ: ยังไม่มีโหมดนำทางระหว่างทริป");
  $("#sayTour").onclick = () => { const t = tourNow(); speak(t.summary + ". " + t.stops.map(s => `${s.order}. ${s.name_th} ถึง ${s.arrive}`).join(". ")); };
  renderTour();
}
function tourBase(){ return B.tours[`${S.tour.hour}|${S.tour.need}|${S.tour.interest}`]; }
function tourNow(){ const b = tourBase(); return S.tour.replan && b.replans ? b.replans[S.tour.replan] : b; }
function renderTour(){
  const box = $("#ts"); if (!box) return;
  const base = tourBase(), t = tourNow(), rp = t.replan;
  const name = id => POI[id] ? POI[id].name_th : id;
  const src = t.source === "api" ? '<span class="tag ok">AI เลือกจุดแวะ ระบบตรวจซ้ำ</span>' : '<span class="tag ai">planner แบบกฎ ไม่ใช่ AI</span>';
  box.innerHTML = `
    <div class="sec"><h1 class="h1">วางทริปเดินเที่ยว</h1><p class="muted" style="margin:6px 0 0;font-size:.9rem">เลือกว่าใครเดินด้วยและสนใจอะไร ระบบจะเลือกเฉพาะที่เปิดอยู่ แล้วคิดเวลาเดินแต่ละช่วงให้</p></div>
    <div class="sec"><p class="eyebrow">ใครเดินด้วย</p><div class="chips">${NEEDS.map(([k, th, i]) => `<button class="chip" data-need="${k}" aria-pressed="${S.tour.need === k}">${ic(i)}${th}</button>`).join("")}</div></div>
    <div class="sec"><p class="eyebrow">สนใจอะไร</p><div class="chips">${INTERESTS.map(([k, th, i]) => `<button class="chip" data-int="${k}" aria-pressed="${S.tour.interest === k}">${ic(i)}${th}</button>`).join("")}</div></div>
    <div class="sec" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
      <div><p class="eyebrow" style="margin-bottom:4px">เริ่มกี่โมง</p><span class="small muted">จาก MRT วัดมังกร · ราว 2 ชั่วโมง · ${dateTh()}</span></div>
      <div class="seg" role="group" aria-label="เวลาเริ่ม">${B.tour_hours.map(h => `<button data-th="${h}" aria-pressed="${S.tour.hour === h}">${pad2(h)}:00</button>`).join("")}</div>
    </div>
    <div class="sec" aria-live="polite">
      <p class="eyebrow">${rp ? "แผนใหม่" : "แผนที่ได้"} ${src} <span class="tag">เวลาเปิดจำลอง</span></p>
      ${t.source !== "api" && t.fallback_reason ? `<p class="small muted" style="margin:-4px 0 8px">${esc(t.fallback_reason)}</p>` : ""}
      <h2 class="h2">${esc(t.summary || t.error || "")}</h2>
      ${t.constraints ? `<p class="small muted" style="margin:4px 0 14px">${esc(t.constraints.profile_label_th)} · ความเร็วเดิน ${t.constraints.speed_mps} ม./วินาที (ค่าสมมติ) · ช่วงละไม่เกิน ${t.constraints.max_leg_min} นาที</p>` : ""}
      ${rp ? `<div class="callout" style="margin-bottom:14px"><b>ปรับจากแผนเดิม</b>
        ${rp.kept.length ? `คงไว้: ${rp.kept.map(name).map(esc).join(", ")}<br>` : ""}${rp.removed.length ? `ตัดออก: ${rp.removed.map(name).map(esc).join(", ")}<br>` : ""}${rp.added.length ? `เพิ่ม: ${rp.added.map(name).map(esc).join(", ")}` : ""}${!rp.removed.length && !rp.added.length ? "ลำดับเดิมยังทันเวลา ไม่ต้องเปลี่ยนจุดแวะ" : ""}</div>` : ""}
      ${t.stops && t.stops.length ? `<ol class="tl">
        <li><span class="n s">${ic("train")}</span><div class="card"><div class="row"><b>${esc(shortName((t.start || {}).name_th || POI.P01.name_th)[0])}</b><span class="time num">${esc((t.start || {}).time || "")}</span></div><div class="why">จุดเริ่ม</div></div></li>
        ${t.stops.map(s => `<li><span class="n">${s.order}</span><div>
          <div class="leg num">เดิน ${s.leg.minutes} นาที · ${esc(s.leg.note || "")}</div>
          <div class="card lift"><div class="row"><b>${esc(s.name_th)}</b><span class="time num">${esc(s.arrive)}–${esc(s.depart)}</span></div>
          <div class="why">${esc(s.reason)}</div>
          <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap">${s.status_at_arrival === "open" ? `<span class="tag ok">เปิดตอนไปถึง${s.closes_in_min != null ? ` · ปิดในอีก ${s.closes_in_min} นาที` : ""}</span>` : `<span class="tag warn">${esc(s.status_at_arrival)}</span>`}
          ${s.chosen_by === "llm" ? '<span class="tag ok">AI เลือก</span>' : '<span class="tag">ระบบเลือก</span>'}${s.warning ? `<span class="tag warn">${esc(s.warning)}</span>` : ""}</div></div></div></li>`).join("")}
      </ol>` : `<div class="callout warn">${esc((t.warnings || []).join(" · ") || "ช่วงเวลานี้ไม่มีที่เปิดตรงกับที่เลือก")}</div>`}
      ${t.stops && t.stops.length ? `<p class="small muted num" style="margin:2px 0 0">จบราว ${esc(t.end_time)} · รวม ${Math.round(t.total_min)} นาที${t.within_duration === false ? " · เกินเวลาที่ตั้งไว้" : ""}</p>` : ""}
      ${(t.warnings || []).length && t.stops.length ? `<div class="callout warn" style="margin-top:10px">${t.warnings.map(esc).join("<br>")}</div>` : ""}
    </div>
    ${base.replans ? `<div class="sec"><p class="eyebrow">ถึงที่แรกแล้ว มีอะไรเปลี่ยนไหม</p>
      <div class="chips">${REPLAN.map(([k, th]) => `<button class="chip" data-rp="${k}" aria-pressed="${S.tour.replan === k}">${th}</button>`).join("")}
      ${S.tour.replan ? '<button class="chip" data-rp="">กลับแผนเดิม</button>' : ""}</div></div>`
      : `<div class="sec"><p class="small muted" style="margin:0">ตัวอย่างการวางแผนใหม่ระหว่างทางมีในรอบ 14:00 เท่านั้น</p></div>`}
    <div class="sec">
      ${t.excluded && t.excluded.length ? `<details class="more"><summary>ที่ตัดออกเพราะปิด (${t.excluded.length})</summary><ul class="list" style="margin-top:10px">${t.excluded.map(x => `<li><span>${esc(x.name_th)}</span><span class="small muted" style="text-align:right">${esc(x.reason)}</span></li>`).join("")}</ul></details>` : ""}
      ${t.corrections && t.corrections.length ? `<details class="more"><summary>ระบบแก้สิ่งที่ AI เสนอ (${t.corrections.length})</summary><ul class="list" style="margin-top:10px">${t.corrections.map(c => `<li><span>${esc(name(c.poi_id))}</span><span class="small muted" style="text-align:right">${esc(c.detail)}</span></li>`).join("")}</ul></details>` : ""}
      ${(t.caveats || []).length ? `<ul class="caveats" style="margin-top:12px">${t.caveats.map(c => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}
    </div>`;
  $$("[data-need]", box).forEach(b => b.onclick = () => { S.tour.need = b.dataset.need; S.tour.replan = null; renderTour(); });
  $$("[data-int]", box).forEach(b => b.onclick = () => { S.tour.interest = b.dataset.int; S.tour.replan = null; renderTour(); });
  $$("[data-th]", box).forEach(b => b.onclick = () => { S.tour.hour = S.hour = +b.dataset.th; S.tour.replan = null; applyLight(); renderTour(); });
  $$("[data-rp]", box).forEach(b => b.onclick = () => { S.tour.replan = b.dataset.rp || null; renderTour(); });

  MAP.scene(() => {
    MAP.m.setPadding({left: 0, right: 0, top: 0, bottom: 0});
    MAP.set("net", netFeatures());
    const stops = t.stops || [], coords = [];
    if (S.tour.replan && base.stops.length){ MAP.set("alt", [line(base.stops.flatMap(s => s.leg.geometry.map(([la, lo]) => [lo, la])))]); }
    for (const s of stops) for (const [la, lo] of s.leg.geometry) coords.push([lo, la]);
    MAP.set("route", coords.length > 1 ? [line(coords)] : []);
    MAP.marker(ll((t.start && t.start.node) || "N01"), `<div class="puck">${ic(S.tour.replan ? "walk" : "train")}</div>`, "start");
    for (const s of stops) MAP.marker([s.lon, s.lat], `<div class="puck num">${s.order}</div><div class="lab">${esc(s.name_th)}</div>`, "stop");
    const shown = new Set(stops.map(s => s.poi_id));
    for (const x of t.excluded || []){ const p = (B.places[S.tour.hour] || []).find(q => q.poi_id === x.poi_id); if (p && !shown.has(p.poi_id)) MAP.marker([p.lon, p.lat], `<div class="puck">${ic(CAT_IC[p.category] || "x")}</div>`, "small closed"); }
    const all = coords.concat([ll("N01")]).concat(stops.map(s => [s.lon, s.lat]));
    MAP.fit(all.length > 1 ? all : B.pack.nodes.map(n => [n.lon, n.lat]), "tour:" + all.length + ":" + (stops[0] || {}).poi_id + S.tour.replan);
  });
}

/* =====================================================================
   REPORT (vision)
   ===================================================================== */
const FX = {
  "day_awning_removed.json": ["กันสาดถูกรื้อ", "กลางวัน"],
  "day_steps_detected.json": ["พบขั้นบันไดบนทางเท้า", "กลางวัน"],
  "night_bright_ok.json": ["ไฟถนนสว่างดี", "กลางคืน"],
  "night_dark_alley.json": ["ตรอกมืด มีของกีดขวาง", "กลางคืน"]
};
const FIELD_TH = {has_steps: "มีขั้นบันได", kerb_type: "ขอบทาง", ramp_detected: "พบทางลาด", surface_condition: "สภาพพื้นผิว", obstruction_score: "สิ่งกีดขวาง"};
const VAL_TH = v => v === true ? "ใช่" : v === false ? "ไม่" : v == null ? "ไม่ทราบ" : ({flush: "เรียบ", low: "ต่ำ", high: "สูง", none: "ไม่มี", good: "ดี", fair: "พอใช้", poor: "แย่"}[v] || v);
function pageReport(v){
  const edges = B.pack.edges.slice().sort((a, b) => a.street_th.localeCompare(b.street_th, "th"));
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
    </div>
    <div class="sec"><p class="eyebrow">หรือดูตัวอย่างที่เตรียมไว้ <span class="tag">ตัวอย่างจำลอง</span></p>
      <div class="fx">${Object.entries(FX).map(([k, [a, b]]) => `<button data-fx="${k}" aria-pressed="${S.report.fx === k}"><b>${a}</b>${b} · ${esc(B.vision[k].street || "")}</button>`).join("")}</div></div>
    <div id="vres" aria-live="polite"></div></div></aside>
    <div class="floater lift mapnote">เส้นประสีส้มคือช่วงถนนที่ถูกรายงาน · เส้นจางคือเส้นทางเดิมก่อนรับรายงาน</div>`;
  const file = $("#file"), drop = $("#drop");
  const take = f => {
    if (!f) return;
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) return toast("รองรับเฉพาะ JPG, PNG, WebP");
    if (f.size > 5 * 1024 * 1024) return toast("ไฟล์ใหญ่เกิน 5 MB");
    S.report.file = f; const url = URL.createObjectURL(f);
    drop.querySelector("svg")?.remove(); $("#dropT").textContent = f.name; $("#dropS").textContent = (f.size / 1024 / 1024).toFixed(1) + " MB · กดเพื่อเปลี่ยนรูป";
    let img = drop.querySelector("img"); if (!img){ img = document.createElement("img"); img.alt = "รูปที่เลือก"; drop.prepend(img); } img.src = url;
    $("#sendBtn").disabled = false;
  };
  file.onchange = () => take(file.files[0]);
  ["dragover", "dragenter"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); if (ev === "drop") take(e.dataTransfer.files[0]); }));
  $("#edgeSel").onchange = e => { S.report.edge = e.target.value; reportMap(); };
  $$("[data-per]").forEach(b => b.onclick = () => { S.report.period = b.dataset.per; $$("[data-per]").forEach(x => x.setAttribute("aria-pressed", x === b)); });
  $("#sendBtn").onclick = () => {
    const pool = Object.keys(FX).filter(k => B.vision[k].period === S.report.period);
    const k = pool.find(k => B.vision[k].edge_id === S.report.edge) || pool[0];
    S.report.fx = k; S.report.submitted = true; showVision();
  };
  $$("[data-fx]").forEach(b => b.onclick = () => { S.report.fx = b.dataset.fx; S.report.submitted = false; showVision(); });
  if (S.report.fx) showVision(); else reportMap();
}
function showVision(){
  const k = S.report.fx, r = B.vision[k];
  $$("[data-fx]").forEach(b => b.setAttribute("aria-pressed", b.dataset.fx === k));
  S.hour = r.hour_evaluated; applyLight();
  const fromUser = S.report.submitted;
  const aiOn = B.status.vision;
  const changes = (r.access_changes || []).filter(c => c.old !== c.new);
  $("#vres").innerHTML = `<div class="sec">
    ${fromUser && !aiOn ? `<div class="callout warn" style="margin-bottom:12px"><b>${ic("warn")} ผลนี้ไม่ได้อ่านจากรูปของคุณ</b>ยังไม่ได้ต่อโมเดล Vision ระบบจึงแสดงตัวอย่างจำลองช่วง${r.period === "night" ? "กลางคืน" : "กลางวัน"}แทน${r.edge_id !== S.report.edge ? ` และใช้ช่วงถนนของตัวอย่าง (${esc(r.street)}) ไม่ใช่ช่วงที่เลือก` : ""}</div>` : ""}
    <p class="eyebrow">ผลอ่านภาพ <span class="tag ai">${esc(r.model)}</span><span class="tag">ความมั่นใจ ${Math.round(r.confidence * 100)}%</span></p>
    <h2 class="h2">${esc(r.street)} · ${r.period === "night" ? "กลางคืน" : "กลางวัน"} ${pad2(r.hour_evaluated)}:00</h2>
    <ul class="caveats" style="color:var(--ink-2);font-size:.86rem;margin:10px 0 0">${r.observations.map(o => `<li>${esc(o)}</li>`).join("")}</ul>
    ${changes.length ? `<table class="diff" style="margin-top:14px"><thead><tr><th>ข้อมูลทางเท้า</th><th>เดิม</th><th>ใหม่</th></tr></thead><tbody>
      ${changes.map(c => `<tr><td>${FIELD_TH[c.field] || esc(c.field)}</td><td><s>${esc(VAL_TH(c.old))}</s></td><td><b>${esc(VAL_TH(c.new))}</b></td></tr>`).join("")}</tbody></table>` : ""}
  </div>
  <div class="sec"><p class="eyebrow">ผลต่อเส้นทางแนะนำ</p>
    <div class="compare num"><div class="bx"><b>${r.comfort_before}</b><span>ก่อนรายงาน · ${r.minutes_before} นาที</span></div><span class="muted">→</span>
      <div class="bx"><b>${r.comfort_after_reroute}</b><span>หลังรายงาน · ${r.minutes_after} นาที</span></div></div>
    <ul class="list" style="margin-top:12px">
      <li><span>เส้นทางแนะนำ</span><span class="tag ${r.rerouted ? "warn" : ""}">${r.rerouted ? "เปลี่ยนเส้นแล้ว" : "เส้นเดิม"}</span></li>
      <li><span>เส้นทางไม่มีขั้นบันได</span><span class="tag ${r.step_free_rerouted ? "warn" : ""}">${r.step_free_rerouted ? "เปลี่ยนเส้นแล้ว" : "เส้นเดิม"}</span></li></ul>
    <p class="small muted" style="margin:10px 0 0">ตัวอย่างนี้ไม่ได้บันทึกถาวร ระบบ demo ล้างค่าหลังแสดงผล</p></div>`;
  reportMap(r);
}
function reportMap(r){
  MAP.scene(() => {
    MAP.m.setPadding({left: 0, right: 0, top: 0, bottom: 0});
    MAP.set("net", netFeatures());
    const edge = r ? r.edge_id : S.report.edge;
    MAP.set("hl", [edgeLine(edge)]);
    if (r){
      const before = B.routes[r.hour_evaluated].routes[0].nodes, after = r.after.auto || before;
      MAP.set("alt", r.rerouted ? [line(before.map(ll))] : []);
      MAP.set("route", [line(after.map(ll))]);
      MAP.marker(ll(after[0]), `<div class="puck">${ic("train")}</div>`, "start");
      MAP.marker(ll(after.at(-1)), `<div class="puck">${ic("cup")}</div>`, "goal");
    }
    const e = EDGE[edge];
    MAP.marker([(NODE[e.from].lon + NODE[e.to].lon) / 2, (NODE[e.from].lat + NODE[e.to].lat) / 2], `<div class="puck" style="color:var(--warn)">${ic("camera")}</div><div class="lab">${esc(e.street_th)}</div>`, "small");
    MAP.fit(r ? B.routes[r.hour_evaluated].routes[0].nodes.map(ll).concat([ll(e.from), ll(e.to)]) : [ll(e.from), ll(e.to), ll("N01"), ll("N21")], "rep:" + edge + (r ? r.hour_evaluated : ""));
  });
}

/* =====================================================================
   OPEN DATA
   ===================================================================== */
function pageData(v){
  const sw = B.ref.sidewalk, fb = B.ref.footbridges;
  v.innerHTML = `<aside class="sheet lift-2" aria-label="ข้อมูลเปิด"><div class="scroll">
    <div class="sec"><h1 class="h1">ข้อมูลเปิดที่ใช้อ้างอิง</h1><p class="muted" style="margin:6px 0 0;font-size:.9rem">ข้อมูลจริงจาก กทม. ใช้อธิบายปัญหา ยังไม่ได้ใช้คิดคะแนนเส้นทาง</p></div>
    <div class="sec">
      <p class="eyebrow">ขับขี่บนทางเท้า <span class="tag ok">ข้อมูลเปิด</span></p>
      <div class="stat"><b class="num">${sw.total_offenders.toLocaleString("th-TH")}</b><span>ครั้งที่กล้องตรวจพบ (detections) จาก ${sw.points} จุด ใน ${sw.districts} เขต</span></div>
      <div class="callout" style="margin-top:12px;font-size:.8rem">${esc(sw.caveat)}</div>
      ${sw.samphanthawong.length ? `<p class="eyebrow" style="margin-top:14px">ในเขตสัมพันธวงศ์</p><ul class="list">${sw.samphanthawong.map(p => `<li><span>${esc(p.installation_point)}</span><span class="num">${p.offenders.toLocaleString("th-TH")} ครั้ง</span></li>`).join("")}</ul>` : ""}
      <p class="small muted" style="margin:12px 0 0">${esc(sw.source.publisher)} · ชุดข้อมูล ${esc(sw.source.dataset)} · สัญญาอนุญาต: ${esc(sw.source.license)}</p>
    </div>
    <div class="sec">
      <p class="eyebrow">สะพานคนเดินข้าม <span class="tag ok">ข้อมูลเปิด</span></p>
      <div class="stat"><b class="num">${fb.count_in_bbox}</b><span>จุดในกรอบพื้นที่นำร่อง จากทั้งหมด ${fb.total_in_dataset.toLocaleString("th-TH")} จุดในชุดข้อมูล</span></div>
      <div class="callout warn" style="margin-top:12px;font-size:.84rem"><b>${ic("wheelchair")} ${esc(fb.note_th)}</b></div>
      <ul class="list" style="margin-top:12px">${fb.footbridges.map(b => `<li><button class="btn quiet sm" data-fb="${b.footbridge_id}" style="text-align:left;justify-content:flex-start;flex:1">${esc(b.name)}</button><span class="small muted">${esc(b.district)}</span></li>`).join("")}</ul>
      <p class="small muted" style="margin:12px 0 0">${esc(fb.caveat)}</p>
      <p class="small muted" style="margin:6px 0 0">${esc(fb.source.publisher)} · ชุดข้อมูล ${esc(fb.source.dataset)} · สัญญาอนุญาต: ${esc(fb.source.license)}</p>
    </div></div></aside>`;
  $$("[data-fb]").forEach(b => b.onclick = () => { const f = fb.footbridges.find(x => x.footbridge_id === b.dataset.fb); MAP.m.flyTo({center: [f.lon, f.lat], zoom: 17.2, pitch: 60, duration: 1400}); });
  MAP.scene(() => {
    MAP.m.setPadding({left: 0, right: 0, top: 0, bottom: 0});
    MAP.set("net", netFeatures());
    for (const b of fb.footbridges) MAP.marker([b.lon, b.lat], `<div class="puck">${ic("bridge")}</div>`, "small bridge");
    const bb = fb.bbox;
    MAP.fit([[bb.lon_min, bb.lat_min], [bb.lon_max, bb.lat_max]], "data", {pitch: 45, maxZoom: 15.4});
  });
}

/* =====================================================================
   MERCHANT
   ===================================================================== */
function pageMerchant(v){
  const sp = (B.routes[14].sponsored || [])[0];
  if (S.user.role !== "merchant"){
    v.innerHTML = `<div class="page"><div class="card lift-2" style="max-width:560px"><h1 class="h2">หน้านี้สำหรับบัญชีร้านค้า</h1>
      <p class="muted">สลับบทบาทจากเมนูบัญชีมุมขวาบนเพื่อดูหน้านี้</p><button class="btn primary" id="asM">สลับเป็นร้านค้า (demo)</button></div></div>`;
    $("#asM").onclick = () => login("merchant"); return;
  }
  const render = () => {
    const granted = S.consent === "granted";
    const rules = [
      ["เวลาเดินเพิ่มไม่เกิน 6 นาที", `เพิ่ม ${sp.added_min} นาที`, sp.added_min <= 6],
      ["คะแนนความสบายลดไม่เกิน 8", `เปลี่ยน ${sp.comfort_delta >= 0 ? "+" : ""}${sp.comfort_delta}`, sp.comfort_delta >= -8],
      ["ร้านให้ความยินยอมก่อนขึ้นป้าย Sponsored", granted ? "ยินยอมแล้ว (เก็บในเครื่องนี้)" : "ยังไม่ได้ขอ", granted],
      ["ไม่เกิน 3 ร้านต่อหนึ่งเส้นทาง", `${(B.routes[14].sponsored || []).length} ร้าน`, (B.routes[14].sponsored || []).length <= 3]
    ];
    v.innerHTML = `<div class="page">
      <div class="page-head"><div><p class="eyebrow">ร้านของฉัน <span class="tag">ข้อมูลจำลอง</span></p><h1 class="h1">${esc(sp.display_name)}</h1>
        <p class="muted" style="margin:4px 0 0">${esc(sp.poi_name)} · อยู่บนเส้นทาง${esc(B.routes[14].routes.find(r => r.profile === sp.profile)?.label_th || "")} ช่วง 14:00</p></div>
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
          <p class="small muted" style="margin:10px 0 0">ข้อความปฏิเสธมาจาก policy engine ใน sponsor.py โดยตรง</p></div>
        <div class="card lift-2"><p class="eyebrow">ผู้เดินทางจะเห็นแบบนี้</p>
          <div class="preview"><div class="spon lift"><span class="ic">${ic("cup")}</span><div><b>${esc(sp.display_name)} ${granted ? '<span class="tag">Sponsored</span>' : ""}</b>
            <div class="small muted">${esc(sp.user_facing_text)} · เพิ่ม ${sp.added_min} นาที</div></div></div></div>
          <p class="small muted" style="margin:12px 0 0">${granted ? "ป้าย Sponsored แสดงเพราะผ่านเกณฑ์และร้านยินยอมแล้ว" : "ตอนนี้ร้านแสดงเป็นจุดแวะธรรมดา ป้าย Sponsored จะขึ้นหลังร้านยินยอม"} · สถานะนี้เก็บในเบราว์เซอร์นี้เท่านั้น</p></div>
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
        <div style="display:flex;gap:14px;align-items:center"><span class="avatar" style="padding:0;border:0;box-shadow:none;background:none"><span class="face" style="width:56px;height:56px;border-radius:16px;font-size:1.1rem">${esc(R.init)}</span></span>
          <div><b style="font-size:1.1rem">${esc(u.name)}</b><div class="small muted">${esc(R.th)} · บัญชี demo${u.phone ? " · " + esc(u.phone) : ""}</div></div></div>
        <p class="small muted" style="margin:16px 0 0">บัญชีนี้อยู่ในเบราว์เซอร์เท่านั้น ไม่มีเซิร์ฟเวอร์ยืนยันตัวตน</p>
        <div style="display:flex;gap:8px;margin-top:16px;flex-wrap:wrap"><button class="btn" id="out">${ic("logout")}ออกจากระบบ</button></div>
      </div>
      <div class="card lift-2" id="a11y"><p class="eyebrow">การเข้าถึง</p>
        <div class="toggle"><div class="tx"><b>ขนาดตัวอักษร</b><span>ทั้งแพลตฟอร์ม</span></div>${seg("fs", [[16, "ก"], [19, "ก+"], [22, "ก++"]], P.fs)}</div>
        <div class="toggle"><div class="tx"><b>คอนทราสต์สูง</b><span>พื้นขาว ตัวอักษรดำ ไม่มีเงา</span></div>${sw("hc", P.hc)}</div>
        <div class="toggle"><div class="tx"><b>อ่านออกเสียงอัตโนมัติ</b><span>อ่านสรุปเส้นทางเมื่อเปลี่ยน</span></div>${sw("voice", P.voice)}</div>
      </div>
      <div class="card lift-2"><p class="eyebrow">การเดิน</p>
        <div class="toggle"><div class="tx"><b>ความเร็วเดิน</b><span>ต้นแบบนี้ยังไม่คำนวณเวลาใหม่</span></div>${seg("sp", [["normal", "ปกติ"], ["slow", "ช้า"], ["vslow", "ช้ามาก"]], P.speed)}</div>
        <div class="toggle"><div class="tx"><b>ใช้ตำแหน่งปัจจุบัน</b><span>ปิดไว้ ระบบใช้จุดเริ่มที่เลือกเอง</span></div>${sw("loc", P.loc)}</div>
      </div>
    </div>
    <div class="grid g-2" style="margin-top:18px">
      <div class="card lift-2"><p class="eyebrow">ข้อมูลและความเป็นส่วนตัว</p>
        <p style="margin:0 0 12px">รูปที่เลือกในหน้ารายงานถนนแสดงในเครื่องนี้เท่านั้น ต้นแบบนี้ไม่ได้อัปโหลดรูปไปที่ใด</p>
        <button class="btn" id="wipe">ล้างข้อมูล demo ในเครื่องนี้</button></div>
      <div class="card lift-2"><p class="eyebrow">สถานะ AI ของระบบ</p>
        <ul class="list"><li><span>ผู้ช่วยข้อความ</span><span class="tag ${B.status.assistant ? "ok" : "off"}">${B.status.assistant ? "ต่อแล้ว" : "ไม่ได้ต่อ"}</span></li>
        <li><span>อ่านภาพ (Vision)</span><span class="tag ${B.status.vision ? "ok" : "off"}">${B.status.vision ? "ต่อแล้ว" : "ไม่ได้ต่อ"}</span></li></ul>
        <p class="small muted" style="margin:10px 0 0">${esc(B.status.note)}</p></div>
    </div></div>`;
  $$("[data-fs]").forEach(b => b.onclick = () => { P.fs = +b.dataset.fs; applyPrefs(); pageAccount(v); });
  $$("[data-sp]").forEach(b => b.onclick = () => { P.speed = b.dataset.sp; applyPrefs(); pageAccount(v); });
  $("#hc").onchange = e => { P.hc = e.target.checked; applyPrefs(); };
  $("#voice").onchange = e => { P.voice = e.target.checked; applyPrefs(); };
  $("#loc").onchange = e => { P.loc = e.target.checked; applyPrefs(); if (P.loc) toast("ต้นแบบ: ยังไม่ได้ขอตำแหน่งจริง"); };
  $("#out").onclick = logout;
  $("#wipe").onclick = () => { store.clear(); S.prefs = {fs: 16, hc: false, speed: "normal", voice: false, loc: false}; S.consent = "not_requested"; S.user = null; applyPrefs(); toast("ล้างแล้ว"); location.hash = "#/login"; };
}

/* ---------- boot ---------- */
applyPrefs();
addEventListener("resize", () => { const d = $("#dial"); if (d) dialSVG(d, S.hour); });
MAP.init();
route();
