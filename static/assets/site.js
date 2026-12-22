(function () {
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-lang]');
    if (a) { try { localStorage.setItem('site_lang', a.dataset.lang); } catch (x) {} }
    var d = document.querySelector('details.lang[open]');
    if (d && !d.contains(e.target)) d.open = false;
  });
  document.addEventListener('keydown', function (e) {
    var d = document.querySelector('details.lang[open]');
    if (e.key === 'Escape' && d) { d.open = false; d.querySelector('summary').focus(); }
  });

  var nf = document.querySelectorAll('[data-nf]');
  if (nf.length) {
    var want = null, own = (location.pathname.match(/\/([a-z]{2}(?:-[a-z]{2})?)\//) || [])[1];
    try { want = localStorage.getItem('site_lang'); } catch (x) {}
    want = own || want || (navigator.language || '').toLowerCase().split('-')[0];
    var hit = document.querySelector('[data-nf="' + want + '"]');
    if (hit) for (var i = 0; i < nf.length; i++) nf[i].hidden = nf[i] !== hit;
  }

  var q = document.getElementById('q');
  if (!q) return;
  var list = document.getElementById('apps'), none = document.getElementById('none'), first = list.innerHTML, data = null, wait = null;
  var rest = document.querySelectorAll('.chips,.pages');
  function flat(s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd'); }
  function load() {
    return wait || (wait = fetch(q.dataset.src).then(function (r) { return r.json(); }).then(function (d) {
      data = d.map(function (a) { return { a: a, n: flat(a[2]), k: flat(a.slice(2).join(' ') + ' ' + a[0]) }; });
    }).catch(function () { wait = null; }));
  }
  function el(t, c, x, h) { var e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; if (h) e.href = h; return e; }
  function item(a) {
    var li = el('li'), im = el('img'), d = el('div'), ln = el('p', 'ln');
    im.src = '/' + a[0] + '/icon.webp'; im.alt = ''; im.width = im.height = 56; im.loading = 'lazy';
    ln.append(el('a', '', q.dataset.p, '/' + a[0] + '/privacy/' + a[1] + '/'), el('a', '', q.dataset.t, '/' + a[0] + '/terms/' + a[1] + '/'));
    d.append(el('a', 'nm', a[2], '/' + a[0] + '/' + a[1] + '/'), el('p', '', a[3]), ln);
    li.append(im, d);
    return li;
  }
  function run() {
    var w = flat(q.value.trim()).split(/\s+/).filter(Boolean), i;
    for (i = 0; i < rest.length; i++) rest[i].hidden = w.length > 0;
    if (!w.length) { list.innerHTML = first; none.hidden = true; return; }
    if (!data) { load().then(function () { if (data) run(); }); return; }
    var r = data.filter(function (x) { return w.every(function (t) { return x.k.indexOf(t) >= 0; }); });
    r.sort(function (x, y) { return (y.n.indexOf(w[0]) === 0) - (x.n.indexOf(w[0]) === 0) || (y.n.indexOf(w[0]) >= 0) - (x.n.indexOf(w[0]) >= 0); });
    list.replaceChildren.apply(list, r.slice(0, 60).map(function (x) { return item(x.a); }));
    none.hidden = r.length > 0;
  }
  q.addEventListener('focus', load);
  q.addEventListener('input', run);
  if (q.value) run();
})();
