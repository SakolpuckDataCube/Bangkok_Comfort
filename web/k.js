// ===== K: route options with trade-offs, the user chooses =====
// ตัวเลขทุกตัวมาจาก /api/routes (length_m, scores.*, expensive_segments) และ PACK.edges (awning_cover)
// ไม่มีข้อความผลลัพธ์ที่เขียนตายตัว: ทุกวลีสร้างจากส่วนต่างเทียบเส้นเร็วสุด
(function () {
  const ORDER = ["fastest", "day_comfort", "auto", "step_free_gentle", "night_experience", "step_free", "senior"]; // ลำดับคงที่ ไม่เรียงตามคะแนน
  const COL = ["#56606a", "#0072b2", "#6b3fa0", "#1b7a3a", "#b34700", "#00695c", "#8e2450"];
  const DSH = ["16 10", "2 12", "none", "1 7", "30 8 4 8", "6 6", "20 6 2 6"];
  const CAP = ["butt", "round", "butt", "round", "butt", "butt", "round"];
  const NEEDS = [["none", "ไม่มีข้อจำกัด"], ["elder", "ผู้สูงอายุ"], ["wheelchair", "วีลแชร์ / ไม้เท้า / รถเข็นเด็ก"],
                 ["child", "เด็ก"], ["low_vision", "สายตาเลือนราง"], ["heat_sensitive", "ไม่ชอบแดด"]];
  const Q = [["shade", "ร่มเงา"], ["walk", "ทางน่าเดิน"], ["clear", "ทางโปร่ง ไม่มีสิ่งกีดขวาง"], ["light", "แสงสว่าง"]];
  const HAZ_MULT = 1.5;   // shortcut: เกณฑ์ "ช่วงเดินไม่สบาย" = ตัวคูณต้นทุนจาก server ≥ 1.5, ปรับได้เมื่อ API ส่งคะแนนต่อช่วงถนน
  const esc2 = (t) => esc(t);
  window.NEEDK = "none";
  window.PROFK = "default";   // โปรไฟล์ปุ่มเดียวหน้าแรก: default | step_free | senior
  const PROFS = [["default", "ทั่วไป"], ["step_free", "ทางเรียบ ไม่มีขั้นบันได"], ["senior", "ผู้สูงอายุ"]];
  const SURF = {good: "ดี", fair: "พอใช้", poor: "ขรุขระ"}, KERB = {flush: "ขอบทางเสมอพื้น", low: "ขอบทางต่ำ", high: "ขอบทางสูง", none: "ไม่มีขอบทาง"};
  const REST = {bench: "ม้านั่ง", shade: "จุดร่มเงา", toilet: "ห้องน้ำ", seating_shop: "ร้านที่นั่งได้"};
  const MOCK_ACC = "ข้อมูลจำลอง";
  // ---- จุดเสี่ยงบนแผนที่ จากข้อมูล access ของแต่ละช่วงถนน (/api/pack) ----
  function hazOf(e) {
    const a = e.access; if (!a) return [];
    const o = e.obstruction_score || 0, out = [];
    if (a.has_steps) out.push({k: "steps", ic: "▤", t: "บันได"});
    if (a.no_sidewalk || a.permanent_obstruction || o >= 0.9) out.push({k: "blocked", ic: "⛔", t: "ทางเท้าถูกกีด"});
    if (a.surface_condition === "poor" || (o >= 0.7 && o < 0.9)) out.push({k: "rough", ic: "≋", t: "ผิวขรุขระ"});
    return out;
  }
  function hazDetail(e, h) {
    const a = e.access, c = a.confidence;
    const what = h.k === "steps" ? "รายงานว่ามีขั้นบันได" : h.k === "blocked" ? "รายงานว่าทางเท้าถูกกีดขวางหรือไม่มีทางเท้า" : "รายงานว่าผิวทางขรุขระหรือมีสิ่งกีดขวางมาก";
    return `${h.ic} ${what} (${MOCK_ACC}) · ${e.street_th} (${e.id}) · ผิวทาง ${SURF[a.surface_condition] || "ไม่มีข้อมูล"} · ${KERB[a.kerb_type] || "ไม่มีข้อมูลขอบทาง"}`
      + ` · ความเชื่อมั่น ${c == null ? "ไม่มีข้อมูล" : c} · ที่มา ${a.source && a.source.startsWith("vision") ? "อ่านจากภาพ (" + esc(a.source) + ")" : "ประเมินโดยทีม (" + MOCK_ACC + ")"}`
      + ` · ตรวจล่าสุด ${a.last_verified_at || "ยังไม่เคยตรวจจริง"}`;
  }
  const allHaz = () => { const o = []; for (const e of (PACK.edges || [])) for (const h of hazOf(e)) o.push({e, h}); return o; };
  function showHaz(e, h) { const t = hazDetail(e, h), b = $("hazsel"); if (b) b.textContent = t; announce(t); }
  function hazBox() {
    let b = $("hazbox");
    if (!b) { b = document.createElement("div"); b.id = "hazbox"; b.className = "hazbox"; $("legend").after(b); }
    const hs = allHaz();
    b.innerHTML = `<h3>จุดที่ต้องระวังบนแผนที่ <span class="tag mock">${MOCK_ACC}</span></h3>` + (hs.length
      ? `<ul class="hazlist">${hs.map((x, i) => `<li><button type="button" class="hazb" data-i="${i}">${x.h.ic} ${x.h.t} · ${esc(x.e.street_th)}</button></li>`).join("")}</ul>`
      : `<div class="note">ตอนนี้ไม่มีช่วงที่รายงานว่ามีขั้นบันได ผิวขรุขระ หรือทางเท้าถูกกีด (ข้อมูลจำลอง)</div>`)
      + `<div id="hazsel" class="note" role="status" tabindex="-1">กดที่ชื่อจุดหรือสัญลักษณ์บนแผนที่เพื่อดูรายละเอียด</div>
      <div class="note">สัญลักษณ์: ▤ บันได · ≋ ผิวขรุขระ · ⛔ ทางเท้าถูกกีด · ข้อมูลทั้งหมดเป็นการประเมินของทีม ไม่ใช่การสำรวจจริง</div>`;
    for (const x of b.querySelectorAll(".hazb")) x.onclick = () => { const v = hs[+x.dataset.i]; showHaz(v.e, v.h); };
  }
  window.HAZBOX = hazBox;

  // ---- สร้างกลุ่มตัวเลือกจากข้อมูล API ----------------------------------------
  const awning = (r) => {
    const eb = {}; PACK.edges.forEach(e => eb[e.id] = e);
    let m = 0, a = 0; for (const id of r.edge_ids) { const e = eb[id]; if (e) { m += e.length_m; a += e.awning_cover * e.length_m; } }
    return m ? Math.round(100 * a / m) : null;
  };
  function build(d) {
    const seen = new Map();
    const rs = d.routes.filter(r => r.status !== "blocked").sort((a, b) => ORDER.indexOf(a.profile) - ORDER.indexOf(b.profile));
    for (const r of rs) {
      const k = r.edge_ids.join(">");
      if (!seen.has(k)) seen.set(k, {key: k, r, profiles: []});
      seen.get(k).profiles.push(r);
    }
    const gs = Array.from(seen.values());
    gs.forEach((g, i) => {
      const r = g.r, s = r.scores;
      g.i = i;
      g.m = {min: dmin(r), len: r.length_m, shade: s.shade.value, walk: s.walkability.value, clear: s.clearance.value, light: s.lighting.value,
             awn: awning(r), stepsOn: (r.step_edges_on_route || []).length, rest: r.rest_points ? r.rest_points.count : null, haz: (r.expensive_segments || []).filter(x => x.multiplier >= HAZ_MULT)};
    });
    return gs;
  }
  const fastestOf = (gs) => gs.find(g => g.profiles.some(p => p.profile === "fastest")) || gs.reduce((a, b) => a.m.min <= b.m.min ? a : b);
  function phrases(g, gs) {
    const f = fastestOf(gs), isF = g === f, gain = [], cost = [];
    const ref = {};   // เส้นเร็วสุดเป็นตัวเทียบ ถ้าเป็นเส้นเร็วสุดเองให้เทียบกับค่าดีสุดของแต่ละด้าน
    Q.forEach(([k]) => ref[k] = isF ? Math.max(...gs.map(x => x.m[k])) : f.m[k]);
    const dt = g.m.min - f.m.min, dl = Math.round(g.m.len - f.m.len);
    let head;
    if (isF) { head = "เร็วสุด"; gain.push("ถึงเร็วสุดและสั้นสุดในตัวเลือก"); }
    else if (Math.abs(dt) < 0.5) head = "เวลาเท่าเส้นเร็วสุด";
    else { head = (dt > 0 ? "+" : "−") + Math.abs(dt).toFixed(1) + " นาที"; (dt > 0 ? cost : gain).push(`${dt > 0 ? "ไกลกว่า" : "สั้นกว่า"}เส้นเร็วสุด ${Math.abs(dl)} ม.`); }
    for (const [k, lab] of Q) {
      const dv = g.m[k] - ref[k];
      if (dv >= 5) gain.push(`${lab}มากกว่า +${dv}`);
      else if (dv <= -5) cost.push(`${lab}น้อยกว่า −${Math.abs(dv)}`);
    }
    if (g.m.haz.length) cost.push(`มีช่วงเดินไม่สบาย ${g.m.haz.length} ช่วง`);
    return {head, gain, cost};
  }
  function recommend(gs, d) {
    const n = window.NEEDK, byP = (p) => gs.find(g => g.profiles.some(x => x.profile === p));
    const best = (fn) => gs.reduce((a, b) => fn(b) > fn(a) ? b : a);
    if (window.PROFK === "step_free" || window.PROFK === "senior") {
      const p = window.PROFK, g = byP(p), lab = PROFS.find(x => x[0] === p)[1];
      if (!g) return {g: null, why: ""};
      return {g, why: p === "senior" ? `เพราะคุณเลือก "${lab}" ใช้ความเร็วเดิน 0.8 ม./วินาที และเลือกเส้นที่มีจุดพัก` : `เพราะคุณเลือก "${lab}" เส้นนี้ไม่ผ่านช่วงที่รายงานว่ามีขั้นบันได (${MOCK_ACC})`};
    }
    if (n === "elder" || n === "wheelchair" || n === "child") {
      const g = byP("step_free_gentle") || best(x => x.m.walk);
      return {g, why: `เพราะคุณเลือก "${NEEDS.find(x => x[0] === n)[1]}" ใช้โหมดทางเรียบ เดินสบาย ทางน่าเดิน ${g.m.walk}/100`};
    }
    if (n === "heat_sensitive") { const g = best(x => x.m.shade); return {g, why: `เพราะไม่ชอบแดด เส้นนี้ร่มเงา ${g.m.shade}/100 สูงสุดในตัวเลือก`}; }
    if (n === "low_vision") { const g = best(x => x.m.light + x.m.clear); return {g, why: `เพราะสายตาเลือนราง เส้นนี้แสงสว่าง ${g.m.light} และทางโปร่ง ${g.m.clear} รวมสูงสุดในตัวเลือก`}; }
    const g = byP(d.recommended_profile) || gs[0];
    return {g, why: `เพราะไม่ได้เลือกข้อจำกัด ใช้ตามเวลาที่ออกเดิน (${esc2(d.sun.mode_th)})`};
  }

  // ---- วาดบนแผนที่ -----------------------------------------------------------
  const midOf = (r, f) => { const ns = r.nodes, i = Math.min(ns.length - 1, Math.max(0, Math.round((ns.length - 1) * f))); return xy(ns[i]); };
  function draw(parent, S) {      // S = {gs, sel(key), hov(key)}
    const g0 = el("g", {class: "optlayer"});
    const act = S.hov || S.sel || (S.rec && S.rec.g && S.rec.g.key);
    const order = S.gs.slice().sort((a, b) => (a.key === act ? 1 : 0) - (b.key === act ? 1 : 0));
    for (const g of order) {
      const on = g.key === act, i = g.i % 7;
      const pts = g.r.nodes.map(n => xy(n).join(",")).join(" ");
      g0.append(el("polyline", {points: pts, fill: "none", stroke: "#fff", "stroke-width": (on ? 15 : 9), "stroke-linejoin": "round", opacity: .85}));
      g0.append(el("polyline", {points: pts, fill: "none", stroke: COL[i], "stroke-width": on ? 10 : 5, "stroke-linecap": CAP[i],
        "stroke-linejoin": "round", "stroke-dasharray": DSH[i], opacity: act && !on ? .5 : 1}));
    }
    for (const g of S.gs) {      // ป้ายเลข แยกตำแหน่งตามลำดับ ไม่ให้ซ้อนกัน
      const [x, y] = midOf(g.r, 0.2 + 0.15 * g.i), on = g.key === act;
      g0.append(el("circle", {cx: x, cy: y, r: on ? 22 : 18, fill: COL[g.i % 7], stroke: "#fff", "stroke-width": 4}));
      const t = el("text", {x, y: y + 8, "text-anchor": "middle", "font-size": 24, class: "num"});
      t.setAttribute("style", "fill:#fff;stroke:none;font-weight:700"); t.textContent = g.i + 1; g0.append(t);
    }
    const hz = (S.gs.find(g => g.key === act) || {m: {haz: []}}).m.haz;     // ⚠ เฉพาะเส้นที่เน้นอยู่
    const eb = {}; PACK.edges.forEach(e => eb[e.id] = e);
    for (const h of hz) {
      const e = eb[h.edge_id]; if (!e) continue;
      const [x1, y1] = xy(e.from), [x2, y2] = xy(e.to), x = (x1 + x2) / 2, y = (y1 + y2) / 2;
      g0.append(el("path", {d: `M${x} ${y - 20}L${x + 19} ${y + 14}L${x - 19} ${y + 14}Z`, fill: "#fff3cd", stroke: "#000", "stroke-width": 3}));
      const t = el("text", {x, y: y + 10, "text-anchor": "middle", "font-size": 20}); t.setAttribute("style", "fill:#000;stroke:none;font-weight:700"); t.textContent = "!"; g0.append(t);
    }
    // ช่วงที่ทำให้ไม่มีเส้นทางไร้ขั้นบันได: เส้นประหนาพร้อมป้ายข้อความ
    for (const b of ((S.d && S.d.blocked) || [])) for (const be of (b.blocking_edges || [])) {
      const e = eb[be.edge_id]; if (!e) continue;
      const [x1, y1] = xy(e.from), [x2, y2] = xy(e.to);
      g0.append(el("line", {x1, y1, x2, y2, stroke: "#000", "stroke-width": 14, "stroke-dasharray": "4 8", "stroke-linecap": "butt"}));
    }
    // จุดบันได / ผิวขรุขระ / ทางเท้าถูกกีด จากข้อมูล access (ไอคอน + ข้อความ ไม่ใช้สีอย่างเดียว)
    allHaz().forEach(({e, h}, i) => {
      const [x1, y1] = xy(e.from), [x2, y2] = xy(e.to), x = (x1 + x2) / 2, y = (y1 + y2) / 2 + (i % 3) * 6;
      const m = el("g", {class: "hazmk", tabindex: "0", role: "button", "aria-label": `${h.t} ที่ ${e.street_th} (ข้อมูลจำลอง) กดดูรายละเอียด`});
      const bx = el("rect", {x: x - 50, y: y - 15, width: 100, height: 30, rx: 6, fill: "#fff", stroke: "#000", "stroke-width": 3});
      const t = el("text", {x, y: y + 7, "text-anchor": "middle", "font-size": 18}); t.setAttribute("style", "fill:#000;stroke:none;font-weight:700");
      t.textContent = `${h.ic} ${h.t}`;
      m.append(bx, t);
      const go = () => showHaz(e, h);
      m.addEventListener("click", go); m.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); go(); } });
      g0.append(m);
    });
    parent.append(g0);
  }

  // ประโยคผลกระทบสร้างจากตัวเลขที่ server คำนวณ (steps_avoided, extra_minutes_vs_fastest, rest_points)
  function accessLines(g) {
    const out = [];
    for (const r of g.profiles) {
      if (r.steps_avoided == null && !r.rest_points) continue;
      if (!["step_free", "step_free_gentle", "senior"].includes(r.profile)) continue;
      const x = r.extra_minutes_vs_fastest, n = r.steps_avoided || 0, parts = [];
      const t = x == null ? "" : Math.abs(x) < 0.5 ? "ใช้เวลาใกล้เคียงเส้นเร็วสุด" : x > 0 ? `แต่เดินนานขึ้น ${Math.round(x * 10) / 10} นาที` : `และเดินสั้นลง ${Math.round(-x * 10) / 10} นาที`;
      if (r.profile !== "senior" || n) parts.push(n ? `เลี่ยงขั้นบันได ${n} จุด ${t}` : `เส้นเร็วสุดไม่ผ่านขั้นบันไดตามข้อมูลอยู่แล้ว ${t}`);
      else if (t) parts.push(t.replace(/^แต่/, ""));
      if (r.profile === "senior" && r.rest_points) {
        const rp = r.rest_points;
        parts.push(`มีจุดพัก ${rp.count} จุด` + (rp.count ? ` ห่างกันมากสุด ${Math.round(rp.max_gap_m)} ม.${rp.every_200_300 ? " (ทุก 200-300 ม.)" : " (บางช่วงห่างเกิน 300 ม.)"}` : ""));
      }
      out.push(`${esc(r.label_th)}: ${esc(parts.join(" · "))} · รายงานว่าไม่มีขั้นบันได (${MOCK_ACC})`);
    }
    const on = g.r.segments ? g.r.segments.filter(x => x.has_steps) : [];
    if (g.m.stepsOn) out.push(`⚠ เส้นนี้ผ่านช่วงที่รายงานว่ามีขั้นบันได ${g.m.stepsOn} จุด${on.length ? ": " + esc(on.map(x => x.street_th).join(", ")) : ""} (${MOCK_ACC})`);
    return out;
  }
  function blockedHTML(S) {
    return ((S.d && S.d.blocked) || []).map(b => {
      const es = (b.blocking_edges || []).map(x => `${esc(x.street_th)} (${esc(x.from_name || x.from_node)} → ${esc(x.to_name || x.to_node)})`).join(", ");
      return `<div class="warn blk" role="status"><b>⛔ ${esc(b.label_th || b.profile)}: ไม่มีเส้นทางให้</b><br>${esc(b.message_th || "")}${es ? `<br>ช่วงที่ติด: ${es}` : ""}<br>ระบบไม่แนะนำเส้นที่มีขั้นบันไดแทนให้ (${MOCK_ACC})</div>`;
    }).join("");
  }

  // ---- การ์ด + ตาราง ------------------------------------------------------------
  const fmt = (v, u) => v == null ? "ไม่มีข้อมูล" : v + (u || "");
  function cardsHTML(S, uid) {
    const rec = S.rec;
    return `<div class="optcards">` + S.gs.map(g => {
      const p = phrases(g, S.gs), chosen = S.sel === g.key;
      const names = g.profiles.map(x => `${ICON[x.profile] || ""} ${esc(x.label_th)}`).join(" · ");
      return `<article class="opt${chosen ? " chosen" : ""}" data-k="${esc(g.key)}" aria-labelledby="${uid}h${g.i}">
        <div class="opthead"><span class="onum" aria-hidden="true">${g.i + 1}</span>
          <h3 id="${uid}h${g.i}">ตัวเลือก ${g.i + 1}: ${esc(p.head)}</h3></div>
        <div class="tags">${rec.g === g ? `<span class="tag ai">⭐ แนะนำสำหรับคุณ</span>` : ""}${chosen ? `<span class="tag pilot">✓ คุณเลือกเส้นนี้</span>` : ""}<span class="tag mock">ข้อมูลจำลอง</span></div>
        ${rec.g === g ? `<div class="note">${esc(rec.why)}</div>` : ""}
        <div class="note">โหมด: ${names}</div>
        <div>⏱ ${g.m.min.toFixed(1)} นาที · ${Math.round(g.m.len)} ม.</div>
        ${accessLines(g).map(t => `<div class="accl">♿ ${t}</div>`).join("")}
        ${p.gain.length ? `<div class="gain">👍 ได้: ${esc(p.gain.join(" · "))}</div>` : ""}
        ${p.cost.length ? `<div class="loss">👎 แลกกับ: ${esc(p.cost.join(" · "))}</div>` : ""}
        ${!p.gain.length && !p.cost.length ? `<div class="note">ใกล้เคียงเส้นเร็วสุดในทุกด้านที่วัดได้</div>` : ""}
        ${g.m.haz.length ? `<div class="warn" role="note">⚠ ช่วงเดินไม่สบาย (ตัวคูณต้นทุน ≥ ${HAZ_MULT}) · API ส่งมาแค่ 3 ช่วงที่ต้นทุนสูงสุดของแต่ละเส้น: ${g.m.haz.map(h => `${esc(h.street)} ×${h.multiplier}`).join(", ")}</div>` : ""}
        <button type="button" class="pick" aria-pressed="${chosen}" data-k="${esc(g.key)}">${chosen ? "✓ เลือกเส้นนี้แล้ว (กดเพื่อยกเลิก)" : "เลือกเส้นนี้"}</button>
      </article>`;
    }).join("") + `</div>`;
  }
  function tableHTML(S) {
    const rows = [["เวลาเดิน (นาที)", g => g.m.min.toFixed(1)], ["ระยะ (เมตร)", g => Math.round(g.m.len)],
      ["ร่มเงา (คะแนน /100)", g => g.m.shade], ["หลังคาคลุมทาง (%)", g => fmt(g.m.awn)], ["ทางน่าเดิน (คะแนน /100)", g => g.m.walk],
      ["ทางโปร่ง ไม่มีสิ่งกีดขวาง (คะแนน /100)", g => g.m.clear], ["แสงสว่าง (คะแนน /100)", g => g.m.light], ["ช่วงเดินไม่สบาย (ช่วง)", g => g.m.haz.length],
      ["ผ่านขั้นบันได (จุด)", g => g.r.step_edges_on_route ? g.m.stepsOn : "ไม่มีข้อมูล"], ["จุดพัก (จุด)", g => fmt(g.m.rest)]];
    return `<h3>ข้อแลกเปลี่ยน <span class="tag mock">ข้อมูลจำลอง</span></h3>
      <div class="tblwrap" tabindex="0" role="region" aria-label="ตารางเปรียบเทียบตัวเลือก เลื่อนดูได้"><table class="trade">
      <caption class="sr-only">เปรียบเทียบตัวเลือกเส้นทาง แต่ละคอลัมน์คือหนึ่งตัวเลือก</caption>
      <thead><tr><th scope="col">ด้าน</th>${S.gs.map(g => `<th scope="col">ตัวเลือก ${g.i + 1}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(([t, f]) => `<tr><th scope="row">${t}</th>${S.gs.map(g => `<td>${f(g)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
      <div class="note">คะแนนมาจากข้อมูลจำลองของแต่ละช่วงถนน ค่ามากดีกว่า ยกเว้นเวลา ระยะ และช่วงเดินไม่สบาย · ช่วงเดินไม่สบายนับจาก 3 ช่วงที่ต้นทุนสูงสุดต่อเส้นเท่านั้น (แสดง 3 ช่วงที่ต้นทุนสูงสุด)</div>`;
  }
  const profHTML = (uid) => `<div class="lbl2" id="${uid}pl">โปรไฟล์ผู้เดิน (กดครั้งเดียว ป้ายแนะนำเปลี่ยนตาม ยังเลือกเส้นอื่นเองได้)</div>
      <div class="chips2" role="group" aria-labelledby="${uid}pl">${PROFS.map(([v, t]) => `<button type="button" class="profb" data-v="${v}" aria-pressed="${window.PROFK === v}">${t}</button>`).join("")}</div>`;
  function needsHTML(uid) {
    return profHTML(uid) + `<div class="lbl2" id="${uid}nl">ใครเดิน (ใช้เลือกป้ายแนะนำ ไม่ได้เลือกเส้นแทนคุณ)</div>
      <div class="chips2" role="group" aria-labelledby="${uid}nl">${NEEDS.map(([v, t]) => `<button type="button" class="needb" data-v="${v}" aria-pressed="${window.NEEDK === v}">${t}</button>`).join("")}</div>`;
  }
  function neutralText(S, chosenName) {   // อ่านตามลำดับคงที่ ไม่เรียงตามคะแนน
    const t = S.gs.map(g => { const p = phrases(g, S.gs);
      return `ตัวเลือก ${g.i + 1}. ${p.head}. ${g.m.min.toFixed(1)} นาที ${Math.round(g.m.len)} เมตร. ${p.gain.length ? "ได้ " + p.gain.join(" ") + ". " : ""}${p.cost.length ? "แลกกับ " + p.cost.join(" ") + "." : ""}`; }).join(" ");
    const c = S.gs.find(g => g.key === S.sel);
    return `มี ${S.gs.length} ตัวเลือก. ${t} ` + (c ? `คุณเลือกตัวเลือก ${c.i + 1}.` : "คุณยังไม่ได้เลือก ระบบไม่ได้เลือกให้.");
  }

  // ---- ตัวควบคุมหนึ่งชุด (ใช้ทั้งหน้าเส้นทางหลักและช่วงเดินในโหมดท่องเที่ยว) ----------
  function mount(box, d, uid, hooks) {
    d.blocked = d.blocked || d.routes.filter(r => r.status === "blocked");
    const S = {gs: build(d), sel: null, hov: null, d};
    if (hooks.keepSel) { const k = hooks.keepSel(S); if (k) S.sel = k; }
    S.rec = recommend(S.gs, d);
    const paint = () => {
      box.innerHTML = (S.gs.length < 2 ? `<div class="note" role="status">ตอนนี้ทุกโหมดให้เส้นทางเดียวกัน ไม่มีข้อแลกเปลี่ยนให้เลือก</div>` : "") +
        needsHTML(uid) + blockedHTML(S) + cardsHTML(S, uid) + tableHTML(S);
      for (const b of box.querySelectorAll(".needb")) b.onclick = () => { window.NEEDK = b.dataset.v; S.rec = recommend(S.gs, d); paint(); const n = box.querySelector(`.needb[data-v="${b.dataset.v}"]`); n && n.focus(); announce("เปลี่ยนป้ายแนะนำตามที่คุณเลือก ยังไม่ได้เลือกเส้นให้"); hooks.redraw(S); };
      for (const c of box.querySelectorAll(".opt")) {
        const k = c.dataset.k, on = () => { S.hov = k; hooks.redraw(S); }, off = () => { S.hov = null; hooks.redraw(S); };
        c.onmouseenter = on; c.onmouseleave = off; c.addEventListener("focusin", on); c.addEventListener("focusout", (ev) => { if (!c.contains(ev.relatedTarget)) off(); });
        c.onclick = (ev) => { if (!ev.target.closest(".pick")) on(); };
      }
      for (const b of box.querySelectorAll(".pick")) b.onclick = () => {
        S.sel = S.sel === b.dataset.k ? null : b.dataset.k; S.hov = null;
        const g = S.gs.find(x => x.key === S.sel); paint();
        const nb = box.querySelector(`.pick[data-k="${CSS.escape(b.dataset.k)}"]`); nb && nb.focus();
        announce(g ? `เลือกตัวเลือก ${g.i + 1} แล้ว ${phrases(g, S.gs).head}` : "ยกเลิกการเลือกแล้ว");
        hooks.onChoose(S, g); hooks.redraw(S);
      };
      for (const b of box.querySelectorAll(".profb")) b.onclick = () => setProfile(b.dataset.v);
    };
    S.repaint = () => { S.rec = recommend(S.gs, d); paint(); hooks.redraw(S); };
    paint(); hooks.redraw(S); return S;
  }

  // ---- โปรไฟล์ปุ่มเดียว (หน้าแรกและหน้าผลลัพธ์ใช้ชุดเดียวกัน) ----
  let WALK_AUTO = false;   // true = ความเร็ว 0.8 ถูกตั้งโดยโปรไฟล์ผู้สูงอายุ ไม่ใช่ผู้ใช้
  window.setProfile = async function (v) {
    window.PROFK = v;
    for (const b of document.querySelectorAll(".profb")) b.setAttribute("aria-pressed", String(b.dataset.v === v));
    const lab = PROFS.find(x => x[0] === v)[1];
    if (v === "senior" && ST.walk === 1.15) { WALK_AUTO = true; await setWalk(0.8, true); }          // ปรับความเร็วเดิน (ปุ่ม "ช้า" ก็ติดตาม) ผู้ใช้เปลี่ยนเองได้
    else if (v !== "senior" && WALK_AUTO && ST.walk === 0.8) { WALK_AUTO = false; await setWalk(1.15, true); }
    if (!MAIN) return;
    MAIN.repaint();
    const nb = document.querySelector(`#routes .profb[data-v="${v}"]`); if (nb) nb.focus();
    const bl = (MAIN.d.blocked || []).find(b => b.profile === v);
    if (bl) announce(`${lab}: ${bl.message_th || "ไม่พบเส้นทางที่ไม่มีขั้นบันได"} ระบบไม่แนะนำเส้นที่มีขั้นบันไดแทน`);
    else announce(`เลือกโปรไฟล์ ${lab} ป้ายแนะนำย้ายไปตัวเลือกที่เหมาะ ยังเลือกเส้นอื่นเองได้`);
  };
  document.addEventListener("click", (ev) => { const b = ev.target.closest("#startscreen .profb"); if (b) setProfile(b.dataset.v); });

  // ---- หน้าเส้นทางหลัก ----------------------------------------------------------
  let MAIN = null, CHOSEN_KEY = null;
  window.MAINOPT = () => MAIN;
  window.renderRoutes = function () {
    const box = $("routes");
    MAIN = mount(box, DATA, "m", {
      keepSel: (S) => (S.gs.some(g => g.key === CHOSEN_KEY) ? CHOSEN_KEY : (CHOSEN_KEY = null)),
      redraw: (S) => { MAIN = S; drawMap(); },
      onChoose: (S, g) => { CHOSEN_KEY = g ? g.key : null; if (g) focus = g.r.profile; afterRender(false); },
    });
    hazBox();
    $("legend").innerHTML = `<b>ตัวเลือกเส้นทาง (ลายเส้น + เลข)</b>` + MAIN.gs.map(g => `<div><svg aria-hidden="true" viewBox="0 0 56 12"><line x1="3" y1="6" x2="53" y2="6" stroke="${COL[g.i % 7]}" stroke-width="5" stroke-dasharray="${DSH[g.i % 7]}" stroke-linecap="${CAP[g.i % 7]}"/></svg><span>${g.i + 1}. ${esc(phrases(g, MAIN.gs).head)}</span></div>`).join("")
      + `<div><svg aria-hidden="true" viewBox="0 0 56 14"><path d="M28 1L36 13H20Z" fill="#fff3cd" stroke="#000" stroke-width="2"/></svg><span>⚠ ช่วงเดินไม่สบาย · แสดง 3 ช่วงที่ต้นทุนสูงสุด (ข้อมูลจำลอง)</span></div>`
      + `<div><svg aria-hidden="true" viewBox="0 0 56 14"><rect x="1" y="1" width="54" height="12" rx="3" fill="#fff" stroke="#000" stroke-width="2"/></svg><span>▤ บันได · ≋ ผิวขรุขระ · ⛔ ทางเท้าถูกกีด (ข้อมูลจำลอง)</span></div>`;
  };
  const origRP = window.reloadPack;
  window.reloadPack = async function () { await origRP(); if ($("hazbox")) hazBox(); };
  const origDraw = window.drawMap;
  window.drawMap = function () {
    origDraw();
    if (document.body.classList.contains("easy") || !MAIN) return;
    const svg = $("map"), gRoute = svg.children[1]; if (!gRoute) return;
    gRoute.innerHTML = ""; draw(gRoute, MAIN);
  };
  const origAfter = window.afterRender;
  window.afterRender = function (ann) {
    origAfter(ann);
    if (document.body.classList.contains("easy")) return;
    if (!CHOSEN_KEY) {
      $("stepsbox").innerHTML = `<h2>เส้นทางทีละขั้น <span class="tag mock">ข้อมูลจำลอง</span></h2><div class="note" role="status">ยังไม่ได้เลือกเส้นทาง เลือก "เลือกเส้นนี้" ที่ตัวเลือกด้านบนก่อน แล้วรายการทีละขั้นของเส้นนั้นจะแสดงที่นี่</div>
        <div class="grp"><button type="button" class="listen" data-read="route" aria-pressed="false">🔊 ฟังตัวเลือกทั้งหมด</button></div>`;
    } else {
      const g = MAIN && MAIN.gs.find(x => x.key === CHOSEN_KEY);
      if (g) $("stepsbox").insertAdjacentHTML("afterbegin", `<div class="tag pilot">✓ คุณเลือกตัวเลือก ${g.i + 1}</div>`);
    }
  };
  READ.route = () => {
    if (document.body.classList.contains("easy")) return recRoute() && EASY_TEXT(recRoute());
    if (!MAIN) return "";
    const c = MAIN.gs.find(g => g.key === CHOSEN_KEY);
    return neutralText(MAIN) + (c ? " " + STEP_TEXT(c.r) : "");
  };
  // ผู้ใช้ต้องเลือกเอง: เมื่อโหลดข้อมูลใหม่ที่เส้นเปลี่ยน ล้างการเลือกเดิมและประกาศ
  const origRefreshApply = window.applyRoutes;
  window.applyRoutes = function (d) { CHOSEN_KEY = null; origRefreshApply(d); };

  // ---- ช่วงเดินในโหมดท่องเที่ยว ---------------------------------------------------
  window.mountLegOptions = async function (box, fromNode, toNode, hour) {
    box.innerHTML = `<div class="note" role="status">⏳ กำลังโหลดตัวเลือกเส้นทางช่วงนี้…</div>`;
    try {
      const r = await fetch(`/api/routes?hour=${hour}&start=${fromNode}&goal=${toNode}&speed=${ST.walk || 1.15}`);
      const d = await r.json().catch(() => null);
      if (!r.ok || !d || d.error) throw new Error(friendlyError(r.status, d));
      let S = null;
      const hooks = {redraw: (st) => { S = st; if (window.TOUR_REDRAW) window.TOUR_REDRAW(); }, onChoose: () => {}};
      S = mount(box, d, "l" + toNode, hooks);
      window.TOUR_OPT = {S: () => S, draw, box};
      if (window.TOUR_REDRAW) window.TOUR_REDRAW();
    } catch (e) { box.innerHTML = `<div class="err" role="alert">โหลดตัวเลือกไม่สำเร็จ: ${esc(e.message)}</div>`; }
  };
})();
