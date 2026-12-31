<div align="center">

<img src="assets/simbolo.svg" alt="Símbolo da Horélia" width="84">

# Horélia: a página de entrada

**Beleza no seu tempo.**

Uma página, dois públicos: a cliente baixa o app de agendamento; a dona do salão testa o Horélia Negócios.

![HTML](https://img.shields.io/badge/HTML-puro-B63B64?logo=html5&logoColor=white)
![CSS](https://img.shields.io/badge/CSS-puro-B63B64?logo=css&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-sem%20framework-B63B64?logo=javascript&logoColor=white)
![GSAP](https://img.shields.io/badge/GSAP-3-6B3B52?logo=greensock&logoColor=white)
![WebGL 2](https://img.shields.io/badge/WebGL-2-6B3B52?logo=webgl&logoColor=white)
![Build](https://img.shields.io/badge/build-nenhum-C9A1D9)
![Vercel](https://img.shields.io/badge/no%20ar-Vercel-12060D?logo=vercel&logoColor=white)

**[horelia.vercel.app](https://horelia.vercel.app/)**

[Ver a página por dentro](#a-página-de-cima-para-baixo) · [Rodar](#rodando-localmente) · [A cena do topo](#a-cena-do-topo) · [Publicação](#publicação) · [O que falta](#o-que-falta)

<img src="docs/readme/topo.webp" alt="Topo da página da Horélia, com o título Beleza no seu tempo" width="100%">

</div>

---

## Sobre

A [Horélia](https://github.com/luiggji/app_horelia) é um app para encontrar salões e agendar serviços de beleza. Esta é
a página que apresenta o produto antes do download.

É feita em HTML, CSS e JavaScript puros, **sem etapa de build**: o que está na pasta é o que vai ao ar. A escolha é
proposital. Uma página de entrada precisa abrir rápido, durar anos e poder ser editada sem instalar nada.

| O mesmo dia, de dois jeitos | Tudo ligado num lugar só |
|---|---|
| ![Comparação entre WhatsApp e Horélia Negócios](docs/readme/negocios.webp) | ![Central do salão](docs/readme/hub.webp) |
| **O mês em 3D** | **Planos que florescem com a equipe** |
| ![Mês do salão em 3D](docs/readme/mes.webp) | ![Planos](docs/readme/planos.webp) |

## Rodando localmente

Só precisa de um servidor de arquivos. Com Python:

```bash
git clone https://github.com/luiggji/landing_app-horelia.git
cd landing_app-horelia
python -m http.server 5180 --bind 127.0.0.1
```

Abra `http://127.0.0.1:5180/`. Abrir o `index.html` direto do disco não funciona: a cena do topo não carrega. O WhatsApp e o
e-mail ficam escondidos no computador, porque vêm da configuração da hospedagem (veja [Publicação](#publicação)).

## A cena do topo

Ela começa de longe, na sombra, com uma faixa de luz nos olhos. A câmera chega perto, os olhos se fecham e, quando se
abrem, a luz toma o rosto inteiro. A rolagem conduz tudo, no passo da roda do mouse e igual na ida e na volta. O texto
fica legível a cena inteira, porque a câmera foi desenhada para o rosto nunca cobrir o título.

Um vídeo comum engasga quando a rolagem manda no tempo. A saída foi abrir os quadros um a um no próprio navegador:

```mermaid
flowchart LR
  C["Dois clipes originais"] --> F["ferramentas/<br/>recorta, trata e emenda na piscada"]
  F --> P["Vídeo em pacotes<br/>7 MB, em 7 partes"]
  P --> W["WebCodecs<br/>abre quadro a quadro"]
  W --> G["WebGL 2<br/>desenha figura, luz e título"]
  R["Rolagem"] --> G
```

A cena já roda com o primeiro pacote, de 0,5 MB, e ninguém fica sem topo:

| Situação | O que a pessoa vê |
|---|---|
| Computador atual | a cena completa, conduzida pela rolagem |
| Celular | a mesma cena em vídeo, que toca sozinha, com botão de pausa |
| Navegador sem WebCodecs ou WebGL 2, ou modo de economia de dados | a imagem de abertura |
| Quem pede menos movimento | a imagem parada do olhar |

Os detalhes, as fontes das imagens e as licenças estão em [`topo.md`](topo.md).

## A página, de cima para baixo

1. **Topo:** uma cena só, da faixa de luz ao olhar.
2. **Nichos:** uma linha que corre com a rolagem.
3. **Horélia Negócios:** a comparação "O mesmo dia, de dois jeitos", que vai e volta sozinha.
4. **Hub:** oito ganhos do salão ligados à central.
5. **O mês em 3D:** o mês do salão, com faltas, equipe e meta.
6. **Feito para cada negócio:** quatro painéis de foto, um por tipo de negócio.
7. **Planos:** Botão, Flor, Buquê e Jardim, com flores que crescem conforme a equipe.
8. **Perguntas frequentes:** as respostas curtas para quem agenda e para quem atende.
9. **Mapa:** um filme curto que termina na vitrine do salão.
10. **Baixar:** lojas, QR code e a parede de telas reais. Depois, o rodapé com o nome gigante.

## As outras páginas

| Endereço | O que é |
|---|---|
| `/termos/` | termos de uso, para quem agenda e para salões |
| `/privacidade/` | política de privacidade (LGPD) |
| `/cookies/` | o que o site guarda no navegador: só o cookie do aviso |
| `/excluir-conta/` | como excluir a conta, com ou sem o app (o Google Play exige este endereço) |
| `/ajuda/` | central de ajuda e contato |
| `/sobre/` | sobre a Horélia |

São HTML puro, com um estilo próprio e leve (`pagina.css`), sem animação. Mudou uma regra do produto? O texto muda junto, e a data
no começo dos termos e da privacidade também.

## Estrutura

| Caminho | O que é |
|---|---|
| `index.html`, `site.css`, `site.js` | a página de entrada |
| `termos/`, `privacidade/`, `cookies/`, `excluir-conta/`, `ajuda/`, `sobre/`, `404.html`, `pagina.css` | as páginas de texto |
| `aviso.js`, `aviso.css` | o aviso de cookies, em todas as páginas |
| `api/contato.js`, `contato.js` | o WhatsApp e o e-mail, lidos da configuração da hospedagem |
| `vercel.json`, `.vercelignore`, `robots.txt`, `sitemap.xml` | publicação, cabeçalhos de segurança e buscadores |
| `vendor/` | GSAP 3 com ScrollTrigger, Lenis (rolagem suave) e o gerador de QR code |
| `assets/topo/` | a cena do topo: vídeo em pacotes, vídeo do celular e imagens paradas |
| `assets/mundos/`, `assets/telas/`, `assets/painel/`, `assets/equipe/` | fotos dos tipos de negócio, telas do app e do painel, equipe de exemplo |
| `topo.md` | como a cena do topo funciona, de onde vêm as imagens e as licenças |
| `ferramentas/` | gera a cena do topo a partir dos clipes originais (usa ffmpeg, NumPy e Pillow) |
| `screens/`, `build_screens.cjs` | as páginas de onde saíram as capturas de `assets/telas/`; o script depende do repositório do app |
| `docs/readme/` | as imagens deste README |

## Regras de conteúdo

- Preços, limites e condições seguem os planos oficiais. Nenhum número, depoimento ou logo inventado.
- Toda animação respeita "reduzir movimento".
- O site só guarda o cookie `horelia_aviso`. Medição de visitas ou anúncio só entra com "Recusar" no aviso e com a página de cookies
  atualizada, e nada carrega antes da resposta.
- A pessoa do vídeo é de banco de imagens: nada de depoimento, nome ou frase ao lado dela.

## Publicação

O site fica na [Vercel](https://vercel.com), ligado a este repositório: cada envio para a `main` publica sozinho em
[horelia.vercel.app](https://horelia.vercel.app/). Não há etapa de build, e o `.vercelignore` deixa os bastidores de fora.

O contato não fica no código. São duas variáveis de ambiente no projeto da Vercel:

| Variável | Formato |
|---|---|
| `CONTATO_WHATSAPP` | só números, com 55 e DDD: `5543900000000` |
| `CONTATO_EMAIL` | o e-mail de atendimento |

Depois de mudar uma delas, publique de novo. Sem elas, os botões de contato somem e o teste grátis avisa que abre em breve: nenhum
botão leva a lugar nenhum.

**Quando houver domínio próprio,** troque `https://horelia.vercel.app` nas páginas `.html`, no `robots.txt` e no
`sitemap.xml`. O QR code segue o endereço sozinho.

## O que falta

- [ ] Links das lojas (`STORE_URLS`, no `site.js`). Até lá, os botões avisam que o app está chegando
- [ ] Endereço do Horélia Negócios em "Entrar no Negócios". Até lá, o link leva à central de ajuda
- [ ] Perfil no Instagram, para voltar ao rodapé
- [ ] Domínio próprio
- [ ] Revisão dos termos e da privacidade por um advogado

## Autoria e direitos

Feito por **Luiz Felipe Borges** ([@luiggji](https://github.com/luiggji)). Marca e identidade Horélia: todos os direitos
reservados. Fotos e vídeo do Pexels e bibliotecas de `vendor/` seguem as licenças de cada autor.
