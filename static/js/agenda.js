{
  const $ = id => document.getElementById(id);
  const uf = $('f-uf'), mes = $('f-mes'), list = $('evs'), count = $('count'), empty = $('empty');
  const chips = [...document.querySelectorAll('.chip')];
  const cards = [...list.querySelectorAll('.ev')];
  const hoje = new Date(); const hojeISO = `${hoje.getFullYear()}-${String(hoje.getMonth()+1).padStart(2,'0')}-${String(hoje.getDate()).padStart(2,'0')}`;
  let tipo = '';
  const fixed = uf.dataset.fixed;
  if (!fixed) { try { const s = localStorage.getItem('rt-uf'); if (s) uf.value = s; } catch (e) {} }
  const nomeUF = () => uf.value ? uf.options[uf.selectedIndex].text.replace(/\s*\(\d+\)$/, '') : '';
  function apply() {
    let n = 0;
    for (const c of cards) {
      const ok = c.dataset.fim >= hojeISO && (!uf.value || c.dataset.uf === uf.value) && (!mes.value || c.dataset.mes === mes.value) && (!tipo || c.dataset.tipo === tipo);
      c.hidden = !ok; if (ok) n++;
    }
    count.textContent = `${n} evento${n === 1 ? '' : 's'}${uf.value ? ' em ' + nomeUF() : ''}`;
    empty.hidden = n > 0;
    const h = empty.querySelector('h2'); if (h) h.textContent = `Nenhum evento${uf.value ? ' em ' + nomeUF() : ''} por enquanto`;
  }
  uf.addEventListener('change', () => {
    try { localStorage.setItem('rt-uf', uf.value); } catch (e) {}
    if (fixed) { location.href = uf.value ? `/calendario/${uf.value.toLowerCase()}/` : '/calendario/'; return; }
    apply();
  });
  mes.addEventListener('change', apply);
  for (const b of chips) b.addEventListener('click', () => {
    tipo = b.dataset.tipo; chips.forEach(x => x.setAttribute('aria-pressed', x === b)); apply();
  });
  apply();
}
