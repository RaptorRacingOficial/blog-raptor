/* Raptor Racing \u2014 upsell "invis\u00edvel" na p\u00e1gina de produto da loja Tray.
   Ao clicar em Comprar, abre um painel "Complete seu kit" com at\u00e9 2 itens
   relacionados. Cada item entra no carrinho com 1 clique (API do carrinho da
   Tray), sem sair da p\u00e1gina. Depois o cliente segue para o carrinho normal. */
(function () {
  'use strict';
  if (window.__rrUpsell) return;
  window.__rrUpsell = true;

  // Categoria do produto atual -> produtos sugeridos (ids da Tray).
  var MAP = {
    '23': [207, 215], '35': [215, 207],                       // capacetes, \u00f3culos
    '13': [215, 131], '25': [215, 131], '27': [215, 131], '29': [215, 131],
    '31': [215, 131], '33': [215, 131], '67': [215, 131], '77': [215, 131], '79': [215, 131],
    '17': [215, 131], '47': [215, 131], '49': [215, 131], '51': [215, 131], '69': [215, 131], '93': [215, 131],
    '75': [205, 125],                                          // gal\u00f5es
    '83': [195, 197],                                          // travas de pneu
    '101': [187, 189], '21': [187, 189], '59': [187, 189], '61': [187, 189], '63': [187, 189],
    '15': [183, 139], '39': [183, 139], '41': [183, 139], '43': [139, 131], '45': [183, 139],
    '95': [139, 131],
    '71': [139, 185], '73': [139, 185],
    '7': [187, 195], '37': [187, 195], '81': [187, 195], '85': [187, 195], '87': [187, 195],
    '89': [187, 205], '91': [187, 195], '97': [187, 195], '99': [187, 195],
    '19': [139, 195], '53': [139, 195], '55': [139, 195], '57': [139, 195]
  };
  var DEFAULT = [139, 205];
  var MAX = 2;

  var BTN_SEL = '#button-buy, .botao-comprar, .box-add-cart button.add-cart';
  // O tema monta a caixa de compra depois do carregamento, ent\u00e3o tudo \u00e9 lido na hora do clique.
  var form = null, btn = null, session = '', currentId = '';
  function refresh(b) {
    form = (b && b.closest('[data-app="product.buy-form"]')) || document.querySelector('[data-app="product.buy-form"]');
    session = document.documentElement.getAttribute('data-session') || '';
    currentId = form ? String(form.getAttribute('data-id') || '') : '';
    return !!(form && session && currentId);
  }

  var shown = false, passThrough = false, offersPromise = null, curHasVar = false;

  function money(v) {
    return 'R$ ' + Number(v).toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  }
  function getJSON(url) {
    return fetch(url, { headers: { accept: 'application/json' }, credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
  }
  function today() { return new Date().toISOString().slice(0, 10); }

  function effPrice(p) {
    var promo = parseFloat(p.promotional_price || 0);
    var t = today();
    if (promo > 0 && (!p.start_promotion || p.start_promotion <= t || p.start_promotion === '0000-00-00') &&
        (!p.end_promotion || p.end_promotion >= t)) return promo;
    return parseFloat(p.price);
  }

  function loadOffers() {
    if (offersPromise) return offersPromise;
    offersPromise = Promise.all([
      getJSON('/web_api/products/' + currentId),
      getJSON('/web_api/cart/' + session)
    ]).then(function (res) {
      var cur = res[0] && res[0].Product;
      curHasVar = !!(cur && String(cur.has_variation) === '1');
      var inCart = {};
      (Array.isArray(res[1]) ? res[1] : []).forEach(function (c) {
        if (c && c.Cart) inCart[String(c.Cart.product_id)] = true;
      });
      var ids = (cur && MAP[String(cur.category_id)]) || DEFAULT;
      ids = ids.concat(DEFAULT).filter(function (id, i, a) {
        return a.indexOf(id) === i && String(id) !== currentId && !inCart[String(id)];
      });
      return Promise.all(ids.map(function (id) { return getJSON('/web_api/products/' + id); }));
    }).then(function (list) {
      var out = [];
      (list || []).forEach(function (j) {
        var p = j && j.Product;
        if (!p || out.length >= MAX) return;
        if (String(p.available) !== '1' || parseInt(p.stock, 10) <= 0) return;
        if (String(p.has_variation) === '1') return;
        var img = '';
        if (p.ProductImage && p.ProductImage[0]) {
          var im = p.ProductImage[0];
          img = (im.thumbs && im.thumbs['180'] && im.thumbs['180'].https) || im.https || '';
        }
        var url = (p.url && (p.url.https || p.url.http)) || '';
        var price = parseFloat(p.price), eff = effPrice(p);
        out.push({ id: String(p.id), name: p.name, img: img, url: url, price: price, eff: eff });
      });
      return out;
    }).catch(function () { return []; });
    return offersPromise;
  }

  function addToCart(id) {
    return fetch('/web_api/cart/', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({ Cart: { session_id: session, product_id: id, quantity: '1', variant_id: '0' } })
    }).then(function (r) { return r.status === 201 || r.ok; }).catch(function () { return false; });
  }

  // Adiciona o produto principal pela API do carrinho e abre o carrinho.
  // Nao depende do botao do tema (que no celular as vezes nao reagia ao segundo clique).
  function addMainAndGo() {
    var qEl = form && form.querySelector('input[name*="quant"], input[name="qtd"], input.quantity');
    var qty = qEl ? Math.max(1, parseInt(qEl.value, 10) || 1) : 1;
    var vEl = form && form.querySelector('[name="variacao"]');
    var vid = vEl && /^\d+$/.test(vEl.value) ? String(vEl.value) : '0';
    if (curHasVar && vid === '0') return Promise.reject(new Error('variacao'));
    return fetch('/web_api/cart/', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({ Cart: { session_id: session, product_id: currentId, quantity: String(qty), variant_id: vid } })
    }).then(function (r) { return r.json().then(function (j) { return { ok: r.status === 201 || r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok) throw new Error('cart');
        // Vai para a pagina do carrinho (mostra o produto e o item do upsell juntos).
        var store = document.documentElement.getAttribute('data-store') || '';
        if (/^\d+$/.test(store)) {
          location.href = '/checkout/cart?session_id=' + encodeURIComponent(session) + '&store_id=' + store + '#carrinho';
          return;
        }
        var u = res.j && res.j.cart_url ? String(res.j.cart_url).replace(/^http:/, 'https:') : '';
        if (u && /^https:\/\/(www\.)?raptorracing\.com\.br\//.test(u)) location.href = u;
        else location.href = '/loja/carrinho.php';
      });
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  var CSS = '' +
    '.rr-up-bg{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:99998;opacity:0;transition:opacity .2s}' +
    '.rr-up-bg.on{opacity:1}' +
    '.rr-up{position:fixed;z-index:99999;left:50%;bottom:0;transform:translate(-50%,100%);width:100%;max-width:520px;background:#fff;color:#111;' +
    'border-radius:16px 16px 0 0;box-shadow:0 -10px 40px rgba(0,0,0,.3);padding:22px 20px 18px;font-family:inherit;transition:transform .28s ease}' +
    '.rr-up.on{transform:translate(-50%,0)}' +
    '@media(min-width:700px){.rr-up{bottom:auto;top:50%;border-radius:14px;transform:translate(-50%,-40%);opacity:0;transition:transform .25s,opacity .25s}' +
    '.rr-up.on{transform:translate(-50%,-50%);opacity:1}}' +
    '.rr-up__ok{display:flex;align-items:center;gap:8px;font-size:14px;color:#1a7f37;font-weight:600;margin:0 0 6px}' +
    '.rr-up__ok svg{width:18px;height:18px;flex:none}' +
    '.rr-up h3{font-size:20px;line-height:1.2;margin:0 0 4px;font-weight:800;color:#111}' +
    '.rr-up p.rr-up__sub{font-size:14px;color:#555;margin:0 0 14px}' +
    '.rr-up__item{display:flex;align-items:center;gap:12px;border:1px solid #e6e6e6;border-radius:12px;padding:10px;margin-bottom:10px}' +
    '.rr-up__item img{width:64px;height:64px;object-fit:contain;background:#fff;border-radius:8px;flex:none}' +
    '.rr-up__info{flex:1;min-width:0}' +
    '.rr-up__name{font-size:14px;line-height:1.3;color:#111;text-decoration:none;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}' +
    '.rr-up__price{margin-top:4px;font-size:15px;font-weight:800;color:#111}' +
    '.rr-up__price s{font-weight:400;color:#888;font-size:12px;margin-right:6px}' +
    '.rr-up__off{display:inline-block;background:#e30613;color:#fff;font-size:11px;font-weight:700;border-radius:4px;padding:1px 5px;margin-left:6px;vertical-align:middle}' +
    '.rr-up__add{flex:none;min-width:104px;min-height:40px;border:2px solid #e30613;background:#fff;color:#e30613;font-weight:700;font-size:14px;border-radius:8px;cursor:pointer;padding:0 12px}' +
    '.rr-up__add:hover{background:#e30613;color:#fff}' +
    '.rr-up__add[disabled]{cursor:default}' +
    '.rr-up__add.done{background:#1a7f37;border-color:#1a7f37;color:#fff}' +
    '.rr-up__go{display:block;width:100%;min-height:48px;margin-top:6px;border:0;border-radius:10px;background:#e30613;color:#fff;font-size:16px;font-weight:800;cursor:pointer}' +
    '.rr-up__go:hover{background:#c00510}' +
    '.rr-up__skip{display:block;width:100%;min-height:40px;margin-top:6px;border:0;background:none;color:#555;font-size:14px;text-decoration:underline;cursor:pointer}' +
    '.rr-up__x{position:absolute;top:10px;right:10px;width:36px;height:36px;border:0;background:none;font-size:24px;line-height:1;color:#666;cursor:pointer}';

  function openPanel(offers) {
    var st = document.createElement('style');
    st.textContent = CSS;
    document.head.appendChild(st);

    var bg = document.createElement('div');
    bg.className = 'rr-up-bg';
    var box = document.createElement('div');
    box.className = 'rr-up';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-modal', 'true');
    box.setAttribute('aria-labelledby', 'rr-up-title');

    var items = offers.map(function (o) {
      var off = o.price > o.eff ? Math.round((1 - o.eff / o.price) * 100) : 0;
      return '<div class="rr-up__item">' +
        (o.img ? '<img src="' + esc(o.img) + '" alt="" loading="lazy">' : '') +
        '<div class="rr-up__info"><a class="rr-up__name" href="' + esc(o.url) + '" target="_blank" rel="noopener">' + esc(o.name) + '</a>' +
        '<div class="rr-up__price">' + (off ? '<s>' + money(o.price) + '</s>' : '') + money(o.eff) +
        (off ? '<span class="rr-up__off">-' + off + '%</span>' : '') + '</div></div>' +
        '<button type="button" class="rr-up__add" data-id="' + esc(o.id) + '">+ Adicionar</button></div>';
    }).join('');

    box.innerHTML =
      '<button type="button" class="rr-up__x" aria-label="Fechar">&times;</button>' +
      '<div class="rr-up__ok"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="M5 12l5 5L20 7"/></svg>\u00d3tima escolha!</div>' +
      '<h3 id="rr-up-title">Complete seu kit</h3>' +
      '<p class="rr-up__sub">Quem leva esse produto costuma levar junto. Adicione com 1 clique:</p>' +
      items +
      '<button type="button" class="rr-up__go">Continuar compra</button>' +
      '<button type="button" class="rr-up__skip">N\u00e3o, obrigado</button>';

    document.body.appendChild(bg);
    document.body.appendChild(box);
    requestAnimationFrame(function () { bg.classList.add('on'); box.classList.add('on'); });

    var lastFocus = document.activeElement;
    var go = box.querySelector('.rr-up__go');
    go.focus();

    function proceed() {
      document.removeEventListener('keydown', onKey);
      var go = box.querySelector('.rr-up__go');
      if (go) { go.disabled = true; go.textContent = 'Indo para o carrinho\u2026'; }
      addMainAndGo().catch(function () {
        bg.remove(); box.remove();
        passThrough = true; btn.click(); passThrough = false;
      });
    }
    function close() {
      document.removeEventListener('keydown', onKey);
      bg.remove(); box.remove();
      if (lastFocus && lastFocus.focus) lastFocus.focus();
    }
    function onKey(e) {
      if (e.key === 'Escape') close();
      if (e.key === 'Tab') {
        var f = box.querySelectorAll('button, a[href]');
        var first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    }
    document.addEventListener('keydown', onKey);

    box.addEventListener('click', function (e) {
      var add = e.target.closest('.rr-up__add');
      if (add && !add.disabled) {
        add.disabled = true;
        add.textContent = 'Adicionando\u2026';
        addToCart(add.getAttribute('data-id')).then(function (ok) {
          if (ok) {
            add.classList.add('done');
            add.textContent = '\u2713 Adicionado';
            try { if (window.dataLayer) window.dataLayer.push({ event: 'rr_upsell_add', product_id: add.getAttribute('data-id') }); } catch (err) {}
          } else {
            add.disabled = false;
            add.textContent = '+ Adicionar';
          }
        });
        return;
      }
      if (e.target.closest('.rr-up__go') || e.target.closest('.rr-up__skip')) { proceed(); return; }
      if (e.target.closest('.rr-up__x')) close();
    });
    bg.addEventListener('click', close);
  }

  function needsVariation() {
    // Produto com cor/tamanho e nada escolhido: deixa o tema pedir a escolha.
    var v = form && form.querySelector('[name="variacao"]');
    return curHasVar && !(v && /^\d+$/.test(v.value));
  }

  // Pr\u00e9-carrega as ofertas para o painel abrir na hora.
  setTimeout(function () { if (refresh()) loadOffers(); }, 2500);

  // Escuta no documento (fase de captura): funciona mesmo se o tema recriar o bot\u00e3o.
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest && e.target.closest(BTN_SEL);
    if (!b) return;
    if (passThrough || shown) return;
    if (!refresh(b)) return;
    btn = b;
    if (needsVariation()) return; // deixa o tema pedir o tamanho/cor primeiro
    e.preventDefault();
    e.stopImmediatePropagation();
    shown = true;
    var settled = false;
    function goOn() { passThrough = true; btn.click(); passThrough = false; }
    var t = setTimeout(function () { if (!settled) { settled = true; goOn(); } }, 2500);
    loadOffers().then(function (offers) {
      if (settled) return;
      settled = true;
      clearTimeout(t);
      if (!offers.length || needsVariation()) { shown = false; goOn(); return; }
      openPanel(offers);
    });
  }, true);
})();
