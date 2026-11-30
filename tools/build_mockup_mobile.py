# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail

D = json.load(open('/tmp/mock_data.json'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')
P = D['P']
KW = {'arterial': 7, 'local_street': 5, 'market_alley': 4, 'arcade': 4, 'lane': 3, 'alley': 3, 'footway': 2}
EDGES = [{'x1': P[a][0], 'y1': P[a][1], 'x2': P[b][0], 'y2': P[b][1], 'w': KW.get(k, 4)} for a, b, k in D['edges']]
HRS = {h: {'alt': D['hours'][str(h)]['alt'], 'mode': D['hours'][str(h)]['mode'],
           'min': D['hours'][str(h)]['auto']['min'], 'c': D['hours'][str(h)]['auto']['c'],
           'p': D['hours'][str(h)]['auto']['path'], 'fc': D['hours'][str(h)]['fast']['c'],
           'fm': D['hours'][str(h)]['fast']['min'], 's': D['hours'][str(h)]['auto']['s']} for h in range(6, 24)}
DATA = json.dumps({'E': EDGES, 'H': HRS}, ensure_ascii=False, separators=(',', ':'))
V = D['vision']

STATUS = ('<div style="height:44px;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:600;color:%s" aria-hidden="true">'
          'Comfort Router</div>')

# ---------------------------------------------------------------- MobileStart
ms = head('มือถือ — เริ่มต้น') + '''
<div style="width:390px;height:844px;box-sizing:border-box;background:#FFFDF8;display:flex;flex-direction:column;overflow:hidden">
  ''' + STATUS % '#55656A' + '''
  <div style="flex:1;padding:8px 20px 24px;display:flex;flex-direction:column;gap:24px">
    <div class="rise">
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#A94C17">From Shade to Shine</div>
      <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;line-height:1.4">500 เมตรสุดท้าย<br>ควรเดินได้จริง</h1>
    </div>
    <div class="rise d1" style="display:flex;flex-direction:column;gap:12px">
      <div><label for="mf" style="display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:6px">จุดเริ่มต้น</label>
        <select id="mf" style="width:100%;box-sizing:border-box;font-size:16px;padding:12px 14px;border-radius:12px;border:1.5px solid #E4DDCD;background:#FFFFFF;min-height:48px"><option>MRT วัดมังกร ทางออก 1</option></select></div>
      <div><label for="mt" style="display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:6px">จุดหมาย</label>
        <select id="mt" style="width:100%;box-sizing:border-box;font-size:16px;padding:12px 14px;border-radius:12px;border:1.5px solid #16211F;background:#FFFFFF;min-height:48px"><option>Coffee Talad Noi · ตลาดน้อย</option></select></div>
    </div>
    <div class="rise d2">
      <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">เวลาออกเดินทาง</div>
      <div role="group" aria-label="เวลา" style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px">
        <sc-for list="{{quick}}" as="q" hint-placeholder-count="4">
          <button type="button" onClick="{{q.pick}}" style="{{q.style}}font-size:14px;min-height:48px;border-radius:12px;cursor:pointer;transition:all .2s">{{q.label}}</button>
        </sc-for>
      </div>
      <div style="margin-top:12px;padding:12px 14px;border-radius:12px;background:{{pvBg}};color:{{pvFg}};font-size:14px;line-height:1.6;transition:background .5s,color .5s">{{pv}}</div>
    </div>
    <div class="rise d3">
      <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">ความสนใจ</div>
      <div style="display:flex;flex-wrap:wrap;gap:8px">
        <span style="font-size:14px;padding:10px 14px;border-radius:999px;background:#E3EFED;color:#0E5C5F;border:1.5px solid #0E5C5F;font-weight:600">Street Food</span>
        <span style="font-size:14px;padding:10px 14px;border-radius:999px;background:#E3EFED;color:#0E5C5F;border:1.5px solid #0E5C5F;font-weight:600">ต่อรถไฟฟ้า</span>
        <span style="font-size:14px;padding:10px 14px;border-radius:999px;background:#FFFFFF;border:1.5px solid #E4DDCD">Night Photo</span>
      </div>
    </div>
    <div style="flex:1"></div>
    <a href="Mobile.dc.html" class="rise d4" style="display:block;text-align:center;font-size:17px;font-weight:700;padding:16px;border-radius:14px;background:#16211F;color:#FFFDF8;text-decoration:none">หาเส้นทาง</a>
    <div style="font-size:12px;color:#55656A;text-align:center;line-height:1.6">ไม่เก็บตำแหน่งต่อเนื่อง · ไม่รับประกันความปลอดภัย</div>
  </div>
</div>
'''
ms_script = '''class Component extends DCLogic {
  renderVals() {
    const h = (this.state && this.state.h) || 14;
    const on = 'background:#16211F;color:#FFFDF8;border:1.5px solid #16211F;';
    const off = 'background:#FFFFFF;color:#16211F;border:1.5px solid #E4DDCD;';
    const quick = [['08:00', 8], ['14:00', 14], ['17:00', 17], ['20:00', 20]].map(([label, v]) => ({ label, style: h === v ? on : off, pick: () => this.setState({ h: v }) }));
    const pv = { 8: ['แดดเช้า ระบบจะหาทางที่มีร่มเงา', '#E3EFED', '#0E5C5F'], 14: ['แดดยังแรง ระบบจะหาทางที่มีร่มเงา', '#E3EFED', '#0E5C5F'],
                 17: ['ใกล้ค่ำ ระบบผสมร่มเงากับแสงสว่าง', '#FBEED9', '#7A4300'], 20: ['มืดแล้ว ระบบหาทางที่สว่างและมีร้านเปิด', '#1F2B38', '#E8EEF4'] }[h];
    return { quick, pv: pv[0], pvBg: pv[1], pvFg: pv[2] };
  }
}'''
open(os.path.join(OUT, 'MobileStart.dc.html'), 'w', encoding='utf-8').write(ms + tail(ms_script, 390, 844))

# ---------------------------------------------------------------- Mobile (map + sheet)
mm = head('มือถือ — เส้นทาง') + '''
<div style="width:390px;height:844px;box-sizing:border-box;position:relative;overflow:hidden;background:{{mapBg}};transition:background .7s">
  <svg viewBox="60 60 760 560" preserveAspectRatio="xMidYMid slice" style="position:absolute;left:0;top:0;width:390px;height:430px" role="img" aria-label="แผนที่เส้นทาง">
    <sc-for list="{{edges}}" as="e" hint-placeholder-count="12">
      <line x1="{{e.x1}}" y1="{{e.y1}}" x2="{{e.x2}}" y2="{{e.y2}}" stroke="{{roadColor}}" stroke-width="{{e.w}}" stroke-linecap="round"/>
    </sc-for>
    <path style="d:path('{{p}}');transition:d .8s cubic-bezier(.6,0,.2,1)" fill="none" stroke="{{routeColor}}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" class="route"/>
    <circle cx="117" cy="124" r="9" fill="{{routeColor}}" class="ring"/>
    <circle cx="117" cy="124" r="11" fill="#FFFDF8" stroke="#16211F" stroke-width="4"/>
    <circle cx="676" cy="541" r="13" fill="#16211F" stroke="#FFFDF8" stroke-width="3"/>
  </svg>
  <a href="MobileStart.dc.html" aria-label="กลับ" style="position:absolute;top:52px;left:16px;width:44px;height:44px;border-radius:50%;background:#FFFDF8;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(22,33,31,.15)">
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#16211F" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>
  </a>
  <span style="position:absolute;top:60px;right:16px;font-size:12px;font-weight:600;padding:6px 12px;border-radius:999px;background:#FBEED9;color:#7A4300">Mock data</span>

  <section aria-label="เส้นทางที่แนะนำ" style="position:absolute;left:0;right:0;bottom:0;height:464px;box-sizing:border-box;background:#FFFDF8;border-radius:24px 24px 0 0;box-shadow:0 -8px 30px rgba(22,33,31,.14);padding:12px 20px 20px;display:flex;flex-direction:column;gap:16px">
    <div style="width:40px;height:4px;border-radius:2px;background:#D3CBB8;align-self:center" aria-hidden="true"></div>
    <div>
      <div style="display:flex;justify-content:space-between;align-items:baseline">
        <label for="mh" style="font-size:13px;font-weight:600;color:#55656A">เวลาออกเดิน · {{mode}}</label>
        <span style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;font-variant-numeric:tabular-nums">{{clock}}</span>
      </div>
      <input id="mh" type="range" min="6" max="23" value="{{hour}}" onInput="{{setHour}}" style="width:100%;accent-color:#16211F;height:28px">
    </div>
    <a href="Detail.dc.html" class="lift" style="display:block;text-decoration:none;color:#16211F;padding:16px;border-radius:16px;border:2px solid #5A3E8E;background:#FFFFFF">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
        <div><div style="font-size:12px;font-weight:600;color:#5A3E8E">แนะนำสำหรับเวลานี้</div><div style="font-size:18px;font-weight:700">ตามเวลาจริง</div>
        <div style="font-size:14px;color:#3E4D51;font-variant-numeric:tabular-nums;margin-top:2px">{{min}} นาที · ถึง MRT 4.4 นาที</div></div>
        <div style="text-align:right"><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:36px;font-weight:700;color:#5A3E8E;line-height:1;font-variant-numeric:tabular-nums">{{c}}</div><div style="font-size:12px;color:#55656A">Comfort</div></div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:12px;text-align:center">
        <sc-for list="{{chips}}" as="s" hint-placeholder-count="4">
          <div style="opacity:{{s.op}};transition:opacity .5s"><div style="font-size:16px;font-weight:700;font-variant-numeric:tabular-nums">{{s.v}}</div><div style="font-size:12px;color:#55656A">{{s.l}}</div></div>
        </sc-for>
      </div>
    </a>
    <div style="display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-radius:14px;background:#F4F1E9;font-size:14px">
      <span>เร็วที่สุด</span><span style="font-variant-numeric:tabular-nums;color:#3E4D51">{{fm}} นาที · Comfort <b style="color:#16211F">{{fc}}</b></span>
    </div>
    <a href="MobileLogin.dc.html" style="display:block;text-align:center;font-size:15px;font-weight:600;padding:14px;border-radius:14px;border:1.5px solid #16211F;color:#16211F;text-decoration:none">เจอทางมืด? ส่งภาพ · ต้องล็อกอิน</a>
  </section>
</div>
'''
mm_script = '''class Component extends DCLogic {
  renderVals() {
    const D = ''' + DATA + ''';
    const hour = (this.state && this.state.hour != null) ? Number(this.state.hour) : 14;
    const h = D.H[hour] || D.H[14];
    const day = h.alt > 0.5, night = h.alt <= -6;
    const s = h.s;
    const chips = [
      { l: 'ร่มเงา', v: day ? s.shade : '–', op: day ? 1 : 0.5 },
      { l: 'แสง', v: s.lighting, op: day ? 0.5 : 1 },
      { l: 'กิจกรรม', v: s.activity, op: day ? 0.5 : 1 },
      { l: 'น่าเดิน', v: s.walkability, op: 1 },
    ];
    return {
      hour, clock: String(hour).padStart(2, '0') + ':00', mode: h.mode,
      setHour: (e) => this.setState({ hour: e.target.value }),
      edges: D.E, p: h.p, min: h.min.toFixed(1), c: h.c, fm: h.fm.toFixed(1), fc: h.fc, chips,
      mapBg: night ? '#1B2524' : (day ? '#E9E4D8' : '#E6D3C2'),
      roadColor: night ? '#34433F' : '#D3CBB8',
      routeColor: night ? '#B9A5E0' : '#5A3E8E',
    };
  }
}'''
open(os.path.join(OUT, 'Mobile.dc.html'), 'w', encoding='utf-8').write(mm + tail(mm_script, 390, 844))

# ---------------------------------------------------------------- MobileVision
obs = ''.join('<li style="margin-bottom:4px">%s</li>' % o for o in V['observations'])
mv = head('มือถือ — รายงานสภาพถนน') + '''
<div style="width:390px;height:844px;box-sizing:border-box;background:#16211F;color:#F4F1E9;display:flex;flex-direction:column;overflow:hidden">
  ''' + STATUS % '#A9BAB7' + '''
  <div style="flex:1;padding:8px 20px 24px;display:flex;flex-direction:column;gap:16px">
    <div style="display:flex;align-items:center;gap:12px">
      <a href="Mobile.dc.html" aria-label="กลับ" style="width:44px;height:44px;border-radius:50%;background:#22312F;display:flex;align-items:center;justify-content:center"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#F4F1E9" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg></a>
      <h1 style="margin:0;font-size:18px;font-weight:700">รายงานสภาพถนน</h1>
    </div>
    <div style="position:relative;height:200px;border-radius:18px;overflow:hidden;background:#0F1615">
      <svg viewBox="0 0 350 200" preserveAspectRatio="xMidYMid slice" style="width:100%;height:100%" role="img" aria-label="ภาพประกอบตรอกมืด ไม่ใช่ภาพถ่ายจริง">
        <polygon points="0,0 125,70 125,150 0,200" fill="#1A2322"/><polygon points="350,0 225,70 225,150 350,200" fill="#172020"/>
        <polygon points="125,150 225,150 350,200 0,200" fill="#232B29"/><rect x="125" y="70" width="100" height="80" fill="#0B100F"/>
        <rect x="155" y="132" width="40" height="18" fill="#4A3A25"/><polygon points="205,150 212,126 219,150" fill="#A8541E"/>
      </svg>
      <sc-if value="{{scan}}" hint-placeholder-val="{{ false }}"><div style="position:absolute;left:0;right:0;top:0;height:3px;background:#E9A979;box-shadow:0 0 18px 6px rgba(233,169,121,.55);animation:scan 1.6s ease-in-out infinite"></div></sc-if>
    </div>
    <sc-if value="{{idle}}" hint-placeholder-val="{{ true }}">
      <div style="display:flex;flex-direction:column;gap:12px">
        <div style="font-size:14px;line-height:1.7;color:#C6D3D1">ส่งภาพช่วงถนนที่มืด มีของกีดขวาง หรือกันสาดถูกรื้อ ระบบจะปรับเส้นทางให้คนที่เดินหลังจากคุณ</div>
        <button type="button" onClick="{{go}}" style="min-height:52px;font-size:16px;font-weight:700;border:none;border-radius:14px;background:#E9A979;color:#16211F;cursor:pointer">วิเคราะห์ภาพนี้</button>
      </div>
    </sc-if>
    <sc-if value="{{scan}}" hint-placeholder-val="{{ false }}">
      <div role="status" style="display:flex;flex-direction:column;gap:8px"><div style="font-size:14px;color:#C6D3D1">กำลังวิเคราะห์ภาพ</div>
        <div style="height:12px;width:70%;border-radius:6px;background:#22312F"></div><div style="height:12px;width:90%;border-radius:6px;background:#22312F"></div><div style="height:12px;width:50%;border-radius:6px;background:#22312F"></div></div>
    </sc-if>
    <sc-if value="{{done}}" hint-placeholder-val="{{ false }}">
      <div style="display:flex;flex-direction:column;gap:16px">
        <div class="rise"><div style="font-size:12px;font-weight:600;color:#6FBFB6;margin-bottom:6px">ผ่าน schema · confidence ''' + '%.2f' % V['confidence'] + '''</div>
          <ul style="margin:0;padding-left:20px;font-size:14px;line-height:1.7;color:#E4ECEA">''' + obs + '''</ul></div>
        <div class="rise d1" style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;text-align:center;padding:16px;border-radius:16px;background:#22312F">
          <div><div style="font-size:24px;font-weight:700">''' + str(V['comfort_before']) + '''</div><div style="font-size:12px;color:#A9BAB7">ก่อน</div></div>
          <div><div style="font-size:24px;font-weight:700;color:#F2A08F">''' + str(V['comfort_if_unchanged']) + '''</div><div style="font-size:12px;color:#A9BAB7">ถ้าไม่เปลี่ยน</div></div>
          <div><div style="font-size:24px;font-weight:700;color:#B9A5E0">''' + str(V['comfort_after_reroute']) + '''</div><div style="font-size:12px;color:#A9BAB7">เส้นใหม่</div></div>
        </div>
        <div class="rise d2" style="font-size:14px;line-height:1.6;color:#C6D3D1">เส้นทางปรับแล้ว เลี่ยงไปตรอกที่มีไฟ เวลาเดิน ''' + '%.1f → %.1f' % (V['minutes_before'], V['minutes_after']) + ''' นาที · ผลนี้มาจาก fixture เพราะ Vision API ยังไม่ต่อ</div>
        <button type="button" onClick="{{reset}}" style="align-self:flex-start;min-height:44px;font-size:14px;padding:10px 16px;border-radius:10px;border:1px solid #3C5057;background:transparent;color:#F4F1E9;cursor:pointer">เล่นอีกครั้ง</button>
      </div>
    </sc-if>
  </div>
</div>
'''
mv_script = '''class Component extends DCLogic {
  componentWillUnmount() { clearTimeout(this.t); }
  renderVals() {
    const p = (this.state && this.state.p) || 'idle';
    return {
      idle: p === 'idle', scan: p === 'scan', done: p === 'done',
      go: () => { this.setState({ p: 'scan' }); clearTimeout(this.t); this.t = setTimeout(() => this.setState({ p: 'done' }), 1800); },
      reset: () => { clearTimeout(this.t); this.setState({ p: 'idle' }); },
    };
  }
}'''
open(os.path.join(OUT, 'MobileVision.dc.html'), 'w', encoding='utf-8').write(mv + tail(mv_script, 390, 844))
print('mobile x3 ok')
