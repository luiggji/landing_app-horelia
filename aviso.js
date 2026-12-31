/* Horélia · o aviso de cookies.
   Aparece na primeira visita e só volta quando o cookie vence. O site guarda este cookie e mais nenhum.
   Se um dia entrar medição de visitas ou anúncio, o aviso precisa de "Recusar" ao lado de "Aceitar",
   e nada disso pode carregar antes da resposta. */
(() => {
  'use strict';
  const NOME = 'horelia_aviso';
  const DIAS = 180;
  if (document.cookie.split('; ').includes(`${NOME}=1`)) return;

  const root = document.documentElement;
  const faixa = document.createElement('section');
  faixa.className = 'aviso';
  faixa.setAttribute('aria-label', 'Aviso de cookies');
  faixa.innerHTML = '<p>Usamos só cookies essenciais, sem rastreio nem anúncio. <a href="/cookies/">Ver cookies</a></p><button type="button">Entendi</button>';
  document.currentScript.before(faixa);

  // a altura da faixa vai para o CSS: o que fica no pé da tela sobe e nada é coberto
  const medir = () => root.style.setProperty('--aviso', `${faixa.offsetHeight}px`);
  medir();
  const olho = new ResizeObserver(medir);
  olho.observe(faixa);

  faixa.querySelector('button').addEventListener('click', () => {
    document.cookie = `${NOME}=1; path=/; max-age=${DIAS * 86400}; samesite=lax${location.protocol === 'https:' ? '; secure' : ''}`;
    olho.disconnect();
    faixa.remove();
    root.style.removeProperty('--aviso');
  });
})();
