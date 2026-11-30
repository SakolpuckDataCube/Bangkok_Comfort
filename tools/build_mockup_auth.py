# -*- coding: utf-8 -*-
"""หน้าจอฝั่งบัญชีและการยืนยันตัวตน

หลักที่ยึด (ตรงกับ docs/flows/2_auth_roles.mmd)
  - ใช้ดูเส้นทางได้โดยไม่ล็อกอิน เพราะการหาเส้นทางไม่ต้องรู้ว่าคุณเป็นใคร
  - ต้องล็อกอินเมื่อส่งภาพ (กันสแปมที่จะบิดคะแนนถนน) และบันทึกเส้นทาง
  - สมาชิกยืนยันด้วยเบอร์โทร OTP 6 หลัก อายุ 5 นาที ผิด 3 ครั้งล็อก 15 นาที
  - ร้านค้ายืนยันกิจการและยอมรับ 4 เพดาน ก่อน consent_status = granted
  - ผู้ดูแลใช้อีเมลองค์กร รหัสผ่าน และรหัสขั้นที่สอง
ตัวเลขนโยบาย (5 นาที 3 ครั้ง 15 นาที) เป็นค่าที่ทีมเสนอ ยังไม่ได้ทดสอบกับผู้ใช้จริง
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mockup_shared import head, tail, header, LOGO

OUT = os.path.join(os.path.dirname(__file__), '..', 'mockup', 'project')
EMPTY = 'class Component extends DCLogic {\n  renderVals() { return {}; }\n}'
LBL = 'display:block;font-size:13px;font-weight:600;color:#55656A;margin-bottom:8px'
INP = ('width:100%;box-sizing:border-box;font-size:16px;padding:13px 14px;border-radius:12px;'
       'border:1.5px solid #E4DDCD;background:#FFFFFF;color:#16211F;min-height:48px')
BTN = ('display:flex;align-items:center;justify-content:center;gap:10px;width:100%;font-size:16px;font-weight:700;'
       'padding:15px;border-radius:14px;border:none;background:#16211F;color:#FFFDF8;text-decoration:none;cursor:pointer;min-height:52px;box-sizing:border-box')
SHIELD = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
          'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/>'
          '<path d="M8.5 12l2.5 2.5 4.5-5"/></svg>')


def brand_panel(title, body):
    return '''
  <section aria-hidden="false" style="flex:1 1 460px;min-width:0;position:relative;background:#16211F;color:#F4F1E9;overflow:hidden;min-height:560px;box-sizing:border-box;padding:48px;display:flex;flex-direction:column;justify-content:space-between">
    <svg viewBox="0 0 600 600" style="position:absolute;right:-120px;top:-60px;width:620px;height:620px;opacity:.16" aria-hidden="true">
      <circle cx="420" cy="170" r="70" fill="#E9A979" class="fade"/>
      <path d="M40 470 C160 400 190 300 300 320 S460 420 560 360" fill="none" stroke="#F4F1E9" stroke-width="14" stroke-linecap="round" class="route"/>
    </svg>
    <a href="Start.dc.html" style="position:relative;display:flex;align-items:center;gap:12px;text-decoration:none;color:#F4F1E9">''' + LOGO + '''<span style="font-weight:700;font-size:17px">Comfort Router</span></a>
    <div class="rise" style="position:relative;max-width:460px">
      <h1 style="margin:0;font-family:'Noto Serif Thai',Georgia,serif;font-size:44px;font-weight:700;line-height:1.3">''' + title + '''</h1>
      <p style="margin:16px 0 0;font-size:16px;line-height:1.75;color:#C6D3D1">''' + body + '''</p>
    </div>
    <ul class="rise d2" style="position:relative;margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:12px;font-size:14px;color:#C6D3D1">
      <li style="display:flex;gap:12px;align-items:center"><span style="color:#6FBFB6">''' + SHIELD + '''</span>ไม่ติดตามตำแหน่งต่อเนื่อง คุณเลือกต้นทางปลายทางเอง</li>
      <li style="display:flex;gap:12px;align-items:center"><span style="color:#6FBFB6">''' + SHIELD + '''</span>เก็บเบอร์โทรไว้ยืนยันตัวตนเท่านั้น ไม่ขาย ไม่ส่งต่อร้านค้า</li>
      <li style="display:flex;gap:12px;align-items:center"><span style="color:#6FBFB6">''' + SHIELD + '''</span>ลบบัญชีและข้อมูลทั้งหมดได้เองทุกเมื่อ</li>
    </ul>
  </section>'''


# ================================================================ Login
login = head('Comfort Router — เข้าสู่ระบบ') + '''
<div style="display:flex;flex-wrap:wrap;min-height:900px;background:#FFFDF8">''' + brand_panel(
    'เข้าสู่ระบบ<br>เมื่อคุณต้องการ',
    'ดูเส้นทางได้ทันทีโดยไม่ต้องล็อกอิน บัญชีจำเป็นเฉพาะตอนส่งภาพสภาพถนน บันทึกเส้นทาง หรือจัดการร้านค้า') + '''
  <section aria-label="ฟอร์มเข้าสู่ระบบ" style="flex:1 1 520px;min-width:0;box-sizing:border-box;padding:48px;display:flex;align-items:center;justify-content:center">
    <div style="width:100%;max-width:460px;display:flex;flex-direction:column;gap:24px">
      <div class="rise">
        <h2 style="margin:0;font-size:28px;font-weight:700;line-height:1.4">เข้าสู่ระบบ</h2>
        <p style="margin:4px 0 0;font-size:15px;color:#55656A;line-height:1.6">เลือกบทบาทของคุณ</p>
      </div>

      <div role="tablist" aria-label="บทบาท" class="rise d1" style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;padding:4px;border-radius:14px;background:#EFEADF">
        <sc-for list="{{tabs}}" as="t" hint-placeholder-count="3">
          <button type="button" role="tab" aria-selected="{{t.sel}}" onClick="{{t.pick}}" style="{{t.style}}font-size:14px;font-weight:600;padding:10px;border-radius:10px;border:none;cursor:pointer;min-height:44px;transition:background .25s,color .25s,box-shadow .25s">{{t.label}}</button>
        </sc-for>
      </div>

      <sc-if value="{{isPhone}}" hint-placeholder-val="{{ true }}">
        <div class="rise" style="display:flex;flex-direction:column;gap:16px">
          <div>
            <label for="phone" style="''' + LBL + '''">เบอร์โทรศัพท์มือถือ</label>
            <div style="display:flex;gap:8px">
              <span style="display:flex;align-items:center;padding:0 14px;border-radius:12px;border:1.5px solid #E4DDCD;background:#F7F4EC;font-size:16px;font-variant-numeric:tabular-nums">+66</span>
              <input id="phone" type="tel" inputmode="numeric" autocomplete="tel-national" placeholder="8X XXX XXXX" style="''' + INP + '''">
            </div>
            <div style="font-size:13px;color:#55656A;margin-top:8px;line-height:1.6">เราจะส่งรหัส 6 หลักทาง SMS รหัสมีอายุ 5 นาที</div>
          </div>
          <a href="Verify.dc.html" class="lift" style="''' + BTN + '''">ส่งรหัสยืนยัน</a>
          <div style="padding:16px;border-radius:14px;background:{{noteBg}};font-size:14px;line-height:1.7;color:#3E4D51">{{note}}</div>
        </div>
      </sc-if>

      <sc-if value="{{isAdmin}}" hint-placeholder-val="{{ false }}">
        <div class="rise" style="display:flex;flex-direction:column;gap:16px">
          <div><label for="em" style="''' + LBL + '''">อีเมลองค์กร</label><input id="em" type="email" autocomplete="username" placeholder="[ชื่อ]@[องค์กร]" style="''' + INP + '''"></div>
          <div><label for="pw" style="''' + LBL + '''">รหัสผ่าน</label><input id="pw" type="password" autocomplete="current-password" style="''' + INP + '''"></div>
          <a href="Verify.dc.html" class="lift" style="''' + BTN + '''">ต่อไป · ยืนยันขั้นที่สอง</a>
          <div style="padding:16px;border-radius:14px;background:#EAE3F5;font-size:14px;line-height:1.7;color:#3E2B66">ผู้ดูแลต้องผ่านรหัสขั้นที่สองทุกครั้ง และทุกการเข้าถึงถูกบันทึก log ไว้ตรวจย้อนหลัง</div>
        </div>
      </sc-if>

      <div class="rise d3" style="display:flex;align-items:center;gap:12px;color:#55656A;font-size:13px">
        <span style="flex:1;height:1px;background:#E4DDCD"></span>หรือ<span style="flex:1;height:1px;background:#E4DDCD"></span>
      </div>

      <a href="Start.dc.html" class="rise d3 lift" style="display:flex;align-items:center;justify-content:space-between;gap:16px;padding:16px 20px;border-radius:14px;border:1.5px solid #E4DDCD;text-decoration:none;color:#16211F">
        <span style="display:flex;flex-direction:column"><span style="font-size:15px;font-weight:700">ใช้งานโดยไม่ล็อกอิน</span><span style="font-size:13px;color:#55656A;line-height:1.6">ดูและเปรียบเทียบเส้นทางได้ครบ · ส่งภาพและบันทึกไม่ได้</span></span>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#16211F" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
      </a>

      <p class="rise d4" style="margin:0;font-size:12px;color:#55656A;line-height:1.7">การเข้าสู่ระบบถือว่ายอมรับ <a href="Consent.dc.html">เงื่อนไขและนโยบายความเป็นส่วนตัว</a> · ระบบไม่รับประกันความปลอดภัยของเส้นทาง</p>
    </div>
  </section>
</div>
'''
login_js = '''class Component extends DCLogic {
  renderVals() {
    const role = (this.state && this.state.role) || 'member';
    const on = 'background:#FFFFFF;color:#16211F;box-shadow:0 2px 8px rgba(22,33,31,.1);';
    const off = 'background:transparent;color:#55656A;';
    const tabs = [['member', 'ผู้ใช้'], ['merchant', 'ร้านค้า'], ['admin', 'ผู้ดูแลระบบ']].map(([k, label]) => ({
      label, sel: role === k ? 'true' : 'false', style: role === k ? on : off, pick: () => this.setState({ role: k }),
    }));
    return {
      tabs, isPhone: role !== 'admin', isAdmin: role === 'admin',
      note: role === 'merchant'
        ? 'ร้านค้าใช้เบอร์โทรเข้าสู่ระบบเหมือนผู้ใช้ จากนั้นต้องยืนยันกิจการและยอมรับ 4 เพดานของ Sponsored Stop ก่อนเปิดป้ายได้'
        : 'สมาชิกส่งภาพสภาพถนนและบันทึกเส้นทางได้ การล็อกอินช่วยกันภาพสแปมที่จะบิดคะแนนถนนของคนอื่น',
      noteBg: role === 'merchant' ? '#FBEED9' : '#E3EFED',
    };
  }
}'''
open(os.path.join(OUT, 'Login.dc.html'), 'w', encoding='utf-8').write(login + tail(login_js, 1440, 900))

# ================================================================ Verify (OTP)
verify = head('Comfort Router — ยืนยันรหัส') + '''
<div style="display:flex;flex-wrap:wrap;min-height:900px;background:#FFFDF8">''' + brand_panel(
    'อีกขั้นเดียว',
    'รหัสยืนยันถูกส่งไปที่เบอร์ของคุณ เราใช้รหัสนี้แทนรหัสผ่าน คุณจึงไม่ต้องจำอะไรเพิ่ม') + '''
  <section aria-label="กรอกรหัสยืนยัน" style="flex:1 1 520px;min-width:0;box-sizing:border-box;padding:48px;display:flex;align-items:center;justify-content:center">
    <div style="width:100%;max-width:460px;display:flex;flex-direction:column;gap:24px">

      <sc-if value="{{notDone}}" hint-placeholder-val="{{ true }}">
        <div style="display:flex;flex-direction:column;gap:24px">
          <a href="Login.dc.html" style="display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:600;text-decoration:none;min-height:44px">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 18l-6-6 6-6"/></svg>เปลี่ยนเบอร์
          </a>
          <div class="rise">
            <h2 style="margin:0;font-size:28px;font-weight:700;line-height:1.4">กรอกรหัส 6 หลัก</h2>
            <p style="margin:4px 0 0;font-size:15px;color:#55656A;line-height:1.6">ส่งไปที่ <b style="color:#16211F;font-variant-numeric:tabular-nums">+66 8X XXX XX12</b></p>
          </div>

          <div class="rise d1">
            <label for="otp" style="''' + LBL + '''">รหัสยืนยัน</label>
            <div style="position:relative">
              <div style="display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px" aria-hidden="true">
                <sc-for list="{{boxes}}" as="b" hint-placeholder-count="6">
                  <div style="height:64px;border-radius:14px;border:2px solid {{b.border}};background:{{b.bg}};display:flex;align-items:center;justify-content:center;font-family:'Noto Serif Thai',Georgia,serif;font-size:28px;font-weight:700;font-variant-numeric:tabular-nums;transition:border-color .2s,background .2s,transform .2s;transform:{{b.tf}}">{{b.ch}}</div>
                </sc-for>
              </div>
              <input id="otp" type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="6" value="{{code}}" onInput="{{onCode}}" disabled="{{locked}}" aria-describedby="otpHelp" style="position:absolute;inset:0;width:100%;height:100%;opacity:0;font-size:16px;cursor:text">
            </div>
            <div id="otpHelp" role="status" style="font-size:14px;margin-top:12px;line-height:1.6;color:{{msgColor}}">{{msg}}</div>
          </div>

          <button type="button" onClick="{{submit}}" disabled="{{cantSubmit}}" class="rise d2" style="''' + BTN + ''';opacity:{{submitOp}};transition:opacity .2s">ยืนยัน</button>

          <div class="rise d3" style="display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:14px;flex-wrap:wrap">
            <span style="color:#55656A">ไม่ได้รับรหัส?</span>
            <button type="button" onClick="{{resend}}" disabled="{{cantResend}}" style="font-size:14px;font-weight:700;background:none;border:none;color:{{resendColor}};cursor:pointer;min-height:44px;padding:0 4px;font-variant-numeric:tabular-nums">{{resendLabel}}</button>
          </div>

          <div class="rise d4" style="padding:12px 16px;border-radius:12px;background:#F4F1E9;font-size:13px;color:#3E4D51;line-height:1.7">ทดลองใน mockup: ใส่ตัวเลขใดก็ได้ 6 หลัก · <b>000000</b> จำลองรหัสผิด · ผิดครบ 3 ครั้งจะล็อก 15 นาที</div>
        </div>
      </sc-if>

      <sc-if value="{{done}}" hint-placeholder-val="{{ false }}">
        <div role="status" style="display:flex;flex-direction:column;align-items:center;text-align:center;gap:16px">
          <svg width="96" height="96" viewBox="0 0 96 96" aria-hidden="true">
            <circle cx="48" cy="48" r="44" fill="#E3EFED"/>
            <circle cx="48" cy="48" r="44" fill="none" stroke="#0E5C5F" stroke-width="4" style="stroke-dasharray:277;animation:draw .7s ease-out both"/>
            <path d="M31 49l11 11 23-25" fill="none" stroke="#0E5C5F" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:60;stroke-dashoffset:60;animation:draw .5s ease-out .5s forwards"/>
          </svg>
          <h2 class="rise d2" style="margin:0;font-size:28px;font-weight:700">ยืนยันเบอร์แล้ว</h2>
          <p class="rise d3" style="margin:0;font-size:15px;color:#55656A;line-height:1.7;max-width:360px">ขั้นต่อไปคือเลือกว่าจะให้เราใช้ข้อมูลอะไรบ้าง ใช้เวลาไม่ถึงนาที</p>
          <a href="Consent.dc.html" class="rise d4 lift" style="''' + BTN + ''';max-width:360px">ต่อไป</a>
        </div>
      </sc-if>
    </div>
  </section>
</div>
'''
verify_js = '''class Component extends DCLogic {
  componentDidMount() {
    this.setState({ left: 60 });
    this.iv = setInterval(() => {
      const s = this.state || {};
      if (s.left > 0) this.setState({ left: s.left - 1 });
    }, 1000);
  }
  componentWillUnmount() { clearInterval(this.iv); }
  renderVals() {
    const s = this.state || {};
    const code = s.code || '';
    const tries = s.tries || 0;
    const left = s.left != null ? s.left : 60;
    const locked = tries >= 3;
    const err = !!s.err;
    const boxes = [0, 1, 2, 3, 4, 5].map(i => {
      const ch = code[i] || '';
      const active = i === code.length && !locked;
      return {
        ch,
        border: err ? '#A8321E' : (active ? '#16211F' : (ch ? '#5A3E8E' : '#E4DDCD')),
        bg: err ? '#FDF1EE' : (ch ? '#F6F2FB' : '#FFFFFF'),
        tf: ch && !err ? 'translateY(-2px)' : 'none',
      };
    });
    let msg = 'รหัสหมดอายุใน 5 นาที';
    let msgColor = '#55656A';
    if (locked) { msg = 'ใส่รหัสผิดครบ 3 ครั้ง ระบบล็อกไว้ 15 นาที เพื่อกันการเดารหัส'; msgColor = '#A8321E'; }
    else if (err) { msg = 'รหัสไม่ถูกต้อง เหลืออีก ' + (3 - tries) + ' ครั้ง'; msgColor = '#A8321E'; }
    return {
      code, boxes, msg, msgColor, locked: locked ? 'disabled' : null,
      notDone: !s.ok, done: !!s.ok,
      onCode: (e) => this.setState({ code: e.target.value.replace(/[^0-9]/g, '').slice(0, 6), err: false }),
      cantSubmit: code.length < 6 || locked ? 'disabled' : null,
      submitOp: code.length < 6 || locked ? 0.4 : 1,
      submit: () => {
        if (code === '000000') this.setState({ err: true, tries: tries + 1, code: '' });
        else this.setState({ ok: true });
      },
      cantResend: left > 0 || locked ? 'disabled' : null,
      resendColor: left > 0 || locked ? '#8A9497' : '#0E5C5F',
      resendLabel: left > 0 ? 'ส่งใหม่ได้ใน 0:' + String(left).padStart(2, '0') : 'ส่งรหัสใหม่',
      resend: () => this.setState({ left: 60, code: '', err: false }),
    };
  }
}'''
open(os.path.join(OUT, 'Verify.dc.html'), 'w', encoding='utf-8').write(verify + tail(verify_js, 1440, 900))
print('Login + Verify ok')
