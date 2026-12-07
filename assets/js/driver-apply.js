/* guidetothai — driver registration (/drivers/). Posts multipart form data to the gtt-driver-apply Edge Function.
   Config: <div id="gt-dr" data-fn data-lang data-wa>; strings: <script id="gt-dr-i18n">. */
(function () {
  var root = document.getElementById('gt-dr');
  if (!root) return;
  var FN = root.getAttribute('data-fn'), WA = root.getAttribute('data-wa');
  var T = JSON.parse(document.getElementById('gt-dr-i18n').textContent);
  var form = document.getElementById('gt-dr-form'), err = document.getElementById('gt-dr-err'),
      btn = document.getElementById('gt-dr-submit'), done = document.getElementById('gt-dr-done');
  var MAX = 5 * 1024 * 1024, OK = ['image/jpeg', 'image/png', 'image/webp', 'application/pdf'];

  function show(msg) { err.textContent = msg; err.hidden = false; err.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
  function fieldError(code) {
    if (/^too_big/.test(code)) return T.err_big;
    if (/^type_/.test(code)) return T.err_type;
    if (code === 'too_many') return T.err_many;
    return T.err_gen;
  }

  // Not configured yet: fall back to WhatsApp so no driver is lost.
  if (!FN) {
    btn.textContent = T.wa_btn;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      window.open('https://wa.me/' + WA + '?text=' + encodeURIComponent(T.wa_text), '_blank', 'noopener');
    });
    form.querySelectorAll('input[type=file]').forEach(function (i) { i.closest('label').hidden = true; i.required = false; });
    return;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    err.hidden = true;
    if (!form.checkValidity()) { form.reportValidity(); return; }
    var bad = null;
    form.querySelectorAll('input[type=file]').forEach(function (i) {
      var f = i.files && i.files[0];
      if (!f) return;
      if (f.size > MAX) bad = T.err_big; else if (OK.indexOf(f.type) < 0) bad = T.err_type;
    });
    if (bad) { show(bad); return; }

    var fd = new FormData(form);
    fd.set('lang', root.getAttribute('data-lang') || 'en');
    fd.set('consent', form.elements.consent.checked ? 'yes' : '');
    btn.disabled = true; var label = btn.textContent; btn.textContent = T.sending;

    fetch(FN, { method: 'POST', body: fd })
      .then(function (r) { return r.json().catch(function () { return { ok: false }; }); })
      .then(function (j) {
        if (j && j.ok) {
          form.hidden = true;
          document.getElementById('gt-dr-done-p').textContent = T.ok_p.replace('{ref}', j.ref || '');
          done.hidden = false; done.scrollIntoView({ behavior: 'smooth', block: 'center' });
        } else { show(fieldError((j && j.error) || '')); }
      })
      .catch(function () { show(T.err_gen); })
      .then(function () { btn.disabled = false; btn.textContent = label; });
  });
})();
