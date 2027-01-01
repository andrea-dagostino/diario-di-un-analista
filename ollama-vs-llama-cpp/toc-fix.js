/* TOC anchor fix for Ghost posts: href="#..." sometimes does not match heading id
   when one side is percent-encoded and the other transliterated (case b).
   Native jump is left untouched when getElementById(raw) succeeds (15/19 now,
   and the 4 encoded ones in Chrome). Only when native would fail: find the
   heading by decoded id and scroll. No dependencies, no innerHTML. */
(function () {
  function decode(s) {
    try { return decodeURIComponent(s); } catch (e) { return s; }
  }

  function normalize(s) {
    var d = decode(s).toLowerCase();
    try { d = d.normalize('NFD').replace(/[\u0300-\u036f]/g, ''); } catch (e) { /* old browser */ }
    return d.replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  }

  function findTarget(raw) {
    var el = document.getElementById(raw);
    if (el) { return el; }
    var dec = decode(raw);
    if (dec !== raw) {
      el = document.getElementById(dec);
      if (el) { return el; }
    }
    var heads = document.querySelectorAll('h1[id],h2[id],h3[id],h4[id]');
    var want = normalize(raw);
    for (var i = 0; i < heads.length; i++) {
      var id = heads[i].id;
      if (decode(id) === dec || normalize(id) === want) {
        return heads[i];
      }
    }
    return null;
  }

  function jump(raw) {
    var el = findTarget(raw);
    if (!el) { return false; }
    el.scrollIntoView();
    try { history.replaceState(null, '', '#' + raw); } catch (e) { /* file:// or old browser */ }
    return true;
  }

  document.addEventListener('click', function (ev) {
    var node = ev.target;
    var a = node && node.closest ? node.closest('a[href^="#"]') : null;
    if (!a) { return; }
    var href = a.getAttribute('href');
    if (!href || href.length < 2) { return; }
    var raw = href.slice(1);
    if (document.getElementById(raw)) { return; }  // native jump works: do nothing
    if (jump(raw)) { ev.preventDefault(); }
  }, false);

  function onLoadHash() {
    if (location.hash.length < 2) { return; }
    var raw = location.hash.slice(1);
    if (!document.getElementById(raw)) { jump(raw); }
  }

  if (document.readyState === 'complete') { onLoadHash(); }
  else { window.addEventListener('load', onLoadHash); }
})();
