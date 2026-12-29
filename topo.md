# A cena do topo

Uma cena só, sem corte. A câmera começa no ombro e no queixo, sobe pela boca até o rosto, os olhos se
fecham, se abrem e encaram quem chegou. É nesse olhar que o título volta e o topo termina.

## Como funciona

- **No computador, a rolagem conduz a cena**, igual na ida e na volta. O topo fica parado na tela por
  algumas alturas de tela (`SCREENS`); o fim é uma pausa no olhar, que escurece antes de a página seguir.
- São **três planos**: a luz do fundo, o título e ela, recortada do fundo do estúdio. Por isso o título
  passa por trás dela quando a câmera se aproxima e volta por trás do rosto no fim. O mouse move cada
  plano numa medida diferente, e é isso que dá distância.
- A figura é um **vídeo em pedaços**, aberto quadro a quadro pelo navegador (WebCodecs) e desenhado pela
  placa de vídeo (WebGL). Cada quadro tem 2048 × 1080 de cor e, embaixo, o recorte.
- O vídeo tem um quadro inteiro a cada quatro, então qualquer ponto abre depressa, na ida ou na volta. Vai
  em seis faixas, sem CABAC e sem filtro de blocos: pesa uns 20% a mais e abre bem mais rápido.
- Entre dois quadros, os dois se fundem já alinhados pelo movimento da imagem: o andar é liso até entre
  um quadro e outro.
- **Quando a rolagem corre** mais do que o aparelho consegue abrir, só os quadros inteiros são abertos. Num
  aparelho sobrecarregado, a cena anda numa tela menor e volta à nitidez inteira ao parar.
- Uma mola sem balanço segue a rolagem: a cena ganha e perde velocidade aos poucos.
- Parada no começo ou no fim, a cena respira por meio minuto e depois descansa.
- São 14 MB, que chegam aos poucos, depois da página: a cena já roda com o primeiro pacote (1,4 MB). Numa
  **rede lenta**, vêm só os quadros inteiros.
- Numa janela baixa e larga, a abertura se alinha pelo alto, para o ombro não cobrir o título.
- **No celular** a cena toca sozinha, da abertura ao olhar e de volta, com um botão que pausa. É um
  vídeo 3:4 de 864 × 1152 (AV1, ou H.264 para os aparelhos sem AV1).
- Navegador sem WebCodecs ou WebGL 2 e quem economiza dados veem a imagem parada da abertura. Quem pede
  **menos movimento** vê a do olhar.

Tudo isso está em `initHero` e `heroLoop`, no `site.js`.

## Arquivos

| Caminho | O que é |
|---|---|
| `assets/topo/cena/cena.json` | a câmera, o movimento de cada quadro e o índice dos pacotes |
| `assets/topo/cena/p*.bin` | o vídeo em pacotes: primeiro as pontas, depois a cena inteira espaçada, e os seguintes preenchem os vãos |
| `assets/topo/cena-movel*.mp4` | a cena do celular |
| `assets/topo/topo-abertura*.webp`, `topo-olhar*.webp` | as imagens paradas; no computador, com o fundo transparente |
| `ferramentas/topo.py` | gera tudo isso a partir do clipe original |

A posição da câmera em cada ponto da rolagem mora em `CAMERA`, no `ferramentas/topo.py`; o site a lê
do `cena.json`. Ao gerar de novo, troque a versão `V` em `initHero`: sem isso, o navegador pode juntar
o índice novo com um pacote antigo guardado.

## De onde vem a imagem

Clipe do Pexels, vídeo 6652324 (https://www.pexels.com/video/6652324/), 4096 × 2160, 20 s. Usamos de
0,4 s a 14,4 s. O original (42 MB) não fica no repositório.

A licença do Pexels permite uso comercial e edição, sem crédito obrigatório. Ela **não permite** dar a
entender que a pessoa do vídeo recomenda o produto: nada de depoimento, nome ou frase ao lado dela.

O tratamento é só de cor e luz: o fundo azul do estúdio saiu e deu lugar a um foco framboesa que escurece até a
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
