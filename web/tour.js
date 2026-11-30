// ===== Tourism mode (I): map + open/closed + AI tour planner =====
// ต้องโหลดหลังสคริปต์หลักใน index.html (ใช้ $, esc, PACK, nodeById, xy, speak, announce ฯลฯ)
(function () {
  const STAT = {
    open:         {th: "เปิดอยู่",   ic: "✓", cls: "open"},
    closing_soon: {th: "ใกล้ปิด",    ic: "!", cls: "closing_soon"},
    closed:       {th: "ปิดอยู่",    ic: "✕", cls: "closed"},
    unknown:      {th: "ไม่ทราบเวลา", ic: "?", cls: "unknown"},
  };
  const stOf = (s) => STAT[s] || STAT.unknown;
  const CAT = {transit:"🚇", temple:"🛕", market:"🛍️", street_food:"🍜", heritage:"🏛️",
               cafe:"☕", shrine:"⛩️", photo_spot:"📷", drinks:"🥤"};
  const WD = ["จันทร์","อังคาร","พุธ","พฤหัสบดี","ศุกร์","เสาร์","อาทิตย์"]; // 0 = จันทร์
  const NEEDS = [
    {id:"none",     ic:"🚶", th:"ไม่มีข้อจำกัด"},
    {id:"elder",    ic:"🧓", th:"ผู้สูงอายุ"},
    {id:"wheelchair", ic:"🦽", th:"วีลแชร์ / ไม้เท้า / รถเข็นเด็ก"},
    {id:"child",    ic:"🧒", th:"เด็ก"},
    {id:"low_vision", ic:"👓", th:"สายตาเลือนราง"},
    {id:"heat_sensitive", ic:"⛱️", th:"ไม่ชอบแดด"},
  ];
  const INTS = [{id:"food", th:"🍜 กิน"}, {id:"temple", th:"🛕 วัด"},
                {id:"cafe", th:"☕ คาเฟ่"}, {id:"photo", th:"📷 ถ่ายรูป"}];
  const DURS = [[60,"1 ชั่วโมง"], [120,"2 ชั่วโมง"], [180,"3 ชั่วโมง"]];

  const T = {minutes: (new Date().getHours() >= 6 && new Date().getHours() <= 23 ? new Date().getHours() : 14) * 60,
             wd: (new Date().getDay() + 6) % 7, places: null, byId: {}, sel: null,
             needs: "none", ints: new Set(["food"]), dur: 120, plan: null, req: null, seq: 0};
  const hhmm = (m) => String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
  const txt = (x) => typeof x === "string" ? x :
    (x && (x.message_th || x.text_th || x.th || x.text || x.message || x.reason_th || x.reason || x.name_th)) || "";
  const arr = (x) => Array.isArray(x) ? x : (x ? [x] : []);

  // ---- โครงหน้า ---------------------------------------------------------------
  const sec = document.createElement("section");
  sec.id = "tour"; sec.setAttribute("aria-labelledby", "tourH");
  sec.innerHTML = `
  <h2 id="tourH" class="th" tabindex="-1">🗺️ โหมดท่องเที่ยว ทรงวาด · เยาวราช · ตลาดน้อย <span class="tag mock">ข้อมูลจำลอง</span></h2>
  <p class="sub">ดูว่าที่ไหนเปิดหรือปิดตามวันและเวลาที่เลือก แล้วให้ AI จัดทริปให้ ไม่ต้องพิมพ์ · เวลาเปิด-ปิดเป็นข้อมูลจำลอง ควรโทรถามร้านก่อนไปจริง</p>

  <div class="panel2" role="group" aria-labelledby="tTimeL">
    <div id="tTimeL" class="lbl2">วันและเวลาที่จะไป</div>
    <div class="trow">
      <div><label for="tWd">วัน</label><select id="tWd"></select></div>
      <div><label for="tTime">เวลา</label>
        <div class="slider-row"><input type="range" id="tTime" min="360" max="1425" step="15" aria-describedby="tClock"><span id="tClock"></span></div></div>
    </div>
  </div>

  <div id="tstatus" role="status" aria-live="polite"></div>
  <div class="legend2" aria-label="สัญลักษณ์สถานะ">
    <span><svg viewBox="0 0 22 22" aria-hidden="true"><circle cx="11" cy="11" r="9" fill="#17652b" stroke="#000" stroke-width="2"/><text x="11" y="16" font-size="14" text-anchor="middle" fill="#fff">✓</text></svg>เปิดอยู่ (วงกลมทึบ)</span>
    <span><svg viewBox="0 0 22 22" aria-hidden="true"><path d="M11 2 20 11 11 20 2 11Z" fill="#fff" stroke="#8a4b00" stroke-width="3" stroke-dasharray="4 2"/><text x="11" y="16" font-size="14" font-weight="700" text-anchor="middle" fill="#5a3000">!</text></svg>ใกล้ปิด (สี่เหลี่ยมข้าวหลามตัด เส้นประ)</span>
    <span><svg viewBox="0 0 22 22" aria-hidden="true"><defs><pattern id="hatchL" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff"/><line x1="0" y1="0" x2="0" y2="6" stroke="#333" stroke-width="2"/></pattern></defs><rect x="3" y="3" width="16" height="16" fill="url(#hatchL)" stroke="#000" stroke-width="2"/></svg>ปิดอยู่ (สี่เหลี่ยม ลายเฉียง)</span>
    <span><svg viewBox="0 0 22 22" aria-hidden="true"><circle cx="11" cy="11" r="8" fill="#fff" stroke="#333" stroke-width="2" stroke-dasharray="2 3"/><text x="11" y="16" font-size="13" text-anchor="middle" fill="#000">?</text></svg>ไม่ทราบเวลา (วงกลมจุด)</span>
  </div>
  <a class="skip2" href="#placeList" id="skipMap">ข้ามแผนที่ ไปที่รายการสถานที่</a>
  <div id="tmapwrap"><svg id="tmap" role="img" aria-label="แผนที่ท่องเที่ยว รายละเอียดอยู่ในรายการสถานที่ด้านล่าง" viewBox="0 0 1000 900" preserveAspectRatio="xMidYMid meet"></svg></div>
  <div class="note">แผนที่เป็นภาพจำลอง ไม่ใช่พิกัดจริง · สถานที่ซ้อนกันแยกออกเล็กน้อยเพื่อให้กดได้</div>
  <div id="placeInfo" aria-live="polite"></div>
  <h3 id="plH">รายการสถานที่ (แทนแผนที่ ใช้คีย์บอร์ดได้)</h3>
  <ul id="placeList" aria-labelledby="plH"></ul>

  <div class="panel2" id="fbBox">
    <button type="button" id="fbBtn" aria-pressed="false" aria-controls="fbPanel" aria-expanded="false">🌉 สะพานลอย (ข้อมูลเปิด กทม.)</button>
    <div id="fbPanel" hidden aria-live="polite"></div>
  </div>
  <h3 id="planH" tabindex="-1">✨ วางแผนเที่ยวด้วย AI <span class="tag mock">ข้อมูลจำลอง</span></h3>
  <div class="panel2">
    <div id="whoL" class="lbl2">1. ใครเดิน</div>
    <div class="big2" id="tNeeds" role="group" aria-labelledby="whoL"></div>
    <div id="intL" class="lbl2" style="margin-top:14px">2. สนใจอะไร (เลือกได้หลายอย่าง)</div>
    <div class="chips2" id="tInts" role="group" aria-labelledby="intL"></div>
    <div id="durL" class="lbl2" style="margin-top:14px">3. เที่ยวนานแค่ไหน</div>
    <div class="chips2" id="tDur" role="group" aria-labelledby="durL"></div>
    <div style="margin-top:14px"><label for="tStart">4. เริ่มจากที่ไหน</label><select id="tStart"></select></div>
    <div style="margin-top:14px"><label for="tText">อยากบอกเพิ่มไหม (ไม่บังคับ)</label>
      <textarea id="tText" placeholder="เช่น อยากกินของหวานก่อนกลับ"></textarea>
      <div class="row"><button type="button" id="tMic" aria-pressed="false">🎤 พูด</button></div>
      <div id="tMicNote" class="note" style="color:#8c2a1e"></div></div>
    <div class="row"><button type="button" class="primary" id="tGo">✨ วางแผนให้หน่อย</button></div>
  </div>
  <div id="tOut" aria-live="polite"></div>`;
  document.querySelector("main").before(sec);
  sec.querySelector("#skipMap").onclick = (ev) => { ev.preventDefault(); const f = sec.querySelector("#placeList button"); if (f) f.focus(); };
  const q = (id) => document.getElementById(id);
  const live = (t) => { try { announce(t); } catch (e) {} };

  // ---- ตัวควบคุมเวลา -----------------------------------------------------------
  q("tWd").innerHTML = WD.map((d, i) => `<option value="${i}">${d}</option>`).join("");
  q("tWd").value = T.wd;
  q("tTime").value = Math.round(T.minutes / 15) * 15;
  const showClock = () => { q("tClock").textContent = hhmm(T.minutes);
    q("tTime").setAttribute("aria-valuetext", hhmm(T.minutes) + " น."); };
  showClock();
  let tm = null;
  const timeChanged = () => { clearTimeout(tm); tm = setTimeout(loadPlaces, 200); };
  q("tTime").oninput = () => { T.minutes = Number(q("tTime").value); showClock(); timeChanged(); };
  q("tWd").onchange = () => { T.wd = Number(q("tWd").value); timeChanged(); };

  // ---- ข้อมูลสถานที่ -----------------------------------------------------------
  const poiNode = (id) => { const p = (PACK.pois || []).find(x => x.id === id); return p && p.node; };
  async function loadPlaces() {
    const my = ++T.seq;
    q("tstatus").textContent = "⏳ กำลังอัปเดตเวลาเปิด-ปิด…";
    let d;
    try {
      const r = await fetch(`/api/places?hour=${Math.floor(T.minutes/60)}&minute=${T.minutes%60}&weekday=${T.wd}`);
      d = await r.json().catch(() => null);
      if (!r.ok || !d || d.error) throw new Error(friendlyError(r.status, d));
    } catch (e) {
      if (my !== T.seq) return;
      q("tstatus").innerHTML = `<div class="err" role="alert">ดูเวลาเปิด-ปิดไม่สำเร็จ: ${esc(e.message || "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้")} <button type="button" id="tRetry">ลองอีกครั้ง</button></div>`;
      q("tRetry").onclick = loadPlaces;
      return;
    }
    if (my !== T.seq) return;            // มีคำขอใหม่กว่าแล้ว ทิ้งผลเก่า
    T.places = arr(d.places || d.pois || d);
    T.byId = {}; T.places.forEach(p => T.byId[p.poi_id || p.id] = p);
    drawAll(); renderList();
    const c = {open:0, closing_soon:0, closed:0, unknown:0};
    T.places.forEach(p => c[(STAT[p.status] ? p.status : "unknown")]++);
    const s = `${WD[T.wd]} ${hhmm(T.minutes)} น.: เปิด ${c.open} · ใกล้ปิด ${c.closing_soon} · ปิด ${c.closed} · ไม่ทราบ ${c.unknown}`;
    q("tstatus").textContent = s;
    if (T.sel) showPlace(T.sel, false);
  }

  // ---- แผนที่ --------------------------------------------------------------------
  function positions() {          // สถานที่ที่อยู่โหนดเดียวกัน แยกเป็นวงเล็ก ๆ
    const groups = {}, pos = {};
    for (const p of PACK.pois) { if (nodeById[p.node]) (groups[p.node] = groups[p.node] || []).push(p); }
    for (const n in groups) {
      const g = groups[n], [x, y] = xy(n);
      g.forEach((p, i) => {
        if (g.length === 1) pos[p.id] = [x, y];
        else { const a = (2 * Math.PI * i) / g.length - Math.PI / 2; pos[p.id] = [x + 30 * Math.cos(a), y + 30 * Math.sin(a)]; }
      });
    }
    return pos;
  }
  function shape(status, x, y, r) {
    const g = el("g", {});
    const ring = el("circle", {class: "ring", cx: x, cy: y, r: r + 9, fill: "none", stroke: "none"});
    let s, glyph = stOf(status).ic, gc = "#000";
    if (status === "open") { s = el("circle", {cx: x, cy: y, r, fill: "#17652b", stroke: "#000", "stroke-width": 3}); gc = "#fff"; }
    else if (status === "closing_soon") { s = el("path", {d: `M${x} ${y-r-4}L${x+r+4} ${y}L${x} ${y+r+4}L${x-r-4} ${y}Z`, fill: "#fff", stroke: "#8a4b00", "stroke-width": 5, "stroke-dasharray": "8 4"}); gc = "#5a3000"; }
    else if (status === "closed") { s = el("rect", {x: x-r, y: y-r, width: 2*r, height: 2*r, fill: "url(#hatch)", stroke: "#000", "stroke-width": 3}); }
    else { s = el("circle", {cx: x, cy: y, r, fill: "#fff", stroke: "#333", "stroke-width": 3, "stroke-dasharray": "3 5"}); }
    const t = el("text", {x, y: y + 7, "font-size": 20, "text-anchor": "middle", fill: gc, stroke: "none"});
    t.style.stroke = "none"; t.style.fill = gc; t.textContent = glyph;
    g.append(ring, s, t);
    return g;
  }
  window.TOUR_REDRAW = () => drawAll();
  function drawAll() {
    const svg = q("tmap"); svg.innerHTML = "";
    const defs = el("defs", {});
    defs.innerHTML = `<pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#fff"/><line x1="0" y1="0" x2="0" y2="8" stroke="#333" stroke-width="3"/></pattern>`;
    svg.append(defs);
    const width = {arterial:11, local_street:8, market_alley:6, arcade:6, lane:5, alley:5, footway:4};
    for (const e of PACK.edges) {
      const [x1, y1] = xy(e.from), [x2, y2] = xy(e.to);
      svg.append(el("line", {x1, y1, x2, y2, stroke: "#d6cfbd", "stroke-width": width[e.kind] || 6, "stroke-linecap": "round"}));
    }
    drawPlan(svg);
    if (window.TOUR_OPT) { const S = window.TOUR_OPT.S(); if (S) window.TOUR_OPT.draw(svg, S); }   // K: ตัวเลือกเส้นทางของช่วงที่เปิดดู
    const pos = positions(), nums = {};
    if (T.plan) T.plan.stops.forEach((s, i) => nums[s.id] = i + 1);
    for (const p of PACK.pois) {
      if (!pos[p.id]) continue;
      const [x, y] = pos[p.id];
      const pl = T.byId[p.id] || {}, status = pl.status || "unknown";
      // ผู้ใช้คีย์บอร์ด/โปรแกรมอ่านจอใช้รายการสถานที่ด้านล่างแทน (ปุ่มเท่ากัน) จึงไม่ซ้ำ tab stop 15 จุดบนแผนที่
      const g = el("g", {class: "mk" + (T.sel === p.id ? " sel" : ""), "aria-hidden": "true"});
      g.append(shape(status, x, y, 17));
      const lab = el("text", {x, y: y + 40, class: "st"}); lab.textContent = stOf(status).th; g.append(lab);
      if (nums[p.id]) {
        g.append(el("circle", {cx: x + 22, cy: y - 22, r: 17, fill: "#0f5e63", stroke: "#fff", "stroke-width": 3}));
        const n = el("text", {x: x + 22, y: y - 13, class: "num"}); n.textContent = nums[p.id]; g.append(n);
      }
      if (T.sel === p.id) { const nm = el("text", {x: x + 24, y: y + 6, class: "pn"}); nm.textContent = p.name_th; g.append(nm); }
      const pick = () => showPlace(p.id, true);
      g.onclick = pick;
      svg.append(g);
    }
  }
  function ptOf(g) {      // รองรับ node id, [lat,lon] หรือ {lat,lon}
    if (typeof g === "string") return nodeById[g] ? xy(g) : null;
    if (Array.isArray(g) && g.length >= 2) return PROJ(g[0], g[1]);
    if (g && g.lat != null) return PROJ(g.lat, g.lon);
    return null;
  }
  function drawPlan(svg) {
    if (!T.plan) return;
    const pos = positions();
    let prev = T.plan.start.poi_id;
    if (pos[prev]) { const t = el("text", {x: pos[prev][0] - 30, y: pos[prev][1] - 26, "font-size": 20}); t.textContent = "เริ่ม"; svg.append(t); }
    T.plan.stops.forEach((s) => {
      let pts = s.geo.map(ptOf).filter(Boolean);
      if (pts.length < 2 && pos[prev] && pos[s.id]) pts = [pos[prev], pos[s.id]];
      prev = s.id;
      if (pts.length < 2) return;
      svg.append(el("polyline", {points: pts.map(p => p.join(",")).join(" "), fill: "none", stroke: "#0f5e63",
        "stroke-width": 9, "stroke-linecap": "round", "stroke-linejoin": "round", "stroke-dasharray": "2 12", opacity: .95}));
      const k = Math.floor((pts.length - 1) / 2), m = [(pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2];
      const t = el("text", {x: m[0] + 10, y: m[1], "font-size": 20}); t.textContent = s.legMin ? Math.round(s.legMin) + " นาที" : "";
      svg.append(t);
    });
  }

  // ---- รายละเอียดสถานที่ ---------------------------------------------------------
  function hoursText(pl) {
    return pl.opening_hours ? esc(pl.opening_hours) : "ยังไม่มีข้อมูลเวลาเปิด-ปิด";
  }
  const dur = (m) => m < 60 ? `${m} นาที` : `${Math.floor(m / 60)} ชม.${m % 60 ? " " + (m % 60) + " นาที" : ""}`;
  function nextChange(pl) {
    const n = pl.next_change;
    if (!n || typeof n !== "object") return "ไม่ทราบ";
    return `${n.type === "close" ? "ปิด" : "เปิด"}เวลา ${esc(n.time)} น. (วัน${esc(WD[n.weekday] || "")}) อีกประมาณ ${esc(dur(n.in_min))}`;
  }
  function showPlace(id, focusIt) {
    T.sel = id;
    const p = PACK.pois.find(x => x.id === id); if (!p) return;
    const pl = T.byId[id] || {}, s = stOf(pl.status || "unknown");
    q("placeInfo").innerHTML = `<div class="box" tabindex="-1" id="pBox">
      <b>${CAT[p.category] || "📍"} ${esc(p.name_th)}</b>
      <span class="pst ${s.cls}">${s.ic} ${s.th}</span> <span class="tag mock">ข้อมูลจำลอง</span>
      <div>เวลาเปิด-ปิด (ข้อมูลจำลอง): ${hoursText(pl)}</div>
      <div>เปลี่ยนสถานะถัดไป: ${nextChange(pl)}</div>
      <div class="row"><button type="button" class="primary" id="pGo">ไปที่นี่ (เส้นทางสบายที่สุดตามเวลา)</button></div>
      <div id="pMsg" class="note" role="status"></div></div>`;
    q("pGo").onclick = () => goHere(p);
    drawAll();
    if (focusIt) { q("pBox").focus({preventScroll: false}); live(`${p.name_th} ${s.th}`); }
  }
  function goHere(p) {
    const transit = PACK.pois.find(x => x.category === "transit" && nodeById[x.node]);
    let from = q("tStart").value ? poiNode(q("tStart").value) : (transit && transit.node);
    if (from === p.node) from = transit && transit.node !== p.node ? transit.node : null;
    if (!from) { q("pMsg").textContent = "นี่คือจุดเริ่มต้นอยู่แล้ว เลือกจุดเริ่มต้นอื่นในแผนด้านล่าง"; return; }
    FROM = from; GOAL = p.node;
    $("hour").value = Math.min(23, Math.max(6, Math.floor(T.minutes / 60)));
    $("clock").textContent = String($("hour").value).padStart(2, "0") + ":00";
    q("pMsg").textContent = "กำลังหาเส้นทาง…";
    refresh().then(() => { hideStart(); q("pMsg").textContent = "ได้เส้นทางแล้ว ดูด้านล่าง"; focusResults(); });
  }
  function renderList() {
    q("placeList").innerHTML = PACK.pois.filter(p => nodeById[p.node]).map(p => {
      const s = stOf((T.byId[p.id] || {}).status || "unknown");
      return `<li><button type="button" data-id="${esc(p.id)}" aria-pressed="${T.sel === p.id}"><span>${CAT[p.category] || "📍"} ${esc(p.name_th)}</span><span class="pst ${s.cls}">${s.ic} ${s.th}</span></button></li>`;
    }).join("");
    for (const b of q("placeList").querySelectorAll("button")) b.onclick = () => { showPlace(b.dataset.id, true); renderList(); };
  }

  // ---- เลเยอร์สะพานลอย (ข้อมูลเปิด กทม.) ----------------------------------------
  // ไม่วางบนแผนที่: แผนที่นี้เป็นภาพจำลอง (พิกัดโหนดยังเป็นร่าง) การวางพิกัดจริงลงไปจะทำให้ตำแหน่งผิด จึงแสดงเป็นรายการข้อความ
  let FB = null;
  q("fbBtn").onclick = async () => {
    const b = q("fbBtn"), on = b.getAttribute("aria-pressed") !== "true", box = q("fbPanel");
    b.setAttribute("aria-pressed", String(on)); b.setAttribute("aria-expanded", String(on)); box.hidden = !on;
    if (!on) return;
    if (!FB) {
      box.innerHTML = `<div class="note" role="status">⏳ กำลังโหลดข้อมูลสะพานลอย…</div>`;
      try {
        const r = await fetch("/api/reference/footbridges?bbox=default"), d = await r.json().catch(() => null);
        if (!r.ok || !d || d.error) throw new Error(friendlyError(r.status, d));
        FB = d;
      } catch (e) { box.innerHTML = `<div class="err" role="alert">โหลดข้อมูลสะพานลอยไม่สำเร็จ: ${esc(e.message)}</div>`; b.setAttribute("aria-pressed", "false"); b.setAttribute("aria-expanded", "false"); return; }
    }
    const src = FB.source || {};
    box.innerHTML = `<h3 style="margin-top:0">🌉 สะพานลอยในพื้นที่ ${esc(FB.count_in_bbox)} แห่ง <span class="tag open">ข้อมูลเปิด กทม. (${esc(FB.data_label)})</span></h3>
      <div class="warn" role="note">⚠ ${esc(FB.note_th)}</div>
      <div class="note">${esc(FB.caveat)}</div>
      <div class="note">ไม่ได้วางบนแผนที่ เพราะแผนที่นี้เป็นภาพจำลอง พิกัดยังเป็นร่าง ถ้าวางจะทำให้ตำแหน่งผิด จึงแสดงเป็นรายการ (พิกัดจริงจากข้อมูลเปิด ไม่ใช่ข้อมูลจำลอง)</div>
      <ul class="fblist">${FB.footbridges.map(f => `<li><b>🌉 ${esc(f.name)}</b><br>เขต${esc(f.district)} · โครงสร้าง ${esc(f.structure_type)} · พิกัด ${esc(f.lat)}, ${esc(f.lon)}</li>`).join("")}</ul>
      <div class="note">แหล่งข้อมูล: ${esc(src.title_th || "")} · ${esc(src.publisher || "")} · <a href="${esc(src.url || "#")}" target="_blank" rel="noopener">${esc(src.dataset || "ลิงก์")}</a> · สัญญาอนุญาต: ${esc(src.license || "")}</div>`;
    live(`แสดงรายการสะพานลอย ${FB.count_in_bbox} แห่ง จากข้อมูลเปิด กทม. ไม่มีข้อมูลทางลาดหรือลิฟต์`);
  };

  // ---- ตัวเลือกวางแผน ---------------------------------------------------------------
  const pressGroup = (box, onPick) => box.querySelectorAll("button").forEach(b => b.onclick = () => onPick(b));
  function renderChoices() {
    q("tNeeds").innerHTML = NEEDS.map(n => `<button type="button" data-v="${n.id}" aria-pressed="${T.needs === n.id}"><span class="ic" aria-hidden="true">${n.ic}</span><span>${n.th}</span></button>`).join("");
    pressGroup(q("tNeeds"), b => { T.needs = b.dataset.v; renderChoices(); });
    q("tInts").innerHTML = INTS.map(i => `<button type="button" data-v="${i.id}" aria-pressed="${T.ints.has(i.id)}">${i.th}</button>`).join("");
    pressGroup(q("tInts"), b => { const v = b.dataset.v; T.ints.has(v) ? T.ints.delete(v) : T.ints.add(v); renderChoices(); });
    q("tDur").innerHTML = DURS.map(([m, t]) => `<button type="button" data-v="${m}" aria-pressed="${T.dur === m}">${t}</button>`).join("");
    pressGroup(q("tDur"), b => { T.dur = Number(b.dataset.v); renderChoices(); });
  }
  function fillStart() {
    const tr = PACK.pois.find(p => p.category === "transit");
    q("tStart").innerHTML = PACK.pois.filter(p => nodeById[p.node]).map(p => `<option value="${esc(p.id)}">${esc(p.name_th)}</option>`).join("");
    if (tr) q("tStart").value = tr.id;
  }

  // ---- ไมค์ -------------------------------------------------------------------------
  let trec = null;
  (function () {
    const b = q("tMic"), SRx = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SRx) { b.disabled = true; q("tMicNote").textContent = "เบราว์เซอร์นี้ไม่รองรับการพูดใส่กล่อง พิมพ์แทนได้ หรือไม่ต้องใส่ก็ได้"; return; }
    const idle = () => { b.setAttribute("aria-pressed", "false"); b.textContent = "🎤 พูด"; };
    b.onclick = () => {
      q("tMicNote").textContent = "";
      if (trec) { trec.stop(); return; }
      trec = new SRx(); trec.lang = "th-TH"; trec.interimResults = false;
      trec.onstart = () => { b.setAttribute("aria-pressed", "true"); b.textContent = "⏹ หยุดฟัง"; live("กำลังฟัง พูดได้เลย"); };
      trec.onresult = (ev) => { const t = Array.from(ev.results).map(r => r[0].transcript).join(" ").trim(); if (t) { q("tText").value = t; live("ได้ยินว่า " + t); } };
      trec.onerror = (ev) => { q("tMicNote").textContent = ev.error === "not-allowed" ? "ไม่ได้รับอนุญาตให้ใช้ไมโครโฟน" : "ฟังไม่สำเร็จ พิมพ์แทนได้"; live(q("tMicNote").textContent); };
      trec.onend = () => { trec = null; idle(); };
      try { trec.start(); } catch (e) { trec = null; idle(); }
    };
  })();

  // ---- เรียก AI วางแผน -------------------------------------------------------------
  function buildReq() {
    const r = {hour: Math.floor(T.minutes / 60), minute: T.minutes % 60, weekday: T.wd,
      duration_min: T.dur, start: q("tStart").value,
      needs: T.needs === "none" ? [] : [T.needs], interests: Array.from(T.ints)};
    const t = q("tText").value.trim(); if (t) r.text = t;
    return r;
  }
  const CORR = {unknown_id:"ตัดรหัสที่ไม่มีอยู่จริง", not_candidate:"ตัดสถานที่ที่ไม่เหมาะ", leg_too_long:"ตัดจุดที่เดินไกลเกินไป",
    closed_at_arrival:"ตัดที่ที่ปิดตอนไปถึง", over_time:"ตัดจุดที่เกินเวลา", moved_to_end:"ย้ายไปไว้ท้ายแผน", bad_wording:"แก้ข้อความ", topped_up:"เพิ่มจุดให้ครบ"};
  function normPlan(d) {
    const it = d.itinerary || {}, pois = PACK.pois;
    const nm = (id) => (pois.find(x => x.id === id) || {}).name_th || id;
    const stops = arr(it.stops).map(s => ({id: s.poi_id, name: s.name_th || nm(s.poi_id), reason: txt(s.reason),
      status: s.status_at_arrival || "unknown", closesIn: s.closes_in_min, warning: txt(s.warning),
      arrive: s.arrive, depart: s.depart, dwell: s.dwell_min, by: s.chosen_by,
      from: s.leg ? s.leg.from_poi_id : null, node: s.node, legMin: s.leg ? s.leg.minutes : null, legNote: s.leg ? txt(s.leg.note) : "", geo: s.leg ? arr(s.leg.geometry) : []}));
    const excl = arr(d.excluded);
    const corr = arr(d.corrections).map(c => `${CORR[c.type] || "แก้แผน"}: ${txt(c.detail)}`);
    return {raw: it, start: it.start || {}, stops, source: d.source, why: d.fallback_reason, summary: txt(d.summary),
      warnings: arr(d.warnings).map(txt).filter(Boolean), caveats: arr(d.caveats).map(txt).filter(Boolean),
      excluded: excl, corrections: corr, total: it.total_min, end: it.end_time, fits: it.within_duration,
      profile: d.constraints && d.constraints.profile_label_th, replan: d.replan};
  }
  function planText(p) {
    const lines = [`แผนเที่ยว ${WD[T.wd]} ${hhmm(T.minutes)} น. เริ่มที่ ${p.start.name_th || ""} (ข้อมูลจำลอง)`];
    p.stops.forEach((s, i) => {
      lines.push(`${i + 1}. ${s.name}${s.arrive ? " ถึง " + s.arrive + " น." : ""}${s.reason ? " เพราะ " + s.reason : ""}${s.dwell ? " อยู่ประมาณ " + s.dwell + " นาที" : ""}`);
      if (s.warning) lines.push("   ระวัง: " + s.warning);
      if (s.legMin != null) lines.push(`   เดินมาจุดนี้ ${Math.round(s.legMin)} นาที ${s.legNote}`.trimEnd());
    });
    p.warnings.forEach(w => lines.push("คำเตือน: " + w));
    p.caveats.forEach(w => lines.push("หมายเหตุ: " + w));
    lines.push("ข้อมูลจำลองเพื่อสาธิต เวลาเปิด-ปิดควรตรวจกับร้านก่อนไปจริง");
    return lines.join("\n");
  }
  function renderPlan() {
    const p = T.plan, out = q("tOut");
    window.TOUR_OPT = null;
    const srcLine = `${srcBadge(p.source)} <span class="tag mock">ข้อมูลจำลอง</span>${p.source === "api" ? "" : `<div class="note">${esc(p.why || "ไม่ได้เรียก AI ใช้ตัวจัดทริปสำรองของระบบ")}</div>`}`;
    const ex = p.excluded.length ? `<div class="ok" role="note">🔧 ระบบตัดสถานที่ที่ไม่เหมาะกับช่วงเวลานี้ออก ${p.excluded.length} แห่ง
      <ul>${p.excluded.map(e => `<li>${esc(e.name_th || nm0(e.poi_id))}: ${esc(txt(e.reason))}</li>`).join("")}</ul></div>` : "";
    if (!p.stops.length) {
      out.innerHTML = `<div class="panel2" id="tResult" tabindex="-1"><h3 style="margin-top:0">ยังจัดทริปไม่ได้</h3>${srcLine}${ex}
        ${p.warnings.map(w => `<div class="warn" role="note">⚠ ${esc(w)}</div>`).join("") || "<p>ไม่มีสถานที่ที่เหมาะกับเวลานี้ ลองเปลี่ยนวัน เวลา หรือความสนใจ</p>"}</div>`;
      return;
    }
    const lis = p.stops.map((s, i) => {
      const st = stOf(s.status);
      return `<li>${s.legMin != null ? `<div class="leg">🚶 เดินมาจุดนี้ ${s.legMin > 0 ? "<b>" + Math.round(s.legMin) + " นาที</b>" : "<b>อยู่ที่เดียวกัน</b>"}${s.legNote ? " · " + esc(s.legNote) : ""}</div>
          ${s.legMin > 0 && s.from ? `<div class="grp"><button type="button" class="cmpLeg" data-i="${i}">⚖️ เทียบตัวเลือกเส้นทางช่วงนี้</button></div><div class="legopt" id="lo${i}" aria-live="polite"></div>` : ""}` : ""}
        <div style="margin-top:6px"><span class="sn" aria-hidden="true">${i + 1}</span><b>จุดที่ ${i + 1}: ${esc(s.name)}</b> <span class="pst ${st.cls}">${st.ic} ${st.th}ตอนถึง</span></div>
        ${s.reason ? `<div>${esc(s.reason)}</div>` : ""}
        <div class="note">${s.arrive ? `ถึง ${esc(s.arrive)} น.` : ""}${s.dwell ? ` · อยู่ประมาณ ${esc(s.dwell)} นาที` : ""}${s.by === "engine" ? " · ระบบเลือกเพิ่ม" : ""}</div>
        ${s.closesIn != null && s.closesIn <= 60 ? `<div class="warn" role="note">⚠ ปิดใน ${esc(Math.round(s.closesIn))} นาทีหลังถึง</div>` : ""}
        ${s.warning ? `<div class="warn" role="note">⚠ ${esc(s.warning)}</div>` : ""}
        <div class="grp"><button type="button" class="replan" data-why="closed" data-poi="${esc(s.id)}">🔄 ไปแล้วปิด จัดใหม่</button></div></li>`;
    }).join("");
    out.innerHTML = `<div class="panel2" id="tResult" tabindex="-1">
      <h3 style="margin-top:0">ทริปของคุณ${p.total != null ? ` · ประมาณ ${esc(Math.round(p.total))} นาที` : ""}${p.end ? ` · จบ ${esc(p.end)} น.` : ""}</h3>
      <div>${srcLine}</div>
      ${p.replan ? `<div class="ok" role="note">🔄 จัดใหม่แล้ว: ${p.replan.kept.length ? "คงไว้ " + p.replan.kept.length + " แห่ง" : "ไม่มีจุดที่คงไว้"}${p.replan.added.length ? " · เพิ่ม " + p.replan.added.length : ""}${p.replan.removed.length ? " · เอาออก " + p.replan.removed.length : ""}</div>` : ""}
      ${p.summary ? `<p>${esc(p.summary)}</p>` : ""}
      ${p.fits === false ? `<div class="warn" role="note">⚠ แผนนี้เกินเวลาที่เลือก</div>` : ""}
      ${p.profile ? `<div class="note">ใช้เส้นทางแบบ: ${esc(p.profile)}</div>` : ""}
      ${ex}
      ${p.corrections.length ? `<div class="ok" role="note">🔧 ระบบตรวจและแก้ข้อเสนอ ${p.corrections.length} ข้อ<ul>${p.corrections.map(c => `<li>${esc(c)}</li>`).join("")}</ul></div>` : ""}
      ${p.warnings.map(w => `<div class="warn" role="note">⚠ ${esc(w)}</div>`).join("")}
      ${p.caveats.map(c => `<div class="note" style="margin-top:8px">ℹ️ ${esc(c)}</div>`).join("")}
      <h3>ทีละขั้น (ข้อความแทนแผนที่)</h3>
      <div class="note">เริ่มที่ ${esc(p.start.name_th || "")} ${esc(p.start.time || "")} น.</div>
      <ol class="itin">${lis}</ol>
      <div class="grp"><button type="button" class="listen" data-read="tour" aria-pressed="false">🔊 ฟังทั้งแผน</button>
        <button type="button" id="tCopy">📋 คัดลอกเป็นข้อความ</button></div>
      <div class="lbl2" style="margin-top:10px">จัดใหม่</div>
      <div class="grp"><button type="button" class="replan" data-why="too_hot">🔄 ร้อนเกินไป จัดใหม่</button>
        <button type="button" class="replan" data-why="late">🔄 เหลือเวลาน้อย จัดใหม่ (ไม่เกิน 3 จุด)</button></div></div>`;
    q("tCopy").onclick = async () => {
      const t = planText(p); let ok = false;
      try { await navigator.clipboard.writeText(t); ok = true; } catch (e) {
        try { const ta = document.createElement("textarea"); ta.value = t; ta.style.cssText = "position:fixed;left:-9999px"; document.body.append(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch (e2) {}
      }
      live(ok ? "คัดลอกแผนแล้ว" : "คัดลอกไม่สำเร็จ ลองเลือกข้อความแล้วคัดลอกเอง");
    };
    for (const b of out.querySelectorAll(".cmpLeg")) b.onclick = () => {
      const s = p.stops[Number(b.dataset.i)], prev = p.stops[Number(b.dataset.i) - 1];
      const fromNode = poiNode(s.from), toNode = s.node || poiNode(s.id);
      window.NEEDK = T.needs; window.TOUR_OPT = null;
      mountLegOptions(q("lo" + b.dataset.i), fromNode, toNode, Math.min(23, Math.max(6, Math.floor(T.minutes / 60))));
    };
    for (const b of out.querySelectorAll(".replan")) b.onclick = () => run("/api/tour/replan", b.dataset.why, b.dataset.poi);
  }
  const nm0 = (id) => (PACK.pois.find(x => x.id === id) || {}).name_th || id || "";
  READ.tour = () => T.plan ? planText(T.plan).replace(/\n\s*/g, ". ") : "";

  async function run(url, why, poi) {
    if (!T.places) await loadPlaces();
    const replan = url.endsWith("replan");
    let req;
    if (replan) {
      req = {itinerary: T.plan.raw, reason: why, hour: Math.floor(T.minutes / 60), minute: T.minutes % 60, weekday: T.wd};
      if (poi) req.closed_poi_id = poi;
    } else req = buildReq();
    const busy = [q("tGo"), ...document.querySelectorAll(".replan")];
    busy.forEach(b => b.disabled = true);
    q("tOut").innerHTML = `<div class="box" role="status"><span class="spin" aria-hidden="true">⏳</span> ${replan ? "กำลังจัดใหม่…" : "AI กำลังจัดทริปให้…"}</div>`;
    try {
      const d = await postJSON(url, req);
      T.plan = normPlan(d); await loadPlaces().catch(() => {});
      drawAll(); renderPlan();
      const r = q("tResult"); if (r) r.focus();
      live(`${T.plan.source === "api" ? "AI จริง" : "โหมดสำรอง ไม่ได้เรียก AI"} ได้ทริป ${T.plan.stops.length} จุด`);
      if (ST.auto) speak(READ.tour(), "tour");
    } catch (e) {
      q("tOut").innerHTML = `<div class="err" role="alert">จัดทริปไม่สำเร็จ: ${esc(e.message)} <button type="button" id="tAgain">ลองอีกครั้ง</button></div>`;
      q("tAgain").onclick = () => run(url, why, poi);
    }
    busy.forEach(b => { if (b.isConnected) b.disabled = false; });
  }
  q("tGo").onclick = () => run("/api/tour");

  // ---- เริ่มต้น -------------------------------------------------------------------
  function initTour() { renderChoices(); fillStart(); drawAll(); renderList(); loadPlaces(); }
  window.addEventListener("load", async () => { while (typeof PACK === "undefined" || !PACK || !PACK.pois) await new Promise(r => setTimeout(r, 60)); initTour(); });
  window.showTour = function () { hideStart(); q("tourH").focus(); q("tourH").scrollIntoView(); };
})();
