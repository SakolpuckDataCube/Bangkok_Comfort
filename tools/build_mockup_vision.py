# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header

D = json.load(open('/tmp/mock_data.json'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')
V = D['vision']
P = D['P']
KW = {'arterial': 9, 'local_street': 7, 'market_alley': 5, 'arcade': 5, 'lane': 4, 'alley': 4, 'footway': 3}
EDGES = [{'x1': P[a][0], 'y1': P[a][1], 'x2': P[b][0], 'y2': P[b][1], 'w': KW.get(k, 5)} for a, b, k in D['edges']]
LABEL = {'lighting_score_night': 'แสงสว่างกลางคืน', 'activity_score_night': 'กิจกรรมกลางคืน',
         'obstruction_score': 'สิ่งกีดขวาง', 'walkability_score': 'ความน่าเดิน'}
changes = ''.join('''
            <div style="display:grid;grid-template-columns:120px 1fr 92px;align-items:center;gap:12px;font-size:14px">
              <span>%s</span>
              <div style="height:8px;border-radius:4px;background:#ECE6D8;overflow:hidden"><div class="shrink" style="--from:%d%%;height:100%%;width:%d%%;border-radius:4px;background:%s"></div></div>
              <span style="text-align:right;font-variant-numeric:tabular-nums"><span style="color:#55656A">%.2f</span> → <b style="color:#A8321E">%.2f</b></span>
            </div>''' % (LABEL[c['field']], round(c['old'] * 100), round(c['new'] * 100),
                         '#A8321E' if c['field'] != 'obstruction_score' else '#7A4300', c['old'], c['new'])
                  for c in V['changes'])
obs = ''.join('<li style="margin-bottom:4px">%s</li>' % o for o in V['observations'])
(fx1, fy1), (fx2, fy2) = V['flag']
DATA = json.dumps({'E': EDGES}, separators=(',', ':'))

html = head('Comfort Router — Vision-to-Reroute') + header('Vision.dc.html') + '''
<div style="display:flex;flex-wrap:wrap;align-items:stretch;min-height:1056px">
  <section aria-label="ขั้นตอนวิเคราะห์ภาพ" style="flex:0 0 520px;max-width:100%;box-sizing:border-box;padding:24px;display:flex;flex-direction:column;gap:24px;background:#FFFDF8;border-right:1px solid #E4DDCD">

    <div class="rise">
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#A8321E">รายงานสภาพถนน · 20:00</div>
      <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;line-height:1.4">ภาพเปลี่ยน เส้นทางเปลี่ยน</h1>
      <p style="margin:8px 0 0;font-size:14px;line-height:1.7;color:#3E4D51">AI อ่านสภาพถนนจากภาพแล้วคืนผลเป็น JSON ที่ระบบตรวจได้ทุกฟิลด์ ก่อนนำไปปรับต้นทุนของช่วงถนนนั้น</p>
    </div>

    <div class="rise d1">
      <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">1 · ภาพที่ส่งมา · ตรอกตลาดน้อย สายตรง</div>
      <div style="position:relative;border-radius:16px;overflow:hidden;background:#0F1615;height:200px">
        <svg viewBox="0 0 470 200" preserveAspectRatio="xMidYMid slice" style="width:100%;height:100%;display:block" role="img" aria-label="ภาพประกอบตรอกกลางคืนที่มืดและมีของกองกีดขวาง ไม่ใช่ภาพถ่ายจริง">
          <polygon points="0,0 170,70 170,150 0,200" fill="#1A2322"/>
          <polygon points="470,0 300,70 300,150 470,200" fill="#172020"/>
          <polygon points="170,150 300,150 470,200 0,200" fill="#232B29"/>
          <rect x="170" y="70" width="130" height="80" fill="#0B100F"/>
          <circle cx="235" cy="88" r="3" fill="#5B5A4C"/>
          <rect x="214" y="132" width="44" height="18" rx="2" fill="#4A3A25"/>
          <polygon points="270,150 278,124 286,150" fill="#A8541E"/>
          <polygon points="196,150 203,128 210,150" fill="#A8541E"/>
          <rect x="40" y="60" width="38" height="26" fill="#141B1A"/><rect x="392" y="56" width="40" height="30" fill="#131A19"/>
        </svg>
        <sc-if value="{{scanning}}" hint-placeholder-val="{{ false }}">
          <div style="position:absolute;left:0;right:0;top:0;height:3px;background:#E9A979;box-shadow:0 0 18px 6px rgba(233,169,121,.55);animation:scan 1.6s ease-in-out infinite"></div>
        </sc-if>
        <div style="position:absolute;left:12px;bottom:12px;font-size:12px;color:#C6D3D1;background:rgba(15,22,21,.75);padding:4px 10px;border-radius:8px">[ภาพจริง PH08 · ต้องเบลอใบหน้าและป้ายทะเบียน]</div>
      </div>
      <sc-if value="{{idle}}" hint-placeholder-val="{{ true }}">
        <button type="button" onClick="{{analyze}}" class="lift" style="margin-top:12px;width:100%;min-height:52px;font-size:16px;font-weight:700;border:none;border-radius:14px;background:#16211F;color:#FFFDF8;cursor:pointer">วิเคราะห์ภาพนี้</button>
      </sc-if>
      <sc-if value="{{scanning}}" hint-placeholder-val="{{ false }}">
        <div role="status" style="margin-top:12px;padding:14px 16px;border-radius:14px;background:#F4F1E9;font-size:14px;color:#3E4D51">กำลังวิเคราะห์ · ตรวจแสง กิจกรรม สิ่งกีดขวาง และความน่าเดิน</div>
      </sc-if>
    </div>

    <sc-if value="{{scanning}}" hint-placeholder-val="{{ false }}">
      <div>
        <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">2 · ผลวิเคราะห์</div>
        <div style="display:flex;flex-direction:column;gap:8px;padding:16px;border-radius:14px;background:#F4F1E9">
          <div class="sk" style="height:12px;width:70%"></div><div class="sk" style="height:12px;width:90%"></div><div class="sk" style="height:12px;width:55%"></div><div class="sk" style="height:12px;width:80%"></div>
        </div>
      </div>
    </sc-if>

    <sc-if value="{{done}}" hint-placeholder-val="{{ false }}">
      <div style="display:flex;flex-direction:column;gap:24px">
        <div class="rise">
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;gap:8px;flex-wrap:wrap">
            <span style="font-size:13px;font-weight:600;color:#55656A">2 · ผลวิเคราะห์ที่ตรวจแล้ว</span>
            <span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:#E3EFED;color:#0E5C5F">ผ่าน schema 7/7 · confidence ''' + '%.2f' % V['confidence'] + '''</span>
          </div>
          <ul style="margin:0;padding:16px 16px 16px 36px;border-radius:14px;background:#16211F;color:#E4ECEA;font-size:14px;line-height:1.7">''' + obs + '''</ul>
          <div style="font-size:12px;color:#55656A;margin-top:8px">source: fixture · Vision API ยังไม่ต่อ ระบบใช้ผลที่ cache ไว้และบอกตามจริง</div>
        </div>

        <div class="rise d1">
          <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:12px">3 · คะแนนของช่วงถนนนี้ที่เปลี่ยน</div>
          <div style="display:flex;flex-direction:column;gap:12px">''' + changes + '''
          </div>
        </div>

        <div class="rise d2" style="padding:20px;border-radius:18px;background:#FFFFFF;border:2px solid #5A3E8E;box-shadow:0 0 0 4px #EAE3F5">
          <div style="font-size:13px;font-weight:600;color:#55656A;margin-bottom:12px">4 · ผลต่อคุณ</div>
          <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;text-align:center">
            <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;font-variant-numeric:tabular-nums">''' + str(V['comfort_before']) + '''</div><div style="font-size:12px;color:#55656A;line-height:1.5">Comfort ก่อนรับภาพ</div></div>
            <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;color:#A8321E;font-variant-numeric:tabular-nums">''' + str(V['comfort_if_unchanged']) + '''</div><div style="font-size:12px;color:#55656A;line-height:1.5">ถ้าเดินเส้นเดิมต่อ</div></div>
            <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;color:#5A3E8E;font-variant-numeric:tabular-nums">''' + str(V['comfort_after_reroute']) + '''</div><div style="font-size:12px;color:#55656A;line-height:1.5">หลังเปลี่ยนเส้น</div></div>
          </div>
          <div style="font-size:14px;line-height:1.6;margin-top:12px;text-align:center">เลี่ยงไปตรอกที่มีไฟ เวลาเดิน ''' + '%.1f → %.1f' % (V['minutes_before'], V['minutes_after']) + ''' นาที</div>
        </div>
        <button type="button" onClick="{{reset}}" style="align-self:flex-start;font-size:14px;font-weight:600;min-height:44px;padding:10px 16px;border-radius:10px;border:1.5px solid #E4DDCD;background:#FFFFFF;color:#16211F;cursor:pointer">เล่นอีกครั้ง</button>
      </div>
    </sc-if>
  </section>

  <section aria-label="แผนที่ก่อนและหลัง" style="flex:999 1 560px;min-width:0;position:relative;background:#1B2524;min-height:720px">
    <svg viewBox="0 0 860 800" preserveAspectRatio="xMidYMid meet" style="position:absolute;inset:0;width:100%;height:100%" role="img" aria-label="แผนที่กลางคืน เส้นทางเดิมและเส้นทางใหม่">
      <g opacity=".7">
        <sc-for list="{{edges}}" as="e" hint-placeholder-count="12">
          <line x1="{{e.x1}}" y1="{{e.y1}}" x2="{{e.x2}}" y2="{{e.y2}}" stroke="#34433F" stroke-width="{{e.w}}" stroke-linecap="round"/>
        </sc-for>
      </g>
      <path d="''' + V['before_path'] + '''" fill="none" stroke="{{beforeColor}}" stroke-width="{{beforeW}}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{{beforeDash}}" style="transition:stroke .5s,stroke-width .5s"/>
      <sc-if value="{{done}}" hint-placeholder-val="{{ false }}">
        <g>
          <line x1="''' + str(fx1) + '''" y1="''' + str(fy1) + '''" x2="''' + str(fx2) + '''" y2="''' + str(fy2) + '''" stroke="#E5533A" stroke-width="7" stroke-linecap="round" stroke-dasharray="10 8"/>
          <circle cx="''' + str((fx1 + fx2) // 2) + '''" cy="''' + str((fy1 + fy2) // 2) + '''" r="8" fill="#E5533A" class="ring"/>
          <path d="''' + V['after_path'] + '''" fill="none" stroke="#B9A5E0" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" class="route"/>
          <text x="''' + str((fx1 + fx2) // 2 + 20) + '''" y="''' + str((fy1 + fy2) // 2 + 40) + '''" font-size="15" font-weight="600" font-family="Noto Sans Thai,sans-serif" fill="#F2A08F">E-TNA-01 · มืดและมีของกีดขวาง</text>
        </g>
      </sc-if>
      <circle cx="117" cy="124" r="10" fill="#1B2524" stroke="#F4F1E9" stroke-width="4"/>
      <circle cx="676" cy="541" r="12" fill="#F4F1E9"/>
      <text x="136" y="112" font-size="17" font-weight="600" font-family="Noto Sans Thai,sans-serif" fill="#F4F1E9">MRT วัดมังกร</text>
      <text x="700" y="530" font-size="17" font-weight="600" font-family="Noto Sans Thai,sans-serif" fill="#F4F1E9">Coffee Talad Noi</text>
    </svg>
    <div style="position:absolute;top:20px;left:20px;background:rgba(15,22,21,.85);padding:12px 16px;border-radius:14px;font-size:13px;line-height:1.9;color:#E4ECEA">
      <div style="display:flex;align-items:center;gap:8px"><span style="width:24px;height:0;border-top:4px dashed #C98A5A" aria-hidden="true"></span>เส้นเดิมก่อนรับภาพ</div>
      <div style="display:flex;align-items:center;gap:8px"><span style="width:24px;height:5px;border-radius:3px;background:#B9A5E0" aria-hidden="true"></span>เส้นใหม่หลังรับภาพ</div>
      <div style="display:flex;align-items:center;gap:8px"><span style="width:24px;height:0;border-top:4px dashed #E5533A" aria-hidden="true"></span>ช่วงที่ AI ชี้ว่ามีปัญหา</div>
    </div>
    <div style="position:absolute;bottom:16px;right:20px;font-size:12px;color:#C6D3D1;background:rgba(15,22,21,.8);padding:4px 10px;border-radius:8px">© OpenStreetMap contributors · ภาพผลวิเคราะห์ใช้ fixture</div>
  </section>
</div>
'''

script = '''class Component extends DCLogic {
  componentWillUnmount() { clearTimeout(this.t); }
  renderVals() {
    const D = ''' + DATA + ''';
    const phase = (this.state && this.state.phase) || 'idle';
    const done = phase === 'done';
    return {
      idle: phase === 'idle', scanning: phase === 'scan', done,
      analyze: () => { this.setState({ phase: 'scan' }); clearTimeout(this.t); this.t = setTimeout(() => this.setState({ phase: 'done' }), 1900); },
      reset: () => { clearTimeout(this.t); this.setState({ phase: 'idle' }); },
      edges: D.E,
      beforeColor: done ? '#C98A5A' : '#B9A5E0',
      beforeW: done ? 5 : 9,
      beforeDash: done ? '4 10' : 'none',
    };
  }
}'''
open(os.path.join(OUT, 'Vision.dc.html'), 'w', encoding='utf-8').write(html + tail(script, 1440, 1120))
print('Vision.dc.html', len(html))
