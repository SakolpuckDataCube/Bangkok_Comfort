# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header

D = json.load(open('/tmp/mock_data.json'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')
P = D['P']
KW = {'arterial': 9, 'local_street': 7, 'market_alley': 5, 'arcade': 5, 'lane': 4, 'alley': 4, 'footway': 3}
EDGES = [{'x1': P[a][0], 'y1': P[a][1], 'x2': P[b][0], 'y2': P[b][1], 'w': KW.get(k, 5)} for a, b, k in D['edges']]
SUN = {h: [D['hours'][str(h)]['alt'], D['hours'][str(h)]['mode']] for h in range(6, 24)}
DATA = json.dumps({'E': EDGES, 'S': SUN, 'p14': D['hours']['14']['auto']['path']}, ensure_ascii=False, separators=(',', ':'))

html = head('Comfort Router — เริ่มต้น') + header('Start.dc.html', signed_in=False) + '''
<div style="display:flex;flex-wrap:wrap;align-items:stretch;min-height:836px">

  <section style="flex:1 1 520px;min-width:0;box-sizing:border-box;padding:48px 48px 32px;display:flex;flex-direction:column;gap:32px;background:#FFFDF8">
    <div class="rise">
      <div style="font-size:12px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#A94C17;margin-bottom:12px">From Shade to Shine</div>
      <h1 style="margin:0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.3">500 เมตรสุดท้าย<br>ควรเดินได้จริง</h1>
      <p style="margin:16px 0 0;font-size:16px;line-height:1.7;color:#3E4D51;max-width:480px">เราเลือกเส้นทางตามมุมดวงอาทิตย์จริงตอนที่คุณออกเดิน ไม่ใช่เส้นที่สั้นที่สุดเสมอไป และบอกว่าเดินต่อถึงรถไฟฟ้าอีกกี่นาที</p>
    </div>

    <form onsubmit="return false" class="rise d1" style="display:flex;flex-direction:column;gap:24px;padding:24px;border-radius:20px;background:#FFFFFF;border:1px solid #E4DDCD;box-shadow:0 12px 40px rgba(22,33,31,.06);max-width:520px">
      <div style="display:flex;gap:12px;align-items:stretch">
        <div style="display:flex;flex-direction:column;align-items:center;padding:38px 0 18px" aria-hidden="true">
          <span style="width:12px;height:12px;border-radius:50%;border:3px solid #16211F;background:#FFFFFF"></span>
          <span style="flex:1;width:2px;margin:4px 0;background:repeating-linear-gradient(#B9B0A0 0 3px,transparent 3px 7px)"></span>
          <span style="width:12px;height:12px;border-radius:50%;background:#16211F"></span>
        </div>
        <div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:16px">
          <div>
            <label for="from" style="display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">จุดเริ่มต้น</label>
            <select id="from" style="width:100%;box-sizing:border-box;font-size:16px;padding:12px 14px;border-radius:12px;border:1.5px solid #E4DDCD;background:#FFFDF8;color:#16211F">
              <option>MRT วัดมังกร ทางออก 1</option><option>วัดมังกรกมลาวาส</option><option>ตลาดสำเพ็ง</option>
            </select>
          </div>
          <div>
            <label for="to" style="display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">จุดหมาย</label>
            <select id="to" style="width:100%;box-sizing:border-box;font-size:16px;padding:12px 14px;border-radius:12px;border:1.5px solid #16211F;background:#FFFDF8;color:#16211F">
              <option>Coffee Talad Noi · ตลาดน้อย</option><option>ฮงเซียงกง</option><option>MRT หัวลำโพง ทางออก 1</option>
            </select>
          </div>
        </div>
        <button type="button" aria-label="สลับจุดเริ่มต้นกับจุดหมาย" style="align-self:center;width:44px;height:44px;border-radius:50%;border:1.5px solid #E4DDCD;background:#FFFFFF;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0;margin-top:22px">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#16211F" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 4v16M7 20l-4-4M17 20V4M17 4l4 4"/></svg>
        </button>
      </div>

      <div>
        <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px">
          <label for="t" style="font-size:13px;font-weight:600;color:#55656A">เวลาออกเดินทาง</label>
          <span style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;font-variant-numeric:tabular-nums">{{clock}}</span>
        </div>
        <div role="group" aria-label="เวลาที่ใช้บ่อย" style="display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap">
          <sc-for list="{{quick}}" as="q" hint-placeholder-count="4">
            <button type="button" onClick="{{q.pick}}" style="{{q.style}}font-size:14px;padding:10px 16px;border-radius:999px;cursor:pointer;min-height:44px;transition:background .25s,color .25s">{{q.label}}</button>
          </sc-for>
        </div>
        <input id="t" type="range" min="6" max="23" value="{{hour}}" onInput="{{setHour}}" style="width:100%;accent-color:#16211F;height:24px">
        <div style="margin-top:12px;padding:12px 16px;border-radius:12px;background:{{pvBg}};color:{{pvFg}};font-size:14px;line-height:1.6;transition:background .5s,color .5s">
          <b>{{pvHead}}</b> · {{pvBody}}
        </div>
      </div>

      <div>
        <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:12px">ความสนใจ · เลือกได้หลายอย่าง</div>
        <div role="group" aria-label="ความสนใจ" style="display:flex;flex-wrap:wrap;gap:8px">
          <sc-for list="{{chips}}" as="c" hint-placeholder-count="5">
            <button type="button" aria-pressed="{{c.on}}" onClick="{{c.toggle}}" style="{{c.style}}font-size:14px;padding:10px 16px;border-radius:999px;cursor:pointer;min-height:44px;transition:all .2s">{{c.label}}</button>
          </sc-for>
        </div>
      </div>

      <a href="Main.dc.html" class="lift" style="display:flex;align-items:center;justify-content:center;gap:12px;font-size:17px;font-weight:700;padding:18px;border-radius:14px;background:#16211F;color:#FFFDF8;text-decoration:none">
        หาเส้นทาง
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#E9A979" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
      </a>
    </form>

    <p class="rise d2" style="margin:0;font-size:13px;line-height:1.7;color:#55656A;max-width:520px">เราไม่เก็บตำแหน่งต่อเนื่อง คุณเลือกต้นทางปลายทางเอง ระบบบอกได้ว่าเส้นไหนสว่างกว่า มีคนมากกว่า หรือเดินสะดวกกว่า <b style="color:#16211F">แต่ไม่รับประกันความปลอดภัย</b></p>
  </section>

  <section aria-label="ภาพรวมพื้นที่นำร่อง" style="flex:1 1 520px;min-width:0;position:relative;background:#16211F;min-height:620px;overflow:hidden">
    <svg viewBox="0 0 860 800" preserveAspectRatio="xMidYMid slice" style="position:absolute;inset:0;width:100%;height:100%" role="img" aria-label="แผนที่พื้นที่นำร่องวัดมังกรถึงตลาดน้อย">
      <g class="fade" opacity=".55">
        <sc-for list="{{edges}}" as="e" hint-placeholder-count="12">
          <line x1="{{e.x1}}" y1="{{e.y1}}" x2="{{e.x2}}" y2="{{e.y2}}" stroke="#3B4A49" stroke-width="{{e.w}}" stroke-linecap="round"/>
        </sc-for>
      </g>
      <path d="{{p14}}" fill="none" stroke="#E9A979" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" class="route"/>
      <circle cx="117" cy="124" r="8" fill="#E9A979" class="ring"/>
      <circle cx="117" cy="124" r="10" fill="#16211F" stroke="#F4F1E9" stroke-width="4"/>
      <circle cx="676" cy="541" r="12" fill="#F4F1E9"/>
      <circle cx="790" cy="625" r="8" fill="#6FBFB6"/>
    </svg>
    <div style="position:absolute;left:32px;right:32px;bottom:32px;display:flex;gap:16px;flex-wrap:wrap">
      <div class="rise d3" style="flex:1 1 160px;padding:16px 20px;border-radius:16px;background:rgba(255,253,248,.08);border:1px solid rgba(255,253,248,.14);color:#F4F1E9">
        <div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">48</div>
        <div style="font-size:13px;color:#C6D3D1;line-height:1.5">ช่วงถนนในพื้นที่นำร่อง</div>
      </div>
      <div class="rise d4" style="flex:1 1 160px;padding:16px 20px;border-radius:16px;background:rgba(255,253,248,.08);border:1px solid rgba(255,253,248,.14);color:#F4F1E9">
        <div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">5 เส้น</div>
        <div style="font-size:13px;color:#C6D3D1;line-height:1.5">ที่ต่างกันจาก 6 ช่วงเวลาในหนึ่งวัน</div>
      </div>
      <div class="rise d5" style="flex:1 1 160px;padding:16px 20px;border-radius:16px;background:rgba(255,253,248,.08);border:1px solid rgba(255,253,248,.14);color:#F4F1E9">
        <div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">0</div>
        <div style="font-size:13px;color:#C6D3D1;line-height:1.5">ครั้งที่เรียกเน็ตระหว่างคำนวณ</div>
      </div>
    </div>
    <div style="position:absolute;top:24px;right:24px;font-size:12px;color:#C6D3D1;background:rgba(22,33,31,.7);padding:4px 10px;border-radius:8px">© OpenStreetMap contributors · ผังจำลอง</div>
  </section>
</div>
'''

script = '''class Component extends DCLogic {
  renderVals() {
    const D = ''' + DATA + ''';
    const st = this.state || {};
    const hour = st.hour != null ? Number(st.hour) : 14;
    const picked = st.picked || { 0: true, 3: true };
    const sun = D.S[hour] || D.S[14];
    const alt = sun[0];
    const day = alt > 14, dusk = alt > -6 && alt <= 14;
    const on = 'background:#16211F;color:#FFFDF8;border:1.5px solid #16211F;';
    const off = 'background:#FFFFFF;color:#16211F;border:1.5px solid #E4DDCD;';
    const quick = [['เช้า 08:00', 8], ['บ่าย 14:00', 14], ['เย็น 17:00', 17], ['ค่ำ 20:00', 20]].map(([label, h]) => ({
      label, style: hour === h ? on : off, pick: () => this.setState({ hour: h }),
    }));
    const names = ['Street Food', 'Local Culture', 'Night Photo', 'ต่อรถไฟฟ้า', 'จุดพัก คาเฟ่'];
    const chips = names.map((label, i) => ({
      label, on: picked[i] ? 'true' : 'false',
      style: picked[i] ? 'background:#E3EFED;color:#0E5C5F;border:1.5px solid #0E5C5F;font-weight:600;' : off,
      toggle: () => { const n = Object.assign({}, picked); n[i] = !n[i]; this.setState({ picked: n }); },
    }));
    return {
      hour, clock: String(hour).padStart(2, '0') + ':00',
      setHour: (e) => this.setState({ hour: Number(e.target.value) }),
      quick, chips, edges: D.E, p14: D.p14,
      pvHead: day ? 'แดดยังแรง' : dusk ? 'ช่วงเปลี่ยนผ่าน' : 'มืดแล้ว',
      pvBody: day ? 'ดวงอาทิตย์มุมเงย ' + alt.toFixed(0) + '° ระบบจะหาทางที่มีร่มเงา'
            : dusk ? 'ระบบจะผสมร่มเงากับแสงสว่างเข้าด้วยกัน'
                   : 'ระบบจะหาทางที่สว่างและมีร้านเปิดต่อเนื่อง',
      pvBg: day ? '#E3EFED' : dusk ? '#FBEED9' : '#1F2B38',
      pvFg: day ? '#0E5C5F' : dusk ? '#7A4300' : '#E8EEF4',
    };
  }
}'''
open(os.path.join(OUT, 'Start.dc.html'), 'w', encoding='utf-8').write(html + tail(script, 1440, 900))
print('Start.dc.html', len(html))
