# A cena do topo

Uma cena só, sem corte. A câmera começa no ombro e no queixo, sobe pela boca até o rosto, os olhos se
fecham, se abrem e encaram quem chegou. É nesse olhar que o título volta e o topo termina.

## Como funciona

- **No computador, a rolagem conduz a cena**, igual na ida e na volta. O topo fica parado na tela por
  4 alturas de tela: 92% são a cena, o resto é a pausa no olhar, que escurece de leve antes de a
  página seguir.
- A cena é uma sequência de **351 fotos** (uma por quadro do clipe, 25 por segundo, JPEG de
  1600 × 900) desenhadas numa tela (`canvas`). Procurar um ponto num vídeo trava; abrir uma foto, não.
- Cada foto guarda um recorte do clipe um pouco maior do que a câmera vê. A **câmera anda dentro
  dele** a cada quadro da página, por isso o movimento é liso até entre duas fotos.
- Uma mola sem balanço segue a rolagem: a cena ganha e perde velocidade aos poucos.
- Com a página parada no começo ou no fim, a cena **continua viva**: o tempo do clipe vai e volta
  meio segundo, bem devagar.
- As fotos somam cerca de 19 MB e chegam aos poucos, depois da página: a cena já roda com o primeiro
  pacote (menos de 2 MB). Numa **rede lenta**, só vem uma foto a cada duas, metade do peso.
- Um grão de película quase invisível (`grao.png`) desfaz os degraus do degradê do fundo.
- As sombras existem por causa do texto: saem com o título (4% a 18% da cena) e voltam com ele
  (83% a 96%).
- **No celular** a cena toca sozinha, da abertura ao olhar e de volta, sem emenda, com um botão que
  pausa. É um vídeo 3:4 (AV1, ou H.264 para os aparelhos sem AV1).
- Quem pede **menos movimento** vê a imagem parada do olhar. Quem economiza dados vê só a abertura.

Tudo isso está em `initHero` e `heroLoop`, no `site.js`.

## Arquivos

| Caminho | O que é |
|---|---|
| `assets/topo/cena/cena.json` | a câmera, o recorte de cada foto e o índice dos pacotes |
| `assets/topo/cena/p*.bin` | as fotos em pacotes: primeiro a abertura, depois a cena inteira com uma foto a cada 8, e os seguintes preenchem os vãos |
| `assets/topo/cena-movel*.mp4` | a cena do celular |
| `assets/topo/topo-abertura*.webp`, `topo-olhar*.webp` | as imagens paradas |
| `ferramentas/topo.py` | gera tudo isso a partir do clipe original |

A posição da câmera em cada ponto da rolagem mora em `CAMERA`, no `ferramentas/topo.py`; o site a lê
do `cena.json`. Ao gerar de novo, troque a versão `V` em `initHero`: sem isso, o navegador pode juntar
o índice novo com um pacote antigo guardado.

## De onde vem a imagem

Clipe do Pexels, vídeo 6652324 (https://www.pexels.com/video/6652324/), 4096 × 2160, 20 s. Usamos de
0,4 s a 14,4 s. O original (42 MB) não fica no repositório.

A licença do Pexels permite uso comercial e edição, sem crédito obrigatório. Ela **não permite** dar a
entender que a pessoa do vídeo recomenda o produto: nada de depoimento, nome ou frase ao lado dela.

O tratamento é só de cor e luz: o fundo azul do estúdio virou um foco framboesa que escurece até a
ameixa, a beirada da pele recebe essa mesma luz e a pele esquentou um pouco. O rosto não foi
redesenhado.

## Outras fotos da página

Também do Pexels, com o mesmo tratamento de cor, em `assets/mundos/`:

| Arquivo | Original |
|---|---|
| `salao.webp` | https://www.pexels.com/photo/modern-hair-salon-interior-with-stylish-lighting-35844833/ |
| `unhas.webp` | https://www.pexels.com/photo/nail-polish-bottle-on-surface-1373748/ |
| `maquiagem.webp` | https://www.pexels.com/photo/powder-above-makeup-brushes-22605374/ |
| `spa.webp` | https://www.pexels.com/photo/lighted-candles-on-white-candle-holder-1926811/ |
