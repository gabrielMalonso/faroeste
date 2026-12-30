"""Estudo de estilo: a mesma rua de faroeste em três acabamentos.

blender -b --factory-startup -P cena.py -- --estilo NOME --saida arq.png [--rascunho] [--perto]
"""
import argparse, math, os, random, sys, time
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'jogo'))
from geo import Malha
from rosto import cabeca
from materiais import Materiais, Nos, cor

ap = argparse.ArgumentParser()
ap.add_argument('--estilo', choices=['cartum', 'real', 'pixel', 'animacao', 'anime', 'quadrinho', 'recorte', 'anos30', '16bits', 'noite', 'poente', 'cartumtarde'], required=True)
ap.add_argument('--saida', required=True)
ap.add_argument('--rascunho', action='store_true')
ap.add_argument('--perto', action='store_true', help='close do herói')
ap.add_argument('--blend')
ap.add_argument('--cena', choices=['rua', 'trem', 'fase', 'sprites'], default='rua')
ap.add_argument('--ator', help='personagem da cena sprites')
ap.add_argument('--quadro', default='0/36', help='quadro/total da cena do trem')
ap.add_argument('--anima', help='parte/partes: renderiza a volta inteira em --saida (pasta)')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
ANIMACAO, ANIME = A.estilo == 'animacao', A.estilo == 'anime'
NOVO = ANIMACAO or ANIME
V = A.estilo
ROSTO = NOVO or V in ('recorte', 'anos30')                              # estilos com rosto próprio
E = {'animacao': 'real', 'anime': 'cartum', 'quadrinho': 'cartum', 'recorte': 'cartum', 'anos30': 'cartum',
     'cartumtarde': 'cartum', '16bits': 'pixel', 'noite': 'pixel', 'poente': 'pixel'}.get(V, V)      # estilo que serve de base
random.seed(1891)
bpy.ops.wm.read_factory_settings(use_empty=True)
cena = bpy.context.scene
M = Materiais(E, A.estilo)
CONT = None if E == 'real' else M.contorno('#1c1018' if E == 'cartum' else '#1a0f22')
ESP_CEN = {'cartum': .010, 'real': 0, 'pixel': 0}[E]
ESP_PER = {'cartum': .017, 'real': 0, 'pixel': .020}[E]
CONT_CEN = M.contorno('#4a2a2c') if ANIME else CONT
if ANIME:
    ESP_CEN, ESP_PER = .0045, .0125
if V == 'quadrinho':
    ESP_CEN, ESP_PER = .013, .026
if V == 'recorte':
    CONT = CONT_CEN = None
if V == 'anos30':
    CONT_CEN, ESP_CEN, ESP_PER = M.contorno('#4a382c'), .007, .020
if V in ('16bits', 'poente'):
    ESP_PER = .026 if V == '16bits' else .016
if A.perto:
    ESP_PER *= .55 if ANIME else .5
FONTE = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'

PAL = {
    'cartum': dict(ceu=['#ffe9b8', '#9fe0e6', '#3aa5d8'], longe=['#e58a5e', '#c9634a'], terra='#e2a765',
                   saloon='#c8503c', loja='#3f9a92', mad='#b5763f', escura='#7b4a2c', viga='#f0dcae', nuvem='#fff6e0'),
    'real': dict(ceu=['#ffb060', '#f0906a', '#5f86b8'], longe=['#b5674a', '#8d4a3a'], terra='#a87a50',
                 saloon='#8a3b2c', loja='#5f7f78', mad='#8f6a48', escura='#5a3d29', viga='#cbb994', nuvem='#ffd9b0'),
    'pixel': dict(ceu=['#ffb35c', '#e8607a', '#54397f'], longe=['#a8436a', '#6c3068'], terra='#cf8a5a',
                  saloon='#b8433f', loja='#3b7f8c', mad='#a5653f', escura='#6b3d35', viga='#e8c690', nuvem='#ff9d74'),
}[E]
if ANIMACAO:
    PAL.update(ceu=['#d9f0fb', '#8fd0f2', '#3f97dc'], longe=['#e08a62', '#cf6a48'], terra='#d9a066', saloon='#c23c2a', loja='#2f9c94',
               mad='#b87a45', escura='#80502f', viga='#f4e4bf', nuvem='#ffffff')
if ANIME:
    PAL.update(ceu=['#cfeaf2', '#6fb7e4', '#2a6fc0'], longe=['#c98a68', '#b56a4a'], terra='#d8ad74', saloon='#b0503c', loja='#5a9a8c',
               mad='#a87848', escura='#70492f', viga='#e6d5ae', nuvem='#ffffff')

PAL.update({
    'quadrinho': dict(ceu=['#ffd84a', '#ffb52e', '#f08a24'], longe=['#d9502e', '#b03a2a'], terra='#f0b04a', saloon='#d8352a', loja='#2a8f9a',
                      mad='#c97a34', escura='#7a4422', viga='#fff0c0', nuvem='#fff4cf'),
    'recorte': dict(ceu=['#ffe2b0', '#ffb98a', '#f58a7a'], longe=['#e8806a', '#cf5f5c'], terra='#f2b277', saloon='#c8443f', loja='#2f7f86',
                    mad='#a8603f', escura='#6e3a3a', viga='#ffe9c4', nuvem='#fff0d6'),
    'anos30': dict(ceu=['#efe2c0', '#c9d3c0', '#93b0ae'], longe=['#c4977a', '#b0806a'], terra='#d9b98a', saloon='#a8584a', loja='#6f9488',
                   mad='#a8845c', escura='#745a42', viga='#eadfbf', nuvem='#f6eed8'),
    '16bits': dict(ceu=['#c8f0f8', '#70c8f0', '#3088d8'], longe=['#e08850', '#c06040'], terra='#e8b068', saloon='#c84038', loja='#30a090',
                   mad='#b87840', escura='#784828', viga='#f8e0a8', nuvem='#ffffff'),
    'noite': dict(ceu=['#3a5a8c', '#22356a', '#111a40'], longe=['#2c3a6a', '#222c56'], terra='#a08a80', saloon='#a8443f', loja='#3f7f8c',
                  mad='#8f6a50', escura='#5a4038', viga='#cdbfa8', nuvem='#4a669c'),
    'cartumtarde': dict(ceu=['#ffd982', '#ff9a5e', '#b5507c'], longe=['#d9705a', '#b9505a'], nuvem='#ffc79a'),
}.get(V, {}))
if A.cena in ('trem', 'fase') and V == 'cartum':       # montanhas claras, para o trem se destacar
    PAL.update(longe=['#f0bd94', '#e8a37c'])


def rz(g):
    return Euler((0, 0, math.radians(g))).to_matrix()


def ry(g):
    return Euler((0, math.radians(g), 0)).to_matrix()


def rx(g):
    return Euler((math.radians(g), 0, 0)).to_matrix()


def fim(*malhas, bisel=.006, solidez=0):
    for m in malhas:
        if m.v:
            m.objeto(CONT if m.personagem else CONT_CEN, ESP_PER if m.personagem else ESP_CEN, bisel * (2.2 if ANIMACAO else 1), solidez)


def texto(t, pos, tam, mat, prof=.02):
    c = bpy.data.curves.new(t, 'FONT')
    c.body, c.size, c.extrude, c.align_x, c.align_y = t, tam, prof, 'CENTER', 'CENTER'
    if os.path.exists(FONTE):
        c.font = bpy.data.fonts.load(FONTE, check_existing=True)
    o = bpy.data.objects.new(t, c)
    o.location, o.rotation_euler = pos, (math.pi / 2, 0, 0)
    c.materials.append(mat)
    cena.collection.objects.link(o)


# ---------------------------------------------------------------- cenário
def tabuas(m, x0, x1, y, z0, z1, larg=.17, vertical=False):
    """Parede de tábuas com emendas, tortas de leve."""
    if vertical:
        x = x0
        while x < x1 - .01:
            l = min(larg * random.uniform(.85, 1.15), x1 - x)
            m.caixa((x + l / 2, y + random.uniform(-.008, .008), (z0 + z1) / 2 + random.uniform(-.02, .02)),
                    (l - .008, .04, z1 - z0), ry(random.uniform(-.3, .3)))
            x += l
        return
    z = z0
    while z < z1 - .01:
        h = min(larg, z1 - z)
        x = x0
        while x < x1 - .01:
            l = min(random.uniform(1.3, 3.2), x1 - x)
            if x1 - x - l < .5:
                l = x1 - x
            m.caixa((x + l / 2, y + random.uniform(-.006, .006), z + h / 2), (l - .006, .045, h + .012),
                    rx(-6) @ ry(random.uniform(-.25, .25)))
            x += l
        z += h


def janela(x, y, z, l, h, moldura, vidro, acesa=False):
    vidro.caixa((x, y - .035, z), (l, .02, h))
    for dx in (-1, 1):
        moldura.caixa((x + dx * l / 2, y - .06, z), (.09, .07, h + .18))
    moldura.caixa((x, y - .07, z + h / 2 + .06), (l + .30, .11, .12))
    moldura.caixa((x, y - .08, z - h / 2 - .05), (l + .26, .15, .07))
    moldura.caixa((x, y - .055, z), (.04, .035, h))
    moldura.caixa((x, y - .055, z + h * .12), (l, .035, .04))


def calcada(m, x0, x1, y0, y1, z):
    x = x0
    while x < x1:
        l = random.uniform(.17, .24)
        m.caixa((x + l / 2, (y0 + y1) / 2 + random.uniform(-.03, .03), z - .03 + random.uniform(-.006, .006)),
                (l - .012, y1 - y0, .05), ry(random.uniform(-.7, .7)))
        x += l


def lampiao(x, y, z):
    f = Malha('lampiao', M('#3a3436', 'metal'))
    f.tubo([(x, y, z + .55), (x, y, z + .22)], [.006, .006], seg=6)
    f.tubo([(x, y, z + .22), (x, y, z + .16)], [.03, .075], seg=12, sub=1)
    f.tubo([(x, y, z - .10), (x, y, z - .14)], [.07, .07], seg=12, sub=1)
    f.aro((x, y, z + .03), .075, .006, seg=16)
    v = Malha('chama', M.luz('#ffb04a', {'cartum': 1.2, 'real': 5, 'pixel': 1.6}[E]))
    v.bola((x, y, z + .02), (.052, .052, .10), 12, 8)
    fim(f, v, bisel=0)
    l = bpy.data.lights.new('lampiao', 'POINT')
    l.color, l.energy, l.shadow_soft_size = (1, .55, .2), {'cartum': 8, 'real': 45, 'pixel': 420 if V == 'noite' else 95}[E], .06
    o = bpy.data.objects.new('lampiao', l)
    o.location = (x, y - (.45 if V == 'noite' else .12), z)
    cena.collection.objects.link(o)


def saloon(nome='SALOON'):
    x0, x1, y = -7.2, 1.05, 2.3
    par = Malha('saloon_parede', M(PAL['saloon'], 'pintada', .22, PAL['mad']))
    mad = Malha('saloon_madeira', M(PAL['mad'], 'madeira'))
    esc = Malha('saloon_escura', M(PAL['escura'], 'madeira'))
    vig = Malha('saloon_vigas', M(PAL['viga'], 'pintada', .12, PAL['mad']))
    vid = Malha('saloon_vidro', M('#26323c', 'vidro', .3))
    ace = Malha('saloon_acesa', M.cortina() if E == 'real' else M.luz('#ffb757', {'cartum': 1.0, 'pixel': 1.25}[E]))
    # peças que ficam na frente de quem está na varanda
    cor_, pla = Malha('frente_corrimao', M(PAL['viga'], 'pintada', .12, PAL['mad'])), Malha('frente_placa', M(PAL['escura'], 'madeira'))
    bre = Malha('saloon_breu', M('#1a1013', 'liso'))
    tabuas(par, x0, x1, y, .3, 6.6)
    esc.caixa(((x0 + x1) / 2, y + .07, 3.45), (x1 - x0, .03, 6.3))      # fundo: não deixa ver o céu pelas frestas
    vig.caixa((x1 + .02, y - .03, 3.4), (.17, .14, 6.4))
    # porta vaivém
    xp = -2.55
    bre.caixa((xp, y - .035, 1.35), (1.25, .03, 2.1))
    ace.caixa((xp, y - .052, 2.12), (1.18, .012, .42))
    for d in (-1, 1):
        vig.caixa((xp + d * .70, y - .08, 1.42), (.15, .13, 2.35))
        for k in range(7):
            vig.caixa((xp + d * .30, y - .16, .92 + k * .115), (.46, .025, .085), rx(28))
        for e in (.07, .53):
            vig.caixa((xp + d * e, y - .16, 1.27), (.07, .05, .95))
    vig.caixa((xp, y - .09, 2.55), (1.75, .15, .16))
    for x, acesa in ((-4.75, True), (-.55, True)):
        janela(x, y, 1.62, 1.05, 1.35, vig, ace if acesa else vid)
    for x, acesa in ((-4.75, False), (-2.55, True), (-.55, False)):
        janela(x, y, 4.35, .85, 1.35, vig, ace if acesa else vid)
    # varanda
    yb = .55
    calcada(mad, x0, x1 + .12, yb, y, .30)
    mad.caixa(((x0 + x1) / 2, yb - .01, .15), (x1 - x0 + .24, .06, .26))
    calcada(mad, x0, x1 + .12, yb - .06, y, 3.08)
    vig.caixa(((x0 + x1) / 2, yb, 2.94), (x1 - x0 + .24, .12, .20))
    postes = [-5.9, -3.75, -1.35, .93]
    for px in postes:
        vig.caixa((px, yb + .05, 1.6), (.14, .14, 2.65))
        vig.caixa((px, yb + .05, .42), (.21, .21, .24))
        vig.caixa((px, yb + .05, 2.68), (.21, .21, .10))
        cor_.caixa((px, yb + .02, 3.62), (.12, .12, 1.10))
        cor_.bola((px, yb + .02, 4.23), .075, 12, 8)
        for d in (-1, 1):
            vig.tubo([(px + d * .05, yb + .05, 2.32), (px + d * .16, yb + .05, 2.62), (px + d * .46, yb + .05, 2.80)],
                     [.035, .035, .03], seg=8)
    cor_.caixa(((x0 + x1) / 2, yb + .02, 4.02), (x1 - x0, .11, .075))
    cor_.caixa(((x0 + x1) / 2, yb + .02, 3.22), (x1 - x0, .07, .06))
    x = x0
    while x < x1 - .1:
        x += .165
        if min(abs(x - p) for p in postes) > .08:
            cor_.tubo([(x, yb + .02, 3.24), (x, yb + .02, 3.46), (x, yb + .02, 3.62), (x, yb + .02, 3.80), (x, yb + .02, 4.0)],
                     [.018, .030, .016, .030, .018], seg=8, sub=2, tampa=0)
    # letreiro pendurado na beira da varanda
    pla.caixa((-2.55, yb - .12, 3.56), (2.75, .07, .74))
    for dz in (-.37, .37):
        cor_.caixa((-2.55, yb - .15, 3.56 + dz), (2.90, .10, .08))
    for dx in (-1.42, 1.42):
        cor_.caixa((-2.55 + dx, yb - .15, 3.56), (.09, .10, .80))
    texto(nome, (-2.55, yb - .165, 3.55), .60, M('#f4c65a', 'liso'))
    # degraus
    for k in range(2):
        mad.caixa((-2.55, yb - .20 - .28 * (1 - k), .09 + .11 * k), (1.7, .30, .05))
    fim(par, mad, esc, vig, vid, ace, bre, cor_, pla)
    lampiao(-3.75, yb - .02, 2.18)
    lampiao(-1.35, yb - .02, 2.18)


def armazem(nome='ARMAZÉM'):
    x0, x1, y = 3.05, 9.0, 2.0
    par = Malha('loja_parede', M(PAL['loja'], 'pintada', .20, PAL['mad']))
    mad = Malha('loja_madeira', M(PAL['mad'], 'madeira'))
    vig = Malha('loja_vigas', M(PAL['viga'], 'pintada', .12, PAL['mad']))
    vid = Malha('loja_vidro', M('#26323c', 'vidro', .3))
    lat = Malha('loja_lado', M(PAL['escura'], 'madeira'))
    tab = Malha('loja_telha', M('#7d5a43', 'madeira', .45))
    lat.caixa(((x0 + x1) / 2, y + .07, 2.75), (x1 - x0, .03, 4.85))
    tabuas(par, x0, x1, y, .3, 5.2, .2, True)
    for k in range(26):
        lat.caixa((x0 - .01, y + 2.5, .3 + k * .17), (.05, 5, .175), ry(6))
    vig.caixa((x0, y - .03, 2.6), (.18, .14, 4.9))
    vig.caixa(((x0 + x1) / 2, y - .10, 5.2), (x1 - x0 + .4, .34, .14))
    vig.caixa(((x0 + x1) / 2, y - .06, 5.02), (x1 - x0 + .2, .20, .14))
    janela(4.35, y, 1.60, 1.25, 1.35, vig, vid)
    janela(4.35, y, 3.95, .8, .9, vig, vid)
    yb = .75
    calcada(mad, x0, x1, yb, y, .26)
    mad.caixa(((x0 + x1) / 2, yb, .12), (x1 - x0, .06, .22))
    for px in (x0 + .15, 5.4):
        vig.caixa((px, yb + .06, 1.45), (.13, .13, 2.4))
    # telhadinho de ripas
    for fila in range(6):
        x = x0 - .12
        while x < x1:
            l = random.uniform(.14, .24)
            t = fila / 6
            tab.caixa((x + l / 2, yb - .14 + t * 1.42, 2.66 + t * .58 + random.uniform(-.008, .008)),
                      (l - .012, .33, .025), rx(20 + random.uniform(-2, 2)))
            x += l
    vig.caixa(((x0 + x1) / 2, yb, 2.60), (x1 - x0 + .2, .10, .13))
    pl = Malha('loja_placa', M('#efe0b8', 'pintada', .1, PAL['mad']))
    pl.caixa((5.05, yb - .06, 2.97 + .33), (2.9, .06, .56))
    texto(nome, (4.80, yb - .10, 3.28), .40 if len(nome) < 9 else .34, M('#7c2b22', 'liso'))
    fim(par, mad, vig, vid, lat, tab, pl)


def barril(m, a, x, y, z=0, r=.27, h=.78, deitado=False):
    base = Matrix.Translation((x, y, z)) @ rz(random.uniform(0, 90)).to_4x4()
    n = 14
    for k in range(n):
        g = 2 * math.pi * k / n
        pts = [base @ Vector((math.cos(g) * r * q, math.sin(g) * r * q, h * t))
               for t, q in ((0, .84), (.25, .96), (.5, 1), (.75, .96), (1, .84))]
        d = Vector((math.cos(g), math.sin(g), 0))
        m.tubo(pts, [(.016, math.pi * r / n * q) for q in (.84, .96, 1, .96, .84)], seg=8, ref=rz(0) @ (base.to_3x3() @ d), tampa=0)
    m.tubo([(x, y, z + h - .05), (x, y, z + h - .03)], [r * .82] * 2, seg=20, sub=1, tampa=0)
    for t, q in ((.08, .895), (.30, .985), (.70, .985), (.92, .895)):
        a.aro((x, y, z + h * t), r * q + .012, .012, seg=26)


def caixote(m, x, y, z, s, g):
    R, c = rz(g), Vector((x, y, z + s / 2))
    for lado in range(4):
        L = R @ rz(90 * lado)
        for k in range(4):
            m.caixa(c + L @ Vector((0, -s / 2 + .01, -s / 2 + s * (k + .5) / 4)), (s - .02, .025, s / 4 - .008), L)
        for d in (-1, 1):
            m.caixa(c + L @ Vector((d * (s / 2 - .045), -s / 2 - .012, 0)), (.08, .03, s), L)
        m.caixa(c + L @ Vector((0, -s / 2 - .010, 0)), (s * 1.18, .022, .07), L @ ry(45))
    for k in range(4):
        m.caixa(c + R @ Vector((0, -s / 2 + s * (k + .5) / 4, s / 2)), (s, s / 4 - .008, .025), R)


def roda(m, a, c, r, incl):
    B = Matrix.Translation(c) @ (rx(90 + incl)).to_4x4()
    pts = [B @ Vector((math.cos(2 * math.pi * k / 32) * r, math.sin(2 * math.pi * k / 32) * r, 0)) for k in range(32)]
    eixo = B.to_3x3() @ Vector((0, 0, 1))
    m.tubo(pts, [(.035, .035)] * 32, seg=8, ref=eixo, fechado=True)
    a.tubo([p + (p - Vector(c)).normalized() * .032 for p in pts], [(.032, .008)] * 32, seg=8, ref=eixo, fechado=True)
    for k in range(12):
        g = 2 * math.pi * k / 12
        d = B.to_3x3() @ Vector((math.cos(g), math.sin(g), 0))
        m.tubo([Vector(c) + d * .06, Vector(c) + d * (r - .02)], [.022, .017], seg=8)
    m.tubo([Vector(c) - eixo * .11, Vector(c) + eixo * .11], [.075, .06], seg=14, sub=1)


def cacto(x, y, h, m):
    def braco(pts, r):
        pts = [Vector(p) + Vector((x, y, 0)) for p in pts]
        m.tubo(pts, [r] * len(pts), seg=24, tampa=.9)
        if E != 'pixel':
            for k in range(9):
                a = 2 * math.pi * k / 9
                m.tubo([p + Vector((math.cos(a) * r * .93, math.sin(a) * r * .93, 0)) for p in pts], [r * .16] * len(pts), seg=6)
    braco([(0, 0, -.1), (.02, 0, h * .5), (0, 0, h)], .17)
    braco([(.1, 0, h * .42), (.42, 0, h * .45), (.50, 0, h * .60), (.50, 0, h * .82)], .105)
    braco([(-.1, 0, h * .30), (-.38, 0, h * .33), (-.45, 0, h * .47), (-.45, 0, h * .66)], .10)


def terreno():
    from mathutils import noise
    m = Malha('chao', M(PAL['terra'], 'terra', 0))

    def fn(u, v):
        x, y = -13 + 26 * u, -9 + 17 * v ** 1.0
        z = .035 * noise.noise(Vector((x * .6, y * 1.1, 0))) + .018 * noise.noise(Vector((x * 2.3, y * 4, 3)))
        for yr in (-2.05, -.55):   # sulcos de carroça
            d = (y - yr - .10 * math.sin(x * .7)) / .12
            z += -.040 * math.exp(-d * d) + .018 * math.exp(-(abs(d) - 1.7) ** 2 * 2)
        return Vector((x, y, z - .01))
    m.superficie(fn, 420, 260)
    longe = Malha('planicie', M(PAL['terra'], 'terra', 0))
    longe.superficie(lambda u, v: Vector((-70 + 140 * u, 7.9 + 60 * v, -.05)), 20, 20)
    m.objeto(); longe.objeto()
    ped = Malha('pedras', M('#a98a6b' if E != 'pixel' else '#a8705a', 'planta', .4))
    for _ in range(170):
        x, y = random.uniform(-6.5, 6.5), random.uniform(-5.0, .4)
        r = random.uniform(.010, .040) * (1.8 if random.random() < .06 else 1)
        s = random.random() * 90
        ped.bola((x, y, r * .3), (r * 1.3, r, r * .75), 9, 6,
                 lambda p: p * (1 + .5 * noise.noise(p * 1.4 + Vector((s, s, s)))))
    cap = Malha('capim', M({'cartum': '#c9b04a', 'real': '#a08c50', 'pixel': '#b8904a'}[E], 'planta', .4))
    tufos = [(random.uniform(-6.5, 6.5), random.choice([random.uniform(.15, .45), random.uniform(-4.6, -3.0)])) for _ in range(17)]
    tufos += [(random.uniform(1.3, 2.9), random.uniform(1, 6)) for _ in range(10)]
    for x, y in tufos:
        for _ in range(random.randint(14, 26)):
            a, h = random.uniform(0, 6.3), random.uniform(.10, .30)
            d = Vector((math.cos(a), math.sin(a), 0)) * random.uniform(.03, .15)
            o = Vector((x, y, -.02)) + d * .4
            cap.tubo([o, o + d * .5 + Vector((0, 0, h * .65)), o + d * 1.3 + Vector((0, 0, h))], [.006, .005, .0015], seg=4, sub=2, tampa=0)
    fim(ped, bisel=0)
    cap.objeto()


MESAS = {'rua': ([(-2, 9), (13.5, 8), (28, 12), (-20, 13)], [(4.2, 4.2), (17, 6), (-12, 9)]),
         'fase': ([(-44, 12), (-25, 13), (-6, 8), (9, 15), (30, 10), (46, 14)], [(-33, 8), (-15, 7), (2.5, 4.5), (19, 9), (38, 6)]),
         'trem': ([(-25, 13), (-6, 8), (9, 15), (30, 10)], [(-15, 7), (2.5, 4.5), (19, 9)])}


def fundo():
    from mathutils import noise
    for i, (y, esc, h, passo) in enumerate(((62, 1.5, 12.5, 7), (46, 1.0, 8.0, 3))):
        m = Malha('mesa', M(PAL['longe'][i], 'terra', 0))
        for cx, l in (MESAS[A.cena][i]):
            def fn(u, v, cx=cx, l=l):
                a = 2 * math.pi * u
                per = ((0, 1.75), (.30, 1.28), (.36, 1.02), (.62, .97), (.66, .86), (.97, .80), (1.0, .70), (1.001, 0))
                t = v * (len(per) - 1)
                k = min(int(t), len(per) - 2)
                hh, r = [per[k][j] + (per[k + 1][j] - per[k][j]) * (t - k) for j in (0, 1)]
                r *= 1 + .16 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, cx))) + .07 * noise.noise(Vector((math.cos(a) * 8, math.sin(a) * 8, cx + hh)))
                return Vector((cx + math.cos(a) * l * r * .5, y + math.sin(a) * l * r * .4, hh * h * (1 + .05 * noise.noise(Vector((a * 2, cx, 0)))) - .3))
            m.superficie(fn, 110, 43, True, E == 'real')
        m.objeto()
    # céu
    mat, n = M.novo('ceu')
    z = n.no('SeparateXYZ', n.no('NewGeometry', saida=0), saida=2)
    t = n.conta('DIVIDE', z, 34.0)
    c = [cor(h) for h in PAL['ceu']]
    if NOVO:
        r = n.rampa(t, [(0, c[0]), (.22, c[1]), (.62, c[2])])
    elif V in ('recorte', 'anos30'):
        r = n.rampa(t, [(0, c[0]), (.30, c[1]), (.75, c[2])])
    elif E == 'real':
        r = n.rampa(t, [(0, c[0]), (.30, c[1]), (.80, c[2])])
        nv = n.ruido(n.vezes(n.no('NewGeometry', saida=0), (.035, 1, .16)), 1.0, 8.0, .6)
        r = n.mistura(n.rampa(nv, [(.52, (0, 0, 0, 1)), (.74, (.75, .75, .75, 1))]), r, cor(PAL['nuvem']))
    else:
        k = 7 if E == 'cartum' else 11
        pts = []
        for i in range(k):
            f = i / (k - 1) * 2
            a, b = c[int(min(f, 1.999))], c[int(min(f, 1.999)) + 1]
            f -= int(min(f, 1.999))
            pts.append((i / k * .78, tuple(p + (q - p) * f for p, q in zip(a, b))))
        r = n.rampa(t, pts, 'CONSTANT')
    n.fim(n.no('Emission', r, 1.25 if E == 'real' else 1.0))
    s = Malha('ceu', mat)
    s._add([(-90, 95, -2), (90, 95, -2), (90, 95, 60), (-90, 95, 60)], [(0, 1, 2, 3)])
    o = s.objeto()
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    if NOVO:
        nv = Malha('nuvens', M.nuvem())
        for cx, cz, l in ((8.5, 9.5, 8), (15.5, 13.5, 7), (12.5, 4.5, 11), (-20, 16, 10)):
            for q in range(22):
                t = random.uniform(-1, 1)
                b = l * random.uniform(.10, .19) * (1.25 - abs(t) * .75)
                nv.bola((cx + t * l * .5, 80 + random.uniform(-1.5, 1.5), cz + random.uniform(-.2, 1.9) * (1 - abs(t)) * l * .16), (b * 1.15, b, b), 28, 18,
                        lambda p: p * (1 + .10 * noise.noise(p * 2.2 + Vector((cx, t, q)))))
        o = nv.objeto()
        o.visible_shadow = o.visible_diffuse = False
    elif E != 'real':
        if V == 'noite':
            est = Malha('estrelas', M.luz('#dfeaff', 1.2))
            for _ in range(260):
                est.caixa((random.uniform(-30, 30), 92, random.uniform(5, 30)), (.16, .1, .16))
            est.objeto().visible_shadow = False
        sol = Malha('sol', M.luz('#f4f6ff' if V == 'noite' else '#fff8e0' if V == 'recorte' else '#fff3cf' if E == 'cartum' else '#ffe7a0', 1.1))
        sol.bola((9.2 if A.cena == 'rua' else -19.5, 90, 13.5 if A.cena in ('trem', 'fase') else 14.5 if V in ('recorte', 'quadrinho') else 20 if E == 'cartum' or V == '16bits' else 15.5),
                 (5.2, .1, 5.2) if V in ('recorte', 'quadrinho') else (2.6, .1, 2.6) if V == 'noite' else (3.0, .1, 3.0) if E == 'cartum' else (4.2, .1, 4.2), 40, 20)
        nv = Malha('nuvens', M.luz(PAL['nuvem'], 1.0))
        for cx, cz, l in ((3.5, 24, 7), (14, 28, 9), (12, 13.5, 5), (-22, 27, 10)) if A.cena == 'rua' else ((-27, 15.5, 9), (-13, 11.5, 7), (12, 17.5, 9), (27, 13, 10)):
            for q in range(6):
                nv.bola((cx + (q - 2.5) * l * .19, 80, cz + random.uniform(0, .6)), (l * random.uniform(.14, .22), .2, random.uniform(.5, 1.25)), 24, 10,
                        lambda p: Vector((p.x, p.y, max(p.z, -.12))))
        for q in (sol.objeto(), nv.objeto()):
            q.visible_shadow = False


def aderecos():
    b, a = Malha('barris', M('#96603a' if E != 'real' else '#74523a', 'madeira', .35)), Malha('aros', M('#5b5550', 'metal'))
    barril(b, a, .55, .15); barril(b, a, 1.18, .02, r=.24, h=.70)
    barril(b, a, 2.62, -.85, r=.30, h=.86)
    barril(b, a, -5.15, 1.4, .27)
    c = Malha('caixotes', M('#c08a4e' if E != 'real' else '#94703f', 'madeira', .3))
    caixote(c, 3.45, .10, 0, .68, 8); caixote(c, 4.25, .18, 0, .58, -12); caixote(c, 3.68, .14, .70, .50, 24)
    caixote(c, -5.0, .12, 0, .62, 14)
    r = Malha('roda', M(PAL['escura'], 'madeira', .3))
    roda(r, a, (5.15, .30, .56), .57, -14)
    # palanque de amarrar cavalo
    p = Malha('palanque', M(PAL['mad'], 'madeira', .3))
    for x in (-.95, .18):
        p.tubo([(x, -.02, -.1), (x + .01, -.02, .5), (x, -.02, 1.0)], [.055, .05, .055], seg=10)
    p.tubo([(-1.18, -.04, .88), (-.4, -.05, .86), (.40, -.04, .89)], [.045, .05, .045], seg=10)
    # cartaz
    cz = Malha('cartaz', M('#ecd7a0', 'pano', .05))
    cz.superficie(lambda u, v: Vector((-1.72 + .44 * u, 2.215 - .02 * math.sin(v * 5) * u, 1.30 + .60 * v)), 8, 8)
    q = Malha('foto', M('#6e4a34', 'pano', .05))
    q.caixa((-1.50, 2.19, 1.60), (.27, .012, .24))
    texto('PROCURADO', (-1.50, 2.185, 1.80), .064, M('#3a1d16', 'liso'), .003)
    texto('$ 5.000', (-1.50, 2.185, 1.40), .080, M('#3a1d16', 'liso'), .003)
    pl = Malha('cactos', M({'cartum': '#4f9a53', 'real': '#5a7146', 'pixel': '#3f7d60'}[E], 'planta', .15))
    cacto(2.05, 5.2, 3.0, pl); cacto(6, 24, 4.2, pl); cacto(3.4, 33, 4.4, pl)
    # bola de feno
    t = Malha('feno', M({'cartum': '#c79a4e', 'real': '#8d6f43', 'pixel': '#b57f45'}[E], 'planta', .4))
    o = Vector((-4.25, -2.55, .30))
    for _ in range(80):
        d = Vector([random.gauss(0, 1) for _ in range(3)]).normalized()
        e = Vector([random.gauss(0, 1) for _ in range(3)]).cross(d).normalized()
        R = random.uniform(.20, .31)
        t.tubo([o + (d * math.cos(k) + e * math.sin(k)) * R * random.uniform(.88, 1.1) for k in (0, .5, 1, 1.5, 2)], [.005] * 5, seg=4, sub=3, tampa=0)
    fim(b, a, c, r, p, bisel=.004)
    cz.objeto(); q.objeto(); fim(pl, bisel=0); t.objeto()


# ---------------------------------------------------------------- personagens
def encolhe(p, f):
    """Encurta o corpo sem mexer na altura do tornozelo."""
    e = lambda q: (q[0], q[1], .125 + (q[2] - .125) * f)
    return {**p, 'pernas': [(e(a), e(b), e(c), g) for a, b, c, g in p['pernas']], 'tronco': [e(q) for q in p['tronco']],
            'bracos': [(e(a), e(b), e(c), d, t) for a, b, c, d, t in p['bracos']]}


def pistoleiro(nome, pos, virado, cores, pose, chapeu='alto', capa=True, barba=None, mascara=False, fogo=True, escala=1.0):
    """Pistoleiro original, olhando para +x. As proporções mudam conforme o estilo."""
    K = {'cartum': 1.42, 'real': 1.0, 'pixel': 1.36}[E]      # cabeça, chapéu
    KM = {'cartum': 1.40, 'real': 1.0, 'pixel': 1.34}[E]     # mãos, botas, armas
    G = {'cartum': 1.12, 'real': 1.0, 'pixel': 1.12}[E]      # volume do corpo
    if ANIMACAO:
        K, KM, G = 1.62, 1.42, 1.13
    if ANIME:
        K, KM, G = 1.50, 1.32, 1.20
        cores = {**cores, 'cabelo': cores.get('cabelo_anime', cores['cabelo'])}
    GP = GB = G                                               # grossura de pernas e braços
    if V == 'recorte':
        K, KM, G, GP, GB, pose = 1.75, 1.45, 1.28, .82, .95, encolhe(pose, .90)
    if V == 'anos30':
        K, KM, G, GP, GB, pose = 1.80, 1.70, 1.05, .52, .52, encolhe(pose, .92)
    if V == '16bits':
        K, KM, G, GP, GB, pose = 1.95, 1.65, 1.25, 1.20, 1.15, encolhe(pose, .78)
    X = Matrix.Translation(pos) @ rz(virado).to_4x4() @ Matrix.Scale(escala, 4)
    if pose.get('gira'):                    # corpo inteiro tombando: (graus, altura do eixo, deslocamento)
        gr, eixo, desl = pose['gira']
        X = X @ Matrix.Translation(Vector(desl) + Vector((0, 0, eixo))) @ ry(gr).to_4x4() @ Matrix.Translation(Vector((0, 0, -eixo)))

    def mm(parte, c, tipo, var=.05):
        return Malha(f'{nome}_{parte}', M(c, tipo, var, per=True), X, True)
    C = cores
    calca, bota, camisa, colete = mm('calca', C['calca'], 'pano'), mm('bota', C['bota'], 'couro'), mm('camisa', C['camisa'], 'pano'), mm('colete', C['colete'], 'couro')
    casaco, pele, lenco = mm('casaco', C['casaco'], 'pano'), mm('pele', C['pele'], 'pele'), mm('lenco', C['lenco'], 'pano')
    chap, fita, cinto = mm('chapeu', C['chapeu'], 'couro'), mm('fita', C['fita'], 'couro'), mm('cinto', C['cinto'], 'couro')
    aco, ouro, cabelo = mm('aco', '#8f979e', 'metal'), mm('ouro', '#e2b04a', 'metal'), mm('cabelo', C['cabelo'], 'pano')
    cabo, olho, preto = mm('cabo', '#6d3b22', 'couro'), mm('olho', '#f6efe2', 'liso'), mm('preto', '#120c0e', 'liso')
    P = pose
    iris, brilho, boca, tinta = mm('iris', '#5b3216', 'liso'), Malha(f'{nome}_brilho', M.luz('#ffffff', 1.0), X, True), mm('boca', '#5a1a1c', 'liso'), mm('tinta', '#2a1210' if ANIME else C['cabelo'], 'chapado' if ANIME else 'pano')
    mao = mm('mao', '#f7efdc' if V == 'anos30' else C['pele'], 'pele')
    rosto, sombra = mm('rosto', C['pele'], 'chapado'), mm('sombra', C['pele'], 'chapado_sombra')
    # pernas e botas
    for quadril, joelho, torn, pe in P['pernas']:
        q, j, t = Vector(quadril), Vector(joelho), Vector(torn)
        calca.tubo([q, q.lerp(j, .5), j, j.lerp(t, .45), t.lerp(j, .12)],
                   [(.105 * GP, .115 * GP), (.092 * GP, .10 * GP), (.068 * GP, .072 * GP), (.064 * GP, .068 * GP), (.058 * GP, .06 * GP)])
        d = rz(0) @ Vector((math.cos(math.radians(pe)), 0, math.sin(math.radians(pe))))
        cano = t.lerp(j, .62)
        bota.tubo([t + Vector((0, 0, -.02)), t.lerp(j, .25), cano], [(.052 * KM, .056 * KM), (.058 * KM, .062 * KM), (.072 * KM, .080 * KM)], tampa=.15)
        calc = t + Vector((0, 0, -.068 * KM)) - d * .035
        bota.tubo([calc - d * .035, calc + d * .05 + Vector((0, 0, .012)), calc + d * .16 * KM ** .5, calc + d * .265 * KM ** .5],
                  [(.043 * KM, .048 * KM), (.047 * KM, .052 * KM), (.050 * KM, .036 * KM), (.030 * KM, .020 * KM)], tampa=.7)
        bota.caixa(calc - d * .035 + Vector((0, 0, -.050 * KM)), (.075 * KM, .075 * KM, .05), ry(-pe))
        ouro.aro(calc - d * .115 + Vector((0, 0, .0)), .026 * KM, .006 * KM, (0, 1, 0), 10)
    # tronco
    T = [Vector(p) for p in P['tronco']]           # quadril, cintura, peito, ombro, pescoço
    camisa.tubo(T[:4] + [T[3].lerp(T[4], .55)], [(.108 * G, .150 * G), (.104 * G, .140 * G), (.128 * G, .178 * G), (.105 * G, .175 * G), (.058, .062)], seg=28, ref=(1, 0, 0))
    calca.tubo([T[0] + Vector((0, 0, -.07)), T[0], T[0].lerp(T[1], .4)], [(.112 * G, .155 * G), (.120 * G, .160 * G), (.112 * G, .150 * G)], seg=26, ref=(1, 0, 0))

    def aro_corpo(c, a, b, incl):
        q = Euler((0, math.radians(incl), 0)).to_matrix()
        return [Vector(c) + q @ Vector((math.cos(k * math.pi / 16) * a, math.sin(k * math.pi / 16) * b, 0)) for k in range(32)]
    # colete aberto na frente
    def fcolete(u, v):
        a = math.radians(32 + 296 * u)
        t = v * 2
        i = min(int(t), 1)
        c = T[1 + i].lerp(T[2 + i], t - i)
        ra = [.128, .146, .118][i] + ([.146, .118][i] - [.128, .146][i]) * (t - i)
        rb = [.160, .196, .186][i] + ([.196, .186][i] - [.160, .196][i]) * (t - i)
        return c + Vector((math.cos(a) * ra * G, math.sin(a) * rb * G, -.03 * (1 - v)))
    colete.superficie(fcolete, 40, 14)
    c0 = T[0].lerp(T[1], .30)
    cinto.tubo(aro_corpo(c0, .128 * G, .168 * G, 4), [(.026, .010)] * 32, seg=8, ref=(0, 0, 1), fechado=True)
    cinto.tubo(aro_corpo(c0 + Vector((0, 0, -.05)), .136 * G, .182 * G, 9), [(.028, .011)] * 32, seg=8, ref=(0, 0, 1), fechado=True)
    ouro.caixa(c0 + Vector((.137 * G, 0, 0)), (.02, .08, .065))
    for k in range(0 if ROSTO and capa else 9):
        a = math.radians(200 + k * 13)
        ouro.caixa(c0 + Vector((math.cos(a) * .150 * G, math.sin(a) * .196 * G, -.05 + .02 * math.cos(a))), (.014, .014, .05))
    q = P['pernas'][0]
    h0 = Vector(q[0]) + Vector((.0, -.105 * G, -.03))
    if not (ROSTO and capa):     # com casaco fechado, o coldre fica escondido
        cinto.tubo([h0, h0.lerp(Vector(q[1]) + Vector((0, -.10, 0)), .55)], [(.030, .062), (.022, .040)], seg=12, sub=2)
    if capa:   # aba do casaco ao vento
        def faba(u, v):
            a = math.radians(48 + 264 * u)
            s = v
            r = (1 - .06 * max(0, 1 - s * 8) if ROSTO else 1) + s * .55 + .10 * s * math.sin(a * 6 + 1) + .05 * s * math.sin(a * 11)
            c = T[1] + Vector((-.03 * (min(1, s * 5) if ROSTO else 1), 0, .05 if ROSTO else .02)) + Vector((-.30 * s ** 1.6 * max(0, -math.cos(a) + .35), 0, -.66 * s + .10 * s * s * max(0, -math.cos(a))))
            if P.get('vento'):       # galopando: o casaco voa para trás
                fw = P.get('fase', 0)
                fv = float(P['vento'])
                c += Vector((-.62 * s ** 1.15, 0, .44 * s + .07 * s * math.sin(fw - s * 3.2))) * fv
                r = 1 + s * (.30 * fv + .50 * (1 - fv)) + .07 * s * math.sin(a * 6 + fw)
            return c + Vector((math.cos(a) * .142 * G * r, math.sin(a) * .176 * G * r, .035 * s * math.sin(a * 6)))
        casaco.superficie(faba, 96, 22)

        def fcorpo(u, v):
            a = math.radians(44 + 272 * u)
            t = v * 2
            i = min(int(t), 1)
            c = T[1 + i].lerp(T[2 + i], t - i)
            A1, B1 = [.140, .160, .128], [.174, .212, .204]
            return c + Vector((math.cos(a) * (A1[i] + (A1[i + 1] - A1[i]) * (t - i)) * G, math.sin(a) * (B1[i] + (B1[i + 1] - B1[i]) * (t - i)) * G, 0))
        casaco.superficie(fcorpo, 48, 14)
    manga = casaco if capa else camisa
    # braços, mãos e revólveres
    for om, cot, pul, mira, atira in P['bracos']:
        o, c, p = Vector(om), Vector(cot), Vector(pul)
        d = Vector(mira).normalized()
        manga.tubo([T[3].lerp(o, .55), o, o.lerp(c, .5), c, c.lerp(p, .5), p], [.075 * GB, (.098 if ANIME else .083) * GB, (.078 if ANIME else .068) * GB, .062 * GB, (.068 if ANIME else .056) * GB, .054 * GB * KM ** .5], tampa=.4)
        camisa.tubo([p - d * .01, p + d * .03], [.047 * KM ** .6] * 2, sub=1, tampa=.2)
        lado, cima = Vector((0, 1, 0)), None
        cima = d.cross(lado) * -1
        if cima.z < 0:
            cima = -cima
        m = p + d * .075 * KM
        mao.tubo([p + d * .02, m, m + d * .035 * KM], [(.027 * KM, .038 * KM), (.030 * KM, .044 * KM), (.024 * KM, .036 * KM)], sub=2)
        gx = m + d * .030 * KM
        for k in range(3):
            z0 = gx + cima * (.018 - .024 * k) * KM
            mao.tubo([z0 - lado * .034 * KM, z0 + d * .030 * KM - lado * .022 * KM, z0 + d * .032 * KM + lado * .02 * KM], [.0125 * KM] * 3, seg=8, sub=3)
        mao.tubo([m + cima * .02 * KM + lado * .02 * KM, gx + cima * .050 * KM], [.014 * KM, .011 * KM], seg=8)
        if atira is None:            # esta mão segura outra coisa (rédea)
            continue
        W = lambda a, b=0, l=0: gx + (d * a + cima * b + lado * l) * KM
        cabo.tubo([W(.012, .050), W(-.004, .005), W(-.022, -.052)], [(.013 * KM, .020 * KM), (.013 * KM, .018 * KM), (.016 * KM, .024 * KM)], seg=10)
        aco.tubo([W(.010, .062), W(.105, .062)], [(.012 * KM, .024 * KM)] * 2, seg=8, sub=1, tampa=.1)
        aco.tubo([W(.035, .060), W(.090, .060)], [.0255 * KM] * 2, seg=12, sub=1, tampa=.15)
        aco.tubo([W(.095, .068), W(.270, .068)], [.0115 * KM] * 2, seg=10, sub=1, tampa=.1)
        aco.tubo([W(.100, .048), W(.200, .048)], [.007 * KM] * 2, seg=8, sub=1, tampa=.1)
        aco.tubo([W(.012, .070), W(-.012, .096)], [.007 * KM, .010 * KM], seg=6, sub=1)
        aco.tubo([W(.262, .078), W(.262, .090)], [.004 * KM] * 2, seg=6, sub=1)
        aco.tubo([W(.030, .038), W(.050, .012), W(.078, .036)], [.0045 * KM] * 3, seg=6)
        if fogo and atira:
            b = W(.285, .068)
            f = Malha('clarao', M.luz('#ff7a1a' if V == 'noite' else '#ffb52e' if ANIMACAO else '#ff8a1e' if E == 'real' else '#ffd23f', {'cartum': 1.15, 'real': 1.5 if ANIMACAO else 5, 'pixel': 1.7}[E]), X)
            nuc = Malha('nucleo', M.luz('#fff6d2', {'cartum': 1.3, 'real': 1.6 if ANIMACAO else 14, 'pixel': 2.2}[E]), X)
            kf = .62 if E == 'real' else 1.0
            f.tubo([b, b + d * .10 * kf, b + d * .34 * kf], [.022 * kf, .062 * kf, .003], seg=12, tampa=0)
            for s, t in ((cima, .16), (-cima, .16), (lado, .10), (-lado, .10)):
                f.tubo([b + d * .03, b + (d * .13 + s * t) * kf], [.030 * kf, .002], seg=8, sub=3, tampa=0)
            nuc.tubo([b, b + d * .07 * kf, b + d * .20 * kf], [.013 * kf, .034 * kf, .002], seg=10, tampa=0)
            f.objeto(); nuc.objeto()
            l = bpy.data.lights.new('tiro', 'POINT')
            l.color, l.energy, l.shadow_soft_size = (1, .66, .28), {'cartum': 7, 'real': 26, 'pixel': 32}[E], .05
            ob = bpy.data.objects.new('tiro', l)
            ob.location = X @ (b + d * .12 - lado * .10)
            cena.collection.objects.link(ob)
    # cabeça
    H = T[4] + Vector(P.get('cabeca', (.03, 0, .115))) + Vector((0, 0, .115 * (K - 1)))
    pele.tubo([T[3].lerp(T[4], .3), H + Vector((-.02, 0, -.03 * K))], [.055 * G, .054 * G], tampa=0)

    if ROSTO:            # vira o rosto um pouco para a câmera
        g = (-30 if math.cos(math.radians(virado)) > 0 else 30) * (1.35 if ANIME else 1) * (1.15 if nome == 'heroi' else .8)
        XH = X @ Matrix.Translation(H) @ rz(g).to_4x4() @ Matrix.Translation(-H)
        for q in (rosto, sombra, pele, olho, preto, iris, brilho, boca, tinta, cabelo, lenco, chap, fita):
            q.xf = XH
        cabeca(V, H, K, dict(pele=pele, olho=olho, preto=preto, iris=iris, brilho=brilho, boca=boca, tinta=tinta, cabelo=cabelo, lenco=lenco, rosto=rosto, sombra=sombra),
               barba, mascara, nome == 'heroi')
        lenco.xf = X

    def cranio(p):
        q = p.copy()
        if p.z < 0:
            q.y *= 1 - .30 * p.z * p.z
            q.x = p.x * (1 - .18 * -p.z) + .16 * -p.z
        return q
    if not ROSTO:
        pele.bola(H, (.098 * K, .080 * K, .122 * K), 28, 18, cranio)
        f = lambda x, y, z: H + Vector((x, y, z)) * K
        pele.tubo([f(.090, 0, .025), f(.118, 0, -.012), f(.092, 0, -.022)], [.012 * K, .019 * K, .014 * K], seg=10)
        for l in (-1, 1):
            pele.bola(f(-.012, l * .080, -.004), (.020 * K, .011 * K, .030 * K), 10, 8)
            olho.bola(f(.080, l * .034, .016), (.013 * K, .018 * K, .012 * K), 10, 8)
            preto.bola(f(.090, l * .036, .015), (.007 * K, .009 * K, .010 * K), 8, 6)
            cabelo.tubo([f(.090, l * .014, .034), f(.088, l * .040, .042), f(.066, l * .062, .034)], [.007 * K, .009 * K, .005 * K], seg=8)
            cabelo.tubo([f(-.004, l * .076, .06), f(.004, l * .079, .0), f(.012, l * .074, -.034)], [(.010 * K, .020 * K), (.008 * K, .018 * K), (.004 * K, .008 * K)], seg=8, ref=(0, 1, 0))
            if barba:
                cabelo.tubo([f(.112, l * .004, -.036), f(.104, l * .034, -.044), f(.080, l * .060, -.070), f(.078, l * .068, -.092)], [.011 * K, .013 * K, .009 * K, .003 * K], seg=8)
        cabelo.bola(f(-.022, 0, .022), (.092 * K, .083 * K, .104 * K), 22, 14)
        if barba == 'cheia':
            cabelo.bola(f(.020, 0, -.070), (.088 * K, .070 * K, .068 * K), 18, 12)
        if mascara:
            lenco.bola(f(.014, 0, -.052), (.106 * K, .086 * K, .078 * K), 24, 14, lambda p: Vector((p.x, p.y, p.z * (1.5 if p.z < 0 else .75))))
    lenco.tubo(aro_corpo(T[4] + Vector((.005, 0, .0)), .082 * G, .086 * G, 12), [(.034, .024)] * 32, seg=10, ref=(0, 0, 1), fechado=True)
    lenco.superficie(lambda u, v: T[4] + Vector((.088 * G + .035 * math.sin(v * 3), (u - .5) * .19 * (1 - v), -.01 - .17 * v)), 10, 10)
    for s in (-1, 1):
        lenco.tubo([T[4] + Vector((-.09, 0, 0)), T[4] + Vector((-.19, s * .03, .03)), T[4] + Vector((-.30, s * .05, .01 + .03 * s))], [(.010, .022), (.008, .034), (.004, .012)], seg=8, ref=(0, 1, 0))
    # chapéu
    B = Matrix.Translation(H + Vector((-.012, 0, .068)) * K) @ ry(P.get('chapeu', 4)).to_4x4()
    if ROSTO:                # cabeça maior: copa mais larga e chapéu um pouco mais alto
        B = Matrix.Translation(Vector((0, 0, .020 if ANIME else .026)) * K) @ B @ Matrix.Diagonal((1.17, 1.24, 1.08, 1))
    aba, alt = (.215, .150) if chapeu == 'alto' else (.185, .118)
    aba *= K ** .9 / K * 1.04

    def faba2(u, v):
        a, r = 2 * math.pi * u, .080 + (aba - .080) * v
        x, y = math.cos(a) * r * 1.10, math.sin(a) * r * .98
        z = 2.3 * max(0, abs(y) - .06) ** 1.6 * (1 if chapeu == 'alto' else .5) - .9 * max(0, abs(x) - .10) ** 2 * (1 if x > 0 else .5)
        return B @ (Vector((x, y, z)) * K)
    chap.superficie(faba2, 56, 10, True)

    def fcopa(u, v):
        a = 2 * math.pi * u
        if v < .7:
            t = v / .7
            r, z = 1 - .16 * t ** 1.5, alt * t
        else:
            t = (v - .7) / .3
            r, z = .84 * math.cos(t * math.pi / 2) ** .8 if t < .999 else 0, alt + .022 * math.sin(t * math.pi / 2)
        x, y = math.cos(a) * .100 * r, math.sin(a) * .084 * r
        s = max(0, (z / alt - .45) / .55)
        z -= s * .045 * math.exp(-(y / .030) ** 2)
        if x > 0:
            y *= 1 - .42 * s * (x / .1)
        return B @ (Vector((x, y, z)) * K)
    chap.superficie(fcopa, 48, 24, True)
    fita.tubo([B @ (Vector((math.cos(k * math.pi / 16) * .1005, math.sin(k * math.pi / 16) * .0845, .016)) * K) for k in range(32)], [(.013 * K, .0045 * K)] * 32, seg=8, ref=(0, 0, 1), fechado=True)
    if E != 'real':        # nos estilos de tons, a sombra do chapéu apagaria o rosto
        for q in (chap, fita):
            q.objeto(CONT, ESP_PER).visible_shadow = False
            q.v = []
    if ANIME or V == 'anos30':             # traços do rosto já são tinta: sem contorno em volta deles
        preto.objeto()
        preto.v = []
    fim(calca, bota, camisa, pele, mao, chap, fita, cinto, aco, ouro, cabelo, cabo, preto, bisel=0)
    fim(rosto, bisel=0)
    for q in (sombra, olho, iris, brilho, boca, tinta):
        if q.v:
            q.objeto()
    fim(colete, casaco, lenco, bisel=0, solidez=.012)


POSE_HEROI = dict(
    pernas=[((-.03, -.095, .90), (-.17, -.15, .50), (-.43, -.17, .125), 0), ((.03, .095, .90), (.31, .13, .56), (.33, .14, .125), 0)],
    tronco=[(0, 0, .93), (.01, 0, 1.06), (.03, 0, 1.28), (.035, 0, 1.43), (.055, 0, 1.52)],
    bracos=[((.03, -.215, 1.42), (.24, -.30, 1.30), (.50, -.24, 1.41), (1, .02, .03), True),
            ((.04, .215, 1.42), (.10, .36, 1.17), (.40, .32, 1.19), (1, -.02, .02), False)], chapeu=6)
POSE_VILAO = dict(
    pernas=[((-.02, -.095, .84), (.20, -.17, .50), (.03, -.18, .125), 0), ((.02, .095, .84), (.02, .20, .44), (-.36, .20, .125), 0)],
    tronco=[(0, 0, .87), (-.01, 0, 1.0), (-.03, 0, 1.22), (-.04, 0, 1.37), (-.02, 0, 1.46)],
    bracos=[((-.03, -.215, 1.36), (.10, -.33, 1.14), (.38, -.27, 1.22), (1, .02, .05), False),
            ((-.04, .215, 1.36), (-.20, .40, 1.44), (-.16, .42, 1.70), (.35, 0, 1), False)], chapeu=-4)
POSE_VARANDA = dict(
    pernas=[((0, -.095, .90), (.10, -.12, .50), (.02, -.12, .125), 0), ((0, .095, .90), (.02, .12, .5), (-.12, .13, .125), 0)],
    tronco=[(0, 0, .93), (.02, 0, 1.06), (.07, 0, 1.27), (.09, 0, 1.41), (.12, 0, 1.49)],
    bracos=[((.09, -.215, 1.40), (.26, -.30, 1.22), (.50, -.24, 1.20), (1, 0, -.42), False),
            ((.09, .215, 1.40), (.16, .34, 1.18), (.38, .22, 1.16), (1, 0, -.3), False)], cabeca=(.045, 0, .10), chapeu=16)

HEROI = dict(calca='#4a4f68', bota='#5b3423', camisa='#efe3c8', colete='#8d4a2a', casaco='#23787c', pele='#d39a6e', lenco='#d8402f',
             chapeu='#d8a552', fita='#5a2a1c', cinto='#4b2a1b', cabelo='#4a2618', cabelo_anime='#8a3a1e')
VILAO = dict(calca='#5c4a3a', bota='#33231d', camisa='#a03a48', colete='#34303c', casaco='#34303c', pele='#c98d65', lenco='#e8d9b0',
             chapeu='#3c3338', fita='#a83a34', cinto='#6a4025', cabelo='#1f1614')
OLHEIRO = dict(calca='#5a5560', bota='#33231d', camisa='#d6a640', colete='#5c3a28', casaco='#5c3a28', pele='#c98d65', lenco='#4a6a9a',
               chapeu='#7a4a30', fita='#2c1c18', cinto='#4b2a1b', cabelo='#2a1a14')

if A.cena == 'trem':
    import trem
    fundo()
    quadro = trem.montar(globals())
    iq, nq = [int(x) for x in A.quadro.split('/')]
    quadro(iq, nq, True)
elif A.cena == 'rua':
    terreno(); fundo(); saloon(); armazem(); aderecos()
    pistoleiro('heroi', (-1.75, -1.45, 0), -14, HEROI, POSE_HEROI, barba='bigode')
    pistoleiro('vilao', (3.55, -1.20, 0), 194, VILAO, POSE_VILAO, chapeu='baixo', capa=False, mascara=True)
    pistoleiro('olheiro', (.15, 1.25, 3.08), 197, OLHEIRO, POSE_VARANDA, chapeu='baixo', capa=False, barba='cheia')

    # rastro da bala
    if E != 'real':
        r = Malha('rastro', M.luz('#fff0b0', 1.3))
        r.tubo([(.55, -1.66, 1.64), (1.45, -1.70, 1.66)], [.004, .017], seg=8, sub=1)
        r.objeto().visible_shadow = False

# ---------------------------------------------------------------- luz, câmera e saída
sol = bpy.data.lights.new('sol', 'SUN')
az, el = {'cartum': (-38, 47), 'real': (60, 23), 'pixel': (52, 24)}[E]      # de onde vem: graus a partir de -y
if NOVO:
    az, el = (38, 44) if ANIMACAO else (34, 40)
if V in ('recorte', 'quadrinho'):
    az, el = (48, 30) if V == 'recorte' else (50, 36)
if V in ('anos30', '16bits'):
    az, el = 34, 42
if V == 'noite':
    az, el = 40, 50
if V == 'cartumtarde':
    az, el = 42, 27
sol.energy, sol.angle = {'cartum': 3.3, 'real': 7.5, 'pixel': 3.1}[E], math.radians({'cartum': .5, 'real': .9, 'pixel': .3}[E])
sol.color = {'cartum': (1, .97, .90), 'real': (1, .66, .40), 'pixel': (1, .86, .74)}[E]
if ANIMACAO:
    sol.energy, sol.angle, sol.color = 4.6, math.radians(3.5), (1, .90, .76)
if ANIME:
    sol.color = (1, .98, .94)
if V == 'noite':
    sol.energy, sol.color = .34, (.45, .62, 1)
so = bpy.data.objects.new('sol', sol)
origem = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
so.rotation_euler = origem.to_track_quat('Z', 'Y').to_euler()
cena.collection.objects.link(so)
w = bpy.data.worlds.new('mundo')
w.use_nodes = True
cena.world = w
n = Nos(w.node_tree)
n.fim(n.no('Background', cor({'cartum': '#a9c4e6', 'real': '#93a9cc', 'pixel': '#7a62b0'}[E]), {'cartum': .16, 'real': .42, 'pixel': .16}[E]), 'OutputWorld')

if ANIMACAO:
    n = Nos(w.node_tree)
    n.fim(n.no('Background', cor('#a8cdf0'), .85), 'OutputWorld')

if E == 'real' and not NOVO:   # poeira no ar
    mat, n = M.novo('poeira')
    v = n.no('VolumePrincipled')
    nd = v.node
    nd.inputs['Color'].default_value = cor('#ffdcb4')
    nd.inputs['Density'].default_value = .0045
    nd.inputs['Anisotropy'].default_value = .45
    mat.node_tree.links.new(v, mat.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
    p = Malha('poeira', mat)
    p.caixa((0, 36, 7), (44, 108, 14.5))
    p.objeto()

cam = bpy.data.cameras.new('camera')
cam.lens, cam.clip_end = 50, 300
co = bpy.data.objects.new('camera', cam)
co.location = (0, -15.4, 2.75)
co.rotation_euler = (Vector((0, 0, 2.18)) - Vector((0, -1.4, 0)) - Vector((0, -15.4, 2.75))).to_track_quat('-Z', 'Y').to_euler()
if E == 'real':
    cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = True, 14.0, 1.0
if A.perto:
    alvo = Vector((-1.10, -1.55, 1.50))
    cam.lens = 118
    co.location = alvo + Vector((.25, -8.0, .12))
    co.rotation_euler = (alvo - co.location).to_track_quat('-Z', 'Y').to_euler()
    if E == 'real':
        cam.dof.focus_distance, cam.dof.aperture_fstop = 7.9, 2.0
cena.collection.objects.link(co)
cena.camera = co
rd = cena.render
rd.resolution_x, rd.resolution_y = {'16bits': (384, 216), 'poente': (640, 360)}.get(V, (480, 270)) if E == 'pixel' else (1920, 1080)
rd.resolution_percentage = 50 if A.rascunho and E != 'pixel' else 100
rd.image_settings.file_format = 'PNG'
if E == 'real':
    rd.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'OPTIX'
    c = cena.cycles
    c.device, c.samples, c.use_denoising, c.denoiser = 'GPU', 48 if A.rascunho else 200, True, 'OPENIMAGEDENOISE'
    c.max_bounces, c.volume_bounces = 6, 1
    cena.view_settings.view_transform = 'AgX'
    cena.view_settings.look = 'AgX - High Contrast'
    cena.view_settings.exposure = .15
    if ANIMACAO:
        cena.view_settings.look = 'None'
        cena.view_settings.view_transform = 'Khronos PBR Neutral'
        cena.view_settings.exposure = 0
else:
    rd.engine = 'BLENDER_EEVEE'
    cena.eevee.taa_render_samples = 16 if A.rascunho else 64
    cena.view_settings.view_transform = 'Standard'
    if E == 'pixel':
        rd.filter_size = .01
rd.filepath = os.path.abspath(A.saida)
if A.blend:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend))
if A.cena in ('fase', 'sprites'):
    import importlib
    importlib.import_module(A.cena).renderizar(globals())
elif A.anima:
    parte, partes = [int(x) for x in A.anima.split('/')]
    rd.resolution_x, rd.resolution_y = 1280, 720
    cena.eevee.taa_render_samples = 24
    for i in range(parte, nq, partes):
        quadro(i, nq)
        rd.filepath = os.path.join(os.path.abspath(A.saida), f'{i:03d}.png')
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(write_still=True)
print('PRONTO', rd.filepath)
