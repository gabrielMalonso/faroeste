"""Acabamento do estilo pixel: paleta reduzida, ampliação sem borrar, brilho, foco e luz.

blender -b --factory-startup -P pos_pixel.py -- entrada.png saida.png [pixel|16bits|noite|poente]
"""
import sys
import bpy
import numpy as np

ent, sai, modo = (sys.argv[sys.argv.index('--') + 1:] + ['pixel'])[:3]
im = bpy.data.images.load(ent)
w, h = im.size
a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]
rng = np.random.default_rng(7)

# paleta de 48 cores tirada da própria imagem (k-means em espaço perceptual simples)
peso = np.array([.55, .75, .40], np.float32)
px = a.reshape(-1, 3) * peso
POENTE = '1a1030 3b1c4a 6b2a55 a83a50 d95b43 f0883e f8bb55 fde9a9 1f3a55 2f7a80 7fc0a4 8a5a4a'
nc, forca, efeitos = {'16bits': (40, 0, 0), 'noite': (56, .020, 1.5), 'poente': (12, .085, .55)}.get(modo, (48, .028, 1))
am = px[rng.choice(len(px), 6000, False)]          # começa pelas cores mais distantes entre si
c = am[:1]
while len(c) < nc:
    c = np.vstack([c, am[((am[:, None] - c[None]) ** 2).sum(2).min(1).argmax()]])
if modo == 'poente':
    c = np.array([[int(x[i:i + 2], 16) / 255 for i in (0, 2, 4)] for x in POENTE.split()], np.float32) * peso
for _ in range(0 if modo == 'poente' else 18):
    l = ((px[:, None] - c[None]) ** 2).sum(2).argmin(1)
    for k in range(len(c)):
        s = px[l == k]
        c[k] = s.mean(0) if len(s) else px[rng.integers(len(px))]
bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - .47
d = np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * forca
q = (a + d).reshape(-1, 3) * peso
a = (c[((q[:, None] - c[None]) ** 2).sum(2).argmin(1)] / peso).reshape(h, w, 3)

F = 1920 // w
g = a.repeat(F, 0).repeat(F, 1)
H, W = g.shape[:2]


def borra(x, r):
    for eixo in (0, 1):
        for _ in range(3):
            p = np.pad(x, [(r + 1, r) if i == eixo else (0, 0) for i in range(3)], 'edge').cumsum(eixo, dtype=np.float64)
            n = x.shape[eixo]
            x = ((np.take(p, range(2 * r + 1, 2 * r + 1 + n), eixo) - np.take(p, range(0, n), eixo)) / (2 * r + 1)).astype(np.float32)
    return x


y = np.linspace(0, 1, H)[:, None, None]
foco = np.clip((np.abs(y - .55) - .44) / .25, 0, 1)                # desfoque de maquete em cima e embaixo
foco = foco * (efeitos > .9)
g = g * (1 - foco) + borra(g, 5) * foco
luz = np.clip(g.max(2, keepdims=True) - .80, 0, 1) * 3.2 * g
g = 1 - (1 - np.clip(g, 0, 1)) * (1 - np.clip((borra(luz, 9) * .40 + borra(luz, 40) * .50) * efeitos, 0, 1))
X, Y = np.meshgrid(np.linspace(0, 1, W), np.linspace(0, 1, H))
u = X + Y * .55                                                     # raios de sol em diagonal
raio = sum(np.exp(-((u - p) / l) ** 2) * f for p, l, f in ((.72, .035, .8), (.84, .06, 1), (1.0, .03, .6), (1.10, .05, .7)))
raio = (raio * np.clip(1.1 - Y, 0, 1) * .13 * (efeitos if efeitos < 1.2 else 0))[..., None] * np.array([1, .66, .42])
g = 1 - (1 - g) * (1 - raio)
v = 1 - .42 * efeitos * np.clip(((X - .5) ** 2 * 1.5 + (Y - .5) ** 2 * 1.7) - .10, 0, 1)[..., None]
g = np.clip(g * v, 0, 1).astype(np.float32)
o = bpy.data.images.new('saida', W, H)
o.pixels.foreach_set(np.dstack([g, np.ones((H, W), np.float32)])[::-1].ravel())
o.filepath_raw, o.file_format = sai, 'PNG'
o.save()
print('PRONTO', sai)
