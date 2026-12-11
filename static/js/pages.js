/* FaceAttend - page behaviour. Each page registers an init function below. */
(function () {
  'use strict';
  const { $, $$, esc, icon, toast, api, openModal, closeModal, confirmBox, setBusy, barChart, donut, Camera, PhotoPicker, cameraError } = window.FA;
  const hue = (s) => Array.from(String(s)).reduce((a, c) => a + c.charCodeAt(0), 0) % 360;
  const initials = (name) => (String(name).replace(/[.\-]/g, ' ').trim().split(/\s+/).slice(0, 2).map((p) => p[0]).join('') || '?').toUpperCase();

  // messages that should survive a page reload
  function flashAndReload(messages) {
    try { sessionStorage.setItem('fa_toast', JSON.stringify(messages)); } catch (e) { /* ignore */ }
    location.reload();
  }
  try {
    const pending = sessionStorage.getItem('fa_toast');
    if (pending) { sessionStorage.removeItem('fa_toast'); JSON.parse(pending).forEach(([m, t]) => toast(m, t, 5500)); }
  } catch (e) { /* ignore */ }

  function photoMessages(p, name) {
    const out = [];
    out.push(p.used ? [`${name}: ${p.used} photo${p.used > 1 ? 's' : ''} saved and learned.`, 'ok'] : [`${name}: no photo was accepted yet.`, 'warn']);
    if (p.rejected && p.rejected.length) out.push(['Skipped: ' + p.rejected.map((r) => `photo ${r.index} (${r.reason})`).join(', '), 'warn']);
    return out;
  }

  function bindRebuild() {
    const b = $('#rebuild-btn');
    if (!b) return;
    b.addEventListener('click', async () => {
      setBusy(b, true, 'Rebuilding...');
      try {
        const r = await api('/api/rebuild', { method: 'POST' });
        flashAndReload([[`Face data rebuilt: ${r.students} students, ${r.encodings} face encodings.`, 'ok']]);
      } catch (e) { toast(e.message, 'bad', 6000); setBusy(b, false); }
    });
  }

  const pages = {
    /* ---------------- dashboard ---------------- */
    dashboard() {
      const d = JSON.parse($('#dash-data').textContent);
      barChart($('#trend-chart'), d.daily.map((x) => ({ label: x.label, value: x.rate, sub: `${x.present} of ${d.total} students present` })), { max: 100, unit: '%', threshold: d.threshold });
      donut($('#today-donut'), [{ value: d.present, color: '#2dd4a0', label: 'Present' }, { value: d.absent, color: '#ff5d73', label: 'Absent' }],
        d.total ? Math.round(d.present / d.total * 100) + '%' : '-', 'present today');
    },

    /* ---------------- students list ---------------- */
    students() {
      const search = $('#student-search');
      if (search) search.addEventListener('input', () => {
        const q = search.value.trim().toLowerCase(); let shown = 0;
        $$('#students-table tbody tr').forEach((tr) => { const hit = !q || tr.dataset.search.includes(q); tr.style.display = hit ? '' : 'none'; if (hit) shown++; });
        $('#no-match').hidden = shown > 0;
      });
      const picker = new PhotoPicker($('#add-modal [data-photopicker]'));
      ['#add-student-btn', '#add-student-btn-2'].forEach((s) => { const b = $(s); if (b) b.addEventListener('click', () => openModal('add-modal')); });
      $('#add-modal').addEventListener('modal:close', () => { picker.reset(); $('#add-form').reset(); });
      $('#add-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = $('#add-submit'), fd = new FormData(e.target);
        picker.files.forEach((f) => fd.append('photos', f, f.name));
        setBusy(btn, true, picker.files.length ? 'Learning faces...' : 'Saving...');
        try {
          const r = await api('/api/students', { method: 'POST', form: fd });
          flashAndReload(photoMessages(r.photos, r.student.name));
        } catch (err) { toast(err.message, 'bad', 7000); setBusy(btn, false); }
      });
      $$('.js-delete').forEach((b) => b.addEventListener('click', async () => {
        if (!(await confirmBox('Delete ' + b.dataset.name + '?', 'Their photos, face data and attendance records will be removed permanently.', 'Delete student'))) return;
        try { await api('/api/students/' + encodeURIComponent(b.dataset.roll), { method: 'DELETE' }); flashAndReload([[b.dataset.name + ' was deleted.', 'ok']]); }
        catch (err) { toast(err.message, 'bad'); }
      }));
      bindRebuild();
    },

    /* ---------------- one student ---------------- */
    student() {
      const roll = $('#student-root').dataset.roll, base = '/api/students/' + encodeURIComponent(roll);
      $('#edit-btn').addEventListener('click', () => openModal('edit-modal'));
      $('#edit-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const f = new FormData(e.target);
        try { await api(base, { method: 'PUT', json: { name: f.get('name'), section: f.get('section') } }); flashAndReload([['Student updated.', 'ok']]); }
        catch (err) { toast(err.message, 'bad'); }
      });
      const picker = new PhotoPicker($('#photos-modal [data-photopicker]'));
      $('#photos-btn').addEventListener('click', () => openModal('photos-modal'));
      $('#photos-modal').addEventListener('modal:close', () => picker.reset());
      $('#photos-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!picker.files.length) { toast('Add at least one photo first.', 'warn'); return; }
        const btn = $('#photos-submit'), fd = new FormData();
        picker.files.forEach((f) => fd.append('photos', f, f.name));
        setBusy(btn, true, 'Learning faces...');
        try { const r = await api(base + '/photos', { method: 'POST', form: fd }); flashAndReload(photoMessages(r.photos, 'Photos')); }
        catch (err) { toast(err.message, 'bad', 7000); setBusy(btn, false); }
      });
      $('#delete-student').addEventListener('click', async () => {
        if (!(await confirmBox('Delete this student?', 'Their photos, face data and attendance records will be removed permanently.', 'Delete student'))) return;
        try { await api(base, { method: 'DELETE' }); sessionStorage.setItem('fa_toast', JSON.stringify([['Student deleted.', 'ok']])); location.href = '/students'; }
        catch (err) { toast(err.message, 'bad'); }
      });
      $$('.js-del-photo').forEach((b) => b.addEventListener('click', async () => {
        if (!(await confirmBox('Delete this photo?', 'The face data is rebuilt from the remaining photos.', 'Delete photo'))) return;
        try { await api(base + '/photos/' + encodeURIComponent(b.dataset.file), { method: 'DELETE' }); flashAndReload([['Photo deleted.', 'ok']]); }
        catch (err) { toast(err.message, 'bad'); }
      }));
    },

    /* ---------------- live scan ---------------- */
    live() {
      const root = $('#live-root'), interval = parseInt(root.dataset.interval, 10) || 900;
      const video = $('#cam-video'), overlay = $('#cam-overlay'), box = $('#cam-box'), btn = $('#cam-toggle'), sel = $('#cam-select');
      const cam = new Camera(video), seen = new Set();
      let running = false, timer = null, fails = 0;

      const setBtn = (on) => { btn.innerHTML = on ? icon('stop') + 'Stop camera' : icon('play') + 'Start camera'; btn.classList.toggle('btn-primary', !on); btn.classList.toggle('btn-danger', on); };
      const clearOverlay = () => { const c = overlay.getContext('2d'); c.clearRect(0, 0, overlay.width, overlay.height); };

      function addLog(r) {
        const empty = $('#log-empty'); if (empty) empty.remove();
        const t = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const el = document.createElement('div');
        el.className = 'log-item';
        el.innerHTML = `<span class="avatar" style="--h:${hue(r.roll)}">${esc(initials(r.name))}</span><div class="grow"><b>${esc(r.name)}</b><small>${esc(r.roll)} · ${t}</small></div><span class="badge ok">${Math.round(r.confidence * 100)}% match</span>`;
        $('#log-list').prepend(el);
      }

      function render(data) {
        if (overlay.width !== video.videoWidth) { overlay.width = video.videoWidth; overlay.height = video.videoHeight; }
        const ctx = overlay.getContext('2d');
        ctx.clearRect(0, 0, overlay.width, overlay.height);
        const k = overlay.width / data.width, fs = Math.max(14, Math.round(overlay.width / 42));
        ctx.lineWidth = Math.max(2, overlay.width / 300); ctx.font = `700 ${fs}px "Segoe UI", Arial, sans-serif`; ctx.textBaseline = 'middle';
        data.results.forEach((r) => {
          const [top, right, bottom, left] = r.box.map((v) => v * k);
          const color = r.status === 'unknown' ? '#ff5d73' : r.status === 'marked' ? '#2dd4a0' : '#4f8cff';
          ctx.strokeStyle = color; ctx.strokeRect(left, top, right - left, bottom - top);
          const label = r.roll ? `${r.name} ${Math.round(r.confidence * 100)}%` : 'Unknown';
          const tw = ctx.measureText(label).width + 16, th = fs + 12, ly = Math.max(0, top - th);
          ctx.fillStyle = color; ctx.fillRect(left, ly, tw, th);
          ctx.fillStyle = '#04101f'; ctx.fillText(label, left + 8, ly + th / 2 + 1);
        });
        const n = data.results.length;
        $('#faces-badge').textContent = n + (n === 1 ? ' face in view' : ' faces in view');
        $('#live-text').textContent = n ? `Scanning · ${n} face${n > 1 ? 's' : ''}` : 'Scanning...';
        data.results.filter((r) => r.status === 'marked').forEach((r) => {
          if (seen.has(r.roll)) return;
          seen.add(r.roll); addLog(r); toast(r.name + ' marked present', 'ok', 2600);
        });
        $('#present-count').textContent = data.present_today; $('#total-count').textContent = data.total;
        $('#live-bar').style.width = (data.total ? data.present_today / data.total * 100 : 0) + '%';
      }

      async function loop() {
        if (!running) return;
        const t0 = performance.now();
        try {
          const shot = await cam.snapshot(480, 0.7);
          const res = await fetch('/api/recognize', { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: shot.blob, credentials: 'same-origin' });
          if (res.status === 401) { location.href = '/login'; return; }
          const data = await res.json();
          if (!res.ok || data.ok === false) throw Object.assign(new Error(data.error || 'Scan failed'), { fatal: res.status === 409 });
          fails = 0; render(data);
        } catch (e) {
          fails++;
          if (e.fatal || fails >= 4) { toast(e.message || 'Live scan stopped.', 'bad', 7000); stop(); return; }
        }
        timer = setTimeout(loop, Math.max(0, interval - (performance.now() - t0)));
      }

      async function start() {
        try {
          await cam.start(sel.hidden ? undefined : sel.value);
          box.classList.add('on', 'scanning'); running = true; fails = 0; setBtn(true);
          if (sel.hidden) {
            const cams = await cam.devices();
            if (cams.length > 1) { sel.innerHTML = cams.map((d, i) => `<option value="${esc(d.deviceId)}">${esc(d.label || 'Camera ' + (i + 1))}</option>`).join(''); sel.hidden = false; }
          }
          loop();
        } catch (e) { toast(cameraError(e), 'bad', 7000); }
      }
      function stop() {
        running = false; clearTimeout(timer); cam.stop(); box.classList.remove('on', 'scanning'); setBtn(false); clearOverlay();
        $('#faces-badge').textContent = '0 faces in view';
      }
      btn.addEventListener('click', () => (running ? stop() : start()));
      sel.addEventListener('change', () => { if (running) { stop(); start(); } });
      window.addEventListener('beforeunload', () => cam.stop());
    },

    /* ---------------- photo attendance ---------------- */
    photo() {
      const input = $('#photo-file'), drop = $('#photo-drop'), btn = $('#scan-btn');
      let file = null;
      function choose(f) {
        if (!f || !f.type.startsWith('image/')) { toast('Please choose an image file.', 'warn'); return; }
        file = f; $('#preview-img').src = URL.createObjectURL(f); $('#photo-preview').hidden = false; btn.disabled = false;
      }
      input.addEventListener('change', () => choose(input.files[0]));
      ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('drag'); }));
      ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('drag'); }));
      drop.addEventListener('drop', (e) => choose(e.dataTransfer.files[0]));
      const labels = { marked: ['ok', 'Marked present'], already: ['info', 'Already marked'], duplicate: ['mute', 'Duplicate face'] };
      btn.addEventListener('click', async () => {
        if (!file) return;
        const fd = new FormData(); fd.append('photo', file); fd.append('date', $('#scan-date').value);
        setBusy(btn, true, 'Scanning faces...');
        try {
          const r = await api('/api/scan-photo', { method: 'POST', form: fd });
          $('#result-empty').hidden = true; $('#result-body').hidden = false;
          $('#result-img').src = r.image + '?t=' + Date.now(); $('#r-open').href = r.image;
          $('#r-faces').textContent = r.faces; $('#r-marked').textContent = r.marked; $('#r-already').textContent = r.already; $('#r-unknown').textContent = r.unknown;
          $('#result-sub').textContent = r.faces ? `${r.faces} face${r.faces > 1 ? 's' : ''} analysed` : 'No faces found';
          $('#r-list').innerHTML = r.recognized.map((p, i) => {
            const [cls, text] = labels[p.status] || ['mute', p.status];
            return `<div class="item" style="--r:${i}"><span class="avatar" style="--h:${hue(p.roll_no)}">${esc(initials(p.name))}</span><div class="grow"><b>${esc(p.name)}</b><small>${esc(p.roll_no)} · ${Math.round(p.confidence * 100)}% match</small></div><span class="badge ${cls}">${text}</span></div>`;
          }).join('') || '<div class="empty-sm">No enrolled student was recognized in this photo.</div>';
          toast(r.faces ? `${r.marked} marked present, ${r.already} already marked, ${r.unknown} unknown.` : 'No faces were found in this photo.', r.marked ? 'ok' : 'warn', 5000);
        } catch (e) { toast(e.message, 'bad', 7000); }
        finally { setBusy(btn, false); }
      });
    },

    /* ---------------- attendance sheet ---------------- */
    sheet() {
      const root = $('#sheet-root'), day = root.dataset.date;
      const dateInput = $('#sheet-date');
      if (dateInput) dateInput.addEventListener('change', () => { if (dateInput.value) location.href = '/attendance?date=' + dateInput.value; });
      const search = $('#sheet-search');
      if (search) search.addEventListener('input', () => {
        const q = search.value.trim().toLowerCase();
        $$('tbody tr', root).forEach((tr) => { tr.style.display = !q || tr.dataset.search.includes(q) ? '' : 'none'; });
      });
      const srcLabel = { live: ['ok', 'Live scan'], photo: ['info', 'Photo'], manual: ['mute', 'Manual'] };
      function updateRow(tr, r) {
        $('.c-status', tr).innerHTML = r.present ? '<span class="badge ok">Present</span>' : '<span class="badge bad">Absent</span>';
        $('.c-time', tr).textContent = r.present ? r.time : '—';
        $('.c-conf', tr).textContent = r.present && r.confidence != null ? Math.round(r.confidence * 100) + '%' : '—';
        const [cls, text] = srcLabel[r.source] || ['mute', 'Command line'];
        $('.c-src', tr).innerHTML = r.present ? `<span class="badge ${cls}">${text}</span>` : '—';
      }
      function updateCounts(present, total) {
        $('#present-count').textContent = present; $('#absent-count').textContent = total - present;
        const pct = total ? present / total * 100 : 0;
        $('#rate-text').textContent = Math.round(pct) + '%'; $('#rate-bar').style.width = pct + '%';
      }
      $$('.js-toggle', root).forEach((t) => t.addEventListener('change', async () => {
        const want = t.checked; t.disabled = true;
        try {
          const r = await api('/api/attendance/set', { method: 'POST', json: { roll_no: t.dataset.roll, date: day, present: want } });
          updateRow(t.closest('tr'), r.row); updateCounts(r.present, r.total);
        } catch (e) { t.checked = !want; toast(e.message, 'bad'); }
        finally { t.disabled = false; }
      }));
    },

    /* ---------------- reports ---------------- */
    reports() {
      const d = JSON.parse($('#report-data').textContent), n = d.good + d.low;
      donut($('#status-donut'), [{ value: d.good, color: '#2dd4a0', label: 'On track' }, { value: d.low, color: '#ffb84d', label: 'Low attendance' }],
        d.has && n ? Math.round(d.good / n * 100) + '%' : '-', 'on track');
    },

    /* ---------------- settings ---------------- */
    settings() {
      const tol = $('#tolerance'), label = $('#tol-label');
      const show = () => { const v = parseFloat(tol.value); label.textContent = v.toFixed(2) + ' · ' + (v < 0.45 ? 'Strict' : v <= 0.55 ? 'Balanced' : 'Lenient'); };
      tol.addEventListener('input', show); show();
      $('#settings-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const f = Object.fromEntries(new FormData(e.target).entries()), btn = $('#settings-save');
        setBusy(btn, true, 'Saving...');
        try { await api('/api/settings', { method: 'POST', json: f }); toast('Settings saved and applied.', 'ok'); }
        catch (err) { toast(err.message, 'bad', 6000); }
        finally { setBusy(btn, false); }
      });
      $('#password-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const f = Object.fromEntries(new FormData(e.target).entries());
        try { await api('/api/password', { method: 'POST', json: f }); toast('Password updated.', 'ok'); e.target.reset(); }
        catch (err) { toast(err.message, 'bad', 6000); }
      });
      $('#reset-btn').addEventListener('click', () => { $('#reset-input').value = ''; openModal('reset-modal'); });
      $('#reset-yes').addEventListener('click', async () => {
        try { await api('/api/reset-attendance', { method: 'POST', json: { confirm: $('#reset-input').value.trim() } }); closeModal('reset-modal'); flashAndReload([['All attendance records were deleted.', 'ok']]); }
        catch (err) { toast(err.message, 'bad'); }
      });
      bindRebuild();
    },
  };

  const init = pages[document.body.dataset.page];
  if (init) init();
})();
