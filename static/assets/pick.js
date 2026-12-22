(function () {
  var s = document.currentScript, has = s.dataset.langs.split(' '), base = s.dataset.base, def = s.dataset.default, l = null;
  try { l = localStorage.getItem('site_lang'); } catch (e) {}
  if (has.indexOf(l) < 0) {
    l = null;
    var n = navigator.languages || [navigator.language || ''];
    for (var i = 0; i < n.length && !l; i++) {
      var x = n[i].toLowerCase();
      if (/^zh/.test(x)) x = /tw|hk|mo|hant/.test(x) ? 'zh-tw' : 'zh-cn';
      else if (/^in\b/.test(x)) x = 'id';
      else x = x.split('-')[0];
      if (has.indexOf(x) >= 0) l = x;
    }
  }
  if (l && l !== def) location.replace(base + l + '/' + location.search + location.hash);
})();
