/* Raptor Racing \u2014 "Oferta rel\u00e2mpago" com contagem regressiva.
   Vale para produtos da categoria "Ofertas da semana" (id 11) que estejam em
   promo\u00e7\u00e3o com data final em at\u00e9 30 dias. O rel\u00f3gio conta at\u00e9 23:59:59 da
   data final da promo\u00e7\u00e3o cadastrada na Tray (hor\u00e1rio de Bras\u00edlia). */
(function () {
  'use strict';
  if (window.__rrFlash) return;
  window.__rrFlash = true;

  var CAT = 11;

  function getJSON(u) {
    return fetch(u, { headers: { accept: 'application/json' }, credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function endOf(dateStr) { return new Date(dateStr + 'T23:59:59-03:00').getTime(); }
  // Data final da oferta rel\u00e2mpago (mude aqui para a pr\u00f3xima campanha).
  var END_DATE = '2026-12-31';
  function isFlash(p) {
    if (!p) return false;
    var promo = parseFloat(p.promotional_price || 0), price = parseFloat(p.price || 0);
    if (!(promo > 0 && promo < price)) return false;
    if (endOf(END_DATE) < Date.now()) return false;
    // S\u00f3 itens da marca Raptor entram na oferta rel\u00e2mpago.
    if (!/raptor/i.test(String(p.brand || '') + ' ' + String(p.name || ''))) return false;
    var cats = [String(p.category_id)].concat((p.related_categories || []).map(String));
    return cats.indexOf(String(CAT)) !== -1;
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function parts(ms) {
    if (ms < 0) ms = 0;
    var s = Math.floor(ms / 1000);
    return { d: Math.floor(s / 86400), h: Math.floor(s % 86400 / 3600), m: Math.floor(s % 3600 / 60), s: s % 60 };
  }

  var CSS = '' +
    '.rr-fl{background:#111;color:#fff;border-radius:10px;padding:12px 14px;margin:12px 0;font-family:inherit;border-left:4px solid #e30613}' +
    '.rr-fl__top{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#ffcc00}' +
    '.rr-fl__top svg{width:16px;height:16px;flex:none;fill:#ffcc00}' +
    '.rr-fl__clock{display:flex;gap:6px;margin-top:8px}' +
    '.rr-fl__u{background:#e30613;border-radius:6px;min-width:48px;padding:6px 4px;text-align:center;line-height:1}' +
    '.rr-fl__u b{display:block;font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}' +
    '.rr-fl__u span{display:block;font-size:10px;margin-top:3px;text-transform:uppercase;letter-spacing:.06em;opacity:.9}' +
    '.rr-fl__note{font-size:12px;color:#ccc;margin-top:8px}' +
    '.rr-fl__stock{font-size:13px;font-weight:700;color:#ff6b6b;margin-top:6px}' +
    '.rr-fl--banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin:8px 0 18px;padding:14px 18px}' +
    '.rr-fl--banner .rr-fl__clock{margin-top:0}' +
    '.rr-fl--banner .rr-fl__title{font-size:20px;font-weight:800;margin-top:2px;color:#fff}' +
    '.rr-fl-tag{position:absolute;top:8px;left:8px;z-index:3;background:#e30613;color:#fff;font-size:11px;font-weight:800;letter-spacing:.04em;' +
    'text-transform:uppercase;border-radius:4px;padding:4px 7px;display:flex;align-items:center;gap:4px;box-shadow:0 2px 6px rgba(0,0,0,.25)}' +
    '.rr-fl-tag svg{width:11px;height:11px;fill:#ffcc00}' +
    '.rr-fl-mini{font-size:12px;font-weight:700;color:#e30613;margin-top:4px;font-variant-numeric:tabular-nums}';
  var BOLT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2L3 14h7l-1 8 10-12h-7z"/></svg>';

  function injectCSS() {
    if (document.getElementById('rr-fl-css')) return;
    var st = document.createElement('style');
    st.id = 'rr-fl-css';
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  var tickers = [];
  function tick() {
    var now = Date.now();
    tickers.forEach(function (t) { t(now); });
  }
  setInterval(tick, 1000);

  function clockHTML() {
    return '<div class="rr-fl__clock" role="timer" aria-live="off">' +
      ['dias', 'horas', 'min', 'seg'].map(function (l, i) {
        return '<div class="rr-fl__u"><b data-k="' + 'dhms'[i] + '">00</b><span>' + l + '</span></div>';
      }).join('') + '</div>';
  }
  function bindClock(root, end) {
    var els = {};
    root.querySelectorAll('[data-k]').forEach(function (e) { els[e.getAttribute('data-k')] = e; });
    var fn = function (now) {
      var p = parts(end - now);
      els.d.textContent = pad(p.d); els.h.textContent = pad(p.h); els.m.textContent = pad(p.m); els.s.textContent = pad(p.s);
      if (end - now <= 0) root.style.display = 'none';
    };
    tickers.push(fn); fn(Date.now());
  }
  function fmtDate(d) { var a = d.split('-'); return a[2] + '/' + a[1]; }

  // P\u00e1gina de produto
  function productPage() {
    var form = document.querySelector('[data-app="product.buy-form"]');
    if (!form) return;
    var id = form.getAttribute('data-id');
    getJSON('/web_api/products/' + id).then(function (j) {
      var p = j && j.Product;
      if (!isFlash(p)) return;
      injectCSS();
      var end = endOf(END_DATE);
      var box = document.createElement('div');
      box.className = 'rr-fl';
      box.innerHTML = '<div class="rr-fl__top">' + BOLT + 'Oferta rel\u00e2mpago \u00b7 termina em</div>' + clockHTML() +
        '<div class="rr-fl__note">Pre\u00e7o v\u00e1lido at\u00e9 ' + fmtDate(END_DATE) + ' \u00e0s 23h59 ou enquanto durar o estoque.</div>';
      var anchor = form.querySelector('.box-price, .product-price, .price') || form.firstElementChild;
      if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(box, anchor.nextSibling);
      else form.insertBefore(box, form.firstChild);
      bindClock(box, end);
    });
  }

  // Listagens (cards) e p\u00e1gina "Ofertas da semana"
  function listings() {
    var cards = document.querySelectorAll('article.product[data-ga4-id]');
    var isOffers = /^\/ofertas-da-semana/.test(location.pathname);
    if (!cards.length && !isOffers) return;
    getJSON('/web_api/products?category_id=' + CAT + '&limit=50&available=1').then(function (j) {
      var list = (j && j.Products) || [];
      var flash = {}, minEnd = 0, minDate = '';
      list.forEach(function (x) {
        var p = x.Product;
        if (isFlash(p)) {
          flash[String(p.id)] = endOf(END_DATE);
          minEnd = endOf(END_DATE); minDate = END_DATE;
        }
      });
      if (!minEnd) return;
      injectCSS();
      cards.forEach(function (c) {
        var end = flash[c.getAttribute('data-ga4-id')];
        if (!end || c.querySelector('.rr-fl-tag')) return;
        var img = c.querySelector('.image') || c;
        if (getComputedStyle(img).position === 'static') img.style.position = 'relative';
        var tag = document.createElement('div');
        tag.className = 'rr-fl-tag';
        tag.innerHTML = BOLT + 'Rel\u00e2mpago';
        img.appendChild(tag);
        var mini = document.createElement('div');
        mini.className = 'rr-fl-mini';
        var priceBox = c.querySelector('.box-price') || c.querySelector('.info-product');
        if (priceBox) priceBox.appendChild(mini);
        tickers.push(function (now) {
          var p = parts(end - now);
          mini.textContent = end - now > 0 ? 'Acaba em ' + (p.d ? p.d + 'd ' : '') + pad(p.h) + ':' + pad(p.m) + ':' + pad(p.s) : '';
        });
      });
      if (isOffers) {
        var h1 = document.querySelector('h1.catalog-name, h1');
        if (h1 && !document.querySelector('.rr-fl--banner')) {
          var b = document.createElement('div');
          b.className = 'rr-fl rr-fl--banner';
          b.innerHTML = '<div><div class="rr-fl__top">' + BOLT + 'Oferta rel\u00e2mpago Raptor</div>' +
            '<div class="rr-fl__title">Pre\u00e7os especiais at\u00e9 ' + fmtDate(minDate) + ' \u00e0s 23h59</div></div>' + clockHTML();
          h1.parentNode.insertBefore(b, h1.nextSibling);
          bindClock(b, minEnd);
        }
      }
      tick();
    });
  }

  function run() { productPage(); listings(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
