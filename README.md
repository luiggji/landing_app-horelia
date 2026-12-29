# Horélia: a página de entrada

A landing page da Horélia, o app para agendar serviços de beleza. É **uma página só para dois
públicos**: a cliente baixa o app; a dona do salão testa o Horélia Negócios.

HTML, CSS e JavaScript puros, sem etapa de build: o que está na pasta é o que vai ao ar.

## Como abrir

```bash
python -m http.server 5180 --bind 127.0.0.1
```

Depois abra `http://127.0.0.1:5180/`. Precisa de um servidor: abrir o `index.html` direto do disco não
carrega a cena do topo.

## Arquivos

| Caminho | O que é |
|---|---|
| `index.html`, `site.css`, `site.js` | a página |
| `vendor/` | GSAP 3 com ScrollTrigger, Lenis (rolagem suave) e o gerador de QR code |
| `assets/topo/` | a cena do topo: vídeo em pacotes, vídeo do celular e imagens paradas |
| `assets/mundos/`, `assets/telas/`, `assets/equipe/` | fotos dos tipos de negócio, telas reais do app e fotos da equipe de exemplo |
| `topo.md` | como a cena do topo funciona, de onde vêm as imagens e as licenças |
| `ferramentas/topo.py` | gera a cena do topo a partir do clipe original |
| `screens/`, `build_screens.cjs` | as páginas de onde saíram as capturas de `assets/telas/`; o script depende do repositório do app |

## A página, de cima para baixo

1. **Topo:** uma cena só, do ombro ao olhar, conduzida pela rolagem.
2. **Nichos:** uma linha que corre com a rolagem.
3. **Horélia Negócios:** título e a comparação "O mesmo dia, de dois jeitos", que se arrasta.
4. **Hub:** oito ganhos do salão ligados à central.
5. **O mês em 3D:** o mês do salão, com faltas, equipe e meta.
6. **Feito para cada negócio:** quatro painéis de foto, um por tipo de negócio.
7. **Planos:** Botão, Flor, Buquê e Jardim, com flores que crescem conforme a equipe.
8. **Perguntas frequentes.**
9. **Mapa:** um filme curto que termina na vitrine do salão.
10. **Baixar:** lojas, QR code e a parede de telas reais. Depois, o rodapé com o nome gigante.

## Regras de conteúdo

- Preços, limites e condições seguem os planos oficiais. Nenhum número, depoimento ou logo inventado.
- Toda animação respeita "reduzir movimento".

## Antes de publicar

- [ ] Links das lojas (`STORE_URLS`, no `site.js`)
- [ ] Destino dos botões "Testar grátis", "Entrar no Negócios" e WhatsApp
- [ ] Rodapé: termos de uso, privacidade, cookies, excluir conta, ajuda e redes
- [ ] Imagem de compartilhamento (`og:image`), para o link aparecer bonito no WhatsApp e no Instagram
- [ ] Domínio definitivo no `canonical` e no QR code (`DOWNLOAD_URL`, no `site.js`)
