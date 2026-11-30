# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, LOGO
from build_mockup_auth import OUT, SHIELD

TOP = '<div style="height:44px;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:600;color:#55656A" aria-hidden="true">Comfort Router</div>'
INP = ('width:100%;box-sizing:border-box;font-size:17px;padding:14px;border-radius:14px;border:1.5px solid #E4DDCD;'
       'background:#FFFFFF;min-height:52px')
BTN = ('display:block;text-align:center;font-size:17px;font-weight:700;padding:16px;border-radius:14px;border:none;'
       'background:#16211F;color:#FFFDF8;text-decoration:none;width:100%;box-sizing:border-box;cursor:pointer;min-height:54px')

ml = head('มือถือ — เข้าสู่ระบบ') + '''
<div style="width:390px;height:844px;box-sizing:border-box;background:#FFFDF8;display:flex;flex-direction:column;overflow:hidden">
  ''' + TOP + '''
  <div style="flex:1;padding:16px 24px 24px;display:flex;flex-direction:column;gap:24px">
    <div class="rise" style="display:flex;align-items:center;gap:12px">''' + LOGO + '''<span style="font-weight:700;font-size:17px">Comfort Router</span></div>
    <div class="rise d1"><h1 style="margin:0;font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;line-height:1.4">เข้าสู่ระบบ<br>เมื่อคุณต้องการ</h1>
      <p style="margin:8px 0 0;font-size:15px;line-height:1.7;color:#3E4D51">ดูเส้นทางได้ทันทีโดยไม่ล็อกอิน บัญชีใช้ตอนส่งภาพและบันทึกเส้นทาง</p></div>
    <div class="rise d2">
      <label for="mp" style="display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">เบอร์โทรศัพท์มือถือ</label>
      <div style="display:flex;gap:8px"><span style="display:flex;align-items:center;padding:0 14px;border-radius:14px;border:1.5px solid #E4DDCD;background:#F7F4EC;font-size:17px">+66</span>
      <input id="mp" type="tel" inputmode="numeric" autocomplete="tel-national" placeholder="8X XXX XXXX" style="''' + INP + '''"></div>
    </div>
    <a href="MobileOtp.dc.html" class="rise d3" style="''' + BTN + '''">ส่งรหัสยืนยัน</a>
    <div style="flex:1"></div>
    <a href="Mobile.dc.html" class="rise d4" style="display:block;text-align:center;font-size:15px;font-weight:600;padding:14px;border-radius:14px;border:1.5px solid #E4DDCD;color:#16211F;text-decoration:none">ใช้งานโดยไม่ล็อกอิน</a>
    <div style="display:flex;gap:8px;align-items:center;justify-content:center;font-size:12px;color:#55656A"><span style="color:#0E5C5F">''' + SHIELD + '''</span>ไม่ติดตามตำแหน่ง · ไม่ส่งเบอร์ให้ร้านค้า</div>
  </div>
</div>
'''
open(os.path.join(OUT, 'MobileLogin.dc.html'), 'w', encoding='utf-8').write(
    ml + tail('class Component extends DCLogic {\n  renderVals() { return {}; }\n}', 390, 844))

mo = head('มือถือ — ยืนยันรหัส') + '''
<div style="width:390px;height:844px;box-sizing:border-box;background:#FFFDF8;display:flex;flex-direction:column;overflow:hidden">
  ''' + TOP + '''
  <div style="flex:1;padding:16px 24px 24px;display:flex;flex-direction:column;gap:24px">
    <sc-if value="{{notDone}}" hint-placeholder-val="{{ true }}">
      <div style="display:flex;flex-direction:column;gap:24px">
        <a href="MobileLogin.dc.html" aria-label="กลับ" style="width:44px;height:44px;border-radius:50%;border:1.5px solid #E4DDCD;display:flex;align-items:center;justify-content:center"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#16211F" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg></a>
        <div class="rise"><h1 style="margin:0;font-size:24px;font-weight:700;line-height:1.4">กรอกรหัส 6 หลัก</h1>
          <p style="margin:4px 0 0;font-size:15px;color:#55656A">ส่งไปที่ <b style="color:#16211F">+66 8X XXX XX12</b></p></div>
        <div class="rise d1">
          <label for="mo" style="display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px">รหัสยืนยัน</label>
          <div style="position:relative">
            <div style="display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px" aria-hidden="true">
              <sc-for list="{{boxes}}" as="b" hint-placeholder-count="6">
                <div style="height:56px;border-radius:12px;border:2px solid {{b.border}};background:{{b.bg}};display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:700;transition:border-color .2s,background .2s">{{b.ch}}</div>
              </sc-for>
            </div>
            <input id="mo" type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="6" value="{{code}}" onInput="{{onCode}}" style="position:absolute;inset:0;width:100%;height:100%;opacity:0;font-size:16px">
          </div>
          <div role="status" style="font-size:14px;margin-top:12px;color:{{msgColor}}">{{msg}}</div>
        </div>
        <button type="button" onClick="{{submit}}" disabled="{{cant}}" style="''' + BTN + ''';opacity:{{op}};transition:opacity .2s">ยืนยัน</button>
        <div style="font-size:12px;color:#55656A;line-height:1.6;text-align:center">ทดลอง: เลขใดก็ได้ 6 หลัก · 000000 = รหัสผิด</div>
      </div>
    </sc-if>
    <sc-if value="{{done}}" hint-placeholder-val="{{ false }}">
      <div role="status" style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:16px;min-height:640px">
        <svg width="96" height="96" viewBox="0 0 96 96" aria-hidden="true"><circle cx="48" cy="48" r="44" fill="#E3EFED"/>
          <circle cx="48" cy="48" r="44" fill="none" stroke="#0E5C5F" stroke-width="4" style="stroke-dasharray:277;animation:draw .7s ease-out both"/>
          <path d="M31 49l11 11 23-25" fill="none" stroke="#0E5C5F" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:60;stroke-dashoffset:60;animation:draw .5s ease-out .5s forwards"/></svg>
        <h1 class="rise d2" style="margin:0;font-size:24px;font-weight:700">ยืนยันเบอร์แล้ว</h1>
        <p class="rise d3" style="margin:0;font-size:15px;color:#55656A;line-height:1.7">ตอนนี้คุณส่งภาพสภาพถนนได้แล้ว</p>
        <a href="MobileVision.dc.html" class="rise d4" style="''' + BTN + '''">ไปส่งภาพ</a>
      </div>
    </sc-if>
  </div>
</div>
'''
mo_js = '''class Component extends DCLogic {
  renderVals() {
    const s = this.state || {};
    const code = s.code || '', err = !!s.err, tries = s.tries || 0;
    const boxes = [0, 1, 2, 3, 4, 5].map(i => ({ ch: code[i] || '',
      border: err ? '#A8321E' : (i === code.length ? '#16211F' : (code[i] ? '#5A3E8E' : '#E4DDCD')),
      bg: err ? '#FDF1EE' : (code[i] ? '#F6F2FB' : '#FFFFFF') }));
    return {
      code, boxes, notDone: !s.ok, done: !!s.ok,
      onCode: (e) => this.setState({ code: e.target.value.replace(/[^0-9]/g, '').slice(0, 6), err: false }),
      msg: err ? 'รหัสไม่ถูกต้อง เหลืออีก ' + Math.max(0, 3 - tries) + ' ครั้ง' : 'รหัสหมดอายุใน 5 นาที',
      msgColor: err ? '#A8321E' : '#55656A',
      cant: code.length < 6 ? 'disabled' : null, op: code.length < 6 ? 0.4 : 1,
      submit: () => code === '000000' ? this.setState({ err: true, tries: tries + 1, code: '' }) : this.setState({ ok: true }),
    };
  }
}'''
open(os.path.join(OUT, 'MobileOtp.dc.html'), 'w', encoding='utf-8').write(mo + tail(mo_js, 390, 844))
print('mobile auth ok')
