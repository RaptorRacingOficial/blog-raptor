{
  const f = document.getElementById('anuncie');
  const v = id => document.getElementById(id).value.trim();
  const br = d => d ? d.split('-').reverse().join('/') : '';
  f.addEventListener('submit', e => {
    e.preventDefault();
    if (!f.reportValidity()) return;
    const uf = document.getElementById('a-uf');
    const msg = [
      'Olá! Quero anunciar meu evento na Agenda Off-Road da Raptor (plano de R$ 9,90/mês).', '',
      `*Evento:* ${v('a-nome')}`, `*Modalidade:* ${v('a-tipo')}`,
      `*Data:* ${br(v('a-ini'))}${v('a-fim') && v('a-fim') !== v('a-ini') ? ' a ' + br(v('a-fim')) : ''}`,
      `*Local:* ${v('a-cidade')} - ${uf.value}`, `*Inscrição:* ${v('a-link')}`,
      `*Organizador:* ${v('a-org')}`, `*WhatsApp do organizador:* ${v('a-wa')}`,
      v('a-desc') ? `*Descrição:* ${v('a-desc')}` : ''
    ].filter(Boolean).join('\n');
    location.href = `https://wa.me/${f.dataset.wa}?text=${encodeURIComponent(msg)}`;
  });
}
