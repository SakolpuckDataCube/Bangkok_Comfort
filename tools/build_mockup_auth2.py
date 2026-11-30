# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header
from build_mockup_auth import LBL, INP, BTN, SHIELD, OUT, EMPTY

# ================================================================ Consent (PDPA)
consent = head('Comfort Router — ความยินยอม') + '''
<div style="min-height:900px;background:#F4F1E9;display:flex;justify-content:center;padding:48px 24px;box-sizing:border-box">
  <div style="width:100%;max-width:720px;display:flex;flex-direction:column;gap:24px">
    <div class="rise">
      <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#0E5C5F">ขั้นที่ 2 จาก 2 · ความเป็นส่วนตัว</div>
      <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.3">คุณเลือกเองว่าเราใช้อะไรได้</h1>
      <p style="margin:12px 0 0;font-size:16px;line-height:1.75;color:#3E4D51">มีข้อเดียวที่จำเป็นต่อการใช้บัญชี ที่เหลือเป็นทางเลือก ปิดไว้ก็ใช้หาเส้นทางได้ครบเหมือนเดิม และเปลี่ยนใจได้ทุกเมื่อที่หน้าบัญชี</p>
    </div>

    <section class="rise d1" aria-label="สิ่งที่เราไม่ทำ" style="padding:20px 24px;border-radius:18px;background:#16211F;color:#E4ECEA;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px">
      <div style="display:flex;gap:12px;font-size:14px;line-height:1.6"><span style="color:#6FBFB6;flex:none">''' + SHIELD + '''</span>ไม่ติดตาม GPS ต่อเนื่อง</div>
      <div style="display:flex;gap:12px;font-size:14px;line-height:1.6"><span style="color:#6FBFB6;flex:none">''' + SHIELD + '''</span>ไม่ส่งเบอร์โทรให้ร้านค้า</div>
      <div style="display:flex;gap:12px;font-size:14px;line-height:1.6"><span style="color:#6FBFB6;flex:none">''' + SHIELD + '''</span>ไม่เผยแพร่ประวัติการเดินรายบุคคล</div>
    </section>

    <div style="display:flex;flex-direction:column;gap:12px">
      <sc-for list="{{items}}" as="it" hint-placeholder-count="4">
        <div class="lift" style="display:flex;gap:16px;align-items:flex-start;padding:20px 24px;border-radius:18px;background:#FFFFFF;border:1.5px solid {{it.border}};transition:border-color .25s">
          <div style="flex:1;min-width:0">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <span id="{{it.id}}" style="font-size:16px;font-weight:700">{{it.title}}</span>
              <span style="font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;background:{{it.tagBg}};color:{{it.tagFg}}">{{it.tag}}</span>
            </div>
            <p style="margin:6px 0 0;font-size:14px;line-height:1.7;color:#3E4D51">{{it.body}}</p>
            <div style="font-size:12px;color:#55656A;margin-top:6px">เก็บไว้ {{it.keep}}</div>
          </div>
          <button type="button" role="switch" aria-checked="{{it.on}}" aria-labelledby="{{it.id}}" onClick="{{it.toggle}}" disabled="{{it.lock}}" style="flex:none;width:56px;height:32px;border-radius:999px;border:none;padding:3px;cursor:{{it.cursor}};background:{{it.track}};transition:background .25s;margin-top:4px">
            <span style="display:block;width:26px;height:26px;border-radius:50%;background:#FFFFFF;box-shadow:0 1px 4px rgba(0,0,0,.2);transform:translateX({{it.x}}px);transition:transform .25s cubic-bezier(.2,.7,.2,1)"></span>
          </button>
        </div>
      </sc-for>
    </div>

    <div class="rise d3" style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
      <a href="Start.dc.html" class="lift" style="''' + BTN + ''';flex:1 1 240px;width:auto">บันทึกและเริ่มใช้งาน</a>
      <span style="font-size:13px;color:#55656A;flex:1 1 240px;line-height:1.6">เปิดอยู่ {{onCount}} จาก 4 ข้อ · แก้ได้ที่ บัญชีของฉัน › ความเป็นส่วนตัว</span>
    </div>
    <p style="margin:0;font-size:12px;color:#55656A;line-height:1.7">ระยะเวลาเก็บข้อมูลในหน้านี้เป็นค่าที่ทีมเสนอสำหรับ pilot ต้องให้ผู้เชี่ยวชาญด้าน PDPA ตรวจก่อนใช้จริง</p>
  </div>
</div>
'''
consent_js = '''class Component extends DCLogic {
  renderVals() {
    const st = (this.state && this.state.on) || { photo: true };
    const defs = [
      { k: 'terms', title: 'เงื่อนไขการใช้บัญชี', tag: 'จำเป็น', body: 'ใช้เบอร์โทรเพื่อยืนยันว่าคุณเป็นคนจริง และติดต่อเมื่อบัญชีมีปัญหาเท่านั้น', keep: 'จนกว่าคุณจะลบบัญชี', req: true },
      { k: 'photo', title: 'ส่งภาพสภาพถนน', tag: 'ทางเลือก', body: 'ภาพที่คุณส่งใช้ปรับคะแนนช่วงถนนนั้น ใบหน้าและป้ายทะเบียนจะถูกเบลอก่อนเก็บ', keep: '90 วัน แล้วเหลือแค่คะแนน' },
      { k: 'trail', title: 'ข้อมูลการเดินแบบไม่ระบุตัวตน', tag: 'ทางเลือก', body: 'เราดูว่าคนเลือกเส้นไหนในช่วงเวลาไหน รวมผลเป็นระดับช่วงถนน ไม่ผูกกับตัวคุณ', keep: '12 เดือน' },
      { k: 'offer', title: 'ข้อเสนอจากร้านค้าบนเส้นทาง', tag: 'ทางเลือก', body: 'แสดงร้านที่ผ่านเพดานเวลาและความสบาย พร้อมป้าย Sponsored ปิดไว้ก็ยังเห็นเส้นทางครบ', keep: 'ไม่เก็บ คำนวณตอนแสดงผล' },
    ];
    let count = 0;
    const items = defs.map(d => {
      const on = d.req || !!st[d.k];
      if (on) count++;
      return {
        id: 'c-' + d.k, title: d.title, tag: d.tag, body: d.body, keep: d.keep,
        tagBg: d.req ? '#16211F' : '#EFEADF', tagFg: d.req ? '#FFFDF8' : '#3E4D51',
        on: on ? 'true' : 'false', lock: d.req ? 'disabled' : null, cursor: d.req ? 'not-allowed' : 'pointer',
        track: on ? (d.req ? '#7C8C90' : '#0E5C5F') : '#D3CBB8', x: on ? 24 : 0,
        border: on && !d.req ? '#0E5C5F' : '#E4DDCD',
        toggle: () => { if (d.req) return; const n = Object.assign({}, st); n[d.k] = !n[d.k]; this.setState({ on: n }); },
      };
    });
    return { items, onCount: count };
  }
}'''
open(os.path.join(OUT, 'Consent.dc.html'), 'w', encoding='utf-8').write(consent + tail(consent_js, 1440, 1000))

# ================================================================ MerchantVerify
mv = head('Comfort Router — ยืนยันกิจการ') + header('Merchant.dc.html') + '''
<div style="max-width:1080px;margin:0 auto;box-sizing:border-box;padding:32px 32px 48px;display:flex;flex-direction:column;gap:32px">
  <div class="rise">
    <div style="font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#A94C17">ร้านค้า · ยืนยันกิจการ</div>
    <h1 style="margin:8px 0 0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.3">ก่อนร้านจะขึ้นป้าย Sponsored</h1>
  </div>

  <ol aria-label="ขั้นตอน" class="rise d1" style="margin:0;padding:0;list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px">
    <sc-for list="{{steps}}" as="s" hint-placeholder-count="4">
      <li aria-current="{{s.cur}}" style="display:flex;flex-direction:column;gap:8px">
        <div style="height:6px;border-radius:3px;background:#E4DDCD;overflow:hidden"><div class="bar" style="height:100%;width:{{s.fill}}%;background:#16211F"></div></div>
        <div style="display:flex;gap:8px;align-items:center;font-size:14px;font-weight:{{s.w}};color:{{s.c}}"><span style="width:24px;height:24px;border-radius:50%;background:{{s.dotBg}};color:{{s.dotFg}};display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;flex:none;transition:background .3s">{{s.n}}</span>{{s.label}}</div>
      </li>
    </sc-for>
  </ol>

  <section aria-label="เนื้อหาขั้นตอน" style="padding:32px;border-radius:20px;background:#FFFFFF;border:1px solid #E4DDCD;min-height:420px;box-sizing:border-box">
    <sc-if value="{{s1}}" hint-placeholder-val="{{ true }}">
      <div class="rise" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px">
        <div><label for="shop" style="''' + LBL + '''">ชื่อร้าน</label><input id="shop" type="text" value="[ชื่อร้าน]" style="''' + INP + '''"></div>
        <div><label for="cat" style="''' + LBL + '''">ประเภทกิจการ</label><select id="cat" style="''' + INP + '''"><option>คาเฟ่</option><option>ร้านอาหาร</option><option>แกลเลอรี</option></select></div>
        <div><label for="loc" style="''' + LBL + '''">ตำแหน่งร้าน</label><select id="loc" style="''' + INP + '''"><option>ถนนทรงวาด ตัด ทรงสวัสดิ์</option><option>ตรอกตลาดน้อย</option></select></div>
        <div><label for="hrs" style="''' + LBL + '''">เวลาเปิด–ปิด</label><input id="hrs" type="text" value="[__:__ – __:__]" style="''' + INP + '''"></div>
        <div style="grid-column:1/-1;font-size:13px;color:#55656A;line-height:1.7">เวลาเปิดที่ร้านยืนยันเองจะแทนค่า "ไม่ทราบเวลาเปิด" ที่ผู้ใช้เห็นอยู่ตอนนี้</div>
      </div>
    </sc-if>
    <sc-if value="{{s2}}" hint-placeholder-val="{{ false }}">
      <div class="rise" style="display:flex;flex-direction:column;gap:16px">
        <div style="font-size:15px;line-height:1.7;color:#3E4D51">แนบเอกสารอย่างใดอย่างหนึ่ง เพื่อยืนยันว่ากิจการมีอยู่จริงที่ตำแหน่งนี้</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px">
          <label class="lift" style="position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:28px;border-radius:16px;border:2px dashed #B9B0A0;background:#F7F4EC;cursor:pointer;text-align:center;min-height:160px">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#16211F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 001 1h14a1 1 0 001-1v-3"/></svg>
            <span style="font-size:15px;font-weight:700">ใบทะเบียนพาณิชย์</span><span style="font-size:13px;color:#55656A">PDF หรือภาพ ไม่เกิน 10 MB</span>
            <input type="file" style="position:absolute;width:1px;height:1px;opacity:0">
          </label>
          <div style="display:flex;flex-direction:column;justify-content:center;gap:8px;padding:24px;border-radius:16px;border:1.5px solid #0E5C5F;background:#E3EFED">
            <div style="display:flex;gap:8px;align-items:center;font-size:15px;font-weight:700;color:#0E5C5F">''' + SHIELD + '''หนังสือรับรองบริษัท.pdf</div>
            <div style="font-size:13px;color:#3E4D51">อัปโหลดแล้ว · ตัวอย่าง</div>
            <div style="height:6px;border-radius:3px;background:#C9E2DE;overflow:hidden"><div class="shrink" style="--from:0%;height:100%;width:100%;background:#0E5C5F"></div></div>
          </div>
        </div>
        <div style="font-size:13px;color:#55656A;line-height:1.7">ไม่ต้องแนบบัตรประชาชน เอกสารใช้ตรวจกิจการเท่านั้น และลบหลังอนุมัติ 30 วัน</div>
      </div>
    </sc-if>
    <sc-if value="{{s3}}" hint-placeholder-val="{{ false }}">
      <div class="rise" style="display:flex;flex-direction:column;gap:16px">
        <div style="font-size:15px;line-height:1.7;color:#3E4D51">ร้านจะถูกแนะนำเฉพาะเมื่อผ่านทั้ง 4 ข้อ ทุกครั้งที่ระบบสร้างเส้นทาง แม้ร้านจะจ่ายแล้วก็ตาม</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
          <div style="padding:16px;border-radius:14px;background:#F7F4EC"><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">6 นาที</div><div style="font-size:13px;color:#3E4D51">เวลาเดินที่เพิ่มได้สูงสุด</div></div>
          <div style="padding:16px;border-radius:14px;background:#F7F4EC"><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">8 แต้ม</div><div style="font-size:13px;color:#3E4D51">Comfort ที่ลดได้สูงสุด</div></div>
          <div style="padding:16px;border-radius:14px;background:#F7F4EC"><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">3 ร้าน</div><div style="font-size:13px;color:#3E4D51">ต่อหนึ่งเส้นทาง</div></div>
          <div style="padding:16px;border-radius:14px;background:#F7F4EC"><div style="font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">เสมอ</div><div style="font-size:13px;color:#3E4D51">ผู้ใช้เห็นเวลาที่เพิ่มและป้าย Sponsored</div></div>
        </div>
        <label style="display:flex;gap:12px;align-items:flex-start;font-size:15px;line-height:1.6;cursor:pointer;padding:12px 0">
          <input type="checkbox" checked="{{agree}}" onChange="{{toggleAgree}}" style="width:22px;height:22px;accent-color:#16211F;flex:none;margin-top:2px">
          ร้านยอมรับว่าระบบอาจไม่แสดงร้าน ถ้าทำให้การเดินของผู้ใช้แย่ลงเกินเพดาน และให้ความยินยอมแสดงป้าย Sponsored
        </label>
      </div>
    </sc-if>
    <sc-if value="{{s4}}" hint-placeholder-val="{{ false }}">
      <div class="rise" style="display:flex;flex-direction:column;gap:20px">
        <div style="display:flex;gap:12px;align-items:center"><span style="width:12px;height:12px;border-radius:50%;background:#C98A2E;animation:fade 1s ease infinite alternate" aria-hidden="true"></span><span style="font-size:20px;font-weight:700">รอผู้ดูแลตรวจ</span></div>
        <ol style="margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:12px;font-size:15px">
          <li style="display:flex;gap:12px"><span style="color:#0E5C5F;font-weight:700;width:20px">✓</span>ส่งข้อมูลร้านแล้ว</li>
          <li style="display:flex;gap:12px"><span style="color:#0E5C5F;font-weight:700;width:20px">✓</span>แนบเอกสารแล้ว</li>
          <li style="display:flex;gap:12px"><span style="color:#0E5C5F;font-weight:700;width:20px">✓</span>ยอมรับ 4 เพดานแล้ว</li>
          <li style="display:flex;gap:12px;color:#7A4300"><span style="font-weight:700;width:20px">…</span>ผู้ดูแลตรวจเอกสาร · ระยะเวลาตรวจ [__] วันทำการ</li>
          <li style="display:flex;gap:12px;color:#55656A"><span style="width:20px">○</span>consent_status = granted · ป้าย Sponsored เปิดได้</li>
        </ol>
        <a href="Merchant.dc.html" style="align-self:flex-start;font-size:15px;font-weight:700;text-decoration:none;padding:12px 18px;border-radius:12px;border:1.5px solid #16211F;color:#16211F;min-height:44px;box-sizing:border-box">ไปที่หน้าร้านค้า</a>
      </div>
    </sc-if>
  </section>

  <div style="display:flex;justify-content:space-between;gap:12px">
    <button type="button" onClick="{{back}}" disabled="{{noBack}}" style="font-size:15px;font-weight:600;padding:12px 20px;min-height:48px;border-radius:12px;border:1.5px solid #E4DDCD;background:#FFFFFF;cursor:pointer;opacity:{{backOp}}">ย้อนกลับ</button>
    <button type="button" onClick="{{next}}" disabled="{{noNext}}" style="font-size:15px;font-weight:700;padding:12px 24px;min-height:48px;border-radius:12px;border:none;background:#16211F;color:#FFFDF8;cursor:pointer;opacity:{{nextOp}};transition:opacity .2s">{{nextLabel}}</button>
  </div>
</div>
'''
mv_js = '''class Component extends DCLogic {
  renderVals() {
    const st = this.state || {};
    const step = st.step || 1;
    const agree = !!st.agree;
    const labels = ['ข้อมูลร้าน', 'เอกสารยืนยัน', 'ยอมรับ 4 เพดาน', 'รอตรวจ'];
    const steps = labels.map((label, i) => {
      const n = i + 1, done = n < step, cur = n === step;
      return { n: done ? '✓' : String(n), label, cur: cur ? 'step' : 'false', fill: done || cur ? 100 : 0,
        w: cur ? '700' : '500', c: n <= step ? '#16211F' : '#55656A',
        dotBg: n <= step ? '#16211F' : '#E4DDCD', dotFg: n <= step ? '#FFFDF8' : '#55656A' };
    });
    const blockNext = step === 3 && !agree;
    return {
      steps, s1: step === 1, s2: step === 2, s3: step === 3, s4: step === 4,
      agree: agree, toggleAgree: () => this.setState({ agree: !agree }),
      back: () => this.setState({ step: Math.max(1, step - 1) }),
      next: () => this.setState({ step: Math.min(4, step + 1) }),
      noBack: step === 1 ? 'disabled' : null, backOp: step === 1 ? 0.4 : 1,
      noNext: step === 4 || blockNext ? 'disabled' : null, nextOp: step === 4 || blockNext ? 0.4 : 1,
      nextLabel: step === 3 ? 'ส่งตรวจ' : 'ต่อไป',
    };
  }
}'''
open(os.path.join(OUT, 'MerchantVerify.dc.html'), 'w', encoding='utf-8').write(mv + tail(mv_js, 1440, 1000))

# ================================================================ Account + ตารางสิทธิ์ตาม level
CAPS = [
    ('ดูและเปรียบเทียบเส้นทาง', 'y', 'y', 'y', 'y'),
    ('ใช้ Time Slider และผู้ช่วย AI', 'y', 'y', 'y', 'y'),
    ('ส่งภาพสภาพถนน', 'n', 'y', 'y', 'y'),
    ('บันทึกเส้นทางที่ใช้บ่อย', 'n', 'y', 'y', 'y'),
    ('ขอขึ้นเป็น Sponsored Stop', 'n', 'n', 'y', 'n'),
    ('ดูผลการตรวจ policy ของร้านตัวเอง', 'n', 'n', 'y', 'y'),
    ('อนุมัติเอกสารร้านค้า', 'n', 'n', 'n', 'y'),
    ('ลบภาพที่ถูกรายงานว่าไม่เหมาะสม', 'n', 'n', 'n', 'y'),
]
YES = '<span style="display:inline-flex;align-items:center;gap:6px;color:#0E5C5F;font-weight:600"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5L20 7"/></svg>ได้</span>'
NO = '<span style="color:#8A9497">ไม่ได้</span>'
rows = ''.join('<tr><td style="padding:12px 16px;border-top:1px solid #EFE9DC">%s</td>%s</tr>' % (
    c[0], ''.join('<td style="padding:12px 16px;border-top:1px solid #EFE9DC;text-align:center;%s">%s</td>' % (
        'background:#F6F2FB' if i == 1 else '', YES if v == 'y' else NO) for i, v in enumerate(c[1:]))) for c in CAPS)

acct = head('Comfort Router — บัญชีของฉัน') + header('') + '''
<div style="max-width:1200px;margin:0 auto;box-sizing:border-box;padding:32px 32px 48px;display:flex;flex-direction:column;gap:32px">
  <div class="rise" style="display:flex;align-items:center;gap:20px;flex-wrap:wrap">
    <span style="width:72px;height:72px;border-radius:50%;background:#5A3E8E;color:#FFFDF8;display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:700" aria-hidden="true">ผ</span>
    <div style="flex:1;min-width:0">
      <h1 style="margin:0;font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700">บัญชีของฉัน</h1>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px;font-size:14px;color:#3E4D51">
        <span style="font-variant-numeric:tabular-nums">+66 8X XXX XX12</span>
        <span style="display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:#E3EFED;color:#0E5C5F">''' + SHIELD + '''ยืนยันเบอร์แล้ว</span>
        <span style="font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:#EAE3F5;color:#5A3E8E">Level · สมาชิก</span>
      </div>
    </div>
    <a href="MerchantVerify.dc.html" class="lift" style="font-size:14px;font-weight:700;text-decoration:none;padding:12px 18px;border-radius:12px;border:1.5px solid #16211F;color:#16211F;min-height:44px;box-sizing:border-box">อัปเกรดเป็นบัญชีร้านค้า</a>
  </div>

  <section aria-label="สิทธิ์ตาม level" class="rise d1" style="border-radius:20px;background:#FFFFFF;border:1px solid #E4DDCD;overflow:hidden">
    <div style="padding:20px 20px 8px"><h2 style="margin:0;font-size:20px;font-weight:700">แต่ละ level ทำอะไรได้บ้าง</h2>
      <p style="margin:4px 0 0;font-size:14px;color:#55656A;line-height:1.6">คอลัมน์ที่ไฮไลต์คือ level ของคุณตอนนี้</p></div>
    <div style="overflow-x:auto">
      <table style="width:100%;border-collapse:collapse;font-size:14px;min-width:720px">
        <thead><tr style="font-size:13px;color:#55656A">
          <th style="text-align:left;padding:12px 16px;font-weight:600">สิทธิ์</th>
          <th style="padding:12px 16px;font-weight:600">Guest<div style="font-weight:400;font-size:12px">ไม่ล็อกอิน</div></th>
          <th style="padding:12px 16px;font-weight:700;color:#5A3E8E;background:#F6F2FB">สมาชิก<div style="font-weight:400;font-size:12px">ยืนยันเบอร์</div></th>
          <th style="padding:12px 16px;font-weight:600">ร้านค้า<div style="font-weight:400;font-size:12px">ยืนยันกิจการ</div></th>
          <th style="padding:12px 16px;font-weight:600">ผู้ดูแล<div style="font-weight:400;font-size:12px">ยืนยันสองขั้น</div></th>
        </tr></thead>
        <tbody>''' + rows + '''</tbody>
      </table>
    </div>
  </section>

  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px">
    <section aria-label="ความเป็นส่วนตัว" class="rise d2" style="padding:24px;border-radius:20px;background:#FFFDF8;border:1px solid #E4DDCD;display:flex;flex-direction:column;gap:12px">
      <h2 style="margin:0;font-size:16px;font-weight:700">ความเป็นส่วนตัว</h2>
      <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>ส่งภาพสภาพถนน</span><b style="color:#0E5C5F">เปิด</b></div>
      <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>ข้อมูลการเดินแบบไม่ระบุตัวตน</span><b style="color:#55656A">ปิด</b></div>
      <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>ข้อเสนอจากร้านค้า</span><b style="color:#55656A">ปิด</b></div>
      <a href="Consent.dc.html" style="font-size:14px;font-weight:600;min-height:44px;display:flex;align-items:center">แก้ความยินยอม</a>
    </section>
    <section aria-label="ข้อมูลของฉัน" class="rise d3" style="padding:24px;border-radius:20px;background:#FFFDF8;border:1px solid #E4DDCD;display:flex;flex-direction:column;gap:12px">
      <h2 style="margin:0;font-size:16px;font-weight:700">ข้อมูลของฉัน</h2>
      <div style="font-size:14px;line-height:1.7;color:#3E4D51">ภาพที่ส่ง <b style="color:#16211F">[__]</b> ภาพ · เส้นทางที่บันทึก <b style="color:#16211F">[__]</b> เส้น</div>
      <button type="button" style="font-size:14px;font-weight:600;padding:12px 16px;min-height:44px;border-radius:10px;border:1.5px solid #E4DDCD;background:#FFFFFF;cursor:pointer;text-align:left">ดาวน์โหลดข้อมูลทั้งหมด</button>
      <button type="button" style="font-size:14px;font-weight:600;padding:12px 16px;min-height:44px;border-radius:10px;border:1.5px solid #F0C4BA;background:#FDF4F1;color:#A8321E;cursor:pointer;text-align:left">ลบบัญชีและข้อมูลทั้งหมด</button>
    </section>
    <section aria-label="อุปกรณ์ที่ล็อกอิน" class="rise d4" style="padding:24px;border-radius:20px;background:#FFFDF8;border:1px solid #E4DDCD;display:flex;flex-direction:column;gap:12px">
      <h2 style="margin:0;font-size:16px;font-weight:700">อุปกรณ์ที่ล็อกอินอยู่</h2>
      <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>เบราว์เซอร์นี้</span><b style="color:#0E5C5F">ใช้งานอยู่</b></div>
      <div style="display:flex;justify-content:space-between;gap:12px;font-size:14px"><span>มือถือ</span><span style="color:#55656A">[วันที่ใช้ล่าสุด]</span></div>
      <a href="Login.dc.html" style="font-size:14px;font-weight:700;text-decoration:none;padding:12px 16px;min-height:44px;box-sizing:border-box;border-radius:10px;background:#16211F;color:#FFFDF8;text-align:center">ออกจากระบบ</a>
    </section>
  </div>
</div>
'''
open(os.path.join(OUT, 'Account.dc.html'), 'w', encoding='utf-8').write(acct + tail(EMPTY, 1440, 1180))
print('Consent + MerchantVerify + Account ok')
