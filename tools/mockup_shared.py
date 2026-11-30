# -*- coding: utf-8 -*-
"""ส่วนที่ทุก artboard ใช้ร่วมกัน: โทเคน, CSS motion, header, หัวเอกสาร

ระบบที่ตั้งไว้ครั้งเดียว (ตามสกิล uxui-promax ข้อ 2)
  ระยะ   4 8 12 16 24 32 48 64
  ตัวอักษร 12 13 14 16 20 28 44 (ไทยไม่ต่ำกว่า 12 เฉพาะป้ายเล็ก)
  สี     ink #16211F · paper #F4F1E9 · card #FFFDF8 · line #E4DDCD
         muted #55656A (5.9:1 บน card) · teal #0E5C5F · clay #A94C17
         violet #5A3E8E (เส้นทางที่แนะนำ) · red #A8321E · amber #7A4300 บน #FBEED9
"""

FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=Noto+Sans+Thai:wght@400;500;600;700&family=Noto+Serif+Thai:wght@600;700&display=swap">')

CSS = """body{margin:0;font-family:'Noto Sans Thai',Tahoma,sans-serif;color:#16211F;background:#F4F1E9;-webkit-font-smoothing:antialiased}
a{color:#0E5C5F}a:hover{color:#0A4346}
button,a,input,select{font-family:inherit}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #0E5C5F;outline-offset:2px}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes draw{from{stroke-dashoffset:1800}to{stroke-dashoffset:0}}
@keyframes ring{0%{r:8px;opacity:.6}100%{r:28px;opacity:0}}
@keyframes shimmer{from{background-position:-500px 0}to{background-position:500px 0}}
@keyframes scan{0%{transform:translateY(-10px);opacity:0}15%{opacity:1}85%{opacity:1}100%{transform:translateY(170px);opacity:0}}
@keyframes shrink{from{width:var(--from)}}
@keyframes dash{to{stroke-dashoffset:-40}}
.rise{animation:rise .6s cubic-bezier(.2,.7,.2,1) both}.fade{animation:fade .8s ease both}
.d1{animation-delay:.08s}.d2{animation-delay:.16s}.d3{animation-delay:.24s}.d4{animation-delay:.32s}.d5{animation-delay:.4s}.d6{animation-delay:.48s}
.route{stroke-dasharray:1800;animation:draw 1.6s cubic-bezier(.65,0,.25,1) .2s both}
.ring{animation:ring 2s ease-out infinite}.flow{stroke-dasharray:6 10;animation:dash 1.2s linear infinite}
.sk{background:linear-gradient(90deg,#ECE7DB 0,#F8F5EE 50%,#ECE7DB 100%);background-size:1000px 100%;animation:shimmer 1.4s linear infinite;border-radius:8px}
.lift{transition:transform .2s ease,box-shadow .2s ease}.lift:hover{transform:translateY(-2px);box-shadow:0 10px 28px rgba(22,33,31,.09)}
.bar{transition:width .6s cubic-bezier(.2,.7,.2,1)}.shrink{animation:shrink 1.1s cubic-bezier(.6,0,.2,1) .6s both}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"""

LOGO = ('<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">'
        '<circle cx="17" cy="17" r="16" fill="#16211F"/>'
        '<circle cx="22" cy="11" r="4.2" fill="#E9A979"/>'
        '<path d="M7 25 C12 22 13 16 18 17 S24 22 27 19" fill="none" stroke="#F4F1E9" '
        'stroke-width="2.4" stroke-linecap="round"/></svg>')


def head(title, lang="th"):
    return ('<!doctype html>\n<html lang="%s">\n<head>\n<meta charset="utf-8">\n'
            '<title>%s</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n'
            '<helmet>\n%s\n<style>\n%s\n</style>\n</helmet>\n' % (lang, title, FONTS, CSS))


def tail(script, w, h):
    return ('</x-dc>\n<script type="text/x-dc" data-dc-script data-props=\'{"$preview":{"width":%d,"height":%d}}\'>\n'
            '%s\n</script>\n</body>\n</html>\n' % (w, h, script))


def header(active, signed_in=True):
    items = [("Main.dc.html", "เส้นทาง"), ("Vision.dc.html", "รายงานสภาพถนน"),
             ("Merchant.dc.html", "ร้านค้า"), ("States.dc.html", "สถานะระบบ")]
    nav = []
    for href, label in items:
        on = href == active
        nav.append('<a href="%s" style="font-size:14px;font-weight:%s;text-decoration:none;padding:8px 14px;'
                   'border-radius:999px;color:%s;background:%s">%s</a>'
                   % (href, "600" if on else "500", "#FFFDF8" if on else "#16211F",
                      "#16211F" if on else "transparent", label))
    return ('<header style="min-height:64px;box-sizing:border-box;padding:12px 28px;display:flex;align-items:center;'
            'justify-content:space-between;gap:16px;background:#FFFDF8;border-bottom:1px solid #E4DDCD;flex-wrap:wrap">'
            '<a href="Start.dc.html" style="display:flex;align-items:center;gap:12px;text-decoration:none;color:#16211F">%s'
            '<span style="display:flex;flex-direction:column"><span style="font-weight:700;font-size:17px;line-height:1.3">Comfort Router</span>'
            '<span style="font-size:12px;color:#55656A;line-height:1.4">ช่วงสุดท้ายของการเดินทาง · วัดมังกร–ตลาดน้อย</span></span></a>'
            '<nav aria-label="เมนูหลัก" style="display:flex;gap:4px;flex-wrap:wrap">%s</nav>'
            '<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">'
            '<span style="font-size:12px;font-weight:600;padding:6px 12px;border-radius:999px;background:#FBEED9;color:#7A4300">Mock data 48/48 segment</span>'
            '%s</div></header>' % (LOGO, "".join(nav), account_chip(signed_in)))


def account_chip(signed_in):
    if signed_in:
        return ('<a href="Account.dc.html" aria-label="บัญชีของฉัน สมาชิกยืนยันเบอร์แล้ว" style="display:flex;align-items:center;gap:8px;'
                'text-decoration:none;color:#16211F;padding:4px 12px 4px 4px;border-radius:999px;border:1.5px solid #E4DDCD;min-height:44px;box-sizing:border-box">'
                '<span style="width:34px;height:34px;border-radius:50%;background:#5A3E8E;color:#FFFDF8;display:flex;align-items:center;'
                'justify-content:center;font-size:13px;font-weight:700" aria-hidden="true">ผ</span>'
                '<span style="display:flex;flex-direction:column;line-height:1.3"><span style="font-size:13px;font-weight:600">บัญชีของฉัน</span>'
                '<span style="font-size:12px;color:#0E5C5F">ยืนยันเบอร์แล้ว</span></span></a>')
    return ('<a href="Login.dc.html" style="font-size:14px;font-weight:700;text-decoration:none;padding:10px 18px;border-radius:999px;'
            'background:#16211F;color:#FFFDF8;min-height:44px;box-sizing:border-box;display:flex;align-items:center">เข้าสู่ระบบ</a>')
