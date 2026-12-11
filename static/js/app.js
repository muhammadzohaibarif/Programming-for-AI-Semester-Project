/* FaceAttend - shared helpers: toasts, API calls, modals, charts, camera, photo picker. No external libraries. */
(function () {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const NS = 'http://www.w3.org/2000/svg';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const icon = (id) => `<svg class="ico"><use href="#i-${id}"/></svg>`;

  /* ---------- toasts ---------- */
  function toast(message, type = 'info', ms = 4200) {
    const box = $('#toasts');
    if (!box) return;
    const el = document.createElement('div');
    el.className = 'toast ' + type;
    el.textContent = message;
    box.appendChild(el);
    setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 320); }, ms);
  }

  /* ---------- server calls ---------- */
  async function api(url, opts = {}) {
    const init = { method: opts.method || 'GET', headers: {}, credentials: 'same-origin' };
    if (opts.json !== undefined) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(opts.json); }
    else if (opts.form) { init.body = opts.form; }
    let res;
    try { res = await fetch(url, init); }
    catch (e) { throw new Error('Cannot reach the server. Is the app still running in the terminal?'); }
    let data = {};
    try { data = await res.json(); } catch (e) { /* not json */ }
    if (res.status === 401) { location.href = '/login'; throw new Error('Please sign in again.'); }
    if (!res.ok || data.ok === false) throw new Error(data.error || 'Request failed (' + res.status + ')');
    return data;
  }

  /* ---------- modals ---------- */
  function openModal(id) { const m = document.getElementById(id); if (m) m.classList.add('open'); }
  function closeModal(id) {
    const m = document.getElementById(id);
    if (!m) return;
    m.classList.remove('open');
    m.dispatchEvent(new CustomEvent('modal:close'));
  }
  document.addEventListener('click', (e) => {
    const closer = e.target.closest('[data-close]');
    if (closer) { const m = closer.closest('.modal-back'); if (m) closeModal(m.id); return; }
    if (e.target.classList && e.target.classList.contains('modal-back')) closeModal(e.target.id);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') $$('.modal-back.open').forEach((m) => closeModal(m.id));
  });

  function confirmBox(title, text, yes = 'Confirm') {
    return new Promise((resolve) => {
      $('#confirm-title').textContent = title;
      $('#confirm-text').textContent = text;
      const ok = $('#confirm-yes'), no = $('#confirm-no'), m = $('#confirm-modal');
      ok.textContent = yes;
      const done = (v) => { m.classList.remove('open'); ok.onclick = no.onclick = null; resolve(v); };
      ok.onclick = () => done(true); no.onclick = () => done(false);
      m.classList.add('open');
    });
  }

  function setBusy(btn, busy, label) {
    if (busy) { btn.dataset.html = btn.innerHTML; btn.disabled = true; btn.innerHTML = icon('refresh') + (label || 'Working...'); btn.classList.add('spin'); }
    else { btn.disabled = false; btn.classList.remove('spin'); if (btn.dataset.html) btn.innerHTML = btn.dataset.html; }
  }

  /* ---------- count-up numbers and progress bars ---------- */
  function countUp() {
    $$('[data-count]').forEach((el) => {
      const target = parseFloat(el.dataset.count) || 0, dec = parseInt(el.dataset.decimals || '0', 10), suf = el.dataset.suffix || '';
      const t0 = performance.now(), dur = 1000;
      const tick = (t) => {
        const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
        el.textContent = (target * e).toFixed(dec) + suf;
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }
  function fillBars(root = document) {
    setTimeout(() => $$('.bar > i[data-w]', root).forEach((i) => { i.style.width = Math.min(100, parseFloat(i.dataset.w) || 0) + '%'; }), 120);
  }

  /* ---------- charts (plain SVG) ---------- */
  let uid = 0;
  function barChart(el, data, opt = {}) {
    el.innerHTML = '';
    if (!data.length) { el.innerHTML = '<div class="empty-sm">No attendance recorded yet. Mark attendance to see the trend here.</div>'; return; }
    const W = 640, H = 270, pl = 40, pr = 12, pt = 24, pb = 34, max = opt.max || 100, id = 'bg' + (++uid);
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.innerHTML = `<defs>
      <linearGradient id="${id}a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#4f8cff"/></linearGradient>
      <linearGradient id="${id}b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd36b"/><stop offset="1" stop-color="#ff9f43"/></linearGradient></defs>`;
    const ch = H - pt - pb, step = (W - pl - pr) / data.length, bw = Math.min(56, step * 0.56);
    [0, 25, 50, 75, 100].forEach((g) => {
      const y = H - pb - ch * g / max;
      svg.insertAdjacentHTML('beforeend', `<line x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}" stroke="rgba(80,110,170,.18)" stroke-width="1"/><text x="${pl - 8}" y="${y + 4}" text-anchor="end">${g}${opt.unit || ''}</text>`);
    });
    const tip = document.createElement('div'); tip.className = 'chart-tip';
    data.forEach((d, i) => {
      const h = Math.max(2, ch * d.value / max), x = pl + step * i + (step - bw) / 2, y = H - pb - h;
      const low = opt.threshold && d.value < opt.threshold;
      const r = document.createElementNS(NS, 'rect');
      r.setAttribute('x', x); r.setAttribute('y', y); r.setAttribute('width', bw); r.setAttribute('height', h); r.setAttribute('rx', 8);
      r.setAttribute('fill', `url(#${id}${low ? 'b' : 'a'})`); r.setAttribute('class', 'bar-rect');
      r.style.transitionDelay = (i * 90) + 'ms';
      r.addEventListener('mouseenter', () => { tip.innerHTML = `<b>${esc(d.label)}</b> · ${d.value}${opt.unit || ''}<br><span style="color:#8c9abb">${esc(d.sub || '')}</span>`; tip.style.left = ((x + bw / 2) / W * 100) + '%'; tip.style.top = (y / H * 100) + '%'; tip.style.opacity = 1; });
      r.addEventListener('mouseleave', () => { tip.style.opacity = 0; });
      svg.appendChild(r);
      svg.insertAdjacentHTML('beforeend', `<text class="val" x="${x + bw / 2}" y="${y - 7}" text-anchor="middle">${d.value}${opt.unit || ''}</text><text x="${x + bw / 2}" y="${H - 12}" text-anchor="middle">${esc(d.label)}</text>`);
    });
    if (opt.threshold) {
      const ty = H - pb - ch * opt.threshold / max;
      svg.insertAdjacentHTML('beforeend', `<line x1="${pl}" x2="${W - pr}" y1="${ty}" y2="${ty}" stroke="#ffb84d" stroke-width="1.5" stroke-dasharray="6 6"/><text x="${W - pr}" y="${ty - 6}" text-anchor="end" style="fill:#ffb84d">Minimum ${opt.threshold}%</text>`);
    }
    el.appendChild(svg); el.appendChild(tip);
    requestAnimationFrame(() => requestAnimationFrame(() => $$('.bar-rect', svg).forEach((r) => r.classList.add('on'))));
  }

  function donut(el, parts, big, small) {
    const R = 76, C = 2 * Math.PI * R, total = parts.reduce((a, p) => a + p.value, 0);
    let off = 0, segs = '';
    parts.forEach((p, i) => {
      const len = total ? C * p.value / total : 0;
      segs += `<circle class="seg" cx="95" cy="95" r="${R}" fill="none" stroke="${p.color}" stroke-width="22" stroke-dasharray="0 ${C}" stroke-dashoffset="${-off}" data-len="${len}" data-c="${C}" stroke-linecap="butt"/>`;
      off += len;
    });
    el.innerHTML = `<div class="donut-box"><div class="donut"><svg width="190" height="190" viewBox="0 0 190 190"><circle cx="95" cy="95" r="${R}" fill="none" stroke="#eef4ff" stroke-width="22"/>${segs}</svg>
      <div class="donut-center"><b>${esc(big)}</b><small>${esc(small || '')}</small></div></div>
      <div class="legend">${parts.map((p) => `<div><i style="background:${p.color}"></i>${esc(p.label)}<b>${p.value}</b></div>`).join('')}</div></div>`;
    requestAnimationFrame(() => requestAnimationFrame(() => $$('.seg', el).forEach((s) => {
      const len = parseFloat(s.dataset.len), c = parseFloat(s.dataset.c);
      s.setAttribute('stroke-dasharray', `${Math.max(0, len - (len > 3 ? 2 : 0))} ${c}`);
    })));
  }

  /* ---------- camera ---------- */
  function cameraError(e) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return 'Camera is not available. Open the app at http://127.0.0.1:5000 in Chrome or Edge.';
    if (e && e.name === 'NotAllowedError') return 'Camera permission was blocked. Click the camera icon in the address bar and choose Allow.';
    if (e && e.name === 'NotFoundError') return 'No camera was found on this computer.';
    if (e && e.name === 'NotReadableError') return 'The camera is being used by another program. Close it and try again.';
    return 'Could not start the camera: ' + ((e && e.message) || e);
  }
  class Camera {
    constructor(video) { this.video = video; this.stream = null; this.canvas = document.createElement('canvas'); }
    get active() { return !!this.stream; }
    async devices() { const all = await navigator.mediaDevices.enumerateDevices(); return all.filter((d) => d.kind === 'videoinput'); }
    async start(deviceId) {
      this.stop();
      const video = deviceId ? { deviceId: { exact: deviceId } } : { width: { ideal: 1280 }, height: { ideal: 720 } };
      this.stream = await navigator.mediaDevices.getUserMedia({ video, audio: false });
      this.video.srcObject = this.stream;
      await this.video.play();
      if (!this.video.videoWidth) await new Promise((r) => { this.video.onloadedmetadata = r; });
    }
    stop() {
      if (this.stream) this.stream.getTracks().forEach((t) => t.stop());
      this.stream = null; this.video.srcObject = null;
    }
    snapshot(maxW = 480, quality = 0.7) {
      const v = this.video, w = Math.min(maxW, v.videoWidth), h = Math.round(v.videoHeight * w / v.videoWidth);
      this.canvas.width = w; this.canvas.height = h;
      this.canvas.getContext('2d').drawImage(v, 0, 0, w, h);
      return new Promise((res) => this.canvas.toBlob((blob) => res({ blob, width: w, height: h }), 'image/jpeg', quality));
    }
  }

  /* ---------- photo picker (upload files or capture with the webcam) ---------- */
  class PhotoPicker {
    constructor(root) {
      this.root = root; this.files = []; this.urls = []; this.cam = null;
      const q = (r) => root.querySelector(`[data-role="${r}"]`);
      this.el = { drop: q('drop'), file: q('file'), thumbs: q('thumbs'), count: q('count'), video: q('video'), box: q('cambox'), start: q('camstart'), capture: q('capture') };
      $$('[data-role="tab"]', root).forEach((t) => t.addEventListener('click', () => {
        $$('[data-role="tab"]', root).forEach((x) => x.classList.toggle('on', x === t));
        $$('[data-pane]', root).forEach((p) => { p.hidden = p.dataset.pane !== t.dataset.tab; });
      }));
      this.el.file.addEventListener('change', () => { this.add(Array.from(this.el.file.files)); this.el.file.value = ''; });
      ['dragenter', 'dragover'].forEach((ev) => this.el.drop.addEventListener(ev, (e) => { e.preventDefault(); this.el.drop.classList.add('drag'); }));
      ['dragleave', 'drop'].forEach((ev) => this.el.drop.addEventListener(ev, (e) => { e.preventDefault(); this.el.drop.classList.remove('drag'); }));
      this.el.drop.addEventListener('drop', (e) => this.add(Array.from(e.dataTransfer.files)));
      this.el.start.addEventListener('click', () => this.toggleCamera());
      this.el.capture.addEventListener('click', async () => {
        if (!this.cam || !this.cam.active) return;
        const shot = await this.cam.snapshot(1280, 0.92);
        this.files.push(new File([shot.blob], 'capture_' + Date.now() + '.jpg', { type: 'image/jpeg' }));
        this.render();
      });
      this.render();
    }
    add(list) { list.filter((f) => f.type.startsWith('image/')).forEach((f) => this.files.push(f)); this.render(); }
    async toggleCamera() {
      if (this.cam && this.cam.active) { this.stopCamera(); return; }
      try {
        this.cam = this.cam || new Camera(this.el.video);
        await this.cam.start();
        this.el.box.classList.add('on'); this.el.capture.disabled = false;
        this.el.start.innerHTML = icon('stop') + 'Stop camera';
      } catch (e) { toast(cameraError(e), 'bad', 6000); }
    }
    stopCamera() {
      if (this.cam) this.cam.stop();
      this.el.box.classList.remove('on'); this.el.capture.disabled = true;
      this.el.start.innerHTML = icon('camera') + 'Start camera';
    }
    render() {
      this.urls.forEach((u) => URL.revokeObjectURL(u)); this.urls = [];
      this.el.thumbs.innerHTML = '';
      this.files.forEach((f, i) => {
        const url = URL.createObjectURL(f); this.urls.push(url);
        const d = document.createElement('div'); d.className = 'thumb';
        d.innerHTML = `<img src="${url}" alt="photo ${i + 1}"><button type="button" title="Remove">${icon('x')}</button>`;
        d.querySelector('button').addEventListener('click', () => { this.files.splice(i, 1); this.render(); });
        this.el.thumbs.appendChild(d);
      });
      const n = this.files.length;
      this.el.count.textContent = n ? `${n} photo${n > 1 ? 's' : ''} ready` + (n < 3 ? ' (3 or more gives better accuracy)' : '') : 'No photos added yet';
    }
    reset() { this.files = []; this.render(); this.stopCamera(); }
  }

  /* ---------- shell: clock, sidebar ---------- */
  function shell() {
    const time = $('#clock-time'), date = $('#clock-date');
    const tick = () => {
      const n = new Date();
      if (time) time.textContent = n.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      if (date) date.textContent = n.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' });
    };
    tick(); setInterval(tick, 1000);
    const side = $('#sidebar'), scrim = $('#scrim'), btn = $('#menu-btn');
    if (btn) {
      const toggle = (open) => { side.classList.toggle('open', open); scrim.classList.toggle('show', open); };
      btn.addEventListener('click', () => toggle(!side.classList.contains('open')));
      scrim.addEventListener('click', () => toggle(false));
    }
    countUp(); fillBars();
  }
  document.addEventListener('DOMContentLoaded', shell);

  window.FA = { $, $$, esc, icon, toast, api, openModal, closeModal, confirmBox, setBusy, countUp, fillBars, barChart, donut, Camera, PhotoPicker, cameraError };
})();
