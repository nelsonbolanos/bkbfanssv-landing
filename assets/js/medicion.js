// Medición sin cookies (Umami) y origen de la visita. Sin datos personales.
(function () {
  // Origen: utm_* de la URL (o el sitio que nos refirió) en la primera página que abre la persona.
  try {
    if (!sessionStorage.getItem('bkb-origen')) {
      var q = new URLSearchParams(location.search), o = {};
      ['utm_source', 'utm_medium', 'utm_campaign'].forEach(function (k) {
        var v = (q.get(k) || '').trim().slice(0, 100); if (v) o[k] = v;
      });
      if (!o.utm_source && document.referrer) {
        var r = new URL(document.referrer);
        if (r.hostname !== location.hostname) o.referrer = r.hostname.slice(0, 100);
      }
      sessionStorage.setItem('bkb-origen', JSON.stringify(o));
    }
  } catch (e) {}

  // Si Umami aún no cargó (o lo bloquea el navegador), reintenta unos segundos y luego lo descarta.
  function track(name, data, n) {
    try {
      if (window.umami) return window.umami.track(name, data);
      if ((n || 0) < 20) setTimeout(function () { track(name, data, (n || 0) + 1); }, 500);
    } catch (e) {}
  }
  window.bkbTrack = track;

  // Clics a WhatsApp e Instagram.
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]'); if (!a) return;
    var h = a.href;
    if (/wa\.me|whatsapp\.com/i.test(h)) track('clic_whatsapp', { pagina: location.pathname });
    else if (/instagram\.com/i.test(h)) track('clic_instagram', { pagina: location.pathname });
  });

  // Apertura de preguntas frecuentes.
  document.querySelectorAll('details').forEach(function (d) {
    d.addEventListener('toggle', function () {
      if (!d.open) return;
      var s = d.querySelector('summary');
      track('faq_abierta', { pregunta: s ? s.textContent.trim().slice(0, 100) : '' });
    });
  });
})();
