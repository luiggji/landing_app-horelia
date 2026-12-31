/* Horélia · o contato do site.
   O WhatsApp e o e-mail vêm da configuração da hospedagem (api/contato.js), nunca do código.
   Sem eles, tudo que depende de contato fica escondido, para nenhum botão levar a lugar nenhum. */
(() => {
  'use strict';
  const NADA = { whatsapp: '', email: '' };
  const pronto = fetch('/api/contato', { headers: { Accept: 'application/json' } })
    .then((r) => (r.ok ? r.json() : NADA))
    .then((c) => ({
      whatsapp: /^\d{12,13}$/.test(c.whatsapp || '') ? c.whatsapp : '',
      email: /^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]+$/.test(c.email || '') ? c.email : '',
    }))
    .catch(() => NADA);

  const link = (c, canal, texto, assunto) => {
    if (canal === 'whatsapp' && c.whatsapp) return `https://wa.me/${c.whatsapp}${texto ? `?text=${encodeURIComponent(texto)}` : ''}`;
    if (canal === 'email' && c.email) {
      const q = [assunto && `subject=${encodeURIComponent(assunto)}`, texto && `body=${encodeURIComponent(texto)}`].filter(Boolean).join('&');
      return `mailto:${c.email}${q ? `?${q}` : ''}`;
    }
    return '';
  };
  // 55 43 91234 5678 vira (43) 91234-5678
  const numero = (n) => n.replace(/^55(\d{2})(\d{4,5})(\d{4})$/, '($1) $2-$3');

  window.horeliaContato = { pronto, link };

  pronto.then((c) => {
    document.querySelectorAll('[data-contato]').forEach((a) => {
      const canal = a.dataset.contato;
      const href = link(c, canal, a.dataset.texto, a.dataset.assunto);
      const caixa = a.closest('[data-contato-item]') || a;
      caixa.hidden = !href;
      if (!href) return;
      a.href = href;
      if (canal === 'whatsapp') { a.target = '_blank'; a.rel = 'noopener'; }
      const valor = a.querySelector('[data-contato-valor]');
      if (valor) valor.textContent = canal === 'whatsapp' ? numero(c.whatsapp) : c.email;
    });
    const tem = Boolean(c.whatsapp || c.email);
    document.querySelectorAll('[data-com-contato]').forEach((el) => { el.hidden = !tem; });
    document.querySelectorAll('[data-sem-contato]').forEach((el) => { el.hidden = tem; });
  });
})();
