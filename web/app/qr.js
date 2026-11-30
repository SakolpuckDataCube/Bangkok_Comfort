/* Login-screen QR card. Offline: uses vendored qrcode-generator (MIT, vendor/QRCODE-LICENSE.txt). Nothing is stored or sent. */
(function(){
  const LOCAL = /^(localhost|127\.\d+\.\d+\.\d+|\[?::1\]?|0\.0\.0\.0)$/;
  function qrSvg(text){
    const q = qrcode(0, "M"); q.addData(text); q.make();
    const n = q.getModuleCount(), m = 4; let d = "";
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += `M${c + m} ${r + m}h1v1h-1z`;
    const s = n + 2 * m;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${s} ${s}" shape-rendering="crispEdges" role="img" aria-label="คิวอาร์โค้ดเปิดหน้าเข้าสู่ระบบ ${text.replace(/[&<>"]/g, "")}"><rect width="${s}" height="${s}" fill="#fff"/><path d="${d}" fill="#000"/></svg>`;
  }
  window.mountLoginQR = function(host){
    if (!host) return;
    const local = LOCAL.test(location.hostname);
    const pre = new URLSearchParams(location.search).get("qr");
    host.innerHTML = `<h3 id="qrH">สแกนเพื่อทดลองใช้บนมือถือ</h3>
      <div class="qr-box" id="qrBox"></div>
      <label class="field"><span>ลิงก์ที่มือถือเข้าถึงได้</span><input class="input" id="qrUrl" inputmode="url" autocomplete="off" spellcheck="false"></label>
      <p class="small qr-err" id="qrErr" role="alert" hidden></p>
      ${local ? `<p class="small qr-hint">บนเครื่องนี้ที่อยู่เป็น localhost มือถือเปิดไม่ได้ ใส่ลิงก์เดโมออนไลน์ หรือ IP ในวง Wi-Fi เดียวกัน</p>` : ""}
      <div class="qr-row"><code class="qr-text" id="qrText"></code><button type="button" class="btn quiet" id="qrCopy">คัดลอก</button></div>`;
    const inp = host.querySelector("#qrUrl"), box = host.querySelector("#qrBox"), err = host.querySelector("#qrErr"), txt = host.querySelector("#qrText");
    inp.value = pre || (location.origin + "/app/");
    function draw(){
      const u = inp.value.trim();
      if (!/^https?:\/\/\S+$/i.test(u)){ err.textContent = "ลิงก์ต้องขึ้นต้นด้วย http:// หรือ https:// และไม่มีช่องว่าง"; err.hidden = false; box.innerHTML = ""; txt.textContent = ""; return; }
      try { box.innerHTML = qrSvg(u); err.hidden = true; txt.textContent = u; }
      catch (e){ err.textContent = "ลิงก์ยาวเกินไปสำหรับคิวอาร์โค้ด"; err.hidden = false; box.innerHTML = ""; txt.textContent = ""; }
    }
    inp.addEventListener("input", draw); draw();
    host.querySelector("#qrCopy").onclick = async () => {
      const b = host.querySelector("#qrCopy"), u = txt.textContent; if (!u) return;
      try { await navigator.clipboard.writeText(u); b.textContent = "คัดลอกแล้ว"; }
      catch (e){ const r = document.createRange(); r.selectNodeContents(txt); const s = getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = "เลือกข้อความแล้ว"; }
      setTimeout(() => b.textContent = "คัดลอก", 1800);
    };
  };
})();
