"""Gera a cena do topo do site a partir do clipe original em 4K.

O clipe não fica no repositório (42 MB). Origem: Pexels, vídeo 6652324, versão 4096 x 2160.

    python ferramentas/topo.py prova   <clipe> <pasta>    fotos de conferência, em poucos segundos
    python ferramentas/topo.py quadros <clipe> <pasta>    as fotos do computador; com 1/3, 2/3 e 3/3 no fim, em três
                                                          processos ao mesmo tempo; se parar, retoma de onde estava
    python ferramentas/topo.py movel   <fotos> <pasta>    os quadros do celular, recortados das fotos, para virar vídeo
    python ferramentas/topo.py pacotes <pasta> <destino>  junta as fotos em pacotes, com o índice cena.json
    python ferramentas/topo.py capas   <clipe> <destino>  as imagens paradas (abertura e olhar)

Precisa de ffmpeg no PATH, numpy e Pillow. A câmera abaixo é a única fonte: o site a lê do cena.json.
"""
import io
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PROP = 4096 / 2160
LARG, ALT, FPS = 2560, 1350, 25  # tamanho em que o clipe é lido: ainda sobra detalhe para a foto final
INICIO, FIM = 0.4, 14.4

# [ponto da rolagem, instante do clipe, centro x, centro y, aproximação]
CAMERA = [
    [0, 0.4, 0.405, 0.44, 1.27],
    [0.26, 5, 0.42, 0.46, 1.36],
    [0.46, 9.2, 0.45, 0.47, 1.4],
    [0.6, 11.7, 0.45, 0.47, 1.3],
    [0.74, 12.9, 0.42, 0.49, 1.22],
    [1, 14.4, 0.292, 0.5, 1.13],
]
# no celular, o centro do recorte 3:4, tirado de dentro da foto do computador: [instante, centro x no clipe]
CENTRO_MOVEL = [[0.4, 0.42], [9.2, 0.42], [11.7, 0.40], [14.4, 0.39]]
QW, QH = 1600, 900          # tamanho de cada foto do computador
FOLGA = 0.03                # sobra em volta do que a câmera vê, para ela andar entre duas fotos
QUALIDADE = 74
EMBALO = (0.5, 0.6)         # quanto o tempo passeia, em segundos, com a página parada no começo e no fim (SWAY no site.js)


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


US = [k[0] for k in CAMERA]
tempo, cen_x, cen_y, aprox = (curva(US, [k[n] for k in CAMERA]) for n in (1, 2, 3, 4))


def ponto(t):
    """O ponto da rolagem em que o clipe está no instante t (o inverso de tempo)."""
    a, b = 0.0, 1.0
    for _ in range(40):
        m = (a + b) / 2
        if tempo(m) < t:
            a = m
        else:
            b = m
    return (a + b) / 2


def visto(u):
    """O que a câmera vê no ponto u, em frações do quadro: x, y, largura, altura."""
    z = aprox(u)
    w, h = 1 / z, (9 / 16) * PROP / z
    return cen_x(u) - w / 2, min(max(cen_y(u) - h / 2, 0.0), 1 - h), w, h


def janela(t):
    """O recorte guardado na foto do instante t: o que a câmera vê perto dele, com folga."""
    passo = 1.5 / FPS
    rs = [visto(ponto(min(FIM, max(INICIO, s)))) for s in (t - passo, t, t + passo)]
    # parada numa ponta, a cena vai e volta de leve no tempo: as fotos vizinhas cobrem o enquadramento da ponta
    if t < INICIO + EMBALO[0] + passo:
        rs.append(visto(0))
    if t > FIM - EMBALO[1] - passo:
        rs.append(visto(1))
    x0, y0 = min(r[0] for r in rs), min(r[1] for r in rs)
    x1, y1 = max(r[0] + r[2] for r in rs), max(r[1] + r[3] for r in rs)
    w = max(x1 - x0, (y1 - y0) / ((9 / 16) * PROP)) * (1 + 2 * FOLGA)
    h = min(1.0, w * (9 / 16) * PROP)
    w = h / ((9 / 16) * PROP)
    x = (x0 + x1) / 2 - w / 2
    y = min(max((y0 + y1) / 2 - h / 2, 0.0), 1 - h)
    return x, y, w, h


def recorte_movel(img, t):
    """O enquadramento do celular: a altura toda da foto, com a boca e os olhos no centro."""
    x, _, w, _ = janela(t)
    larg = QH * 3 // 4
    cx = (curva([k[0] for k in CENTRO_MOVEL], [k[1] for k in CENTRO_MOVEL])(t) - x) / w * QW
    x0 = min(max(cx - larg / 2, 0), QW - larg)
    return img.resize((larg - larg % 2, QH), Image.BICUBIC, box=(x0, 0, x0 + larg, QH))


def suave(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


POT = np.power(np.arange(1024, dtype=np.float32) / 1023, 0.8)


def borra(x, raio):
    """Desfoque barato: reduz, borra e amplia (x entre 0 e 1)."""
    h, w = x.shape
    k = max(1, int(raio // 6))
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


def revela(quadro, t, jan, w, h):
    """Recorta e dá as cores da marca: o fundo azul do estúdio vira um foco framboesa que escurece até
    a ameixa, a beirada da pele recebe essa mesma luz no lugar do azul, e a pele só esquenta um pouco.
    Nada no rosto é redesenhado."""
    x0, y0, jw, jh = jan
    ah, al = quadro.shape[:2]
    sobra = 0
    if x0 < 0:
        sobra = int(math.ceil(-x0 * al)) + 2
        quadro = np.concatenate([np.repeat(quadro[:, :1], sobra, axis=1), quadro], axis=1)
    cx0, cy0 = x0 * al + sobra, y0 * ah
    img = Image.fromarray(quadro).resize((w, h), Image.LANCZOS, box=(
        max(0, cx0), max(0, cy0), min(quadro.shape[1], cx0 + jw * al), min(ah, cy0 + jh * ah)))
    c8 = np.asarray(img)
    ux = (x0 + (np.arange(w, dtype=np.float32) + 0.5) / w * jw)[None, :]
    uy = (y0 + (np.arange(h, dtype=np.float32) + 0.5) / h * jh)[:, None]
    esc = w / 1600 * 0.8 / jw  # tamanhos em pontos, iguais em qualquer aproximação
    # a conta anda em faixas baixas: cabe na memória rápida do processador e fica várias vezes mais ligeira
    faixas = [slice(y, min(h, y + 60)) for y in range(0, h, 60)]
    plano = lambda: np.empty((h, w), dtype=np.float32)

    # 1. onde é fundo com certeza
    azul, certo = plano(), plano()
    for f in faixas:
        azul[f] = (c8[f][..., 2].astype(np.float32) - c8[f][..., 0]) / 255
    e = 1 - suave(0.03, 0.16, ux)
    r = max(2, round(11 * esc))
    larga = np.pad(azul, r, mode='edge')
    volta = [(round(math.cos(i * math.pi / 4) * r), round(math.sin(i * math.pi / 4) * r)) for i in range(8)]
    for f in faixas:
        # um ponto azul cercado de pele é brilho de maquiagem, não é fundo
        v = sum(larga[r + dy + f.start:r + dy + f.stop, r + dx:r + dx + w] for dx, dy in volta) / 8
        certo[f] = suave(0, 1, (azul[f] - (0.12 - 0.10 * e)) / (0.10 - 0.03 * e)) * suave(0.01, 0.08, v)
    if t > 5:
        certo[:, ux[0] < 0.004] = 1  # além da borda do clipe só existe fundo
    certo *= ligado_a_borda(certo)

    # 2. a borda: quanto do azul do fundo entra em cada ponto, para o contorno ficar macio como na câmera.
    #    A cor da pele na borda vem de dentro dela, sem o azul misturado
    peso = borra(certo, 26 * esc) + 1e-3
    dif = borra(np.maximum(azul, 0) * certo, 26 * esc)
    p7, p4 = borra(certo, 7 * esc), borra(certo, 4 * esc)
    m = plano()
    for f in faixas:
        d = np.maximum(dif[f] / peso[f], 0.05)
        x = np.clip((azul[f] - 0.05) / np.maximum(d * 0.9 - 0.05, 0.03), 0, 1) * np.clip((p7[f] - 0.03) * 6, 0, 1)
        m[f] = np.maximum(x, certo[f] * np.clip(p4[f] * 1.6 - 0.6, 0, 1))
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9)), dtype=np.float32) / 255
    dentro = np.clip(1 - borra(np.clip(m * 4, 0, 1), 2.5 * esc) * 1.5, 0, 1)
    pd = borra(dentro, 9 * esc) + 1e-3
    miolo = [borra(c8[..., k] * dentro / 255, 9 * esc) for k in range(3)]
    pele, frio = np.empty((h, w, 3), dtype=np.float32), plano()
    for f in faixas:
        troca = (suave(0.02, 0.22, m[f]) * np.clip(pd[f] * 12, 0, 1))[..., None]
        p = c8[f].astype(np.float32) / 255
        p += (np.stack([miolo[k][f] / pd[f] for k in range(3)], axis=-1) - p) * troca
        np.clip(p, 0, 1, out=p)
        r1 = np.maximum(p[..., 0], 0.02)
        # o reflexo frio do estúdio (verde e azul tão fortes quanto o vermelho), menos nos pontos claros
        fr = suave(0.86, 1.04, (p[..., 1] + p[..., 2]) / (r1 * 2)) * (1 - suave(0.42, 0.62, p[..., 1]))
        verde = suave(1.0, 1.14, p[..., 1] / r1)  # o brilho verde vira dourado
        if t > 9:  # com os olhos na imagem, nada disso chega perto deles
            rosto = np.maximum(suave(0.46, 0.60, uy[f]), suave(0.60, 0.645, ux))
            fr, verde = fr * rosto, verde * rosto
        ouro = (p @ np.array([0.3, 0.4, 0.3], dtype=np.float32))[..., None] * np.array([1.2, 0.98, 0.8], dtype=np.float32)
        p += (ouro - p) * verde[..., None]
        pele[f], frio[f] = np.clip(p, 0, 1), fr
    frio = borra(frio, 3 * esc)
    beirada = borra(certo, 34 * esc)

    # 3. a cor final: a pele um pouco mais clara e quente, com a luz do novo fundo na beirada e no lugar do reflexo frio
    fim = np.empty((h, w, 3), dtype=np.uint8)
    for f in faixas:
        p = POT[(pele[f] * 1023).astype(np.int32)] * np.array([1.26, 1.04, 1.0], dtype=np.float32)
        p[..., 2] = np.minimum(p[..., 2], p[..., 0] * 0.94)
        foco = np.exp(-(((ux - 0.74) * 1.25) ** 2 + ((uy[f] - 0.42) * 0.95) ** 2) * 4.2)
        banha = np.maximum(np.clip(beirada[f] * 2.2, 0, 1) * (0.2 + 0.8 * foco) * 0.65, frio[f] * 0.9)[..., None]
        luz = (p @ np.array([0.3, 0.5, 0.2], dtype=np.float32))[..., None]
        p += (luz * np.array([1.31, 0.86, 0.89], dtype=np.float32) - p) * banha
        ameixa, framboesa = np.array([0.085, 0.02, 0.05], dtype=np.float32), np.array([0.66, 0.17, 0.32], dtype=np.float32)
        p += (ameixa + (framboesa - ameixa) * foco[..., None] - p) * m[f][..., None]
        p += (RUIDO[f, :w, None] - 0.5) * 0.006  # um grão mínimo dissolve os degraus do degradê
        fim[f] = np.clip(p, 0, 1) * 255 + 0.5
    return cabelo(Image.fromarray(fim), t, jan)


def cabelo(img, t, jan):
    """Limpa os quadradinhos que a compressão do clipe deixou no cabelo escuro, à direita e longe dos olhos."""
    if t < 7:
        return img
    w, h = img.size
    x0, y0, jw, jh = jan
    de = int(max(0, min(w, (0.6 - x0) / jw * w)))
    ate = int(max(0, min(h, (0.62 - y0) / jh * h)))
    if w - de < 8 or ate < 8:
        return img
    p = np.asarray(img.crop((de, 0, w, ate)), dtype=np.float32) / 255
    ux = (x0 + (np.arange(de, w, dtype=np.float32) + 0.5) / w * jw)[None, :]
    uy = (y0 + (np.arange(ate, dtype=np.float32) + 0.5) / h * jh)[:, None]
    luz = p @ np.array([0.3, 0.5, 0.2], dtype=np.float32)
    escuro = 1 - suave(0.105, 0.13, luz)
    peso = borra(escuro, 9) + 1e-3
    liso = np.stack([borra(p[..., k] * escuro, 9) / peso for k in range(3)], axis=-1)
    tom = (liso @ np.array([0.3, 0.5, 0.2], dtype=np.float32))[..., None] * np.array([1.16, 0.86, 0.98], dtype=np.float32)
    liso += (tom - liso) * 0.4
    fio = np.abs(luz - liso @ np.array([0.3, 0.5, 0.2], dtype=np.float32))  # um fio de verdade contrasta mais e fica
    quanto = escuro * (1 - suave(0.045, 0.09, fio)) * suave(0.6, 0.645, ux) * (1 - suave(0.54, 0.62, uy))
    quanto = borra(quanto, 1.5)
    p += (liso + (RUIDO[:ate, :w - de, None] - 0.5) * 0.012 - p) * quanto[..., None]
    img.paste(Image.fromarray((np.clip(p, 0, 1) * 255 + 0.5).astype(np.uint8)), (de, 0))
    return img


RUIDO = np.random.default_rng(7).random((1200, 2000), dtype=np.float32)


def quadros(clipe, de, ate):
    """Lê os quadros de número de..ate (inclusive) do clipe, em sequência."""
    cmd = ['ffmpeg', '-v', 'error', '-threads', '4', '-ss', f'{(de - 0.5) / FPS:.3f}', '-i', clipe, '-frames:v', str(ate - de + 1),
           '-vf', f'scale={LARG}:{ALT}:in_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
    n = LARG * ALT * 3
    for i in range(de, ate + 1):
        buf = bytearray(n)
        mv, lido = memoryview(buf), 0
        while lido < n:
            k = p.stdout.readinto(mv[lido:])
            if not k:
                return
            lido += k
        yield i, np.frombuffer(buf, np.uint8).reshape(ALT, LARG, 3)
    p.wait()


N0, N1 = round(INICIO * FPS), round(FIM * FPS)


def fatia(args):
    """'2/3' = a segunda de três partes, para rodar em processos separados."""
    k, n = (int(x) for x in (args[0] if args else '1/1').split('/'))
    tot = N1 - N0 + 1
    return N0 + tot * (k - 1) // n, N0 + tot * k // n - 1


def pacotes(pasta, destino):
    """p0 traz a abertura e a última foto; os seguintes, a cena toda cada vez mais fina."""
    os.makedirs(destino, exist_ok=True)
    ns = list(range(N0, N1 + 1))
    fotos = {}
    for i, n in enumerate(ns):
        arq = os.path.join(pasta, f'{n:04d}.jpg')
        if os.path.exists(arq):
            Image.open(arq).load()  # uma foto cortada no meio para aqui, e não no site
            with open(arq, 'rb') as f:
                fotos[i] = f.read()
    camadas = [list(range(24)) + [len(ns) - 1]] + [list(range(0, len(ns), passo)) for passo in (8, 4, 2, 1)]
    lotes, feitas, leve = [], set(), 0
    for k, camada in enumerate(camadas):
        lote, peso = [], 0
        for i in camada:
            if i in feitas or i not in fotos:
                continue
            feitas.add(i)
            lote.append(i)
            peso += len(fotos[i])
            if peso > 1_900_000:
                lotes.append(lote)
                lote, peso = [], 0
        if lote:
            lotes.append(lote)
        if k == 3:
            leve = len(lotes)  # até aqui há uma foto a cada duas: é o que basta numa rede lenta
    for velho in os.listdir(destino):
        if velho.startswith('p') and velho.endswith('.bin'):
            os.remove(os.path.join(destino, velho))
    for k, lote in enumerate(lotes):
        with open(os.path.join(destino, f'p{k}.bin'), 'wb') as f:
            f.write(b''.join(fotos[i] for i in lote))
    indice = {
        'prop': round(PROP, 6), 'fps': FPS, 'leve': leve, 'camera': CAMERA,
        'fotos': [[round(n / FPS, 3)] + [round(v, 5) for v in janela(n / FPS)] for n in ns],
        'pacotes': [{'f': lote, 's': [len(fotos[i]) for i in lote]} for lote in lotes],
    }
    with open(os.path.join(destino, 'cena.json'), 'w', newline='\n') as f:
        json.dump(indice, f, separators=(',', ':'))
    print(len(fotos), 'fotos,', len(lotes), 'pacotes,', round(sum(map(len, fotos.values())) / 1e6, 1), 'MB')
    if len(fotos) < len(ns):
        print('ATENÇÃO: faltam', len(ns) - len(fotos), 'fotos; isto serve só para teste')


def main():
    acao, a, b, *resto = sys.argv[1:]
    if acao == 'pacotes':
        return pacotes(a, b)
    os.makedirs(b, exist_ok=True)
    if acao == 'prova':
        for u in [float(x) for x in resto[0].split(',')]:
            n = round(tempo(u) * FPS)
            for _, q in quadros(a, n, n):
                ini = time.perf_counter()
                img = revela(q, n / FPS, janela(n / FPS), QW, QH)
                img.save(os.path.join(b, f'prova-{u:.2f}.jpg'), quality=QUALIDADE, optimize=True)
                gasto = time.perf_counter() - ini
                recorte_movel(img, n / FPS).save(os.path.join(b, f'movel-{u:.2f}.jpg'), quality=88)
                t = io.BytesIO()
                img.save(t, 'JPEG', quality=66, optimize=True)
                print(u, n, os.path.getsize(os.path.join(b, f'prova-{u:.2f}.jpg')) // 1024, 'KB; em 66:', len(t.getvalue()) // 1024, 'KB;', round(gasto, 2), 's', flush=True)
    elif acao == 'quadros':
        passo = int(resto[1]) if len(resto) > 1 else 1
        nome = lambda n: os.path.join(b, f'{n:04d}.jpg')
        de, ate = fatia(resto)
        faltam = [n for n in range(de, ate + 1) if (n - N0) % passo == 0 and not os.path.exists(nome(n))]
        for n, q in quadros(a, faltam[0], faltam[-1]) if faltam else ():
            if n in faltam:  # retoma de onde parou
                revela(q, n / FPS, janela(n / FPS), QW, QH).save(nome(n), quality=QUALIDADE, optimize=True)
                print(n, end=' ', flush=True)
    elif acao == 'movel':
        for n in range(N0, N1 + 1):
            recorte_movel(Image.open(os.path.join(a, f'{n:04d}.jpg')), n / FPS).save(os.path.join(b, f'{n:04d}.png'), compress_level=1)
    elif acao == 'capas':
        for nome, n in (('abertura', N0), ('olhar', N1)):
            for _, q in quadros(a, n, n):
                revela(q, n / FPS, visto(ponto(n / FPS)), QW, QH).save(os.path.join(b, f'topo-{nome}.webp'), quality=80, method=6)
                recorte_movel(revela(q, n / FPS, janela(n / FPS), QW, QH), n / FPS).save(os.path.join(b, f'topo-{nome}-movel.webp'), quality=80, method=6)


if __name__ == '__main__':
    main()
