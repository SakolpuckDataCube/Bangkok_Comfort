# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header

D = json.load(open('/tmp/mock_data.json'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')
H = D['hours']['14']
KIND = {'arterial': 'ถนนใหญ่', 'local_street': 'ถนนรอง', 'market_alley': 'ตรอกตลาด มีผ้าใบคลุม',
        'lane': 'ตรอกแคบ ไม่มีรถ', 'alley': 'ซอย', 'arcade': 'ตรอกมีหลังคา', 'footway': 'ทางเดิน'}

# ไทม์ไลน์ทีละช่วง ตัวเลขทุกตัวมาจาก engine ที่ 14:00
t = 0.0
rows = []
for i, s in enumerate(D['segs14']):
    mins = s['m'] / 1.15 / 60
    rows.append('''
      <li class="rise d%d" style="display:flex;gap:16px;list-style:none">
        <div style="display:flex;flex-direction:column;align-items:center;width:16px" aria-hidden="true">
          <span style="width:12px;height:12px;border-radius:50%%;background:#5A3E8E;margin-top:6px"></span>
          <span style="flex:1;width:3px;background:#DCD3EC;margin-top:4px"></span>
        </div>
        <div style="flex:1;min-width:0;padding-bottom:20px">
          <div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline">
            <span style="font-size:16px;font-weight:600">%s</span>
            <span style="font-size:13px;color:#55656A;font-variant-numeric:tabular-nums;white-space:nowrap">%d ม. · %.1f นาที</span>
          </div>
          <div style="font-size:13px;color:#55656A;margin-top:2px">%s</div>
          <div style="display:flex;align-items:center;gap:12px;margin-top:8px">
            <span style="font-size:12px;color:#55656A;width:44px">ร่มเงา</span>
            <div style="flex:1;max-width:240px;height:6px;border-radius:3px;background:#ECE6D8;overflow:hidden"><div class="shrink" style="--from:0%%;height:100%%;width:%d%%;background:#0E5C5F;border-radius:3px"></div></div>
            <span style="font-size:12px;font-weight:600;font-variant-numeric:tabular-nums">%d</span>
          </div>
        </div>
      </li>''' % (min(6, i + 1), s['name'], s['m'], mins, KIND.get(s['kind'], ''), s['sh'], s['sh']))
    t += mins
TIMELINE = ''.join(rows)

asst = H['auto']['asst']
others = [('ตามเวลาจริง (เส้นนี้)', H['auto']['min'], H['auto']['c'], '#5A3E8E', True),
          ('เร็วที่สุด', H['fast']['min'], H['fast']['c'], '#7C8C90', False),
          ('สบายกลางวัน', H['day']['min'], H['day']['c'], '#0E5C5F', False),
          ('กลางคืนมีชีวิต', H['night']['min'], H['night']['c'], '#A94C17', False)]
cmp_rows = ''.join('''
          <tr style="background:%s"><td style="padding:12px 16px;border-top:1px solid #EFE9DC"><span style="display:inline-block;width:18px;height:4px;border-radius:2px;background:%s;vertical-align:middle;margin-right:8px" aria-hidden="true"></span><span style="font-weight:%s">%s</span></td>
          <td style="padding:12px 16px;border-top:1px solid #EFE9DC;text-align:right;font-variant-numeric:tabular-nums">%.1f</td>
          <td style="padding:12px 16px;border-top:1px solid #EFE9DC;text-align:right;font-variant-numeric:tabular-nums;font-weight:%s">%d</td></tr>'''
                   % ('#F6F2FB' if hi else '#FFFFFF', c, '700' if hi else '500', n, m, '700' if hi else '500', sc)
                   for n, m, sc, c, hi in others)
sp = H['spon'][0]

html = head('Comfort Router — รายละเอียดเส้นทาง') + header('Main.dc.html') + '''
<div style="max-width:1440px;margin:0 auto;box-sizing:border-box;padding:32px 32px 48px">
  <a href="Main.dc.html" class="rise" style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:600;text-decoration:none;padding:8px 0;min-height:44px;box-sizing:border-box">
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 18l-6-6 6-6"/></svg>
    กลับไปเปรียบเทียบเส้นทาง
  </a>

  <div class="rise d1" style="display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:24px;margin:16px 0 32px">
    <div>
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#5A3E8E">ตามเวลาจริง · 14:00 · ดวงอาทิตย์มุมเงย 45.2°</div>
      <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.25">วัดมังกร → ตลาดน้อย</h1>
    </div>
    <div style="display:flex;gap:32px;flex-wrap:wrap">
      <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums">''' + '%.1f' % H['auto']['min'] + '''</div><div style="font-size:13px;color:#55656A;margin-top:4px">นาที</div></div>
      <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums">''' + '{:,}'.format(H['auto']['m']) + '''</div><div style="font-size:13px;color:#55656A;margin-top:4px">เมตร</div></div>
      <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1;color:#5A3E8E;font-variant-numeric:tabular-nums">''' + str(H['auto']['c']) + '''</div><div style="font-size:13px;color:#55656A;margin-top:4px">Comfort / 100</div></div>
      <div><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1;color:#0E5C5F;font-variant-numeric:tabular-nums">4.4</div><div style="font-size:13px;color:#55656A;margin-top:4px">นาที ถึง MRT หัวลำโพง</div></div>
    </div>
  </div>

  <div style="display:flex;flex-wrap:wrap;gap:32px;align-items:flex-start">

    <section aria-label="เส้นทางทีละช่วง" style="flex:1 1 480px;min-width:0;padding:24px;border-radius:20px;background:#FFFDF8;border:1px solid #E4DDCD">
      <h2 style="margin:0 0 20px;font-size:20px;font-weight:700">เส้นทางทีละช่วง</h2>
      <ol style="margin:0;padding:0">
        <li class="rise" style="display:flex;gap:16px;list-style:none">
          <div style="display:flex;flex-direction:column;align-items:center;width:16px" aria-hidden="true"><span style="width:16px;height:16px;border-radius:50%;border:3.5px solid #16211F;box-sizing:border-box;background:#FFFDF8"></span><span style="flex:1;width:3px;background:#DCD3EC;margin-top:4px"></span></div>
          <div style="padding-bottom:20px"><div style="font-size:16px;font-weight:700">MRT วัดมังกร ทางออก 1</div><div style="font-size:13px;color:#55656A">ออกเดิน 14:00</div></div>
        </li>''' + TIMELINE + '''
        <li class="rise d6" style="display:flex;gap:16px;list-style:none">
          <div style="width:16px" aria-hidden="true"><span style="display:block;width:16px;height:16px;border-radius:50%;background:#16211F"></span></div>
          <div><div style="font-size:16px;font-weight:700">Coffee Talad Noi</div><div style="font-size:13px;color:#55656A">ถึงราว 14:18 · เวลาเปิดร้าน: ยังไม่ได้ตรวจจากแหล่งสาธารณะ</div></div>
        </li>
      </ol>

      <div class="rise d6" style="margin-top:24px;padding:16px 20px;border-radius:16px;background:#FBEED9">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
          <span style="font-size:15px;font-weight:700">ตัวเลือกแวะระหว่างทาง · ''' + sp['n'] + '''</span>
          <span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:#FFFDF8;color:#7A4300">ป้าย Sponsored ปิดอยู่ · ยังไม่มี consent</span>
        </div>
        <div style="font-size:14px;line-height:1.6;margin-top:8px">''' + sp['txt'] + '''</div>
        <div style="font-size:13px;color:#7A4300;margin-top:4px">ผ่าน policy · Comfort ''' + '%d → %d' % (sp['cb'], sp['ca']) + '''</div>
      </div>
    </section>

    <div style="flex:1 1 420px;min-width:0;display:flex;flex-direction:column;gap:24px">

      <section aria-label="ผู้ช่วย AI" class="rise d2" style="padding:24px;border-radius:20px;background:#16211F;color:#F4F1E9">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px">
          <div style="display:flex;align-items:center;gap:8px">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#E9A979" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.9 5.3L19 10l-5.1 1.7L12 17l-1.9-5.3L5 10l5.1-1.7z"/></svg>
            <h2 style="margin:0;font-size:16px;font-weight:700">ผู้ช่วยอธิบายเส้นทาง</h2>
          </div>
          <span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:#3A2E1E;color:#F2C9A4">ยังไม่ต่อโมเดล · ข้อความจาก template</span>
        </div>
        <p style="margin:0;font-size:15px;line-height:1.8;color:#E4ECEA">''' + asst + '''</p>
        <div role="group" aria-label="ถามต่อ" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:16px">
          <button type="button" style="font-size:14px;padding:10px 14px;min-height:44px;border-radius:10px;border:1px solid #3C5057;background:#22312F;color:#F4F1E9;cursor:pointer">ทำไมไม่ไปทางเยาวราช</button>
          <button type="button" style="font-size:14px;padding:10px 14px;min-height:44px;border-radius:10px;border:1px solid #3C5057;background:#22312F;color:#F4F1E9;cursor:pointer">มีจุดพักไหม</button>
          <button type="button" style="font-size:14px;padding:10px 14px;min-height:44px;border-radius:10px;border:1px solid #3C5057;background:#22312F;color:#F4F1E9;cursor:pointer">ขอเส้นที่สั้นกว่า</button>
        </div>
        <div style="font-size:12px;color:#A9BAB7;margin-top:16px;line-height:1.6">ผู้ช่วยได้รับข้อเท็จจริงที่ระบบคำนวณแล้ว 11 ฟิลด์ ไม่ต้องเดาตัวเลขเอง และทุกคำตอบผ่านตัวกันคำก่อนแสดง</div>
      </section>

      <section aria-label="เทียบเส้นทาง" class="rise d3" style="border-radius:20px;background:#FFFFFF;border:1px solid #E4DDCD;overflow:hidden">
        <h2 style="margin:0;padding:20px 20px 12px;font-size:16px;font-weight:700">เทียบทุกเส้นที่ 14:00</h2>
        <div style="overflow-x:auto">
        <table style="width:100%;border-collapse:collapse;font-size:14px">
          <thead><tr style="text-align:left;color:#55656A;font-size:12px"><th style="padding:8px 16px;font-weight:600">เส้นทาง</th><th style="padding:8px 16px;font-weight:600;text-align:right">นาที</th><th style="padding:8px 16px;font-weight:600;text-align:right">Comfort</th></tr></thead>
          <tbody>''' + cmp_rows + '''</tbody>
        </table>
        </div>
        <div style="padding:12px 20px 16px;font-size:12px;color:#55656A;line-height:1.6">ทุกเส้นให้คะแนนด้วยสูตรเดียวกันของเวลานั้น จึงเทียบกันได้ตรง ๆ</div>
      </section>

      <section aria-label="ที่มาของคะแนน" class="rise d4" style="padding:20px;border-radius:20px;background:#FFFDF8;border:1px solid #E4DDCD">
        <h2 style="margin:0 0 12px;font-size:16px;font-weight:700">ที่มาของคะแนน</h2>
        <dl style="margin:0;display:grid;grid-template-columns:auto 1fr;gap:8px 16px;font-size:14px;line-height:1.6">
          <dt style="color:#55656A">ร่มเงา</dt><dd style="margin:0">คำนวณจากเรขาคณิตดวงอาทิตย์ มุมเงย 45.2° ทิศ 218.9° และอัตราส่วนความสูงอาคารต่อความกว้างถนน</dd>
          <dt style="color:#55656A">แสง กิจกรรม สิ่งกีดขวาง</dt><dd style="margin:0"><span style="font-weight:600;color:#7A4300">ค่าประมาณจากประเภททาง</span> ยังไม่ได้ลงสำรวจ</dd>
          <dt style="color:#55656A">ภาพถนน</dt><dd style="margin:0">ยังไม่มีภาพจริงบนเส้นนี้</dd>
        </dl>
      </section>
    </div>
  </div>

  <p style="margin:32px 0 0;font-size:12px;color:#55656A;line-height:1.7">ระบบบอกได้ว่าเส้นไหนสว่างกว่า มีคนมากกว่า หรือเดินสะดวกกว่า แต่ไม่รับประกันความปลอดภัย · © OpenStreetMap contributors · พิกัดยังเป็นผังจำลอง</p>
</div>
'''
open(os.path.join(OUT, 'Detail.dc.html'), 'w', encoding='utf-8').write(
    html + tail('class Component extends DCLogic {\n  renderVals() { return {}; }\n}', 1440, 1240))
print('Detail.dc.html', len(html))
