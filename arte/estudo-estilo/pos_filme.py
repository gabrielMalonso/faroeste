"""Acabamento do estilo anime: leve maciez, brilho nas luzes e grão de película.

blender -b --factory-startup -P pos_filme.py -- entrada.png saida.png
"""
import sys
import bpy
import numpy as np

ent, sai, modo = (sys.argv[sys.argv.index('--') + 1:] + ['anime'])[:3]
forte = modo == 'anos30'
im = bpy.data.images.load(ent)
w, h = im.size
a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[..., :3]


def borra(x, s):
    r = int(s * 3) + 1
    k = np.exp(-(np.arange(-r, r + 1) / s) ** 2 / 2)
    k /= k.sum()
    for eixo in (0, 1):
        p = np.pad(x, [(r, r) if i == eixo else (0, 0) for i in range(3)], 'edge')
        x = sum(v * np.take(p, range(i, i + x.shape[eixo]), eixo) for i, v in enumerate(k)).astype(np.float32)
    return x


e = h / 1080
a = a * .45 + borra(a, max(.6, 1.0 * e)) * .55
q = a[::4, ::4]
luz = borra(np.clip(q.max(2, keepdims=True) - .82, 0, 1) * 2.5 * q, 6 * e).repeat(4, 0).repeat(4, 1)[:h, :w]
a = 1 - (1 - a) * (1 - np.clip(borra(luz, 3) * .30, 0, 1))
rng = np.random.default_rng(3)
g = borra(rng.normal(0, 1, (h, w, 1)).astype(np.float32), .8 * e + .2)
a = a * np.array([1.015, 1.0, .965]) * .965 + .018 + g / g.std() * (.021 if forte else .014)
if forte:                                    # filme antigo: cor desbotada, bordas escuras, riscos e poeira
    cz = a.mean(2, keepdims=True)
    a = (cz + (a - cz) * .80) * np.array([1.05, 1.0, .88])
    X, Y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h))
    a = a * (1 - .55 * np.clip(X ** 2 * .55 + Y ** 2 * .60 - .25, 0, 1))[..., None]
    for _ in range(5):
        x0 = int(rng.integers(0, w))
        a[:, x0:x0 + 2] += rng.uniform(-.07, .09)
    for _ in range(26):
        y0, x0, t = int(rng.integers(0, h - 8)), int(rng.integers(0, w - 8)), int(rng.integers(2, 6))
        a[y0:y0 + t, x0:x0 + max(1, t // 2)] += rng.choice([-.25, .25])
o = bpy.data.images.new('saida', w, h)
o.pixels.foreach_set(np.dstack([np.clip(a, 0, 1), np.ones((h, w))]).astype(np.float32).ravel())
o.filepath_raw, o.file_format = sai, 'PNG'
o.save()
print('PRONTO', sai)
