# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header

D = json.load(open('/tmp/mock_data.json'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')

KW = {'arterial': 9, 'local_street': 7, 'market_alley': 5, 'arcade': 5, 'lane': 4, 'alley': 4, 'footway': 3}
P = D['P']
EDGES = [{'x1': P[a][0], 'y1': P[a][1], 'x2': P[b][0], 'y2': P[b][1], 'w': KW.get(k, 5)} for a, b, k in D['edges']]


def sky_xy(h, alt):
    x = 16 + (h - 6) * (348 / 17.0)
    y = max(10, min(92, 64 - alt * 0.85))
    return round(x, 1), round(y, 1)


ARC = ' '.join(('M' if i == 0 else 'L') + '%s %s' % sky_xy(h, D['hours'][str(h)]['alt'])
               for i, h in enumerate(range(6, 24)))

HOURS = {}
for h in range(6, 24):
    x = D['hours'][str(h)]
    sx, sy = sky_xy(h, x['alt'])
    HOURS[h] = {
        'alt': x['alt'], 'az': x['az'], 'blend': x['blend'], 'mode': x['mode'], 'w': x['w'],
        'sx': sx, 'sy': sy,
        'a': {k: x['auto'][k] for k in ('min', 'm', 'c', 's', 'path', 'why', 'streets')},
        'f': x['fast'], 'd': x['day'], 'n': x['night'],
    }
DATA = json.dumps({'H': HOURS, 'E': EDGES}, ensure_ascii=False, separators=(',', ':'))

html = head('Comfort Router — เปรียบเทียบเส้นทางตามเวลา') + header('Main.dc.html') + '''
<div style="display:flex;flex-wrap:wrap;align-items:stretch;min-height:1056px">

  <section aria-label="ควบคุมเวลาและเส้นทาง" style="flex:0 0 440px;max-width:100%;box-sizing:border-box;padding:24px;display:flex;flex-direction:column;gap:24px;background:#FFFDF8;border-right:1px solid #E4DDCD">

    <div class="rise">
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#55656A;margin-bottom:8px">การเดินทาง</div>
      <div style="display:flex;align-items:center;gap:12px">
        <div style="display:flex;flex-direction:column;align-items:center;gap:4px;padding-top:4px" aria-hidden="true">
          <span style="width:10px;height:10px;border-radius:50%;border:2.5px solid #16211F;background:#FFFDF8"></span>
          <span style="width:2px;height:22px;background:repeating-linear-gradient(#B9B0A0 0 3px,transparent 3px 6px)"></span>
          <span style="width:10px;height:10px;border-radius:50%;background:#16211F"></span>
        </div>
        <div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:10px">
          <div style="font-size:16px;font-weight:600;line-height:1.5">MRT วัดมังกร ทางออก 1</div>
          <div style="font-size:16px;font-weight:600;line-height:1.5">Coffee Talad Noi · ตลาดน้อย</div>
        </div>
        <a href="Start.dc.html" style="font-size:14px;font-weight:600;text-decoration:none;padding:10px 14px;border-radius:10px;border:1.5px solid #E4DDCD;color:#16211F">แก้ไข</a>
      </div>
    </div>

    <div class="rise d1">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px">
        <label for="hourSlider" style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#55656A">เวลาออกเดินทาง</label>
        <span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:{{modeBg}};color:{{modeFg}};transition:background .5s,color .5s">{{mode}}</span>
      </div>
      <div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.1;font-variant-numeric:tabular-nums;margin-bottom:12px">{{clock}}</div>

      <svg viewBox="0 0 380 100" style="width:100%;height:auto;display:block;border-radius:14px;background:{{sky}};transition:background .7s ease" role="img" aria-label="ตำแหน่งดวงอาทิตย์ตามเวลา มุมเงย {{alt}} องศา">
        <path d="''' + ARC + '''" fill="none" stroke="{{arcColor}}" stroke-width="1.5" stroke-dasharray="3 5" style="transition:stroke .7s"/>
        <line x1="8" y1="64" x2="372" y2="64" stroke="{{horizon}}" stroke-width="1.5" style="transition:stroke .7s"/>
        <text x="372" y="58" text-anchor="end" font-size="10" font-family="Noto Sans Thai,sans-serif" fill="{{horizon}}">ขอบฟ้า</text>
        <circle style="cx:{{sx}}px;cy:{{sy}}px;transition:cx .6s cubic-bezier(.2,.7,.2,1),cy .6s cubic-bezier(.2,.7,.2,1),fill .6s" r="10" fill="{{sunFill}}"/>
        <circle style="cx:{{sx}}px;cy:{{sy}}px;transition:cx .6s cubic-bezier(.2,.7,.2,1),cy .6s cubic-bezier(.2,.7,.2,1)" r="16" fill="{{sunFill}}" opacity="{{glow}}"/>
        <text x="16" y="92" font-size="10" font-family="Noto Sans Thai,sans-serif" fill="{{horizon}}">06</text>
        <text x="190" y="92" text-anchor="middle" font-size="10" font-family="Noto Sans Thai,sans-serif" fill="{{horizon}}">15</text>
        <text x="364" y="92" text-anchor="end" font-size="10" font-family="Noto Sans Thai,sans-serif" fill="{{horizon}}">23</text>
      </svg>

      <input id="hourSlider" type="range" min="6" max="23" step="1" value="{{hour}}" onInput="{{setHour}}" style="width:100%;margin:16px 0 4px;accent-color:#16211F;height:24px">

      <div style="font-size:13px;color:#55656A;line-height:1.6">ดวงอาทิตย์มุมเงย <b style="color:#16211F;font-variant-numeric:tabular-nums">{{alt}}°</b> · ทิศ <b style="color:#16211F;font-variant-numeric:tabular-nums">{{az}}°</b> · ความเป็นกลางวัน <b style="color:#16211F;font-variant-numeric:tabular-nums">{{blendPct}}%</b></div>

      <div style="margin-top:16px;display:flex;flex-direction:column;gap:8px">
        <sc-for list="{{weights}}" as="w" hint-placeholder-count="3">
          <div style="display:flex;align-items:center;gap:12px;font-size:13px">
            <span style="width:96px;color:#55656A">{{w.label}}</span>
            <div style="flex:1;height:6px;border-radius:3px;background:#ECE6D8;overflow:hidden"><div class="bar" style="height:100%;border-radius:3px;background:{{w.color}};width:{{w.pct}}%"></div></div>
            <span style="width:36px;text-align:right;font-variant-numeric:tabular-nums;font-weight:600">{{w.val}}</span>
          </div>
        </sc-for>
      </div>
      <div style="font-size:12px;color:#55656A;margin-top:8px;line-height:1.6">น้ำหนักไล่ต่อเนื่องตามมุมดวงอาทิตย์ ไม่ใช่สวิตช์ที่ 17:00</div>
    </div>

    <a href="Detail.dc.html" class="rise d2 lift" style="display:block;text-decoration:none;color:#16211F;padding:20px;border-radius:18px;background:#FFFFFF;border:2px solid #5A3E8E;box-shadow:0 0 0 4px #EAE3F5">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
        <div>
          <div style="font-size:12px;font-weight:600;color:#5A3E8E;letter-spacing:.06em;text-transform:uppercase">แนะนำสำหรับเวลานี้</div>
          <div style="font-size:20px;font-weight:700;margin-top:4px">ตามเวลาจริง</div>
        </div>
        <div style="text-align:right">
          <div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1;color:#5A3E8E;font-variant-numeric:tabular-nums">{{aC}}</div>
          <div style="font-size:12px;color:#55656A">Comfort / 100</div>
        </div>
      </div>
      <div style="display:flex;gap:16px;margin-top:12px;font-size:14px;font-variant-numeric:tabular-nums">
        <span><b>{{aMin}}</b> นาที</span><span><b>{{aM}}</b> ม.</span><span>เดินต่อถึง MRT <b>4.4</b> นาที</span>
      </div>
      <div style="font-size:14px;line-height:1.6;color:#3E4D51;margin-top:8px">{{aWhy}}</div>
      <div style="display:flex;flex-direction:column;gap:8px;margin-top:16px">
        <sc-for list="{{scores}}" as="s" hint-placeholder-count="5">
          <div style="display:flex;align-items:center;gap:12px;font-size:13px;opacity:{{s.op}};transition:opacity .5s">
            <span style="width:96px">{{s.label}}</span>
            <div style="flex:1;height:8px;border-radius:4px;background:#ECE6D8;overflow:hidden"><div class="bar" style="height:100%;border-radius:4px;background:{{s.color}};width:{{s.pct}}%"></div></div>
            <span style="width:56px;text-align:right;font-variant-numeric:tabular-nums;font-weight:600">{{s.text}}</span>
          </div>
        </sc-for>
      </div>
      <div style="font-size:12px;color:#55656A;margin-top:12px">{{scoreNote}} · ดูรายละเอียดทีละช่วง &rarr;</div>
    </a>

    <div class="rise d3">
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#55656A;margin-bottom:8px">เทียบกับทางเลือกอื่น · ใช้สูตรคะแนนเดียวกันของเวลานี้</div>
      <div style="border:1px solid #E4DDCD;border-radius:14px;overflow:hidden;background:#FFFFFF">
        <sc-for list="{{others}}" as="o" hint-placeholder-count="3">
          <div style="display:flex;align-items:center;gap:12px;padding:12px 16px;border-top:{{o.border}}">
            <span style="width:22px;height:4px;border-radius:2px;background:{{o.color}}" aria-hidden="true"></span>
            <span style="flex:1;font-size:14px;font-weight:600">{{o.label}}</span>
            <span style="font-size:13px;color:#55656A;font-variant-numeric:tabular-nums">{{o.min}} นาที</span>
            <span style="width:76px;text-align:right;font-size:13px;font-variant-numeric:tabular-nums"><b>{{o.c}}</b> <span style="color:#55656A">Comfort</span></span>
          </div>
        </sc-for>
      </div>
    </div>
  </section>

  <section aria-label="แผนที่" style="flex:999 1 560px;min-width:0;position:relative;background:#E9E4D8;min-height:720px">
    <svg viewBox="0 0 860 800" preserveAspectRatio="xMidYMid meet" style="width:100%;height:100%;display:block;position:absolute;inset:0" role="img" aria-label="แผนที่ pilot corridor แสดงเส้นทางที่แนะนำ">
      <g class="fade">
        <sc-for list="{{edges}}" as="e" hint-placeholder-count="12">
          <line x1="{{e.x1}}" y1="{{e.y1}}" x2="{{e.x2}}" y2="{{e.y2}}" stroke="#D3CBB8" stroke-width="{{e.w}}" stroke-linecap="round"/>
        </sc-for>
      </g>
      <path style="d:path('{{fPath}}');transition:d .7s" fill="none" stroke="#7C8C90" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" class="flow"/>
      <path style="d:path('{{aPath}}');transition:d .8s cubic-bezier(.6,0,.2,1)" fill="none" stroke="#FFFDF8" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" class="route"/>
      <path style="d:path('{{aPath}}');transition:d .8s cubic-bezier(.6,0,.2,1)" fill="none" stroke="#5A3E8E" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" class="route"/>
      <circle cx="117" cy="124" r="8" fill="#16211F" class="ring"/>
      <circle cx="117" cy="124" r="11" fill="#FFFDF8" stroke="#16211F" stroke-width="4"/>
      <circle cx="676" cy="541" r="8" fill="#5A3E8E" class="ring"/>
      <circle cx="676" cy="541" r="12" fill="#16211F"/>
      <circle cx="790" cy="625" r="9" fill="#0E5C5F"/>
      <text x="136" y="112" font-size="17" font-weight="600" font-family="Noto Sans Thai,sans-serif" fill="#16211F">MRT วัดมังกร</text>
      <text x="560" y="582" font-size="17" font-weight="600" font-family="Noto Sans Thai,sans-serif" fill="#16211F">Coffee Talad Noi</text>
      <text x="700" y="658" font-size="14" font-family="Noto Sans Thai,sans-serif" fill="#0E5C5F">MRT หัวลำโพง · 4.4 นาที</text>
    </svg>

    <div class="rise d2" style="position:absolute;top:20px;left:20px;background:rgba(255,253,248,.95);padding:12px 16px;border-radius:14px;box-shadow:0 4px 18px rgba(22,33,31,.08);font-size:13px;line-height:1.9">
      <div style="display:flex;align-items:center;gap:8px"><span style="width:24px;height:5px;border-radius:3px;background:#5A3E8E" aria-hidden="true"></span>ตามเวลาจริง (แนะนำ)</div>
      <div style="display:flex;align-items:center;gap:8px"><span style="width:24px;height:0;border-top:4px dashed #7C8C90" aria-hidden="true"></span>เร็วที่สุด</div>
      <div style="display:flex;align-items:center;gap:8px"><span style="width:11px;height:11px;border-radius:50%;background:#0E5C5F" aria-hidden="true"></span>ทางเข้ารถไฟฟ้า</div>
    </div>

    <div class="rise d3" style="position:absolute;top:20px;right:20px;background:rgba(255,253,248,.95);padding:12px;border-radius:14px;box-shadow:0 4px 18px rgba(22,33,31,.08);display:flex;align-items:center;gap:12px">
      <svg width="64" height="64" viewBox="0 0 80 80" role="img" aria-label="ทิศของดวงอาทิตย์ {{az}} องศา">
        <circle cx="40" cy="40" r="34" fill="#F4F1E9" stroke="#E4DDCD" stroke-width="2"/>
        <text x="40" y="17" text-anchor="middle" font-size="10" font-weight="700" font-family="Noto Sans Thai,sans-serif" fill="#55656A">N</text>
        <g style="transform:rotate({{az}}deg);transform-origin:40px 40px;transition:transform .7s cubic-bezier(.2,.7,.2,1)">
          <line x1="40" y1="40" x2="40" y2="14" stroke="{{sunFill}}" stroke-width="3" stroke-linecap="round"/>
          <circle cx="40" cy="14" r="6" fill="{{sunFill}}"/>
        </g>
        <circle cx="40" cy="40" r="3" fill="#16211F"/>
      </svg>
      <div style="font-size:12px;line-height:1.6;max-width:150px;color:#3E4D51">{{compass}}</div>
    </div>

    <a href="Vision.dc.html" class="rise d4 lift" style="position:absolute;bottom:56px;right:20px;display:flex;align-items:center;gap:12px;text-decoration:none;color:#FFFDF8;background:#16211F;padding:14px 18px;border-radius:14px;font-size:15px;font-weight:600">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#E9A979" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="6" width="18" height="14" rx="3"/><circle cx="12" cy="13" r="3.5"/><path d="M8 6l1.5-2h5L16 6"/></svg>
      เจอทางมืดหรือมีสิ่งกีดขวาง? ส่งภาพ
    </a>

    <div style="position:absolute;bottom:16px;right:20px;font-size:12px;color:#3E4D51;background:rgba(255,253,248,.9);padding:4px 10px;border-radius:8px">© OpenStreetMap contributors · พิกัดยังเป็นผังจำลอง</div>
  </section>
</div>
'''

script = '''class Component extends DCLogic {
  renderVals() {
    const D = ''' + DATA + ''';
    const hour = (this.state && this.state.hour != null) ? Number(this.state.hour) : 14;
    const h = D.H[hour] || D.H[14];
    const day = h.alt > 0.5, dusk = h.alt > -6 && h.alt <= 14;
    const sky = day ? (h.alt > 14 ? '#DCEBE7' : '#F3DEC8') : (dusk ? '#E8CDB8' : '#1F2B38');
    const horizon = (!day && !dusk) ? '#8A98A8' : '#7A8A8E';
    const w = h.w;
    const wl = [
      { label: 'ร่มเงา', val: w.shade, max: 1.4, color: '#0E5C5F' },
      { label: 'แสงสว่าง', val: w.lighting, max: 1.6, color: '#A94C17' },
      { label: 'กิจกรรม', val: -w.activity, max: 0.6, color: '#5A3E8E' },
    ].map(x => ({ label: x.label, color: x.color, val: x.val.toFixed(2), pct: Math.round(100 * x.val / x.max) }));
    const relShade = w.shade > 0.05, relLight = w.lighting > 0.05, relAct = w.activity < -0.05;
    const s = h.a.s;
    const mk = (label, v, rel, color, nightNA) => ({
      label, color: rel ? color : '#B9B0A0', op: rel ? 1 : 0.55,
      pct: nightNA ? 0 : v, text: nightNA ? 'ไม่นับ' : String(v),
    });
    const scores = [
      mk('ร่มเงา', s.shade, relShade, '#0E5C5F', !day),
      mk('แสงสว่าง', s.lighting, relLight, '#A94C17', false),
      mk('กิจกรรม', s.activity, relAct, '#5A3E8E', false),
      mk('ความน่าเดิน', s.walkability, true, '#16211F', false),
      mk('ทางโปร่ง', s.clearance, true, '#16211F', false),
    ];
    const others = [
      { label: 'เร็วที่สุด', min: h.f.min.toFixed(1), c: h.f.c, color: '#7C8C90' },
      { label: 'สบายกลางวัน', min: h.d.min.toFixed(1), c: h.d.c, color: '#0E5C5F' },
      { label: 'กลางคืนมีชีวิต', min: h.n.min.toFixed(1), c: h.n.c, color: '#A94C17' },
    ].map((o, i) => Object.assign(o, { border: i ? '1px solid #EFE9DC' : 'none' }));
    const compass = day
      ? 'แดดมาจากทิศ ' + Math.round(h.az) + '° ถนนที่วางขวางแนวแดดจะได้เงาจากอาคาร'
      : 'ดวงอาทิตย์ลับขอบฟ้าแล้ว ระบบใช้แสงสว่างและกิจกรรมแทนร่มเงา';
    return {
      hour,
      setHour: (e) => this.setState({ hour: e.target.value }),
      clock: String(hour).padStart(2, '0') + ':00',
      mode: h.mode,
      modeBg: day ? '#E3EFED' : (dusk ? '#FBEED9' : '#1F2B38'),
      modeFg: day ? '#0E5C5F' : (dusk ? '#7A4300' : '#E8EEF4'),
      sky, horizon, arcColor: (!day && !dusk) ? '#5D6B7C' : '#B9B0A0',
      sx: h.sx, sy: h.sy,
      sunFill: day ? '#E08A3C' : (dusk ? '#C8643A' : '#C9D3DE'),
      glow: day ? 0.22 : 0.1,
      alt: h.alt.toFixed(1), az: Math.round(h.az), blendPct: Math.round(h.blend * 100),
      weights: wl, scores, others, compass,
      scoreNote: day ? 'แสงและกิจกรรมจางลงเพราะไม่นับตอนกลางวัน' : 'ร่มเงาไม่นับหลังพระอาทิตย์ตก',
      aC: h.a.c, aMin: h.a.min.toFixed(1), aM: h.a.m.toLocaleString('en-US'), aWhy: h.a.why,
      aPath: h.a.path, fPath: h.f.path, edges: D.E,
    };
  }
}'''

open(os.path.join(OUT, 'Main.dc.html'), 'w', encoding='utf-8').write(html + tail(script, 1440, 1120))
print('Main.dc.html', len(html), 'chars markup')
