/* travels.izutech.fr: photo viewer, YouTube on click, trip maps. No tracking, no external calls except map tiles and YouTube when clicked. */
(function () {
  var lang = (document.documentElement.lang || 'en').slice(0, 2);
  var T = {
    en: { viewer: 'Photo viewer', prev: 'Previous photo', next: 'Next photo', close: 'Close', video: 'Video' },
    fr: { viewer: 'Visionneuse de photos', prev: 'Photo précédente', next: 'Photo suivante', close: 'Fermer', video: 'Vidéo' },
    ja: { viewer: '写真ビューア', prev: '前の写真', next: '次の写真', close: '閉じる', video: '動画' }
  }[lang] || null;
  if (!T) T = { viewer: 'Photo viewer', prev: 'Previous photo', next: 'Next photo', close: 'Close', video: 'Video' };
  // ---------- Photo viewer ----------
  var dlg, img, cap, count, items = [], idx = 0, lastFocus;
  function build() {
    dlg = document.createElement('dialog');
    dlg.className = 'lb';
    dlg.setAttribute('aria-label', T.viewer);
    dlg.innerHTML = '<figure><img alt=""><figcaption></figcaption></figure>' +
      '<button type="button" class="lb-btn lb-prev" aria-label="' + T.prev + '">‹</button>' +
      '<button type="button" class="lb-btn lb-next" aria-label="' + T.next + '">›</button>' +
      '<button type="button" class="lb-btn lb-close" aria-label="' + T.close + '">×</button><p class="lb-count" aria-live="polite"></p>';
    document.body.appendChild(dlg);
    img = dlg.querySelector('img'); cap = dlg.querySelector('figcaption'); count = dlg.querySelector('.lb-count');
    dlg.querySelector('.lb-prev').onclick = function () { go(-1); };
    dlg.querySelector('.lb-next').onclick = function () { go(1); };
    dlg.querySelector('.lb-close').onclick = close;
    dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target.tagName === 'FIGURE') close(); });
    dlg.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') go(-1);
      if (e.key === 'ArrowRight') go(1);
    });
    dlg.addEventListener('close', function () { img.removeAttribute('src'); if (lastFocus) lastFocus.focus(); });
    var x0 = null;
    dlg.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    dlg.addEventListener('touchend', function (e) {
      if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 45) go(dx < 0 ? 1 : -1);
    });
  }
  function show() {
    var a = items[idx];
    img.src = a.getAttribute('href');
    var t = a.querySelector('img');
    img.alt = (t && t.alt) || '';
    cap.textContent = a.dataset.caption || '';
    count.textContent = (idx + 1) + ' / ' + items.length;
    var multi = items.length > 1;
    dlg.querySelector('.lb-prev').hidden = !multi; dlg.querySelector('.lb-next').hidden = !multi;
    [idx - 1, idx + 1].forEach(function (k) { if (items[k]) { var p = new Image(); p.src = items[k].getAttribute('href'); } });
  }
  function go(d) { idx = (idx + d + items.length) % items.length; show(); }
  function close() { dlg.close(); }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.ph');
    if (!a || !window.HTMLDialogElement || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    if (!dlg) build();
    var g = a.closest('[data-gallery]') || document.body;
    items = [].slice.call(g.querySelectorAll('a.ph'));
    idx = items.indexOf(a); lastFocus = a;
    show(); dlg.showModal();
  });

  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button.slideshow');
    if (!b) return;
    var first = document.querySelector('.timeline a.ph');
    if (first) first.click();
  });

  // ---------- YouTube: load the player only when asked ----------
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button.yt');
    if (!b) return;
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + b.dataset.id + '?autoplay=1&rel=0';
    f.title = b.getAttribute('aria-label') || T.video;
    f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    f.allowFullscreen = true;
    b.parentNode.replaceChild(f, b);
  });

  // ---------- Maps ----------
  function initMap(el) {
    if (!window.L) return;
    var data = JSON.parse(el.querySelector('script').textContent);
    var map = L.map(el, { scrollWheelZoom: false, tap: true });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(map);
    var all = [];
    data.routes.forEach(function (r) {
      var pts = r.points.map(function (p) { return [p[0], p[1]]; });
      all = all.concat(pts);
      L.polyline(pts, { color: r.color || '#c2552d', weight: 3, opacity: .85 }).addTo(map);
      r.points.forEach(function (p) {
        var m = L.circleMarker([p[0], p[1]], { radius: 5, color: '#fff', weight: 2, fillColor: r.color || '#c2552d', fillOpacity: 1 }).addTo(map);
        if (p[2]) m.bindTooltip(p[2]);
        if (p[3]) m.on('click', function () { location.href = p[3]; });
      });
    });
    if (all.length) map.fitBounds(all, { padding: [24, 24], maxZoom: 9 });
    el.addEventListener('click', function () { map.scrollWheelZoom.enable(); }, { once: true });
  }
  var maps = document.querySelectorAll('.map');
  if (maps.length && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting) { io.unobserve(en.target); initMap(en.target); } });
    }, { rootMargin: '200px' });
    [].forEach.call(maps, function (m) { io.observe(m); });
  } else { [].forEach.call(maps, initMap); }
})();
