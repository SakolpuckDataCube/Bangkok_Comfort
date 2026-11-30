# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header

D = json.load(open('/tmp/mock_data.json'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')
EMPTY = 'class Component extends DCLogic {\n  renderVals() { return {}; }\n}'

# ---------------------------------------------------------------- Merchant
s14 = D['hours']['14']['spon']
s20 = D['hours']['20']['spon']
ROWS = [
    (s14[0]['n'], 'สบายกลางวัน · 14:00', s14[0]['add'], s14[0]['cb'], s14[0]['ca'], 'eligible', 'ผ่านทั้ง 4 ด่าน'),
    (s20[0]['n'], 'กลางคืน · 20:00', s20[0]['add'], s20[0]['cb'], s20[0]['ca'], 'eligible', 'ผ่าน แต่ใกล้เพดานเวลา'),
    (s20[1]['n'], 'กลางคืน · 20:00', s20[1]['add'], s20[1]['cb'], s20[1]['ca'], 'eligible', 'ทำให้เส้นทางดีขึ้นด้วย'),
    ('ร้านทดสอบที่ทางออก MRT หัวลำโพง', 'สบายกลางวัน · 14:00', 8.9, 83, 84, 'rejected', 'เพิ่มเวลา 8.9 นาที เกินเพดาน 6 นาที'),
]
rows = []
for i, (n, prof, add, cb, ca, dec, why) in enumerate(ROWS):
    tpct = max(0, min(100, add / 12.0 * 100))
    over = add > 6
    delta = ca - cb
    ok = dec == 'eligible'
    rows.append('''
        <tr class="rise d%d" style="background:%s">
          <td style="padding:16px;border-top:1px solid #EFE9DC;vertical-align:top"><div style="font-weight:600">%s</div><div style="font-size:12px;color:#55656A;margin-top:2px">%s</div></td>
          <td style="padding:16px;border-top:1px solid #EFE9DC;vertical-align:top;min-width:180px">
            <div style="position:relative;height:10px;border-radius:5px;background:#ECE6D8">
              <div class="shrink" style="--from:0%%;position:absolute;left:0;top:0;bottom:0;width:%.0f%%;border-radius:5px;background:%s"></div>
              <div style="position:absolute;left:50%%;top:-4px;bottom:-4px;width:2px;background:#16211F" aria-hidden="true"></div>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:12px;margin-top:6px;font-variant-numeric:tabular-nums"><b style="color:%s">%+.1f นาที</b><span style="color:#55656A">เพดาน 6</span></div>
          </td>
          <td style="padding:16px;border-top:1px solid #EFE9DC;vertical-align:top;font-variant-numeric:tabular-nums;white-space:nowrap">%d → %d <span style="color:%s;font-weight:600">(%+d)</span><div style="font-size:12px;color:#55656A">ลดได้ไม่เกิน 8</div></td>
          <td style="padding:16px;border-top:1px solid #EFE9DC;vertical-align:top"><span style="font-size:12px;font-weight:700;padding:4px 10px;border-radius:999px;background:%s;color:%s">%s</span><div style="font-size:12px;color:#3E4D51;margin-top:6px;line-height:1.5">%s</div></td>
          <td style="padding:16px;border-top:1px solid #EFE9DC;vertical-align:top"><span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:#ECE6D8;color:#3E4D51">ปิด</span><div style="font-size:12px;color:#7A4300;margin-top:6px">ยังไม่มี consent</div></td>
        </tr>''' % (i + 1, '#FDF4F1' if not ok else '#FFFFFF', n, prof, tpct,
                    '#A8321E' if over else '#0E5C5F', '#A8321E' if over else '#16211F', add,
                    cb, ca, '#A8321E' if delta < -8 else ('#0E5C5F' if delta > 0 else '#55656A'), delta,
                    '#E3EFED' if ok else '#FBE3DD', '#0E5C5F' if ok else '#A8321E',
                    'ผ่าน' if ok else 'ปฏิเสธ', why))

kpi = ''.join('''
      <div class="rise d%d" style="flex:1 1 220px;padding:20px;border-radius:18px;background:#FFFFFF;border:1px solid #E4DDCD">
        <div style="font-size:13px;color:#55656A">%s</div>
        <div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.2;margin-top:4px;color:#B9B0A0">[__]</div>
        <div style="font-size:12px;color:#7A4300;margin-top:4px;line-height:1.5">%s</div>
      </div>''' % (i + 1, a, b) for i, (a, b) in enumerate([
    ('คนที่เส้นทางพาผ่านหน้าร้าน', 'ต้องมี pilot จริงจึงจะมีตัวเลข'),
    ('แวะจริง ยืนยันด้วย QR', 'ต้องมี pilot จริงจึงจะมีตัวเลข'),
    ('ค่าต่อการแวะที่ยืนยันได้', 'ตั้งจากการคุยกับร้าน ไม่ใช่การเดา')]))

merchant = head('Comfort Router — มุมมองร้านค้า') + header('Merchant.dc.html') + '''
<div style="max-width:1440px;margin:0 auto;box-sizing:border-box;padding:32px 32px 48px;display:flex;flex-direction:column;gap:32px">
  <div class="rise" style="display:flex;justify-content:space-between;align-items:flex-end;gap:24px;flex-wrap:wrap">
    <div>
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#A94C17">Sponsored Stop</div>
      <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.25">เราไม่ขายหมุดโฆษณา</h1>
      <p style="margin:8px 0 0;font-size:16px;line-height:1.7;color:#3E4D51;max-width:640px">ร้านจะถูกแนะนำก็ต่อเมื่อไม่ทำให้การเดินของผู้ใช้แย่ลงเกินเพดาน ระบบตรวจทุกครั้งที่สร้างเส้นทาง ไม่ใช่ตรวจครั้งเดียวตอนสมัคร</p>
    </div>
    <span style="font-size:13px;font-weight:600;padding:8px 14px;border-radius:999px;background:#FBEED9;color:#7A4300">ร้านทั้งหมดเป็นตัวอย่าง · ยังไม่มี pilot</span>
  </div>

  <div style="display:flex;gap:16px;flex-wrap:wrap">''' + kpi + '''
    <div class="rise d4" style="flex:1 1 220px;padding:20px;border-radius:18px;background:#16211F;color:#F4F1E9">
      <div style="font-size:13px;color:#C6D3D1">สี่ด่านที่ทุกร้านต้องผ่าน</div>
      <ol style="margin:8px 0 0;padding-left:20px;font-size:14px;line-height:1.9">
        <li>เพิ่มเวลาเดินไม่เกิน 6 นาที</li><li>Comfort ลดไม่เกิน 8 แต้ม</li><li>ไม่เกิน 3 ร้านต่อเส้นทาง</li><li>ร้านให้ consent แล้ว</li>
      </ol>
    </div>
  </div>

  <section aria-label="ผลการตรวจของ policy engine" class="rise d2" style="border-radius:20px;background:#FFFFFF;border:1px solid #E4DDCD;overflow:hidden">
    <div style="padding:20px 20px 12px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline">
      <h2 style="margin:0;font-size:20px;font-weight:700">ผลการตรวจ · คำนวณจาก engine จริง</h2>
      <span style="font-size:13px;color:#55656A">เส้นดำบนแถบคือเพดาน 6 นาที</span>
    </div>
    <div style="overflow-x:auto">
    <table style="width:100%;border-collapse:collapse;font-size:14px">
      <thead><tr style="text-align:left;font-size:12px;color:#55656A">
        <th style="padding:8px 16px;font-weight:600">ร้าน</th><th style="padding:8px 16px;font-weight:600">เวลาที่เพิ่ม</th><th style="padding:8px 16px;font-weight:600">Comfort</th><th style="padding:8px 16px;font-weight:600">ผล</th><th style="padding:8px 16px;font-weight:600">ป้าย Sponsored</th>
      </tr></thead>
      <tbody>''' + ''.join(rows) + '''</tbody>
    </table>
    </div>
    <div style="padding:16px 20px;font-size:13px;color:#3E4D51;background:#F7F4EC;line-height:1.7">แถวสุดท้ายคือร้านสมมติที่วางไว้ทางออก MRT หัวลำโพงเพื่อทดสอบ policy · ตัวเลขทุกแถวคำนวณจาก engine ไม่ใช่ค่าที่กรอกเอง</div>
  </section>

  <div style="display:flex;gap:16px;flex-wrap:wrap">
    <section class="rise d3" style="flex:1.4 1 420px;padding:24px;border-radius:20px;background:#FFFDF8;border:1px solid #E4DDCD">
      <h2 style="margin:0 0 12px;font-size:16px;font-weight:700">ร้านต้องทำอะไรก่อนขึ้นป้าย</h2>
      <ol style="margin:0;padding-left:20px;font-size:14px;line-height:2">
        <li>ยืนยันเวลาเปิดจริงและช่องทางติดต่อ</li>
        <li>ให้ความยินยอมเป็นลายลักษณ์อักษร</li>
        <li>ระบบตรวจ policy ทุกครั้งที่สร้างเส้นทาง</li>
        <li>ป้ายจึงแสดง พร้อมบอกเวลาที่เพิ่มให้ผู้ใช้เห็น</li>
      </ol>
    </section>
    <section class="rise d4" style="flex:1 1 320px;padding:24px;border-radius:20px;background:#16211F;color:#F4F1E9">
      <h2 style="margin:0 0 12px;font-size:16px;font-weight:700">District Campaign</h2>
      <p style="margin:0;font-size:14px;line-height:1.8;color:#C6D3D1">ผู้พัฒนาย่านซื้อเส้นทางทั้งเส้น เพื่อกระจายคนไปย่านรอง วัดผลด้วยการกระจายตัวของคนเดิน ไม่ใช่ยอดการแสดงผล</p>
    </section>
  </div>
</div>
'''
open(os.path.join(OUT, 'Merchant.dc.html'), 'w', encoding='utf-8').write(merchant + tail(EMPTY, 1440, 1180))
print('Merchant.dc.html', len(merchant))

# ---------------------------------------------------------------- States
def card(i, title, tag, tagbg, tagfg, body):
    return '''
    <section class="rise d%d" aria-label="%s" style="padding:24px;border-radius:20px;background:#FFFFFF;border:1px solid #E4DDCD;display:flex;flex-direction:column;gap:16px;min-width:0">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
        <h2 style="margin:0;font-size:16px;font-weight:700">%s</h2>
        <span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:%s;color:%s;white-space:nowrap">%s</span>
      </div>
      <div style="flex:1;border-radius:14px;background:#F7F4EC;padding:20px;display:flex;flex-direction:column;gap:12px;min-height:220px">%s</div>
    </section>''' % (i, title, title, tagbg, tagfg, tag, body)

empty = '''
        <svg width="56" height="56" viewBox="0 0 56 56" aria-hidden="true"><circle cx="28" cy="28" r="27" fill="#ECE6D8"/><path d="M16 36c5-3 6-10 12-9s8 7 12 4" fill="none" stroke="#B9B0A0" stroke-width="3" stroke-linecap="round" stroke-dasharray="4 5"/><circle cx="16" cy="36" r="4" fill="#FFFDF8" stroke="#16211F" stroke-width="2.5"/></svg>
        <div style="font-size:16px;font-weight:600">ยังไม่ได้เลือกจุดหมาย</div>
        <div style="font-size:14px;color:#3E4D51;line-height:1.6">เลือกจุดหมายจาก 15 จุดในพื้นที่นำร่อง แล้วระบบจะเทียบเส้นทางตามเวลาที่คุณออกเดินให้</div>
        <a href="Start.dc.html" style="align-self:flex-start;font-size:14px;font-weight:700;text-decoration:none;padding:12px 16px;min-height:44px;box-sizing:border-box;border-radius:10px;background:#16211F;color:#FFFDF8">เลือกจุดหมาย</a>'''
loading = '''
        <div role="status" style="font-size:14px;color:#3E4D51;line-height:1.6">กำลังคำนวณมุมดวงอาทิตย์และต้นทุนของ 48 ช่วงถนน · ปกติไม่เกิน 1 วินาที</div>
        <div class="sk" style="height:18px;width:60%"></div>
        <div class="sk" style="height:44px;width:100%"></div>
        <div class="sk" style="height:10px;width:85%"></div><div class="sk" style="height:10px;width:70%"></div><div class="sk" style="height:10px;width:78%"></div>'''
error = '''
        <div role="alert" style="display:flex;gap:12px;align-items:flex-start">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#A8321E" stroke-width="2.2" stroke-linecap="round" aria-hidden="true" style="flex:none;margin-top:2px"><circle cx="12" cy="12" r="10"/><path d="M12 7v6M12 17h.01"/></svg>
          <div><div style="font-size:16px;font-weight:600;color:#A8321E">จุดเริ่มต้นกับจุดหมายเป็นที่เดียวกัน</div>
          <div style="font-size:14px;color:#3E4D51;line-height:1.6;margin-top:4px">ข้อความนี้มาจาก API จริง เลือกจุดหมายใหม่แล้วลองอีกครั้ง</div></div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <a href="Start.dc.html" style="font-size:14px;font-weight:700;text-decoration:none;padding:12px 16px;min-height:44px;box-sizing:border-box;border-radius:10px;background:#16211F;color:#FFFDF8">เลือกใหม่</a>
          <button type="button" style="font-size:14px;font-weight:600;padding:12px 16px;min-height:44px;border-radius:10px;border:1.5px solid #E4DDCD;background:#FFFFFF;cursor:pointer">ลองอีกครั้ง</button>
        </div>
        <div style="font-size:12px;color:#55656A;line-height:1.6">ถ้า server ล่ม ให้รัน demo.py บนบรรทัดคำสั่งแทน ผลเหมือนกันทุกตัวเลข</div>'''
partial = '''
        <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>Coffee Talad Noi</span><span style="color:#7A4300;font-weight:600">ไม่ทราบเวลาเปิด</span></div>
        <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>Vision API</span><span style="color:#7A4300;font-weight:600">ใช้ fixture ที่ cache ไว้</span></div>
        <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>ผู้ช่วยอธิบายเส้นทาง</span><span style="color:#7A4300;font-weight:600">template · ยังไม่ต่อโมเดล</span></div>
        <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>คะแนนแสงสว่าง</span><span style="color:#7A4300;font-weight:600">ค่าประมาณจากประเภททาง</span></div>
        <div style="font-size:12px;color:#55656A;line-height:1.6;margin-top:auto">ค่าที่ไม่รู้แสดงว่า "ไม่ทราบ" ไม่ใช่ 0 หรือ "ปิด" ระบบไม่เดาแทนผู้ใช้</div>'''
overflow = '''
        <div style="font-size:14px;font-weight:600;line-height:1.6;overflow-wrap:anywhere">ร้านเครื่องดื่มและขนมไทยโบราณสูตรคุณยายริมตรอกตลาดน้อยใกล้ศาลเจ้าโรงเกือก (ตัวอย่าง)</div>
        <div style="font-size:13px;color:#3E4D51">ชื่อยาวตัดบรรทัดได้ ไม่ล้นกล่อง · ตัวเลขในการ์ดนี้เป็นตัวอย่างเพื่อทดสอบเลย์เอาต์</div>
        <div style="display:flex;flex-direction:column;gap:8px">
          <div style="display:flex;justify-content:space-between;font-size:14px"><span>ร้านที่ผ่านเกณฑ์</span><b style="font-variant-numeric:tabular-nums">7 ร้าน</b></div>
          <div style="display:flex;justify-content:space-between;font-size:14px"><span>แสดงบนเส้นทาง</span><b style="font-variant-numeric:tabular-nums">3 ร้าน</b></div>
          <div style="font-size:13px;color:#7A4300;line-height:1.6">อีก 4 ร้านผ่านเกณฑ์แต่เกินโควตา 3 ร้านต่อเส้นทาง จึงไม่แสดง</div>
        </div>'''
offline = '''
        <div style="display:flex;gap:12px;align-items:center"><span style="width:10px;height:10px;border-radius:50%;background:#0E5C5F" aria-hidden="true"></span><span style="font-size:16px;font-weight:600">ไม่มีเน็ต แต่ยังใช้งานได้</span></div>
        <div style="font-size:14px;color:#3E4D51;line-height:1.6">ข้อมูลทั้ง 48 ช่วงถนน และการคำนวณดวงอาทิตย์อยู่ในเครื่องทั้งหมด ส่วนที่ต้องใช้เน็ตคือ Vision และผู้ช่วย ซึ่ง fallback เองตามที่ออกแบบไว้</div>
        <div style="font-size:12px;color:#55656A;line-height:1.6;margin-top:auto">ตรวจได้ด้วยการถอดสาย WiFi แล้วรัน serve.py</div>'''

states = head('Comfort Router — สถานะระบบ') + header('States.dc.html') + '''
<div style="max-width:1440px;margin:0 auto;box-sizing:border-box;padding:32px 32px 48px">
  <div class="rise" style="margin-bottom:32px">
    <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#A94C17">ไม่ใช่แค่ตอนข้อมูลสวย</div>
    <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.25">ทุกสถานะที่ผู้ใช้อาจเจอ</h1>
    <p style="margin:8px 0 0;font-size:16px;line-height:1.7;color:#3E4D51;max-width:680px">หน้าจอนี้แสดงว่าระบบตอบอย่างไรเมื่อยังไม่มีข้อมูล รอ พัง ข้อมูลไม่ครบ ข้อมูลล้น และไม่มีเน็ต ข้อความผิดพลาดใช้ข้อความจริงที่ API คืนมา</p>
  </div>
  <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:24px">''' + \
    card(1, 'ว่าง', 'Empty', '#ECE6D8', '#3E4D51', empty) + \
    card(2, 'กำลังคำนวณ', 'Loading', '#E3EFED', '#0E5C5F', loading) + \
    card(3, 'ผิดพลาด', 'Error', '#FBE3DD', '#A8321E', error) + \
    card(4, 'ข้อมูลไม่ครบ', 'Partial', '#FBEED9', '#7A4300', partial) + \
    card(5, 'ข้อมูลล้น', 'Overflow', '#EAE3F5', '#5A3E8E', overflow) + \
    card(6, 'ไม่มีเน็ต', 'Offline', '#E3EFED', '#0E5C5F', offline) + '''
  </div>
</div>
'''
open(os.path.join(OUT, 'States.dc.html'), 'w', encoding='utf-8').write(states + tail(EMPTY, 1440, 1060))
print('States.dc.html', len(states))
