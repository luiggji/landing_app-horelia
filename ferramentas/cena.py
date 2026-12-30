"""Monta a cena do topo: a faixa de luz, a piscada e o olhar, numa tomada só.

    python ferramentas/cena.py quadros <pasta> [k/n]     emenda os dois ensaios; com 1/3, 2/3 e 3/3, em três processos
    python ferramentas/cena.py cena    <pasta> <destino> pacotes do vídeo, índice cena.json e imagens paradas
    python ferramentas/cena.py celular <pasta> <destino> o vídeo do celular, que vai e volta, e as imagens dele
    python ferramentas/cena.py prova   <pasta> <imagem> <u,u,...>   como a tela fica em alguns pontos da rolagem

Na <pasta> ficam faixa/ (de faixa.py) e olhar/ (de topo.py). Precisa de ffmpeg no PATH, numpy e Pillow.

Tudo mora numa tela virtual, a do ensaio do olhar (de 0 a 1 nos dois lados). O ensaio da faixa de luz entra nela S vezes
maior, para as pálpebras caírem no mesmo lugar. Cada quadro do filme guarda só a janela que a câmera vê naquele ponto,
então a imagem é nítida de longe e de perto. A câmera e a luz abaixo são a única fonte: o site as lê do cena.json.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

import topo

W, H, MW, MH, FPS = 2048, 1080, 1024, 540, 25
topo.W, topo.H, topo.MW, topo.MH = W, H, MW, MH
suave, curva, PROP = topo.suave, topo.curva, 4096 / 2160
S = 1.42
PB, PA = (881 / 2048, 360 / 1080), (909 / 2048, 348 / 1080)
PASTA = ['video']
dentro = lambda *p: os.path.join(PASTA[0], *p)
LIM_A = (0.0, 0.0, 1.0, 1.0)
LIM_B = (PA[0] - S * PB[0], PA[1] - S * PB[1], PA[0] + S * (1 - PB[0]), PA[1] + S * (1 - PB[1]))
NOITE, FRAM = np.array(topo.AMEIXA, np.float32), np.array(topo.FRAMBOESA, np.float32)

# o filme: (ensaio, quadro do primeiro, quadro do segundo, mistura, quanto a luz já fechou, quanto a faixa já abriu)
FILME = [('b', n, 0, 0, 0, 0) for n in list(range(0, 140)) + list(range(140, 186, 2))]
FILME += [('b', n, 0, 0, float(suave(184, 197, n)), 0) for n in range(186, 198)]
N_FECHA = len(FILME)
FILME += [('ab', 198 + k // 2, 293 + (k + 1) // 2, float(suave(-0.5, 7.5, k)), 1, 0) for k in range(8)]
N_ABRE = len(FILME)
FILME += [('a', 0, n, 1, 0, float(suave(296, 319, n))) for n in range(298, 361)]
N = len(FILME)

# [rolagem, instante do filme, centro x, centro y, aproximação, sombra da esquerda]
q = lambda n: round(n / FPS, 4)
CAMERA = [
    [0, 0, 0.172, 0.415, 0.62, 0.02],
    [0.22, q(58), 0.235, 0.33, 0.68, 0.02],
    [0.4, q(132), 0.343, 0.398, 0.8, 0.02],
    [0.48, q(161), 0.356, 0.4, 0.89, 0.02],
    [0.54, q(N_FECHA), 0.346, 0.402, 0.94, 0.02],
    [0.58, q(N_ABRE), 0.343, 0.401, 0.95, 0.02],
    [0.71, q(N_ABRE + 21), 0.315, 0.436, 0.93, 0.04],
    [1, q(N - 1), 0.239, 0.462, 0.87, 0.05],
]
# a luz do estúdio, atrás dela: [rolagem, x e y na tela, tamanho, força]
LUZ = [
    [0, 0.84, 0.5, 1.8, 1], [0.22, 0.8, 0.48, 2.0, 1], [0.40, 0.76, 0.46, 2.2, 1], [0.455, 0.75, 0.46, 2.25, 0.97],
    [0.54, 0.77, 0.46, 2.25, 0.05], [0.58, 0.8, 0.46, 2.25, 0.05], [0.72, 0.87, 0.47, 2.1, 1], [1, 0.93, 0.47, 1.9, 1],
]
MARGEM = 1.08
REVELA = 1.1  # o olhar um pouco mais claro, a imagem toda por igual


def camera(u):
    us = [k[0] for k in CAMERA]
    t, x, y, z, esq = (curva(us, [k[n] for k in CAMERA])(u) for n in (1, 2, 3, 4, 5))
    lw, lh = 1 / z, (9 / 16) * PROP / z
    return t, x - lw / 2, y - lh / 2, lw, lh, esq


US = np.linspace(0, 1, 2001)
TS = np.array([camera(u)[0] for u in US])


def janela(i):
    """O pedaço da tela virtual que o quadro i guarda."""
    if FILME[i][0] != 'b':
        return (0.0, 0.0, 1.0, 1.0)
    _, x, y, lw, lh, _ = camera(float(US[int(np.argmin(np.abs(TS - i / FPS)))]))
    lado = lh * MARGEM
    return tuple(round(v, 5) for v in (x + lw / 2 - lado / 2, y + lh / 2 - lado / 2, lado, lado))


def limites(i):
    m = FILME[i][3]
    return tuple(round(b + (a - b) * m, 5) for a, b in zip(LIM_A, LIM_B))


def abre(ensaio, n):
    """A figura com a cor já multiplicada pelo recorte, e o recorte, no tamanho em que foi guardada."""
    im = Image.open(topo.nome(dentro('olhar' if ensaio == 'a' else 'faixa'), n)).convert('RGB')
    w, h = im.width, im.height * 2 // 3
    return im.crop((0, 0, w, h)), im.crop((0, h, w // 2, h + h // 2)).convert('L')


def recorte(im, ensaio, jan, tam, modo=Image.BICUBIC):
    """Leva o ensaio para a tela virtual e devolve só a janela, já no tamanho pedido."""
    w, h = im.size
    s, pb = (S, PB) if ensaio == 'b' else (1, PA)
    x0, y0 = [(jan[k] - PA[k]) / s + pb[k] for k in (0, 1)]
    ex, ey = jan[2] / s * w / tam[0], jan[3] / s * h / tam[1]
    if ex > 1.05:  # vai diminuir: primeiro tira o que não cabe, para não serrilhar
        f = 1 / ex
        im = im.resize((max(1, round(w * f)), max(1, round(h * f))), Image.LANCZOS)
        return recorte(im, ensaio, jan, tam, modo)
    return im.transform(tam, Image.AFFINE, (ex, 0, x0 * w, 0, ey, y0 * h), modo)


def faixa(jan, tam, aberta, orelha=False):
    """A faixa de luz na tela virtual, em pixels do ensaio do olhar: 1 dentro, 0 fora."""
    x = ((np.arange(tam[0], dtype=np.float32) + 0.5) / tam[0] * jan[2] + jan[0])[None, :] * 2048
    y = ((np.arange(tam[1], dtype=np.float32) + 0.5) / tam[1] * jan[3] + jan[1])[:, None] * 1080
    y = y - (x - 909) * 0.035
    g = float(aberta) ** 1.25
    cima, baixo, direita = 208 - 620 * g, 420 + 980 * g, 1390 + 1100 * g
    mole = 1 + 3.2 * g
    m = suave(cima - 60 * mole, cima + 50 * mole, y) * (1 - suave(baixo - 60 * mole, baixo + 70 * mole, y))
    if orelha:  # a orelha da esquerda, atrás do rosto, não recebe a faixa
        m = m * suave(462 - 700 * g, 560 - 700 * g, x)
    return m * (1 - suave(direita - 170 * mole, direita + 60 * mole, x))


def sem_azul(c):
    """O reflexo azul do estúdio, na sombra do pescoço e da mandíbula, se desfaz na sombra da pele. A sombra
    lilás dos olhos tem bem menos verde do que vermelho e fica como é."""
    r = np.maximum(c[..., 0], 0.02)
    luz = c @ np.array([0.3, 0.5, 0.2], np.float32)
    frio = suave(1.0, 1.14, c[..., 2] / r) * suave(0.76, 0.86, c[..., 1] / r) * (1 - suave(0.3, 0.4, luz)) * suave(0.03, 0.08, luz)
    frio = topo.borra(frio, 2)[..., None]
    return c + (luz[..., None] * np.array([1.2, 0.82, 0.94], np.float32) - c) * frio


def quadro(i):
    tipo, nb, na, mistura, fecha, aberta = FILME[i]
    jan, tam, tm = janela(i), (W, H), (MW, MH)
    partes = []
    for ensaio, n in (('b', nb), ('a', na)):
        if ensaio not in tipo:
            continue
        cor, rec = abre(ensaio, n)
        if ensaio == 'a' and tipo == 'a' and aberta >= 1:
            return cor.point(lambda v: min(255, round(v * REVELA))), rec
        c = np.asarray(recorte(cor, ensaio, jan, tam), np.float32) / 255
        r = np.asarray(recorte(rec, ensaio, jan, tm), np.float32) / 255
        rg = np.asarray(Image.fromarray(r).resize(tam, Image.BICUBIC), np.float32)[..., None]
        noite = NOITE * rg
        if ensaio == 'b':
            m = faixa(jan, tam, 0)[..., None]
            k = 1 - fecha * (1 - m) * 0.94
            c = np.minimum(sem_azul(c), rg)
        else:
            m = faixa(jan, tam, aberta, True)[..., None]
            c = np.minimum(c * REVELA, rg)
            claro = 1 - float(suave(0.0, 0.34, aberta))  # a força da faixa some antes de os olhos se abrirem
            forte = np.power(np.clip(c, 0, 1), 0.8) * np.array([1.66, 1.46, 1.27], np.float32)
            forte = forte * 1.16 / (1 + 0.3 * forte)  # o alto do nariz não estoura
            c = c + (np.minimum(forte, rg) - c) * claro * m
            piso = 0.06 + 0.94 * float(suave(0.5, 1, aberta))
            k = piso + (1 - piso) * m
        c = noite + (c - noite) * k
        partes.append((c, r))
    if len(partes) == 2:
        (cb, rb), (ca, ra) = partes
        c, r = cb + (ca - cb) * mistura, rb + (ra - rb) * mistura
    else:
        c, r = partes[0]
    ruido = np.random.default_rng(i).random((H, W, 1), dtype=np.float32)
    return (Image.fromarray(np.clip(c * 255 + ruido, 0, 255).astype(np.uint8)), Image.fromarray(np.clip(r * 255 + 0.5, 0, 255).astype(np.uint8)))


def pronto(i):
    """O quadro já montado, se houver."""
    arq = topo.nome(dentro('filme'), i)
    if not os.path.exists(arq):
        return quadro(i)
    im = Image.open(arq).convert('RGB')
    return im.crop((0, 0, W, H)), im.crop((0, H, MW, H + MH)).convert('L')


def compoe(i, u, w=1280, h=720, com_fundo=True, vista=None):
    """A mesma conta da placa de vídeo do site."""
    _, x0, y0, lw, lh, esq = camera(u)
    if vista:
        x0, y0, lw, lh = vista
    cor, rec = pronto(i)
    jan, lim = janela(i), limites(i)
    caixa = lambda im: (im.width / w * lw / jan[2], 0, (x0 - jan[0]) / jan[2] * im.width, 0, im.height / h * lh / jan[3], (y0 - jan[1]) / jan[3] * im.height)
    def pega(im, modo):
        r = im.width / w * lw / jan[2]
        if r > 1.05:
            im = im.resize((round(im.width / r), round(im.height / r)), Image.LANCZOS)
        return np.asarray(im.transform((w, h), Image.AFFINE, caixa(im), modo), np.float32) / 255
    c, a = pega(cor, Image.BICUBIC), pega(rec.convert('L'), Image.BICUBIC)
    ux = ((x0 + (np.arange(w, dtype=np.float32) + 0.5) / w * lw) - lim[0])[None, :] / (lim[2] - lim[0])
    uy = ((y0 + (np.arange(h, dtype=np.float32) + 0.5) / h * lh) - lim[1])[:, None] / (lim[3] - lim[1])
    a = a * suave(0, 0.05, ux) * suave(0, 0.03, 1 - ux)
    c = np.minimum(c, a[..., None])
    c = NOITE * a[..., None] + (c - NOITE * a[..., None]) * (suave(0, esq, ux) * suave(0, 0.08, 1 - ux))[..., None]
    # o ensaio corta o alto da cabeça: ela some na sombra antes dessa linha, e a luz do estúdio cai bem mais devagar
    v = suave(0, 0.18, uy) * suave(0, 0.14, 1 - uy)
    vl = suave(0, 0.4, uy) * suave(-0.02, 0.2, 1 - uy)
    if com_fundo:
        us = [k[0] for k in LUZ]
        lx, ly, tam, forca = (curva(us, [k[n] for k in LUZ])(u) for n in (1, 2, 3, 4))
        largo = h * 16 / 9  # a luz tem o tamanho da tela larga, também no celular
        if vista:
            lx, ly = 0.5 + (lx - 0.5) * 0.34, ly - 0.02
        X, Y = np.meshgrid((np.arange(w, dtype=np.float32) + 0.5 - lx * w) / largo, (np.arange(h, dtype=np.float32) + 0.5 - ly * h) / largo)
        if vista:
            tam *= 0.8
        d = np.sqrt((X / (0.45 * tam)) ** 2 + (Y / (0.312 * tam)) ** 2)
        g = np.interp(d, [0, .13, .26, .39, .52, .65, .78, 1], [1, .914, .698, .445, .237, .105, .039, 0]).astype(np.float32) * forca
        luz = NOITE + (FRAM - NOITE) * (g * vl)[..., None]
        return NOITE * (a * (1 - v))[..., None] + c * v[..., None] + luz * (1 - a[..., None]), np.ones_like(a)
    return NOITE * (a * (1 - v) + (1 - a) * (1 - vl))[..., None] + c * v[..., None], 1 - (1 - a) * vl


# no celular a cena toca sozinha, em pé: [quadro do filme, centro x, centro y, altura vista]
CAMERA_MOVEL = [[0, 0.515, 0.346, 1.46], [70, 0.51, 0.275, 1.34], [140, 0.475, 0.378, 1.16], [N_FECHA, 0.448, 0.395, 1.04],
                [N_ABRE, 0.443, 0.395, 1.04], [N_ABRE + 24, 0.435, 0.434, 1.1], [N - 1, 0.405, 0.451, 1.16]]
LM, AM = 864, 1152


def movel(i):
    ks = [k[0] for k in CAMERA_MOVEL]
    x, y, lh = (curva(ks, [k[n] for k in CAMERA_MOVEL])(i) for n in (1, 2, 3))
    lw = lh / PROP * LM / AM
    u = float(US[int(np.argmin(np.abs(TS - i / FPS)))])
    return Image.fromarray(topo.oito(compoe(i, u, LM, AM, True, (x - lw / 2, y - lh / 2, lw, lh))[0]))


def movimento():
    """Quanto a imagem anda de um quadro ao outro, na tela virtual: medido em cada ensaio e somado."""
    medido = {}
    for tipo, ensaio, pasta in (('b', 1, 'faixa'), ('a', 2, 'olhar')):
        ns = [f[ensaio] for f in FILME if f[0] == tipo]
        topo.N0, topo.N1 = min(ns), max(ns)
        medido[tipo] = (min(ns), topo.movimento(dentro(pasta)))
    topo.N0, topo.N1 = 0, N - 1
    pos, saida, antes = np.zeros(2), [], None
    for tipo, nb, na, *_ in FILME:
        agora = None
        if tipo in medido:
            de, soma = medido[tipo]
            agora = np.array(soma[(nb if tipo == 'b' else na) - de]) * (S if tipo == 'b' else 1)
        if antes is not None and agora is not None and antes[0] == tipo:
            pos = pos + agora - antes[1]
        antes = (tipo, agora)
        saida.append([round(float(v), 5) for v in pos])
    return saida


def main():
    acao, PASTA[0], *resto = sys.argv[1:]
    filme, celular = dentro('filme'), dentro('celular')
    if acao == 'prova':
        us = [float(v) for v in resto[1].split(',')]
        out = Image.new('RGB', (1280, 720 * len(us)))
        for k, u in enumerate(us):
            c, _ = compoe(min(N - 1, round(camera(u)[0] * FPS)), u)
            out.paste(Image.fromarray(topo.oito(c)), (0, 720 * k))
        out.save(resto[0], quality=92)
    elif acao == 'quadros':
        os.makedirs(filme, exist_ok=True)
        k, n = (int(x) for x in (resto[0] if resto else '1/1').split('/'))
        for i in range(k - 1, N, n):
            cor, rec = quadro(i)
            junto = Image.new('RGB', (W, H + MH))
            junto.paste(cor if cor.size == (W, H) else cor.resize((W, H), Image.LANCZOS), (0, 0))
            junto.paste(rec if rec.size == (MW, MH) else rec.resize((MW, MH), Image.BOX), (0, H))
            junto.save(topo.nome(filme, i), quality=97, subsampling=0)
    elif acao == 'cena':
        destino = os.path.join(resto[0], 'cena')
        os.makedirs(destino, exist_ok=True)
        soma = movimento()
        topo.N0, topo.N1, topo.INICIO, topo.FIM, topo.CAMERA = 0, N - 1, 0, q(N - 1), CAMERA
        topo.movimento = lambda pasta: soma
        topo.cena(filme, destino, 20)
        ficha = os.path.join(destino, 'cena.json')
        with open(ficha, encoding='utf-8') as f:
            indice = json.load(f)
        indice.update(luz=LUZ, jan=[janela(i) for i in range(N)], lim=[limites(i) for i in range(N)])
        with open(ficha, 'w', newline='\n') as f:
            json.dump(indice, f, separators=(',', ':'))
        for quem, i, u in (('abertura', 0, 0), ('olhar', N - 1, 1)):  # só a figura, com o fundo transparente
            c, a = compoe(i, u, 1920, 1080, False)
            img = np.dstack([topo.oito(c / np.maximum(a, 1 / 255)[..., None]), (a * 255 + 0.5).astype(np.uint8)])
            Image.fromarray(img, 'RGBA').save(os.path.join(resto[0], f'topo-{quem}.webp'), quality=84, alpha_quality=92, method=4)
    elif acao == 'celular':
        os.makedirs(celular, exist_ok=True)
        for i in range(N):
            movel(i).save(os.path.join(celular, f'{i:04d}.png'), compress_level=1)
        topo.N0, topo.N1 = 0, N - 1
        topo.laco(celular, resto[0])
        for quem, i in (('abertura', 0), ('olhar', N - 1)):
            movel(i).save(os.path.join(resto[0], f'topo-{quem}-movel.webp'), quality=84, method=4)


if __name__ == '__main__':
    main()
