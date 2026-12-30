# A cena do topo

Uma cena só. Ela está de longe, na sombra, com uma faixa de luz nos olhos. A câmera chega perto, os olhos se
fecham e a luz se recolhe até sobrar só essa faixa. Quando os olhos se abrem, a luz toma o rosto inteiro, a
câmera se afasta e ela encara quem chegou. É nesse olhar que o topo termina.

São dois ensaios do mesmo estúdio, emendados na piscada: no escuro, com os olhos fechados no mesmo lugar, um
vira o outro sem que se veja o corte.

## Como funciona

- **No computador, a rolagem conduz a cena**, igual na ida e na volta. O topo fica parado na tela por
  algumas alturas de tela (`SCREENS`); o fim é uma pausa no olhar, que escurece antes de a página seguir.
- São **três planos**: a luz do fundo, que se recolhe na piscada, ela, recortada do fundo do estúdio, e o texto.
  O mouse move cada plano numa medida diferente, e é isso que dá distância.
- **O texto aparece a cena inteira**, sempre no mesmo lugar. A câmera foi desenhada para isso: o rosto fica ao lado do
  título e nunca o cobre. Na piscada, o texto pequeno e os botões baixam um instante, junto com a luz.
- **O menu fica no escuro, longe do rosto.** Os ensaios cortam o alto da cabeça; ela some na sombra antes dessa linha, e a
  luz do estúdio cai mais devagar, para não parecer uma tarja.
- **Onde a cena fica** é o CSS que diz (`--bw`, `--bh` e `--bs`, em `.hero`): uma caixa 16:9 encostada na direita. Em
  tela estreita ou em pé, ela sobe e o texto desce para o pé da tela.
- A figura é um **vídeo em pedaços**, aberto quadro a quadro pelo navegador (WebCodecs) e desenhado pela
  placa de vídeo (WebGL). Cada quadro tem 2048 × 1080 de cor e, embaixo, o recorte.
- O vídeo tem um quadro inteiro a cada quatro, então qualquer ponto abre depressa, na ida ou na volta. Vai
  em seis faixas, sem CABAC e sem filtro de blocos: pesa uns 20% a mais e abre bem mais rápido.
- Entre dois quadros, os dois se fundem já alinhados pelo movimento da imagem: o andar é liso até entre
  um quadro e outro.
- **Quando a rolagem corre** mais do que o aparelho consegue abrir, só os quadros inteiros são abertos. Num
  aparelho sobrecarregado, a cena anda numa tela menor e volta à nitidez inteira ao parar.
- **A cena anda no passo da roda do mouse.** Uma mola sem balanço (`W`) segue a roda direto, e não a rolagem já
  suavizada: a cena responde junto com a página e ganha e perde velocidade aos poucos.
- **O passo é parelho.** `PACE` diz onde a cena está a cada vinte avos da rolagem. Os números vêm de medir quanto a
  imagem muda em cada trecho: cada giro da roda move quase o mesmo tanto, e os olhos se abrem com calma. Se a câmera
  ou a luz mudarem, meça de novo.
- Parada no começo ou no fim, a cena respira por meio minuto e depois descansa.
- São 7 MB, que chegam aos poucos, depois da página: a cena já roda com o primeiro pacote (0,5 MB). Primeiro
  vêm os quadros inteiros; se a **rede for lenta**, medida ali mesmo, o resto não é pedido.
- Cada quadro guarda só a **janela** que a câmera vê naquele ponto, então a imagem é nítida de longe e de perto.
- **No celular** (até 600 de largura, ou deitado) a cena toca sozinha, da abertura ao olhar e de volta, com um botão que pausa. É um
  vídeo 3:4 de 864 × 1152 (AV1, ou H.264 para os aparelhos sem AV1).
- Navegador sem WebCodecs ou WebGL 2 e quem economiza dados veem a imagem parada da abertura. Quem pede
  **menos movimento** vê a do olhar.

Tudo isso está em `initHero` e `heroLoop`, no `site.js`.

## Arquivos

| Caminho | O que é |
|---|---|
| `assets/topo/cena/cena.json` | a câmera, a luz, o que cada quadro guarda e o índice dos pacotes |
| `assets/topo/cena/p*.bin` | o vídeo em pacotes: primeiro as pontas, depois a cena inteira espaçada, e os seguintes preenchem os vãos |
| `assets/topo/cena-movel*.mp4` | a cena do celular |
| `assets/topo/topo-abertura*.webp`, `topo-olhar*.webp` | as imagens paradas; no computador, com o fundo transparente |
| `ferramentas/cena.py` | emenda os dois ensaios e gera tudo isso |
| `ferramentas/faixa.py`, `topo.py` | recortam cada ensaio do fundo do estúdio |

A posição da câmera em cada ponto da rolagem mora em `CAMERA`, e a luz em `LUZ`, no `ferramentas/cena.py`; o site as lê
do `cena.json`. Ao gerar de novo, troque a versão `V` em `initHero`: sem isso, o navegador pode juntar
o índice novo com um pacote antigo guardado.

## Para gerar de novo

Precisa de ffmpeg, Python, numpy e Pillow. Os clipes originais e os quadros de trabalho ficam fora do
repositório (`video/`).

```
python ferramentas/faixa.py <clipe 6652296> video/faixa          # recorta o primeiro ensaio
python ferramentas/topo.py quadros <clipe 6652324> video/olhar   # recorta o segundo
python ferramentas/cena.py quadros video                         # emenda os dois, com a câmera e a luz
python ferramentas/cena.py cena video assets/topo                # pacotes, índice e imagens paradas
python ferramentas/cena.py celular video assets/topo             # o vídeo do celular
```

## De onde vem a imagem

Dois clipes do Pexels, os dois em 4096 × 2160. Os originais não ficam no repositório.

| Parte | Original | Trecho |
|---|---|---|
| a faixa de luz | vídeo 6652296 (https://www.pexels.com/video/6652296/) | 0 s a 8 s |
| o olhar | vídeo 6652324 (https://www.pexels.com/video/6652324/) | 11,7 s a 14,4 s |

A licença do Pexels permite uso comercial e edição, sem crédito obrigatório. Ela **não permite** dar a
entender que a pessoa do vídeo recomenda o produto: nada de depoimento, nome ou frase ao lado dela.

O tratamento é só de cor e luz: o fundo azul do estúdio saiu e deu lugar a um foco framboesa que escurece até a
ameixa, a beirada da pele recebe essa mesma luz, e a sombra se fecha e se abre em volta dos olhos na emenda. O rosto
não foi redesenhado.

## Outras fotos da página

Também do Pexels, com o mesmo tratamento de cor, em `assets/mundos/`:

| Arquivo | Original |
|---|---|
| `salao.webp` | https://www.pexels.com/photo/modern-hair-salon-interior-with-stylish-lighting-35844833/ |
| `unhas.webp` | https://www.pexels.com/photo/nail-polish-bottle-on-surface-1373748/ |
| `maquiagem.webp` | https://www.pexels.com/photo/powder-above-makeup-brushes-22605374/ |
| `spa.webp` | https://www.pexels.com/photo/lighted-candles-on-white-candle-holder-1926811/ |
