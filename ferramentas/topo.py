"""Gera a cena do topo do site a partir do clipe original em 4K.

O clipe não fica no repositório (42 MB). Origem: Pexels, vídeo 6652324, versão 4096 x 2160.

    python ferramentas/topo.py quadros <clipe> <pasta>    recorta a figura em cada quadro; com 1/3, 2/3 e 3/3 no fim, em três
                                                          processos ao mesmo tempo; se parar, retoma de onde estava
    python ferramentas/topo.py cena    <pasta> <destino>  junta tudo num vídeo em pacotes, com o índice cena.json
    python ferramentas/topo.py movel   <pasta> <pasta2>   os quadros do celular, já com o fundo
    python ferramentas/topo.py laco    <pasta2> <destino> o vídeo do celular, que vai e volta, nos dois formatos
    python ferramentas/topo.py capas   <pasta> <destino>  as imagens paradas (abertura e olhar)

Precisa de ffmpeg no PATH, numpy e Pillow. A câmera abaixo é a única fonte: o site a lê do cena.json.

Cada quadro guardado tem duas partes, uma em cima da outra: a figura com as cores da marca, já multiplicada pelo
recorte, e embaixo o recorte (quanto dela existe em cada ponto), na metade do tamanho. O fundo não vai no vídeo:
o site o desenha, e por isso o título pode passar entre o fundo e ela.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PROP = 4096 / 2160
W, H, FPS = 2304, 1216, 25       # tamanho da figura em cada quadro
MW, MH = W // 2, H // 2          # tamanho do recorte
VW, VH = 2048, 1080              # tamanho da figura no vídeo que vai para o site
INICIO, FIM = 0.4, 14.4
GRUPO = 4                        # um quadro inteiro a cada quatro; os outros guardam só a diferença

# [ponto da rolagem, instante do clipe, centro x, centro y, aproximação, sombra da esquerda]
# Abaixo de 1,07 a câmera vê além do clipe: a figura entra na sombra antes da beirada, e o vídeo nunca mostra onde acaba
CAMERA = [
    [0, 0.4, 0.345, 0.47, 1.02, 0.36],
    [0.24, 4.7, 0.45, 0.47, 1.08, 0.3],
    [0.46, 9.2, 0.47, 0.48, 1.12, 0.14],
    [0.62, 11.7, 0.44, 0.49, 1.06, 0.08],
    [0.77, 12.9, 0.37, 0.5, 1.0, 0.06],
    [1, 14.4, 0.29, 0.5, 0.94, 0.05],
]
AMEIXA, FRAMBOESA = (0.071, 0.024, 0.051), (0.66, 0.17, 0.32)
# no celular: [instante, centro x, centro y, altura vista, em frações do clipe]
CAMERA_MOVEL = [[0.4, 0.5, 0.47, 1.02], [5, 0.44, 0.47, 1.0], [9.2, 0.45, 0.48, 1.0], [11.7, 0.425, 0.49, 1.04], [14.4, 0.405, 0.5, 1.08]]
LM, AM = 864, 1152


def curva(xs, ys):
    """Hermite monótona: passa por todos os pontos sem solavanco (a mesma conta do site.js)."""
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])

    def f(x):
        i = 0
        while i < n - 2 and x > xs[i + 1]:
            i += 1
        h = xs[i + 1] - xs[i]
        u = min(1.0, max(0.0, (x - xs[i]) / h))
        a, b = u * u, u * u * u
        return ((2 * b - 3 * a + 1) * ys[i] + (b - 2 * a + u) * h * m[i]
                + (3 * a - 2 * b) * ys[i + 1] + (b - a) * h * m[i + 1])
    return f


def suave(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


POT = np.power(np.arange(1024, dtype=np.float32) / 1023, 0.8)


def borra(x, raio):
    """Desfoque barato: reduz, borra e amplia (x entre 0 e 1)."""
    h, w = x.shape
    k = max(1, int(raio // 4))
    img = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8))
    if k > 1:
        img = img.reduce(k)
    img = img.filter(ImageFilter.GaussianBlur(raio / k))
    return np.asarray(img.resize((w, h), Image.BILINEAR) if k > 1 else img, dtype=np.float32) / 255


def ligado_a_borda(certo):
    """Só é fundo o que se liga ao alto ou aos lados da imagem: brilho, olho e reflexo ficam de fora."""
    h, w = certo.shape
    peq = Image.fromarray((certo * 255).astype(np.uint8)).resize((w // 8, h // 8), Image.BOX).point(lambda v: 255 if v > 110 else 0)
    pw, ph = peq.size
    px = peq.load()
    for x, y in [(x, 0) for x in range(pw)] + [(x, y) for y in range(ph) for x in (0, pw - 1)]:
        if px[x, y] == 255:
            ImageDraw.floodfill(peq, (x, y), 128)
    peq = peq.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(3))
    return np.asarray(peq.resize((w, h), Image.BILINEAR), dtype=np.float32) / 255


def tom(p):
    """A cor que vale para todo ponto da pele: um pouco mais clara e quente."""
    p = POT[(p * 1023).astype(np.int32)] * np.array([1.26, 1.04, 1.0], dtype=np.float32)
    p[..., 2] = np.minimum(p[..., 2], p[..., 0] * 0.94)
    return p


def recorta(quadro, t):
    """Separa a figura do fundo azul do estúdio e dá a ela as cores da marca: a beirada da pele recebe a luz
    framboesa no lugar do azul, e a pele só esquenta um pouco. Nada no rosto é redesenhado.
    As contas de luz e recorte são feitas na metade do tamanho; o detalhe da pele vem do quadro inteiro."""
    cheia = Image.fromarray(quadro)
    c = np.asarray(cheia.resize((MW, MH), Image.BOX), dtype=np.float32) / 255
    w, h = MW, MH
    ux = ((np.arange(w, dtype=np.float32) + 0.5) / w)[None, :]
    uy = ((np.arange(h, dtype=np.float32) + 0.5) / h)[:, None]
    esc = w / 1600 * 0.8

    # 1. onde é fundo com certeza
    azul = c[..., 2] - c[..., 0]
    e = 1 - suave(0.03, 0.16, ux)
    r = max(2, round(11 * esc))
    larga = np.pad(azul, r, mode='edge')
    # um ponto azul cercado de pele é brilho de maquiagem, não é fundo
    v = sum(larga[r + round(math.sin(i * math.pi / 4) * r):][:h, r + round(math.cos(i * math.pi / 4) * r):][:, :w] for i in range(8)) / 8
    certo = suave(0, 1, (azul - (0.12 - 0.10 * e)) / (0.10 - 0.03 * e)) * suave(0.01, 0.08, v)
    certo *= ligado_a_borda(certo)

    # 2. a borda: quanto do azul do fundo entra em cada ponto, para o contorno ficar macio como na câmera.
    #    A cor da pele na borda vem de dentro dela, sem o azul misturado
    peso = borra(certo, 26 * esc) + 1e-3
    dif = borra(np.maximum(azul, 0) * certo, 26 * esc)
    d = np.maximum(dif / peso, 0.05)
    x = np.clip((azul - 0.05) / np.maximum(d * 0.9 - 0.05, 0.03), 0, 1) * np.clip((borra(certo, 7 * esc) - 0.03) * 6, 0, 1)
    m = np.maximum(x, certo * np.clip(borra(certo, 4 * esc) * 1.6 - 0.6, 0, 1))
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)), dtype=np.float32) / 255
    dentro = np.clip(1 - borra(np.clip(m * 4, 0, 1), 2.5 * esc) * 1.5, 0, 1)
    pd = borra(dentro, 9 * esc) + 1e-3
    miolo = np.stack([borra(c[..., k] * dentro, 9 * esc) / pd for k in range(3)], axis=-1)
    p = c + (miolo - c) * (suave(0.02, 0.22, m) * np.clip(pd * 12, 0, 1))[..., None]
    np.clip(p, 0, 1, out=p)
    # o reflexo frio do estúdio (verde e azul tão fortes quanto o vermelho), menos nos pontos claros
    r1 = np.maximum(p[..., 0], 0.02)
    frio = suave(0.86, 1.04, (p[..., 1] + p[..., 2]) / (r1 * 2)) * (1 - suave(0.42, 0.62, p[..., 1]))
    verde = suave(1.0, 1.14, p[..., 1] / r1)  # o brilho verde vira dourado
    if t > 9:  # com os olhos na imagem, nada disso chega perto deles
        rosto = np.maximum(suave(0.46, 0.60, uy), suave(0.60, 0.645, ux))
        frio, verde = frio * rosto, verde * rosto
    ouro = (p @ np.array([0.3, 0.4, 0.3], dtype=np.float32))[..., None] * np.array([1.2, 0.98, 0.8], dtype=np.float32)
    p += (ouro - p) * verde[..., None]
    frio = borra(frio, 3 * esc)
    beirada = borra(certo, 34 * esc)

    # 3. a luz do novo fundo na beirada e no lugar do reflexo frio
    f = tom(np.clip(p, 0, 1))
    foco = np.exp(-(((ux - 0.74) * 1.25) ** 2 + ((uy - 0.42) * 0.95) ** 2) * 4.2)
    banha = np.maximum(np.clip(beirada * 2.2, 0, 1) * (0.2 + 0.8 * foco) * 0.65, frio * 0.9)[..., None]
    luz = (f @ np.array([0.3, 0.5, 0.2], dtype=np.float32))[..., None]
    f += (luz * np.array([1.31, 0.86, 0.89], dtype=np.float32) - f) * banha
    f = np.clip(cabelo(np.clip(f, 0, 1), m, t, ux, uy), 0, 1)

    # 4. o que mudou na metade do tamanho, somado ao detalhe do quadro inteiro. Na borda, o detalhe tem o azul do
    #    fundo misturado: ali vale só a cor calculada
    muda = f - tom(c)
    amplia = lambda a: np.asarray(Image.fromarray(a).resize((W, H), Image.BICUBIC))
    um = 1 - m
    lixo = np.clip(1 - m * 6, 0, 1)
    fim = np.empty((H, W, 3), dtype=np.uint8)
    muda = [amplia(muda[..., k]) for k in range(3)]
    base = [amplia(f[..., k]) for k in range(3)]
    um_g, lixo_g = amplia(um), np.clip(amplia(lixo), 0, 1)
    for y in range(0, H, 64):
        s = slice(y, min(H, y + 64))
        det = tom(quadro[s].astype(np.float32) / 255)
        for k in range(3):
            g = base[k][s] + (det[..., k] + muda[k][s] - base[k][s]) * lixo_g[s]
            fim[s, :, k] = np.clip(np.clip(g, 0, 1) * um_g[s], 0, 1) * 255 + 0.5
    junto = Image.new('RGB', (W, H + MH))
    junto.paste(Image.fromarray(fim), (0, 0))
    junto.paste(Image.fromarray((np.clip(um, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGB'), (0, H))
    return junto


def cabelo(p, m, t, ux, uy):
    """Limpa os quadradinhos que a compressão do clipe deixou no cabelo escuro, à direita e longe dos olhos."""
    if t < 7:
        return p
    luz = p @ np.array([0.3, 0.5, 0.2], dtype=np.float32)
    escuro = (1 - suave(0.105, 0.13, luz)) * (1 - m)
    peso = borra(escuro, 6) + 1e-3
    liso = np.stack([borra(p[..., k] * escuro, 6) / peso for k in range(3)], axis=-1)
    cor = (liso @ np.array([0.3, 0.5, 0.2], dtype=np.float32))[..., None] * np.array([1.16, 0.86, 0.98], dtype=np.float32)
    liso += (cor - liso) * 0.4
    fio = np.abs(luz - liso @ np.array([0.3, 0.5, 0.2], dtype=np.float32))  # um fio de verdade contrasta mais e fica
    quanto = escuro * (1 - suave(0.045, 0.09, fio)) * suave(0.6, 0.645, ux) * (1 - suave(0.54, 0.62, uy))
    return p + (liso - p) * borra(quanto, 1)[..., None]


def quadros(clipe, de, ate):
    """Lê os quadros de número de..ate (inclusive) do clipe, em sequência."""
    cmd = ['ffmpeg', '-v', 'error', '-threads', '3', '-ss', f'{(de - 0.5) / FPS:.3f}', '-i', clipe, '-frames:v', str(ate - de + 1),
           '-vf', f'scale={W}:{H}:in_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
    n = W * H * 3
    for i in range(de, ate + 1):
        buf = bytearray(n)
        mv, lido = memoryview(buf), 0
        while lido < n:
            k = p.stdout.readinto(mv[lido:])
            if not k:
                return
            lido += k
        yield i, np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    p.wait()


N0, N1 = round(INICIO * FPS), round(FIM * FPS)
nome = lambda pasta, n: os.path.join(pasta, f'{n:04d}.jpg')


def compoe(junto, x0, y0, lw, lh, w, h, esq, com_fundo):
    """A cena num recorte qualquer do clipe: a mesma conta que o site faz na placa de vídeo."""
    ux = (x0 + (np.arange(w, dtype=np.float32) + 0.5) / w * lw)[None, :]
    uy = (y0 + (np.arange(h, dtype=np.float32) + 0.5) / h * lh)[:, None]
    cx, cy = W // 2, H // 2
    cor = Image.new('RGB', (2 * W, 2 * H))
    cor.paste(junto.crop((0, 0, W, H)), (cx, cy))
    rec = Image.new('L', cor.size)
    rec.paste(junto.crop((0, H, MW, H + MH)).convert('L').resize((W, H), Image.BICUBIC), (cx, cy))
    caixa = (cx + x0 * W, cy + y0 * H, cx + (x0 + lw) * W, cy + (y0 + lh) * H)
    cor = np.asarray(cor.resize((w, h), Image.LANCZOS, box=caixa), dtype=np.float32) / 255
    a = np.asarray(rec.resize((w, h), Image.BICUBIC, box=caixa), dtype=np.float32) / 255
    a = a * suave(0, 0.05, ux) * suave(0, 0.03, 1 - ux)
    luz = suave(0, esq, ux) * suave(0, 0.08, 1 - ux)
    noite = np.array(AMEIXA, dtype=np.float32)
    cor = np.minimum(cor, a[..., None])
    cor = noite * a[..., None] + (cor - noite * a[..., None]) * luz[..., None]
    if com_fundo:
        foco = np.exp(-(((ux - 0.74) * 1.25) ** 2 + ((uy - 0.42) * 0.95) ** 2) * 4.2)[..., None]
        cor = cor + (noite + (np.array(FRAMBOESA, dtype=np.float32) - noite) * foco) * (1 - a[..., None])
        a = np.ones_like(a)
    v = suave(-0.02, 0.13, uy) * suave(0, 0.2, 1 - uy)
    cor = noite * (1 - v[..., None]) + cor * v[..., None]
    return cor, 1 - (1 - a) * v


def camera(u):
    us = [k[0] for k in CAMERA]
    t, x, y, z, esq = (curva(us, [k[n] for k in CAMERA])(u) for n in (1, 2, 3, 4, 5))
    lw, lh = 1 / z, (9 / 16) * PROP / z
    return t, x - lw / 2, y - lh / 2, lw, lh, esq


def oito(p):
    return np.clip(p * 255 + np.random.default_rng(3).random(p.shape[:2] + (1,), dtype=np.float32), 0, 255).astype(np.uint8)


def movimento(pasta):
    """Quanto a imagem inteira anda de um quadro para o outro, somado desde o começo, em frações do clipe:
    com isso o site funde dois quadros vizinhos já alinhados, sem imagem dupla."""
    jan = np.hanning(MH // 2)[:, None] * np.hanning(MW // 2)[None, :]
    antes, soma, saida = None, np.zeros(2), []
    for n in range(N0, N1 + 1):
        im = Image.open(nome(pasta, n))
        im.draft('L', (W // 2, (H + MH) // 2))
        g = np.asarray(im.convert('L').crop((0, 0, im.width, im.height * 2 // 3)).resize((MW // 2, MH // 2), Image.BOX), dtype=np.float32)
        g = np.fft.rfft2((g - g.mean()) * jan)
        if antes is not None:
            r = np.conj(antes) * g
            c = np.fft.irfft2(r / (np.abs(r) + 1e-3 * np.abs(r).max()), s=jan.shape)
            c = np.roll(c, (16, 16), (0, 1))[:33, :33]
            y, x = np.unravel_index(np.argmax(c), c.shape)
            y, x = min(max(y, 1), 31), min(max(x, 1), 31)
            sub = lambda a, b, d: 0 if abs(a - 2 * b + d) < 1e-9 else (a - d) / (2 * (a - 2 * b + d))
            soma = soma + [(x - 16 + sub(c[y, x - 1], c[y, x], c[y, x + 1])) / (MW // 2),
                           (y - 16 + sub(c[y - 1, x], c[y, x], c[y + 1, x])) / (MH // 2)]
        antes = g
        saida.append([round(float(v), 5) for v in soma])
    return saida


def video(pasta, crf, saida):
    """Seis faixas por quadro, sem CABAC e sem o filtro de blocos: pesa uns 20% a mais e abre seis vezes mais depressa,
    porque o navegador divide as faixas entre os núcleos. A diferença na imagem não se vê."""
    cor = 'in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int'
    filtro = (f'[0]split[a][b];[a]crop={W}:{H}:0:0,scale={VW}:{VH}:{cor},format=yuv420p[c];'
              f'[b]crop={MW}:{MH}:0:{H},scale={VW // 2}:{VH // 2}:{cor},pad={VW}:{VH // 2}:0:0:black,format=yuv420p[d];[c][d]vstack')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(N0), '-i', os.path.join(pasta, '%04d.jpg'),
                    '-filter_complex', filtro, '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-bf', '0', '-refs', '1', '-g', str(GRUPO), '-keyint_min', str(GRUPO),
                    '-sc_threshold', '0', '-x264-params', 'repeat-headers=1:aud=1:aq-mode=3:ipratio=1.25:slices=6:cabac=0:no-deblock=1',
                    '-f', 'h264', saida], check=True)


def cena(pasta, destino, crf):
    """O vídeo, quadro a quadro, em pacotes. p0 traz a abertura e o olhar; depois, os quadros inteiros da cena toda,
    cada vez mais próximos; por fim, as diferenças que completam os outros quadros."""
    bruto = os.path.join(destino, 'cena.h264')
    video(pasta, crf, bruto)
    marca = bytes.fromhex('0000000109')  # o começo de cada quadro
    with open(bruto, 'rb') as f:
        partes = [marca + p for p in f.read().split(marca)[1:]]
    os.remove(bruto)
    tot = N1 - N0 + 1
    assert len(partes) == tot, (len(partes), tot)
    grupos = range(0, tot, GRUPO)
    ordem = [list(range(24)) + list(range(grupos[-1], tot))]
    ordem += [list(grupos)[::passo] for passo in (4, 2, 1)]
    ordem.append(list(range(tot)))
    lotes, feitos, leve = [], set(), 0
    for k, camada in enumerate(ordem):
        lote, peso = [], 0
        for i in camada:
            if i in feitos:
                continue
            feitos.add(i)
            lote.append(i)
            peso += len(partes[i])
            if peso > 1_600_000 and k:
                lotes.append(lote)
                lote, peso = [], 0
        if lote:
            lotes.append(lote)
        if k == len(ordem) - 2:
            leve = len(lotes)  # até aqui estão todos os quadros inteiros: é o que basta numa rede lenta
    for velho in os.listdir(destino):
        if velho.startswith('p') and velho.endswith('.bin'):
            os.remove(os.path.join(destino, velho))
    for k, lote in enumerate(lotes):
        with open(os.path.join(destino, f'p{k}.bin'), 'wb') as f:
            f.write(b''.join(partes[i] for i in lote))
    sps = bytes.fromhex('00000167')
    perfil = partes[0][partes[0].index(sps) + 4:][:3].hex()
    indice = {
        'codec': f'avc1.{perfil}', 'w': VW, 'h': VH * 3 // 2, 'prop': round(PROP, 6), 'fps': FPS, 'inicio': INICIO, 'grupo': GRUPO,
        'leve': leve, 'camera': CAMERA, 'mov': movimento(pasta), 'tam': [len(p) for p in partes], 'pacotes': lotes,
    }
    with open(os.path.join(destino, 'cena.json'), 'w', newline='\n') as f:
        json.dump(indice, f, separators=(',', ':'))
    chaves = [len(partes[i]) for i in grupos]
    print(perfil, len(lotes), 'pacotes,', round(sum(map(len, partes)) / 1e6, 1), 'MB; quadro inteiro', sum(chaves) // len(chaves) // 1024,
          'KB; todos os inteiros', round(sum(chaves) / 1e6, 1), 'MB; leve', leve)


def movel(junto, t):
    """O enquadramento do celular, 3:4."""
    ts = [k[0] for k in CAMERA_MOVEL]
    x, y, lh = (curva(ts, [k[n] for k in CAMERA_MOVEL])(t) for n in (1, 2, 3))
    lw = lh / PROP * LM / AM
    return Image.fromarray(oito(compoe(junto, x - lw / 2, y - lh / 2, lw, lh, LM, AM, 0.02, True)[0]))


def laco(pasta, destino):
    """A cena vai do ombro ao olhar e volta sem emenda; perto das pontas os quadros duram mais, para ela frear antes de voltar."""
    lista = os.path.join(pasta, 'laco.txt')
    with open(lista, 'w', encoding='utf-8') as f:
        for i in list(range(N0, N1 + 1)) + list(range(N1 - 1, N0, -1)):
            ponta = max(0.0, 1 - min(i - N0, N1 - i) / 14)
            f.write(f"file '{i:04d}.png'\nduration {(1 + 1.5 * ponta ** 2) / FPS:.4f}\n")
    for saida, codec in (('cena-movel.mp4', ['libx264', '-preset', 'slow', '-crf', '27', '-g', '100']),
                         ('cena-movel-av1.mp4', ['libsvtav1', '-preset', '6', '-crf', '36', '-g', '125'])):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista,
                        '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', *codec,
                        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-fps_mode', 'vfr',
                        '-an', '-movflags', '+faststart', os.path.join(destino, saida)], check=True)


def capas(pasta, destino):
    """As imagens paradas: no computador, só a figura, com o fundo transparente; no celular, a cena pronta."""
    for quem, u in (('abertura', 0), ('olhar', 1)):
        t, x0, y0, lw, lh, esq = camera(u)
        junto = Image.open(nome(pasta, round(t * FPS)))
        cor, a = compoe(junto, x0, y0, lw, lh, 1920, 1080, esq, False)
        img = Image.fromarray(np.dstack([oito(cor / np.maximum(a, 1 / 255)[..., None]), (a * 255 + 0.5).astype(np.uint8)]), 'RGBA')
        img.save(os.path.join(destino, f'topo-{quem}.webp'), quality=82, alpha_quality=90, method=4)
        movel(junto, t).save(os.path.join(destino, f'topo-{quem}-movel.webp'), quality=82, method=4)


def main():
    acao, a, b, *resto = sys.argv[1:]
    os.makedirs(b, exist_ok=True)
    k, n = (int(x) for x in (resto[0] if resto and '/' in resto[0] else '1/1').split('/'))
    if acao == 'quadros':
        tot = N1 - N0 + 1
        faltam = [x for x in range(N0 + tot * (k - 1) // n, N0 + tot * k // n) if not os.path.exists(nome(b, x))]
        for i, q in quadros(a, faltam[0], faltam[-1]) if faltam else ():
            if i in faltam:  # retoma de onde parou
                recorta(q, i / FPS).save(nome(b, i) + '.tmp', 'JPEG', quality=96, subsampling=0)
                os.replace(nome(b, i) + '.tmp', nome(b, i))
                print(i, end=' ', flush=True)
    elif acao == 'cena':
        cena(a, b, resto[0] if resto else 20)
    elif acao == 'movel':
        for i in range(N0 + k - 1, N1 + 1, n):
            movel(Image.open(nome(a, i)), i / FPS).save(os.path.join(b, f'{i:04d}.png'), compress_level=1)
    elif acao == 'laco':
        laco(a, b)
    elif acao == 'capas':
        capas(a, b)


if __name__ == '__main__':
    main()
