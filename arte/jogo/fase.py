"""Fase 1: rua de 64 m em pedaços de 1920x1080, mais a camada da frente e o fundo distante."""
import math, os, random
import bpy
from mathutils import Matrix, Vector, noise
from camera_jogo import enquadra

LARG, PEDACO, ALT, CHAO = 64.0, 12.8, 7.2, 1.2
g = None


def V(x, y, z):
    return Vector((x, y, z))


def em(dx, fn, *a):
    """Monta fn e desloca tudo o que ela criou."""
    antes = set(bpy.data.objects)
    fn(*a)
    for o in set(bpy.data.objects) - antes:
        o.location.x += dx


def malha(nome, cor, tipo='liso', var=.2, **k):
    return g['Malha'](nome, g['M'](cor, tipo, var, **k))


def chao():
    m = malha('chao', g['PAL']['terra'], 'terra', 0)

    def fn(u, v):
        x, y = -3 + (LARG + 6) * u, -11 + 20.5 * v
        z = .035 * noise.noise(V(x * .6, y * 1.1, 0)) + .018 * noise.noise(V(x * 2.3, y * 4, 3))
        for yr in (-2.45, -.75):
            d = (y - yr - .10 * math.sin(x * .7)) / .12
            z += -.040 * math.exp(-d * d) + .018 * math.exp(-(abs(d) - 1.7) ** 2 * 2)
        if y > 7:
            z += (y - 7) * .10 * noise.noise(V(x * .25, 0, 7))
        return V(x, y, z - .01)
    m.superficie(fn, 1300, 230)
    m.objeto()
    ped, cap = malha('pedras', '#a98a6b', 'planta', .4), malha('capim', '#c9b04a', 'planta', .4)
    for _ in range(620):
        y = random.uniform(-10.5, .3)
        r = random.uniform(.012, .042) * (1.8 if random.random() < .06 else 1)
        if -1.75 < y < -1.05 and r > .03:
            continue
        s = random.random() * 90
        ped.bola((random.uniform(-1, LARG + 1), y, r * .3), (r * 1.3, r, r * .75), 9, 6, lambda p: p * (1 + .5 * noise.noise(p * 1.4 + V(s, s, s))))
    tufos = [(random.uniform(-1, LARG + 1), random.choice([random.uniform(.1, .4), random.uniform(-10, -5)])) for _ in range(95)]
    tufos += [(x, random.uniform(1, 7)) for a, b in ((-1, 5), (14, 15.6), (22, 25.8), (34.6, 36), (43, 47.3), (53.8, 54.4), (63, 65)) for x in [random.uniform(a, b) for _ in range(int((b - a) * 5))]]
    for x, y in tufos:
        for _ in range(random.randint(14, 26)):
            a, h = random.uniform(0, 6.3), random.uniform(.10, .30)
            d = V(math.cos(a), math.sin(a), 0) * random.uniform(.03, .15)
            o = V(x, y, -.02) + d * .4
            cap.tubo([o, o + d * .5 + V(0, 0, h * .65), o + d * 1.3 + V(0, 0, h)], [.007, .006, .0015], seg=4, sub=2, tampa=0)
    g['fim'](ped, bisel=0)
    cap.objeto()


def banco(x0=36.4, x1=42.4, y=2.0):
    par, col = malha('banco_parede', '#d8bf92', 'liso', .10), malha('banco_colunas', '#f3e6c6', 'liso', .04)
    esc, vid, ou = malha('banco_porta', '#5a3626', 'madeira', .2), malha('banco_vidro', '#26323c', 'vidro', .2), malha('banco_ouro', '#e2b04a', 'metal', 0)
    z, k = .3, 0
    while z < 5.3:                               # blocos de pedra
        x = x0 - (.35 if k % 2 else 0)
        while x < x1:
            a, b = max(x, x0), min(x + .7, x1)
            if b - a > .05:
                par.caixa(((a + b) / 2, y, z + .17), (b - a - .012, .10, .328))
            x += .7
        z += .34; k += 1
    esc.caixa(((x0 + x1) / 2, y + .07, 2.8), (x1 - x0, .03, 5.0))
    cx = (x0 + x1) / 2
    for d in (-2.75, -1.15, 1.15, 2.75):
        col.tubo([V(cx + d, y - .55, .42), V(cx + d, y - .55, 3.55)], [.20, .165], seg=20, sub=1, tampa=0)
        for zz in (.38, 3.60):
            col.caixa((cx + d, y - .55, zz), (.50, .50, .15))
    col.caixa((cx, y - .45, 3.86), (x1 - x0 + .3, .75, .38)); col.caixa((cx, y - .42, 4.11), (x1 - x0 + .5, .85, .12))
    for k in range(9):                           # frontão em degraus
        l = (x1 - x0 + .2) * (1 - k / 9)
        col.caixa((cx, y - .35, 4.23 + k * .115), (l, .6, .118))
    ou.tubo([V(cx, y - .72, 4.62), V(cx, y - .66, 4.62)], [.25, .25], seg=26, sub=1, tampa=.1)
    g['texto']('$', (cx, y - .77, 4.62), .36, g['M']('#5a2a1c', 'liso', 0), .01)
    g['texto']('BANCO', (cx, y - .85, 3.86), .34, g['M']('#5a2a1c', 'liso', 0), .012)
    esc.caixa((cx, y - .08, 1.55), (1.35, .08, 2.4))
    for d in (-1, 1):
        ou.bola((cx + d * .10, y - .16, 1.45), .045, 12, 8)
        col.caixa((cx + d * .76, y - .09, 1.6), (.16, .12, 2.6))
        g['janela'](cx + d * 1.95, y - .02, 1.75, .85, 1.35, col, vid)
        for q in range(4):
            esc.caixa((cx + d * 1.95 - .32 + q * .213, y - .13, 1.75), (.03, .03, 1.3))
    col.caixa((cx, y - .09, 2.95), (1.7, .14, .16))
    for k in range(3):
        col.caixa((cx, y - .62 - k * .25, .24 - k * .09), (x1 - x0, .9, .12))
    g['fim'](par, col, esc, vid, ou)


def torre(x, y):
    m, t, a = malha('torre', g['PAL']['mad'], 'madeira', .3), malha('tanque', '#a8623c', 'madeira', .35), malha('torre_aros', '#5b5550', 'metal', 0)
    for dx in (-1, 1):
        for dy in (-1, 1):
            m.tubo([V(x + dx * 1.0, y + dy * .8, 0), V(x + dx * .72, y + dy * .6, 3.5)], [.09, .075], seg=8, sub=1)
    for z in (1.2, 2.4):
        m.caixa((x, y - .75, z), (2.0, .07, .12))
    for s in (-1, 1):
        m.tubo([V(x - s * .95, y - .78, 1.2), V(x + s * .80, y - .70, 2.4)], [.035, .035], seg=6, sub=1)
    m.caixa((x, y, 3.55), (2.3, 1.9, .14))
    for k in range(26):
        q = 2 * math.pi * k / 26
        t.caixa((x + math.cos(q) * 1.02, y + math.sin(q) * .95, 4.5), (.25, .06, 1.75), g['rz'](math.degrees(q) + 90))
    for z in (3.9, 4.5, 5.1):
        a.aro((x, y, z), 1.07, .022, ry=1.0)
    t.tubo([V(x, y, 5.35), V(x, y, 5.95)], [1.22, .05], seg=26, sub=1, tampa=0)
    g['fim'](m, t, a)


def carroca(x, y):
    m, a, lona = malha('carroca', '#8a5a36', 'madeira', .3), malha('carroca_aros', '#5b5550', 'metal', 0), malha('lona', '#f1e4c4', 'liso', 0)
    m.caixa((x, y, .95), (2.9, 1.2, .10))
    for d in (-1, 1):
        for k in range(3):
            m.caixa((x, y + d * .6, 1.08 + k * .17), (2.9, .05, .155))
    lona.superficie(lambda u, v: V(x - 1.45 + 2.9 * u, y - math.cos(math.pi * v) * .66, 1.45 + math.sin(math.pi * v) ** .7 * (1.22 + .06 * math.cos(u * 6.283 * 3))), 40, 26)
    for dx, r in ((-.95, .60), (1.0, .50)):
        for d in (-1, 1):
            g['roda'](m, a, (x + dx, y + d * .74, r), r - .035, 0)
    m.tubo([V(x + 1.4, y, .75), V(x + 2.5, y - .1, .22)], [.05, .04], seg=8, sub=1)
    g['fim'](m, a, bisel=.004)
    lona.objeto(g['CONT_CEN'], g['ESP_CEN'], 0, .02)


def aderecos():
    b, a = malha('barris', '#96603a', 'madeira', .35), malha('aros', '#5b5550', 'metal')
    for x, y, r, h in ((14.5, .15, .27, .78), (15.15, .05, .24, .70), (6.2, 1.4, .27, .78), (25.4, .3, .27, .78), (35.2, .2, .27, .78), (35.8, .35, .24, .7), (46.9, .2, .27, .78), (54.0, .1, .27, .78)):
        g['barril'](b, a, x, y, .27 if y == 1.4 else 0, r, h)
    c = malha('caixotes', '#c08a4e', 'madeira', .3)
    for q in ((16.2, .10, 0, .68, 8), (17.0, .18, 0, .58, -12), (16.42, .14, .70, .50, 24), (7.6, .12, 0, .62, 14), (24.7, .4, 0, .7, 10), (43.1, .5, 0, .66, -9), (43.8, .3, 0, .5, 20), (53.4, .3, 0, .6, 12)):
        g['caixote'](c, *q)
    r = malha('rodas', g['PAL']['escura'], 'madeira', .3)
    g['roda'](r, a, (18.2, .30, .56), .57, -14)
    p = malha('palanque', g['PAL']['mad'], 'madeira', .3)
    for x0 in (11.9, 27.6, 48.6, 60.2):
        for x in (x0, x0 + 1.15):
            p.tubo([(x, -.02, -.1), (x + .01, -.02, .5), (x, -.02, 1.0)], [.055, .05, .055], seg=10)
        p.tubo([(x0 - .23, -.04, .88), (x0 + .55, -.05, .86), (x0 + 1.35, -.04, .89)], [.045, .05, .045], seg=10)
    for x in (1.0, 3.6):                           # placa da cidade
        p.tubo([(x, .5, -.1), (x, .5, 2.6)], [.08, .075], seg=10, sub=1)
    pl = malha('placa', '#efe0b8', 'pintada', .1, por_baixo=g['PAL']['mad'])
    pl.caixa((2.3, .42, 2.05), (3.0, .07, .85))
    g['texto']('BIGODE CITY', (2.3, .37, 2.16), .36, g['M']('#7c2b22', 'liso', 0), .012)
    g['texto']('312 habitantes e um bigode', (2.3, .37, 1.80), .165, g['M']('#4a2a1c', 'liso', 0), .008)
    cac = malha('cactos', '#4f9a53', 'planta', .15)
    for x, y, h in ((4.4, 3.2, 2.7), (-.3, 5, 3.2), (22.3, 5.5, 2.6), (44.0, 6, 3.0), (46.4, 3.5, 2.3), (63.6, 3, 2.6)):
        g['cacto'](x, y, h, cac)
    g['fim'](b, a, c, r, p, pl, bisel=.004)
    g['fim'](cac, bisel=0)


def renderizar(nomes):
    global g
    g = nomes
    cena, co, saida, PAL = g['cena'], g['co'], os.path.abspath(g['A'].saida), g['PAL']
    os.makedirs(saida, exist_ok=True)
    rd = cena.render
    rd.resolution_percentage = 100
    rd.film_transparent = True
    luz = set(o for o in bpy.data.objects)

    def grava(nome):
        rd.filepath = os.path.join(saida, nome + '.png')
        bpy.ops.render.render(write_still=True)
    # fundo distante, em perspectiva
    g['fundo']()
    pl = malha('planicie', '#e6b67c', 'liso', 0)
    pl.superficie(lambda u, v: V(-120 + 240 * u, -10 + 85 * v, 0), 12, 12)
    pl.objeto()
    longe = set(bpy.data.objects) - luz
    rd.resolution_x, rd.resolution_y = 2880, 1080
    co.data.lens, co.data.shift_y = 33.33, .048
    co.location, co.rotation_euler = (0, -15.4, 2.2), (math.pi / 2, 0, 0)
    grava('fundo')
    for o in longe:
        o.hide_render = True
    # rua
    co.data.shift_y = 0
    random.seed(1891)
    chao()
    em(12.7, g['saloon'], 'SALOON')
    em(12.75, g['armazem'], 'ARMAZÉM')
    PAL['saloon'] = '#c98a34'; em(33.2, g['saloon'], 'HOTEL')
    banco()
    PAL['loja'] = '#8a5a8f'; em(44.6, g['armazem'], 'BARBEARIA')
    PAL['saloon'] = '#6f8794'; em(61.7, g['saloon'], 'CADEIA')
    torre(24.0, 4.2); carroca(45.3, 1.6); aderecos()
    for o in bpy.data.objects:                     # o letreiro também fica na frente da varanda
        if o.type == 'FONT' and o.data.body in ('SALOON', 'HOTEL', 'CADEIA'):
            o.name = 'frente_' + o.data.body
    rua = [o for o in bpy.data.objects if o not in luz and o not in longe]
    rd.resolution_x, rd.resolution_y = 1920, 1080
    for camada in ('rua', 'frente'):
        for o in rua:
            if o.type != 'LIGHT':
                o.hide_render = camada == 'frente' and not o.name.startswith('frente_')
        for i in range(round(LARG / PEDACO)):
            enquadra(co, (i + .5) * PEDACO, PEDACO, ALT, CHAO)
            grava(f'{camada}_{i}')
