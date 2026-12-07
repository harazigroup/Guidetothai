/* guidetothai — driver KYC review page. Everything is protected server-side by Row Level Security:
   only users in public.admins can read applications or open documents. */
(function () {
  var root = document.getElementById('ad');
  var URL_ = root.getAttribute('data-url'), KEY = root.getAttribute('data-key');
  var $ = function (id) { return document.getElementById(id); };
  if (!URL_ || !KEY || !window.supabase) { $('ad-cfg').hidden = false; return; }
  var sb = window.supabase.createClient(URL_, KEY);
  var DOCS = { id_doc: 'ID / passport', selfie: 'Selfie with ID', license: 'Driving licence', vehicle_reg: 'Vehicle registration',
               permit: 'Transport permit', insurance: 'Insurance', vehicle_photo: 'Vehicle photo' };
  var STATUS = { pending: 'Pending', needs_info: 'Needs info', approved: 'Approved', rejected: 'Rejected' };
  var rows = [], tab = 'pending', me = null;

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function msg(t, bad) { var m = $('ad-msg'); m.textContent = t || ''; m.hidden = !t; m.className = 'ad-msg' + (bad ? ' bad' : ''); }

  function gate(session) {
    $('ad-login').hidden = !!session; $('ad-app').hidden = !session; $('ad-out').hidden = !session;
    $('ad-user').textContent = session ? session.user.email : '';
    me = session ? session.user : null;
    if (session) load();
  }
  sb.auth.getSession().then(function (r) { gate(r.data.session); });
  sb.auth.onAuthStateChange(function (_e, s) { gate(s); });

  $('ad-login-form').addEventListener('submit', function (e) {
    e.preventDefault();
    var f = e.target, er = $('ad-login-err'); er.hidden = true;
    sb.auth.signInWithPassword({ email: f.email.value.trim(), password: f.password.value }).then(function (r) {
      if (r.error) { er.textContent = 'Sign-in failed. Check your email and password.'; er.hidden = false; }
    });
  });
  $('ad-out').addEventListener('click', function () { sb.auth.signOut(); });

  function load() {
    msg('Loading…');
    sb.from('driver_applications').select('*').order('created_at', { ascending: false }).then(function (r) {
      if (r.error) { rows = []; msg('Could not load applications. This account may not be an admin.', true); render(); return; }
      rows = r.data || []; msg(''); render();
    });
  }

  function counts() { var c = { pending: 0, needs_info: 0, approved: 0, rejected: 0 }; rows.forEach(function (x) { c[x.status]++; }); return c; }

  function render() {
    var c = counts();
    $('ad-tabs').innerHTML = Object.keys(STATUS).map(function (k) {
      return '<button class="ad-tab' + (k === tab ? ' on' : '') + '" data-t="' + k + '">' + STATUS[k] + ' <b>' + c[k] + '</b></button>';
    }).join('');
    var q = ($('ad-q').value || '').toLowerCase();
    var list = rows.filter(function (x) {
      return x.status === tab && (!q || (x.full_name + ' ' + x.phone + ' ' + x.ref + ' ' + (x.vehicle_plate || '')).toLowerCase().indexOf(q) >= 0);
    });
    $('ad-list').innerHTML = list.length ? list.map(card).join('') : '<p class="ad-empty">Nothing here.</p>';
  }

  function card(x) {
    var wa = 'https://wa.me/' + String(x.phone).replace(/\D/g, '');
    var docs = Object.keys(x.docs || {}).map(function (k) {
      return '<button class="ad-doc" data-open="' + esc(x.docs[k]) + '">' + (DOCS[k] || k) + '</button>';
    }).join('');
    return '<article class="ad-card" data-id="' + x.id + '">' +
      '<div class="ad-head"><div><h3>' + esc(x.full_name) + '</h3><div class="ad-sub">' + esc(x.ref) + ' · ' + new Date(x.created_at).toLocaleString() + '</div></div>' +
      '<span class="ad-pill s-' + x.status + '">' + STATUS[x.status] + '</span></div>' +
      '<dl class="ad-dl">' +
      '<dt>WhatsApp</dt><dd dir="ltr"><a href="' + wa + '" target="_blank" rel="noopener">' + esc(x.phone) + '</a></dd>' +
      '<dt>Email</dt><dd dir="ltr">' + esc(x.email || '–') + '</dd>' +
      '<dt>Nationality / city</dt><dd>' + esc(x.nationality || '–') + ' / ' + esc(x.city || '–') + '</dd>' +
      '<dt>Languages</dt><dd>' + esc((x.languages || []).join(', ') || '–') + '</dd>' +
      '<dt>Experience</dt><dd>' + (x.experience_years == null ? '–' : x.experience_years + ' yrs') + '</dd>' +
      '<dt>Vehicle</dt><dd>' + esc(x.vehicle_type || '–') + ' · plate ' + esc(x.vehicle_plate || '–') + ' · ' + (x.seats || '–') + ' seats</dd>' +
      '<dt>Transport permit</dt><dd>' + (x.has_tourist_permit ? 'Declared yes (verify the document)' : 'Not declared') + '</dd>' +
      (x.notes ? '<dt>Notes</dt><dd>' + esc(x.notes) + '</dd>' : '') +
      '</dl>' +
      '<div class="ad-docs">' + (docs || '<em>No documents</em>') + '</div>' +
      '<textarea class="ad-note" placeholder="Review note (shown only to admins)">' + esc(x.review_note || '') + '</textarea>' +
      '<div class="ad-actions">' +
      '<button class="ad-btn ad-ok" data-s="approved">Approve</button>' +
      '<button class="ad-btn ad-warn" data-s="needs_info">Needs info</button>' +
      '<button class="ad-btn ad-bad" data-s="rejected">Reject</button>' +
      '<button class="ad-btn ad-ghost ad-del" data-del="1">Delete all data</button></div></article>';
  }

  $('ad-tabs').addEventListener('click', function (e) { var b = e.target.closest('.ad-tab'); if (b) { tab = b.getAttribute('data-t'); render(); } });
  $('ad-q').addEventListener('input', render);

  $('ad-list').addEventListener('click', function (e) {
    var art = e.target.closest('.ad-card'); if (!art) return;
    var x = rows.filter(function (r) { return r.id === art.getAttribute('data-id'); })[0]; if (!x) return;

    var open = e.target.closest('[data-open]');
    if (open) {
      // Open the window synchronously (avoids popup blockers), then point it at the short-lived signed URL.
      var w = window.open('', '_blank');
      sb.storage.from('driver-kyc').createSignedUrl(open.getAttribute('data-open'), 120).then(function (r) {
        if (r.error) { if (w) w.close(); msg('Could not open the document.', true); return; }
        if (w) { w.opener = null; w.location = r.data.signedUrl; }
      });
      return;
    }

    var st = e.target.closest('[data-s]');
    if (st) {
      var note = art.querySelector('.ad-note').value.trim();
      var next = st.getAttribute('data-s');
      if ((next === 'rejected' || next === 'needs_info') && !note) { msg('Add a short review note first.', true); return; }
      sb.from('driver_applications').update({ status: next, review_note: note || null, reviewed_at: new Date().toISOString(), reviewed_by: me.id })
        .eq('id', x.id).select().then(function (r) {
          if (r.error || !r.data.length) { msg('Update failed.', true); return; }
          x.status = next; x.review_note = note || null; msg('Saved: ' + x.full_name + ' → ' + STATUS[next]); render();
        });
      return;
    }

    if (e.target.closest('[data-del]')) {
      if (!window.confirm('Permanently delete ' + x.full_name + ' (' + x.ref + ') and all uploaded documents? This cannot be undone.')) return;
      var paths = Object.keys(x.docs || {}).map(function (k) { return x.docs[k]; });
      (paths.length ? sb.storage.from('driver-kyc').remove(paths) : Promise.resolve({ error: null })).then(function (r) {
        if (r.error) { msg('Could not delete the files, nothing was removed.', true); return; }
        sb.from('driver_applications').delete().eq('id', x.id).then(function (d) {
          if (d.error) { msg('Files deleted but the record could not be removed.', true); return; }
          rows = rows.filter(function (r2) { return r2.id !== x.id; }); msg('Deleted ' + x.ref); render();
        });
      });
    }
  });
})();
