"""Recorta o ensaio da faixa de luz, a primeira metade da cena do topo.

O clipe não fica no repositório. Origem: Pexels, vídeo 6652296, versão 4096 x 2160.

    python ferramentas/faixa.py <clipe> <pasta> [k/n]    um quadro por arquivo; com 1/3, 2/3 e 3/3 no fim, em três
                                                         processos ao mesmo tempo; se parar, retoma de onde estava

O estúdio é azul. O fundo sai, a sombra dela vai do azul para a ameixa e a beirada recebe a luz framboesa. O rosto não é
redesenhado. Cada quadro sai com a figura em cima, já multiplicada pelo recorte, e o recorte embaixo, na metade do tamanho.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import topo
from topo import borra, suave

W, H = 3072, 1620          # maior do que o do site: no meio da cena a câmera chega perto dos olhos
MW, MH = 1024, 540
LW, LH = MW // 2, MH // 2  # o fundo e a luz são lisos: as contas deles são feitas bem pequenas
ULTIMO = 204               # logo depois de os olhos se fecharem
FOCO, CLARAO = (0.6, 0.42), np.array([1.32, 0.74, 0.88], np.float32)
NUCA = 0.58                # dali para a direita, o que é azul é luz do estúdio, não maquiagem
LUZ = np.array([0.3, 0.5, 0.2], dtype=np.float32)
CLAREIA = np.power(np.arange(1024, dtype=np.float32) / 1023, 0.78).astype(np.float32)
clareia = lambda p: CLAREIA[(np.clip(p, 0, 1) * 1023).astype(np.int32)]
cores = lambda *v: np.array(v, np.float32)
eixos = lambda h, w: (((np.arange(w, dtype=np.float32) + 0.5) / w)[None, :], ((np.arange(h, dtype=np.float32) + 0.5) / h)[:, None])


def ligado(certo, abre):
    """O que se liga ao alto ou aos lados da imagem. Uma passagem estreita não conta: é por ela que a borda azulada da
    mandíbula se confundiria com o fundo."""
    h, w = certo.shape
    peq = Image.fromarray((certo * 255).astype(np.uint8)).resize((256, 135), Image.BOX).point(lambda v: 255 if v > 110 else 0)
    pw, ph = peq.size
    peq = ImageOps.expand(peq, 9, 255).filter(ImageFilter.MinFilter(2 * abre + 1)).crop((9, 9, 9 + pw, 9 + ph))
    px = peq.load()
    for x, y in [(x, 0) for x in range(pw)] + [(x, y) for y in range(ph) for x in (0, pw - 1)]:
        if px[x, y] == 255:
            ImageDraw.floodfill(peq, (x, y), 128)
    peq = peq.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(2 * abre + 3))
    return np.asarray(peq.resize((w, h), Image.BILINEAR), dtype=np.float32) / 255


def espalha(c, peso, raios):
    """A cor de onde há peso, levada para onde não há: do raio menor ao maior."""
    saida, falta = 0, np.ones(peso.shape, np.float32)
    for r in raios:
        p = borra(peso, r)
        media = np.stack([borra(c[..., k] * peso, r) for k in range(3)], axis=-1) / (p[..., None] + 1e-4)
        k = falta if r == raios[-1] else falta * np.clip(p * 14 - 0.15, 0, 1)
        saida, falta = saida + media * k[..., None], falta - k
    return saida


def estudio(c, semente):
    """O fundo do estúdio é um degradê liso: uma conta suave passa por ele inteiro, também por trás dela."""
    pw, ph = MW // 16, MH // 16
    y, x = np.mgrid[0:ph, 0:pw]
    x, y = ((x + 0.5) / pw * 2 - 1).ravel(), ((y + 0.5) / ph * 2 - 1).ravel()
    A = np.stack([x ** i * y ** j for i in range(6) for j in range(4) if i + j <= 5], axis=-1)
    menor = lambda v: np.asarray(Image.fromarray((v * 255).astype(np.uint8)).resize((pw, ph), Image.BOX), dtype=np.float64) / 255
    alvo, peso = menor(c).reshape(-1, 3), np.where(menor(semente).ravel() > 0.9, 1.0, 0.0)
    w = peso
    for _ in range(5):
        k = np.linalg.solve((A * w[:, None]).T @ A + np.eye(A.shape[1]) * 1e-4 * w.sum(), (A * w[:, None]).T @ alvo)
        erro = np.abs(A @ k - alvo).max(-1)
        w = peso * (erro < max(0.03, 2.5 * np.median(erro[peso > 0])))
    pouco = np.clip(A @ k, 0, 1.2).reshape(ph, pw, 3).astype(np.float32)
    return np.stack([np.asarray(Image.fromarray(pouco[..., i]).resize((c.shape[1], c.shape[0]), Image.BICUBIC)) for i in range(3)], -1)


def separa(c):
    """No tamanho pequeno: a cor do fundo por trás dela, a direção que vai do fundo à figura e onde isso vale."""
    azul = c[..., 2] - c[..., 0]
    certo = suave(0.09, 0.14, azul) * suave(0.26, 0.34, c[..., 2])
    fundo = estudio(c, ligado(certo, 2) * certo)
    perto = 1 - suave(0.05, 0.11, np.abs(c - fundo).max(-1))
    certo = perto * ligado(perto, 1)
    fundo = fundo + espalha(c - fundo + 0.5, certo, (6, 23, 70)) - 0.5
    banda = np.clip(borra(certo, 3) * 14 - 0.05, 0, 1)
    # atrás da orelha o cabelo está fora de foco: a mistura com o estúdio vai mais longe do que a faixa normal
    nuca = suave(NUCA, NUCA + 0.05, eixos(*certo.shape)[0]) * np.clip(borra(certo, 12) * 5, 0, 1)
    banda = np.maximum(banda, nuca * suave(0.0, 0.04, azul) * suave(0.12, 0.2, c[..., 2]))
    dentro = np.clip(1 - borra(np.clip(certo * 3, 0, 1), 1.65) * 4, 0, 1)
    dif = espalha(c, dentro, (2.4, 9, 45)) - fundo
    dif /= np.maximum((dif * dif).sum(-1), 0.006)[..., None]
    return fundo, dif, banda, certo


def cor(p):
    """A sombra é levantada e vai do azul para a ameixa: a boca e o queixo voltam a existir, a faixa de luz continua mandando."""
    luz = (p @ LUZ)[..., None]
    f = clareia(p) * cores(1.1, 1.0, 0.95)
    f += (clareia(luz) * cores(1.5, 0.78, 0.92) - f) * np.exp(-luz * 11) * 0.85
    return np.clip(f, 0, 1)


def recorta(quadro):
    c = np.asarray(Image.fromarray(quadro).resize((LW, LH), Image.BOX), dtype=np.float32) / 255
    fundo, dif, banda, certo = separa(c)
    mx, my = eixos(*certo.shape)

    # onde a borda recebia o azul do estúdio, entra a luz framboesa do novo fundo
    foco = np.exp(-(((mx - FOCO[0]) * 1.25) ** 2 + ((my - FOCO[1]) * 0.95) ** 2) * 4.2)
    r = np.maximum(c[..., 0], 0.02)
    frio = suave(0.84, 1.0, c[..., 2] / r) * suave(0.72, 0.88, c[..., 1] / r) * suave(NUCA, NUCA + 0.05, mx) * 0.95
    quanto = np.maximum(np.clip(borra(certo, 10) * 2.2, 0, 1) * (0.2 + 0.8 * foco) * 0.55, borra(frio, 1))

    # o quadro inteiro, em faixas e só onde ela está: o detalhe da pele e dos fios vem daqui
    cols = np.flatnonzero((certo < 0.985).any(0))
    k = W // LW
    x0, x1 = max(0, int(cols[0]) - 6) * k, min(LW, int(cols[-1]) + 7) * k
    amplia = lambda x: np.asarray(Image.fromarray(x.astype(np.float32)).resize((x1 - x0, H), Image.BILINEAR, box=(x0 / k, 0, x1 / k, LH)))
    fundo, dif = ([amplia(v[..., n]) for n in range(3)] for v in (fundo, dif))
    banda, quanto = amplia(banda), amplia(quanto)
    fim, rec = np.zeros((H, W, 3), np.uint8), np.zeros((H, W), np.uint8)
    lado = suave(NUCA, NUCA + 0.05, (np.arange(x0, x1, dtype=np.float32) + 0.5) / W)[None, :]
    for y in range(0, H, 24):
        s = slice(y, y + 24)
        g = quadro[s, x0:x1].astype(np.float32) / 255
        b = np.stack([v[s] for v in fundo], -1)
        al = sum((g[..., n] - b[..., n]) * dif[n][s] for n in range(3))
        # mais claro do que o fundo não é mistura de fundo com sombra: é brilho dela. Claro e azulado ainda é o estúdio
        brilho = suave(0.03, 0.1, (g - b) @ LUZ) * (1 - suave(0.0, 0.06, g[..., 2] - g[..., 0]))
        al = 1 - (1 - np.maximum(np.clip((al - 0.05) / 0.88, 0, 1), brilho)) * banda[s]
        p = np.clip(g - (1 - al[..., None]) * b, 0, 1)
        # fio desfocado é meio transparente: a cor é acertada nele cheio e só depois volta à transparência
        frio = lado * np.clip(banda[s] * 3, 0, 1) * suave(1.0, 1.25, p[..., 2] / np.maximum(p[..., 0], 0.01))
        m = np.maximum(al, 0.04)[..., None]
        cheio = np.clip(p / m, 0, 1)
        cheio += (np.minimum(cheio, 0.07) - cheio) * frio[..., None]
        f = cor(cheio) * m
        f += ((f @ LUZ)[..., None] * CLARAO - f) * quanto[s][..., None]
        fim[s, x0:x1] = np.minimum(np.clip(f, 0, 1), al[..., None]) * 255 + 0.5
        rec[s, x0:x1] = al * 255 + 0.5
    junto = Image.new('RGB', (W, H + H // 2))
    junto.paste(Image.fromarray(fim), (0, 0))
    junto.paste(Image.fromarray(rec).resize((W // 2, H // 2), Image.BOX).convert('RGB'), (0, H))
    return junto


def main():
    clipe, pasta, *resto = sys.argv[1:]
    os.makedirs(pasta, exist_ok=True)
    topo.W, topo.H = W, H
    k, n = (int(x) for x in (resto[0] if resto else '1/1').split('/'))
    tot = ULTIMO + 1
    faltam = [x for x in range(tot * (k - 1) // n, tot * k // n) if not os.path.exists(topo.nome(pasta, x))]
    for i, quadro in topo.quadros(clipe, faltam[0], faltam[-1]) if faltam else ():
        if i in faltam:
            recorta(quadro).save(topo.nome(pasta, i) + '.tmp', 'JPEG', quality=95, subsampling=0)
            os.replace(topo.nome(pasta, i) + '.tmp', topo.nome(pasta, i))


if __name__ == '__main__':
    main()
