# -*- coding: utf-8 -*-
"""วาด flow ทั้ง 4 จาก docs/flows/*.mmd เป็น swimlane ใน mockup (แทน Figma ที่โควตาหมด)

อ่าน Mermaid ชุดย่อยที่เราใช้: subgraph, ([..]) {..} [/../] [..], -->, -.->, |label|, style
จัดคอลัมน์ด้วย longest path หลังตัดเส้นย้อนกลับ (DFS) แล้ววาด SVG ทั้งหมดด้วยมือ
โหนดที่มีหน้าจอใน mockup จะกดแล้วไปหน้านั้นได้
"""
import io, os, re, html, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "mockup", "project")

FLOWS = [
    ("1_main_5_levels.mmd", "FlowMain.dc.html", "F1 · Flow หลัก — 5 Level ผู้ใช้",
     "ตั้งแต่เปิดแอปจนเดินจริง และส่งภาพกลับมาให้ระบบคิดเส้นทางใหม่"),
    ("2_auth_roles.mmd", "FlowAuth.dc.html", "F2 · ล็อกอินและยืนยันตัวตน — 4 บทบาท",
     "guest ใช้ได้ทันที · สมาชิกยืนยันเบอร์ · ร้านค้ายืนยันกิจการ · ผู้ดูแลสองขั้น"),
    ("3_vision_reroute.mmd", "FlowVision.dc.html", "F3 · Vision-to-Reroute — ภาพถนนเปลี่ยนเส้นทาง",
     "มีด่านตรวจ schema และ confidence ก่อนยอมให้ผล AI แตะคะแนน"),
    ("4_sponsored_policy.mmd", "FlowSponsor.dc.html", "F4 · Sponsored Stop — ด่านนโยบาย 4 เพดาน",
     "ร้านจ่ายเงินได้ แต่ซื้อความสะดวกของคนเดินไม่ได้"),
]

# โหนดที่มีหน้าจอจริงใน mockup
LINKS = {
    "uStart": "Start.dc.html", "uInput": "Start.dc.html", "aOtp": "Verify.dc.html",
    "aConsent": "Consent.dc.html", "aCards": "Main.dc.html", "uView": "Detail.dc.html",
    "uPhoto": "Vision.dc.html", "iVision": "Vision.dc.html", "iAssist": "Detail.dc.html",
    "bShow": "Merchant.dc.html", "bDrop": "Merchant.dc.html", "aWarn": "States.dc.html",
    "gRole": "Login.dc.html", "mPhone": "Login.dc.html", "mCode": "Verify.dc.html",
    "mLock": "Verify.dc.html", "mConsent": "Consent.dc.html", "rDocs": "MerchantVerify.dc.html",
    "rTerms": "MerchantVerify.dc.html", "rWait": "MerchantVerify.dc.html", "mDone": "Account.dc.html",
    "gLimit": "Account.dc.html", "pLogin": "Verify.dc.html", "pPhoto": "Vision.dc.html",
    "oNew": "Vision.dc.html", "pStop": "States.dc.html", "sBadge": "Merchant.dc.html",
    "xTime": "Merchant.dc.html", "xComfort": "Merchant.dc.html", "bWhy": "Merchant.dc.html",
}

NODE_RE = re.compile(r'^\s*(\w+)(\(\[|\{|\[/|\[)"(.+?)"(\]\)|\}|/\]|\])\s*$')
EDGE_RE = re.compile(r'(\w+)\s*(-\.->|-->)\s*(?:\|"(.+?)"\|\s*)?')


def parse(path):
    lanes, nodes, edges, styles = [], {}, [], {}
    cur = None
    for line in io.open(path, encoding="utf-8"):
        line = line.rstrip()
        m = re.match(r'\s*subgraph (\w+) \["(.+)"\]', line)
        if m:
            cur = m.group(1); lanes.append((cur, m.group(2))); continue
        if line.strip() == "end":
            cur = None; continue
        m = re.match(r'\s*style (\w+) fill:(#\w+),stroke:(#\w+)', line)
        if m:
            styles[m.group(1)] = (m.group(2), m.group(3)); continue
        m = NODE_RE.match(line)
        if m and cur:
            shape = {"([": "term", "{": "dec", "[/": "io", "[": "box"}[m.group(2)]
            nodes[m.group(1)] = dict(id=m.group(1), lane=cur, shape=shape, text=m.group(3))
            continue
        if "-->" in line or "-.->" in line:
            s = line.strip()
            parts = EDGE_RE.findall(s + " ")
            # สายต่อกันแบบ a --> b --> c
            toks = re.split(r'\s*(-\.->|-->)\s*', s)
            i = 0
            while i + 2 < len(toks):
                a = toks[i]; arrow = toks[i + 1]; b = toks[i + 2]
                lab = None
                mm = re.match(r'\|"(.+?)"\|\s*(\w+)', b)
                if mm:
                    lab, b = mm.group(1), mm.group(2)
                edges.append(dict(a=a.strip(), b=b.strip(), dashed=arrow == "-.->", label=lab))
                toks[i + 2] = b
                i += 2
    return lanes, nodes, edges, styles


def layer(nodes, edges):
    order = list(nodes)
    out = {n: [] for n in nodes}
    for i, e in enumerate(edges):
        out[e["a"]].append(i)
    indeg = {n: 0 for n in nodes}
    for e in edges:
        indeg[e["b"]] += 1
    starts = [n for n in order if indeg[n] == 0] or order[:1]
    state, back = {}, set()

    def dfs(n):
        state[n] = 1
        for i in out[n]:
            b = edges[i]["b"]
            if edges[i]["dashed"] and state.get(b) is not None:
                back.add(i); continue
            if state.get(b) == 1:
                back.add(i)
            elif b not in state:
                dfs(b)
        state[n] = 2
    for s in starts + order:
        if s not in state:
            dfs(s)
    for i, e in enumerate(edges):  # เส้นประที่เหลือก็ถือเป็นย้อนกลับเสมอ ถ้าชี้ไปทางซ้าย
        pass
    col = {n: 0 for n in nodes}
    for _ in range(len(nodes)):
        changed = False
        for i, e in enumerate(edges):
            if i in back:
                continue
            if col[e["b"]] < col[e["a"]] + 1:
                col[e["b"]] = col[e["a"]] + 1; changed = True
        if not changed:
            break
    return col, back


def esc(s):
    return html.escape(s, quote=True)


import unicodedata
HARD = []
CUTS = ["หรือ", "ใช้", "เหนือ", "ขอบฟ้า", "ปลายทาง", "ตำแหน่ง", "ดวงอาทิตย์", "และ", "กิจกรรม", "แทน",
        "ร่มเงา", "ด้วย", "ความ", "ยินยอม", "เส้นทาง", "คะแนน", "ให้", "ได้", "แล้ว", "ก่อน", "ซ้ำ",
        "ผ่าน", "ไม่", "ถูกต้อง", "ครบ", "ข้อมูล", "เอกสาร", "อนุมัติ", "สิทธิ์", "รหัส", "ยืนยัน",
        "เวลา", "ร้าน", "เกิน", "ลด", "แต้ม", "ตรวจ", "ส่ง", "ภาพ", "ถนน", "สภาพ", "จาก", "อ่าน",
        "อธิบาย", "เป็น", "ภาษา", "คน", "พร้อม", "บอก", "เพิ่ม", "เหตุผล", "แสดง", "เลือก", "ใหม่",
        "ปัญหา", "ที่", "พบ", "เริ่ม", "กิจการ", "จดทะเบียน", "ผู้ดูแล", "ขั้น", "ที่สอง", "รายงาน",
        "ปลด", "ล็อก", "ทับ", "บันทึก", "เปลี่ยน", "แจ้ง", "ปรับ", "เงื่อนไข", "รอบ", "ถัดไป",
        "เหมาะ", "แวะ", "ปกติ", "ส่วนต่าง", "โควตา", "ป้าย", "ปิด", "ขอ", "เป็น", "คำนวณ", "สูตร", "ทุก"]


def vlen(s):
    return sum(1 for c in s if unicodedata.category(c) not in ("Mn", "Mc"))


def split_long(w, n):
    out = []
    while vlen(w) > n:
        best = 0
        for k in range(1, len(w)):
            if vlen(w[:k]) > n:
                break
            if any(w.startswith(c, k) for c in CUTS) and unicodedata.category(w[k]) not in ("Mn", "Mc"):
                best = k
        if not best:
            HARD.append(w)
            best = max(k for k in range(1, len(w)) if vlen(w[:k]) <= n)
        out.append(w[:best]); w = w[best:]
    out.append(w)
    return out


def wrap(text, n):
    """ตัดบรรทัดไทย: ใช้ช่องว่างก่อน ถ้าคำยาวเกินให้ตัดหน้าคำที่รู้จัก ไม่ตัดกลางคำ"""
    words, lines, cur = [], [], ""
    for w in text.split(" "):
        words += split_long(w, n)
    for w in words:
        joiner = " " if cur and not (vlen(cur) and False) else ""
        if cur and vlen(cur) + 1 + vlen(w) > n:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w) if cur else w
    lines.append(cur)
    return lines


COLW, NW, NH, DW, DH = 214, 178, 72, 184, 100
LANE_LABEL, PADX, ROWH, LANE_PAD = 176, 40, 118, 26
RED = ("#FFCDC2", "#FF7556")


def build(src, fname, title, sub):
    lanes, nodes, edges, styles = parse(os.path.join(ROOT, "docs", "flows", src))
    col, back = layer(nodes, edges)
    # จัดแถวในแต่ละ lane: โหนดคอลัมน์เดียวกันใน lane เดียวกันซ้อนลงล่าง
    slot = {}
    rows_in_lane = {l: 1 for l, _ in lanes}
    seen = {}
    for n in nodes:
        key = (nodes[n]["lane"], col[n])
        k = seen.get(key, 0)
        slot[n] = k; seen[key] = k + 1
        rows_in_lane[nodes[n]["lane"]] = max(rows_in_lane[nodes[n]["lane"]], k + 1)
    ncols = max(col.values()) + 1
    W = LANE_LABEL + PADX * 2 + ncols * COLW
    top = 176
    lane_y, y = {}, top
    for l, _ in lanes:
        h = rows_in_lane[l] * ROWH + LANE_PAD * 2
        lane_y[l] = (y, h); y += h + 12
    H = y + 150
    W = max(W, 1440)

    def pos(n):
        ly, lh = lane_y[nodes[n]["lane"]]
        cx = LANE_LABEL + PADX + col[n] * COLW + COLW / 2
        cy = ly + LANE_PAD + slot[n] * ROWH + ROWH / 2
        return cx, cy

    def half(n):
        return (DW / 2, DH / 2) if nodes[n]["shape"] == "dec" else (NW / 2, NH / 2)

    svg = []
    # lanes
    for i, (l, name) in enumerate(lanes):
        ly, lh = lane_y[l]
        fill, stroke = styles.get(l, ("#EEE", "#BBB"))
        svg.append('<rect x="24" y="%d" width="%d" height="%d" rx="14" fill="%s" fill-opacity=".38" stroke="%s" stroke-opacity=".6"/>'
                   % (ly, W - 48, lh, fill, stroke))
        svg.append('<rect x="24" y="%d" width="%d" height="%d" rx="14" fill="%s" fill-opacity=".9"/>'
                   % (ly, LANE_LABEL - 12, lh, fill))
        for j, ln in enumerate(wrap(name, 14)):
            svg.append('<text x="40" y="%d" font-size="15" font-weight="700" fill="#16211F">%s</text>'
                       % (ly + 34 + j * 22, esc(ln)))
    # edges ก่อนโหนด
    labels = []
    for i, e in enumerate(edges):
        a, b = e["a"], e["b"]
        ax, ay = pos(a); bx, by = pos(b)
        hax, hay = half(a); hbx, hby = half(b)
        is_back = bx <= ax
        same_lane_skip = (not is_back and nodes[a]["lane"] == nodes[b]["lane"] and col[b] - col[a] > 1
                          and any(nodes[m]["lane"] == nodes[a]["lane"] and col[a] < col[m] < col[b]
                                  and abs(pos(m)[1] - ay) < 30 for m in nodes))
        if same_lane_skip:
            # ข้ามโหนดในเลนเดียวกัน: โค้งขึ้นเหนือโหนด แล้วลงหัวโหนดปลายทาง
            sx, sy, tx, ty = ax + hax * .4, ay - hay, bx - hbx * .4, by - hby - 6
            up = lane_y[nodes[a]["lane"]][0] + 6
            d = "M%.0f,%.0f C%.0f,%.0f %.0f,%.0f %.0f,%.0f" % (sx, sy, sx + 40, up, tx - 40, up, tx, ty)
            lx, ly2 = (sx + tx) / 2, up + 14
        elif not is_back:
            sx, sy, tx, ty = ax + hax, ay, bx - hbx - 6, by
            dx = max(40, (tx - sx) * .5)
            d = "M%.0f,%.0f C%.0f,%.0f %.0f,%.0f %.0f,%.0f" % (sx, sy, sx + dx, sy, tx - dx, ty, tx, ty)
            t = .3
            bz = lambda p0, p1, p2, p3: (1-t)**3*p0 + 3*(1-t)**2*t*p1 + 3*(1-t)*t*t*p2 + t**3*p3
            lx, ly2 = bz(sx, sx + dx, tx - dx, tx), bz(sy, sy, ty, ty)
        else:
            # ย้อนกลับ: ออกล่างโหนด ลอดใต้ แล้วเข้าล่างโหนดปลายทาง
            sx, sy, tx, ty = ax, ay + hay, bx, by + hby + 6
            dip = max(sy, ty) + 46 + (abs(ax - bx) / COLW) * 4
            d = "M%.0f,%.0f C%.0f,%.0f %.0f,%.0f %.0f,%.0f" % (sx, sy, sx, dip, tx, dip, tx, ty)
            lx, ly2 = (sx + tx) / 2, dip - 10
        dash = ' stroke-dasharray="6 6"' if e["dashed"] else ''
        color = "#8A7F6A" if e["dashed"] else "#3D4A47"
        svg.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.8"%s marker-end="url(#ah%s)" class="ed"/>'
                   % (d, color, dash, "d" if e["dashed"] else ""))
        if e["label"]:
            w = 18 + len(e["label"]) * 7.2
            labels.append('<g><rect x="%.0f" y="%.0f" width="%.0f" height="22" rx="11" fill="#FFFDF8" stroke="#D8D0BE"/>'
                          '<text x="%.0f" y="%.0f" font-size="12.5" font-weight="600" text-anchor="middle" fill="#16211F">%s</text></g>'
                          % (lx - w / 2, ly2 - 11, w, lx, ly2 + 4.5, esc(e["label"])))
    svg += labels
    # nodes
    for n, nd in nodes.items():
        cx, cy = pos(n)
        fill, stroke = styles.get(n, ("#FFFDF8", "#55656A"))
        delay = "%.2fs" % (0.04 * col[n])
        sh = nd["shape"]
        g = ['<g class="nd" style="animation-delay:%s">' % delay]
        if sh == "dec":
            pts = "%.0f,%.0f %.0f,%.0f %.0f,%.0f %.0f,%.0f" % (cx, cy - DH / 2, cx + DW / 2, cy, cx, cy + DH / 2, cx - DW / 2, cy)
            f = fill if n in styles else "#FFF6DF"; s = stroke if n in styles else "#B07D10"
            g.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.8"/>' % (pts, f, s))
            lines, fs, lh = wrap(nd["text"], 12), 12.5, 16
        else:
            x, y0 = cx - NW / 2, cy - NH / 2
            if sh == "term":
                f = fill if n in styles else "#16211F"; s = stroke if n in styles else "#16211F"
                g.append('<rect x="%.0f" y="%.0f" width="%d" height="%d" rx="32" fill="%s" stroke="%s" stroke-width="1.8"/>' % (x, y0, NW, NH, f, s))
            elif sh == "io":
                k = 12
                pts = "%.0f,%.0f %.0f,%.0f %.0f,%.0f %.0f,%.0f" % (x + k, y0, x + NW, y0, x + NW - k, y0 + NH, x, y0 + NH)
                f = fill if n in styles else "#E6F2F1"; s = stroke if n in styles else "#0E5C5F"
                g.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.8"/>' % (pts, f, s))
            else:
                f = fill if n in styles else "#FFFDF8"; s = stroke if n in styles else "#7D8A86"
                g.append('<rect x="%.0f" y="%.0f" width="%d" height="%d" rx="10" fill="%s" stroke="%s" stroke-width="1.6"/>' % (x, y0, NW, NH, f, s))
            lines, fs, lh = wrap(nd["text"], 17), 13, 17
        tc = "#FFFDF8" if (sh == "term" and n not in styles) else "#16211F"
        lines = lines[:4]
        y1 = cy - (len(lines) - 1) * lh / 2 + 4.5
        for j, ln in enumerate(lines):
            g.append('<text x="%.0f" y="%.0f" font-size="%s" font-weight="%s" text-anchor="middle" fill="%s">%s</text>'
                     % (cx, y1 + j * lh, fs, "600" if sh in ("dec", "term") else "500", tc, esc(ln)))
        if n in LINKS:
            g.append('<circle cx="%.0f" cy="%.0f" r="9" fill="#0E5C5F"/><path d="M%.0f,%.0f l4,-4 m-3.5,0 h3.5 v3.5" stroke="#fff" stroke-width="1.6" fill="none"/>'
                     % (cx + (DW / 2 - 18 if sh == "dec" else NW / 2 - 4), cy - (8 if sh == "dec" else NH / 2 - 4),
                        cx + (DW / 2 - 18 if sh == "dec" else NW / 2 - 4) - 2, cy - (8 if sh == "dec" else NH / 2 - 4) + 2))
        g.append('</g>')
        body = "".join(g)
        if n in LINKS:
            body = '<a href="%s" aria-label="%s — เปิดหน้าจอ">%s</a>' % (LINKS[n], esc(nd["text"]), body)
        svg.append(body)

    ndec = sum(1 for n in nodes.values() if n["shape"] == "dec")
    legend_y = H - 96
    legend = (
        '<g transform="translate(24,%d)" font-size="13" fill="#16211F">'
        '<rect width="1240" height="64" rx="12" fill="#FFFDF8" stroke="#E4DDCD"/>'
        '<rect x="20" y="20" width="44" height="24" rx="12" fill="#16211F"/><text x="72" y="37">เริ่ม/จบ</text>'
        '<rect x="150" y="20" width="44" height="24" rx="6" fill="#FFFDF8" stroke="#7D8A86"/><text x="202" y="37">ขั้นตอน</text>'
        '<polygon points="290,20 312,32 290,44 268,32" fill="#FFF6DF" stroke="#B07D10"/><text x="322" y="37">เงื่อนไขตัดสินใจ</text>'
        '<polygon points="452,20 492,20 484,44 444,44" fill="#E6F2F1" stroke="#0E5C5F"/><text x="502" y="37">ผู้ใช้ป้อนข้อมูล</text>'
        '<rect x="622" y="20" width="44" height="24" rx="6" fill="#FFCDC2" stroke="#FF7556"/><text x="674" y="37">ทางผิดพลาด / ปฏิเสธ</text>'
        '<line x1="830" y1="32" x2="870" y2="32" stroke="#8A7F6A" stroke-width="1.8" stroke-dasharray="6 6"/><text x="880" y="37">ย้อนกลับ / ทางเลือก</text>'
        '<circle cx="1040" cy="32" r="9" fill="#0E5C5F"/><text x="1056" y="37">กดเพื่อเปิดหน้าจอ</text>'
        '</g>' % legend_y)

    extra = ('.nd{animation:rise .5s cubic-bezier(.2,.7,.2,1) both}.ed{animation:fade .9s ease .3s both}'
             'a .nd{cursor:pointer;transition:filter .2s}a:hover .nd{filter:drop-shadow(0 4px 10px rgba(14,92,95,.35))}')
    page = head(title).replace('</style>\n</helmet>', extra + '\n</style>\n</helmet>') + (
        '<main style="width:%dpx;height:%dpx;position:relative;background:#F4F1E9">'
        '<header style="padding:40px 48px 0" class="rise">'
        '<div style="font-size:13px;font-weight:600;color:#55656A;letter-spacing:.04em">BANGKOK COMFORT ROUTER · USER FLOW</div>'
        '<h1 style="font-family:\'Noto Serif Thai\',serif;font-size:32px;line-height:1.4;margin:6px 0 4px">%s</h1>'
        '<p style="margin:0;font-size:16px;line-height:1.6;color:#55656A">%s · %d ขั้นตอน · %d จุดตัดสินใจ · %d lane</p>'
        '</header>'
        '<svg width="%d" height="%d" viewBox="0 0 %d %d" style="position:absolute;left:0;top:0" font-family="Noto Sans Thai, Tahoma, sans-serif" role="img" aria-label="%s">'
        '<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#3D4A47"/></marker>'
        '<marker id="ahd" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#8A7F6A"/></marker></defs>'
        '%s%s</svg></main>' % (W, H, esc(title.split(" · ", 1)[1]), esc(sub), len(nodes), ndec, len(lanes),
                                W, H, W, H, esc(title), "".join(svg), legend))
    page += tail("class Component extends DCLogic {\n  renderVals() { return {}; }\n}", W, H)
    io.open(os.path.join(OUT, fname), "w", encoding="utf-8").write(page)
    return W, H, len(nodes), ndec, len(edges), len(back)


if __name__ == "__main__":
    for src, fname, title, sub in FLOWS:
        print(fname, build(src, fname, title, sub))
    print("ตัดกลางคำ:", sorted(set(HARD)))
