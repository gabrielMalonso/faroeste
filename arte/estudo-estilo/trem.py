"""Cena da perseguição: pistoleiro a cavalo ao lado de um trem a vapor. Tudo que se move é função do quadro."""
import math, random
import bpy
from mathutils import Euler, Matrix, Vector, noise

L = 15.6            # metros percorridos em uma volta da animação
CICLOS = 3          # galopes por volta
TR = .62            # altura do topo do trilho
YT = 3.3            # eixo do trem
g = None            # nomes de cena.py


def V(x, y, z):
    return Vector((x, y, z))


def malha(nome, cor, tipo='liso', var=.12, xf=None, per=False, **k):
    return g['Malha'](nome, g['M'](cor, tipo, var, **k), xf, per)


# ------------------------------------------------------------------ mundo que passa
def repetido(itens, fn):
    """Desenha cada item em três voltas, idêntico em todas, para a emenda não aparecer."""
    for i, it in enumerate(itens):
        for k in (-1, 0, 1):
            random.seed(9000 + i)
            fn(it, k * L)


def chao():
    objs = []
    sobe = lambda y: max(0, min(1, (y - 1.25) / .75))

    def solo(y0, y1, ny, cor, nome):
        m = malha(nome, cor, 'terra_loop', 0)

        def fn(u, v):
            x, y = -L + 3 * L * u, y0 + (y1 - y0) * v
            a = 2 * math.pi * x / L
            n = noise.noise(V(math.cos(a) * 3, math.sin(a) * 3, y * 1.3)) * .05
            t = sobe(y)
            return V(x, y, n * (1 - t) + .40 * t * t * (3 - 2 * t) + (.05 * noise.noise(V(math.cos(a) * 9, math.sin(a) * 9, y * 3)) if 0 < t < 1 else 0))
        m.superficie(fn, 700, ny)
        m.gc = [V(math.cos(2 * math.pi * p.x / L) * L / 6.283, math.sin(2 * math.pi * p.x / L) * L / 6.283, p.y * 2.2) for p in m.v]
        objs.append(m.objeto())
    solo(-9, 9, 150, g['PAL']['terra'], 'chao')
    pl = malha('planicie', g['PAL']['terra'], 'liso', 0)
    pl.superficie(lambda u, v: V(-80 + 160 * u, 8.9 + 60 * v, .39), 12, 12)
    pl.objeto()
    random.seed(4)
    ped = malha('pedras', '#a98a6b', 'planta', .4)
    repetido([(random.uniform(0, L), random.uniform(-4.8, 1.1), random.uniform(.012, .05)) for _ in range(120)],
             lambda i, dx: ped.bola((i[0] + dx, i[1], i[2] * .4), (i[2] * 1.4, i[2], i[2] * .8), 9, 6))
    cap = malha('capim', '#c9a04a', 'planta', .4)

    def tufo(i, dx):
        for _ in range(int(i[2])):
            a, h = random.uniform(0, 6.3), random.uniform(.10, .30) * i[3]
            d = V(math.cos(a), math.sin(a), 0) * random.uniform(.03, .15)
            o = V(i[0] + dx, i[1], .30 * sobe(i[1])) + d * .4
            cap.tubo([o, o + d * .5 + V(0, 0, h * .65), o + d * 1.4 + V(-.06, 0, h)], [.010, .008, .002], seg=4, sub=2, tampa=0)
    repetido([(random.uniform(0, L), random.uniform(1.25, 1.7), 9, 1.0) for _ in range(70)]
             + [(random.uniform(0, L), random.uniform(-4.4, .6), 16, 1.1) for _ in range(12)], tufo)
    # dormentes, trilhos e brita
    dor = malha('dormentes', '#8a5a36', 'madeira', .35)
    repetido([k * .65 for k in range(24)], lambda x, dx: dor.caixa(V(x + dx, YT, TR - .19), (.27, 2.75, .16)))
    bri = malha('brita', '#b98f64', 'planta', .35)
    repetido([(random.uniform(0, L), random.uniform(1.85, 2.35), random.uniform(.03, .075)) for _ in range(190)],
             lambda i, dx: bri.bola((i[0] + dx, i[1], .40), (i[2] * 1.3, i[2], i[2]), 8, 5))
    # postes de telégrafo e cactos lá atrás
    pos = malha('postes', '#7b5233', 'madeira', .2)

    def poste(x, dx):
        pos.tubo([V(x + dx, 7.2, 0), V(x + dx, 7.2, 5.6)], [.10, .08], seg=10, sub=1)
        pos.caixa(V(x + dx, 7.15, 5.0), (1.3, .10, .12))
    repetido([1.5, 1.5 + L / 2], poste)
    fio = malha('fios', '#4a2f28', 'liso')
    for dz in (-.5, .5):
        def vao(x, dx, dz=dz):
            p = [V(x + dx + dz + L / 2 * k / 8, 7.15, 5.1 - .35 * math.sin(math.pi * k / 8)) for k in range(9)]
            fio.tubo(p, [.012] * 9, seg=5, sub=1, tampa=0)
        repetido([1.5, 1.5 + L / 2], vao)
    cac = malha('cactos', '#4f9a53', 'planta', .15)

    def cacto(i, dx):
        x, y, h = i
        b = lambda pts, r: cac.tubo([V(x + dx + a, y, c * h) for a, c in pts], [r] * len(pts), seg=16, tampa=.9)
        b([(0, 0), (.02, .5), (0, 1)], .20)
        b([(.1, .42), (.48, .45), (.58, .6), (.58, .82)], .13)
        b([(-.1, .3), (-.42, .33), (-.5, .47), (-.5, .66)], .12)
    repetido([(5.2, 10, 3.0), (12.6, 13, 3.6), (8.9, 16, 2.6)], cacto)
    E = g['ESP_CEN']
    for m in (ped, bri, cac):
        objs.append(m.objeto(g['CONT_CEN'], E))
    objs += [dor.objeto(g['CONT_CEN'], E, .01), pos.objeto(g['CONT_CEN'], E, .006), cap.objeto(), fio.objeto()]
    # trilho não precisa andar
    tri = malha('trilhos', '#8f98a6', 'metal', 0)
    for y in (YT - .72, YT + .72):
        tri.caixa(V(0, y, TR - .035), (40, .07, .07))
        tri.caixa(V(0, y, TR - .10), (40, .15, .03))
    tri.objeto(g['CONT_CEN'], E)
    return objs


# ------------------------------------------------------------------ trem
VERM, PRETO, OURO, CREME = '#c23a2c', '#2f3338', '#e6ac3a', '#f2dfae'


def roda_trem(r, raios, grossa):
    """Roda centrada na origem, eixo em y."""
    a, b = malha('roda', OURO, 'liso', 0), malha('aro_roda', '#5a5f68', 'metal', 0)
    for q, m, e, l in ((r - .085, a, .055 * grossa, .10), (r - .02, b, .035, .13)):
        pts = [V(math.cos(2 * math.pi * k / 48) * q, 0, math.sin(2 * math.pi * k / 48) * q) for k in range(48)]
        m.tubo(pts, [(l, e)] * 48, seg=10, ref=(0, 1, 0), fechado=True)
    for k in range(raios):
        t = 2 * math.pi * k / raios
        d = V(math.cos(t), 0, math.sin(t))
        a.tubo([d * .08, d * (r - .10)], [.042 * grossa, .030 * grossa], seg=8, sub=1)
    a.tubo([V(0, -.12, 0), V(0, .10, 0)], [.17 * grossa, .17 * grossa], seg=20, sub=1, tampa=.25)
    c = malha('cubo', VERM, 'liso', 0)
    c.tubo([V(0, -.17, 0), V(0, -.10, 0)], [.085 * grossa] * 2, seg=16, sub=1, tampa=.3)
    return [m.objeto(g['CONT_CEN'], .012) for m in (a, b, c)]


RODAS = [(-2.45, .82, 14, 1.0, CICLOS), (-.45, .82, 14, 1.0, CICLOS), (1.75, .42, 8, .72, 2 * CICLOS), (2.95, .42, 8, .72, 2 * CICLOS),
         (-7.5, .42, 8, .72, 2 * CICLOS), (-5.4, .42, 8, .72, 2 * CICLOS)]


def trem():
    ve, pr, ou, cr = malha('trem_vermelho', VERM, 'liso', 0), malha('trem_preto', PRETO, 'couro', 0), malha('trem_ouro', OURO, 'metal', 0), malha('trem_creme', CREME, 'liso', 0)
    es, tet, mad = malha('trem_escuro', '#7d2622', 'liso', 0), malha('teto', '#3d4148', 'liso', 0), malha('toras', '#a8703c', 'madeira', .3)
    z = lambda h: TR + h
    yf = YT - .80                     # lado da frente (perto da câmera)
    # chassi
    pr.caixa(V(-.3, YT, z(.98)), (8.0, 1.1, .22))
    ve.caixa(V(.85, yf + .06, z(1.52)), (5.5, .42, .07)); ou.caixa(V(.85, yf - .16, z(1.52)), (5.5, .03, .09))
    # caldeira
    cz = z(2.22)
    pr.tubo([V(-2.0, YT, cz + .10), V(-1.1, YT, cz + .10), V(-.35, YT, cz), V(3.0, YT, cz)], [.80, .80, .64, .64], seg=40, sub=6, tampa=0)
    tet.tubo([V(3.0, YT, cz), V(3.72, YT, cz)], [.68, .68], seg=40, sub=1, tampa=.10)
    pr.tubo([V(3.74, YT, cz), V(3.84, YT, cz)], [.42, .40], seg=30, sub=1, tampa=.15)
    ou.tubo([V(3.86, YT, cz), V(3.92, YT, cz)], [.10, .08], seg=16, sub=1)
    for x, r in ((-1.15, .815), (-.30, .652), (.75, .652), (1.85, .652), (2.95, .70)):
        ou.tubo([V(x - .05, YT, cz + (.10 if r > .8 else 0)), V(x + .05, YT, cz + (.10 if r > .8 else 0))], [r, r], seg=40, sub=1, tampa=0)
    # corrimão, placa com número
    ou.tubo([V(-1.7, yf + .04, cz + .42), V(3.4, yf + .04, cz + .42)], [.020, .020], seg=8, sub=1)
    for x in (-.8, .4, 1.5, 2.6):
        ou.tubo([V(x, yf + .04, cz + .42), V(x, YT - .55, cz + .36)], [.018, .018], seg=6, sub=1)
    ou.caixa(V(1.30, YT - .66, cz + .02), (.72, .05, .34)); es.caixa(V(1.30, YT - .69, cz + .02), (.64, .03, .26))
    g['texto']('1891', (1.30, YT - .71, cz + .02), .24, g['M'](CREME, 'liso', 0), .008)
    # chaminé em balão, domos, sino, farol
    x = 3.30
    pr.tubo([V(x, YT, cz + .55), V(x, YT, cz + .95)], [.21, .19], seg=24, sub=1, tampa=0)
    ve.tubo([V(x, YT, cz + .92), V(x, YT, cz + 1.02), V(x, YT, cz + 1.42), V(x, YT, cz + 1.60), V(x, YT, cz + 1.86)], [.20, .24, .56, .56, .34], seg=30, sub=1, tampa=0)
    ou.tubo([V(x, YT, cz + 1.44), V(x, YT, cz + 1.58)], [.585, .585], seg=30, sub=1, tampa=0)
    pr.tubo([V(x, YT, cz + 1.84), V(x, YT, cz + 1.94)], [.38, .38], seg=30, sub=1, tampa=.1)
    for x, r, m in ((.25, .30, ve), (-1.05, .34, ou)):
        m.tubo([V(x, YT, cz + .50), V(x, YT, cz + .86), V(x, YT, cz + 1.02)], [r, r, r * .80], seg=28, sub=4, tampa=.5)
        (ou if m is ve else ve).tubo([V(x, YT, cz + .72), V(x, YT, cz + .80)], [r * 1.09, r * 1.09], seg=28, sub=1, tampa=0)
        ou.bola(V(x, YT, cz + 1.24), .075, 14, 10)
    x = 1.65
    for d in (-.24, .24):
        pr.tubo([V(x + d, YT, cz + .55), V(x + d, YT, cz + 1.12)], [.028, .028], seg=8, sub=1)
    pr.tubo([V(x - .26, YT, cz + 1.12), V(x + .26, YT, cz + 1.12)], [.028, .028], seg=8, sub=1)
    ou.tubo([V(x, YT, cz + 1.08), V(x, YT, cz + .98), V(x, YT, cz + .80), V(x, YT, cz + .70)], [.05, .12, .15, .22], seg=22, sub=3, tampa=0)
    ve.caixa(V(3.82, YT, cz + .98), (.46, .52, .56)); ve.caixa(V(3.82, YT, cz + 1.30), (.56, .62, .07))
    ou.tubo([V(4.05, YT, cz + .98), V(4.14, YT, cz + .98)], [.21, .23], seg=24, sub=1, tampa=0)
    cr.tubo([V(4.08, YT, cz + .98), V(4.13, YT, cz + .98)], [.19, .19], seg=24, sub=1, tampa=.3)
    yc = YT - .99                     # a cabine é mais larga: cobre o aro da roda
    # cabine com janelas vazadas
    x0, x1, zb, zt = -4.35, -2.0, z(1.14), z(3.30)
    for y in (yc, YT + .80):
        ve.caixa(V((x0 + x1) / 2, y, (zb + z(2.15)) / 2), (x1 - x0, .08, z(2.15) - zb))
        ve.caixa(V((x0 + x1) / 2, y, z(3.17)), (x1 - x0, .08, .30))
        for xx, l in ((x0 + .12, .24), ((x0 + x1) / 2, .22), (x1 - .12, .24)):
            ve.caixa(V(xx, y, z(2.6)), (l, .08, .95))
    pr.caixa(V(x1 - .02, YT, z(2.1)), (.06, 1.5, 2.1))
    pr.caixa(V((x0 + x1) / 2, YT + .3, z(1.5)), (x1 - x0 - .1, .6, 1.2))
    for xx in (x0 + .64, x1 - .64):       # molduras
        for d in (-1, 1):
            cr.caixa(V(xx + d * .41, yc - .05, z(2.59)), (.06, .05, .92))
            cr.caixa(V(xx, yc - .05, z(2.59) + d * .445), (.88, .05, .06))
    for d in (-1, 1):                     # friso dourado
        ou.caixa(V((x0 + x1) / 2, yc - .05, z(1.60) + d * .36), (x1 - x0 - .3, .03, .035))
        ou.caixa(V((x0 + x1) / 2 + d * (x1 - x0 - .3) / 2, yc - .05, z(1.60)), (.035, .03, .75))
    es.caixa(V((x0 + x1) / 2, yc - .045, z(1.60)), (x1 - x0 - .34, .02, .66))
    tet.superficie(lambda u, v: V(x0 - .28 + (x1 - x0 + .60) * u, YT - 1.18 + 2.26 * v, z(3.32) + .34 * math.sin(math.pi * v) ** .8), 4, 24)
    tet.caixa(V((x0 + x1) / 2 + .02, YT - 1.18, z(3.32)), (x1 - x0 + .60, .05, .09))
    # cilindro do pistão e limpa-trilhos
    ou.tubo([V(1.95, yf - .02, z(.80)), V(2.85, yf - .02, z(.80))], [.27, .27], seg=26, sub=1, tampa=.15)
    ve.tubo([V(2.05, yf - .02, z(.80)), V(2.75, yf - .02, z(.80))], [.285, .285], seg=26, sub=1, tampa=0)
    ve.caixa(V(2.4, yf + .10, z(1.22)), (.62, .4, .62)); ou.caixa(V(2.4, yf - .115, z(1.24)), (.44, .03, .40))
    ve.caixa(V(3.78, YT, z(.98)), (.22, 1.9, .30))
    for k in range(9):
        t = (k - 4) / 4
        ve.tubo([V(3.86, YT + t * .88, z(.90)), V(5.02 - abs(t) * .72, YT + t * .82, z(.10))], [.050, .045], seg=8, sub=1)
    for s in (-1, 1):
        ve.tubo([V(4.24, YT + s * .86, z(.10)), V(5.08, YT, z(.10))], [.055, .055], seg=8, sub=1)
        ou.tubo([V(3.90, YT + s * .92, z(.94)), V(4.28, YT + s * .88, z(.10))], [.05, .05], seg=8, sub=1)
    # tender com lenha
    ve.caixa(V(-6.5, YT, z(1.55)), (3.5, 1.65, 1.05)); pr.caixa(V(-6.5, YT, z(.95)), (3.7, 1.4, .18)); pr.caixa(V(-4.6, YT, z(.95)), (.6, .2, .12))
    ou.caixa(V(-6.5, yf - .05, z(2.05)), (3.52, .06, .08)); ou.caixa(V(-6.5, yf - .05, z(1.10)), (3.52, .06, .06))
    es.caixa(V(-6.5, yf - .035, z(1.57)), (3.1, .02, .60))
    g['texto']('BIGODE', (-5.62, yf - .05, z(1.57)), .34, g['M'](OURO, 'liso', 0), .01)
    random.seed(12)
    for fila, n in ((0, 7), (1, 6)):
        for k in range(n):
            yy = YT - .66 + (k + fila * .5) * .22
            mad.tubo([V(-8.0 + random.uniform(-.1, .1), yy, z(2.18 + fila * .19)), V(-5.0 + random.uniform(-.12, .12), yy, z(2.18 + fila * .19))], [.112, .112], seg=12, sub=1, tampa=.08)
    fixo = [m.objeto(g['CONT_CEN'], .013, .012) for m in (ve, pr, ou, cr, es, mad)] + [tet.objeto(g['CONT_CEN'], .013, 0, .05)]
    rodas = []
    for x, r, n, e, v in RODAS:
        for y in (YT - .74, YT + .74):
            for o in roda_trem(r, n, e):
                o.location = (x, y, TR + r)
                rodas.append((o, v))
    return fixo, rodas


def bielas(t):
    a = 2 * math.pi * CICLOS * t
    pino = lambda x: V(x + .36 * math.sin(a), YT - .98, TR + .82 + .36 * math.cos(a))
    m, o = malha('bielas', VERM, 'liso', 0), malha('pinos', OURO, 'metal', 0)
    p, q = pino(-2.45), pino(-.45)
    m.tubo([p, q], [(.035, .062)] * 2, seg=10, sub=1)
    cx = V(1.42 + .36 * math.sin(a), YT - 1.04, TR + .80)
    m.tubo([q + V(0, -.06, 0), cx], [(.032, .070), (.030, .050)], seg=10, sub=1)
    o.tubo([cx, V(2.0, cx.y + .2, cx.z)], [.035, .035], seg=8, sub=1)
    for c in (p, q, cx):
        o.tubo([c + V(0, -.12, 0), c + V(0, .16, 0)], [.085, .085], seg=14, sub=1, tampa=.2)
    m.objeto(g['CONT_CEN'], .012); o.objeto(g['CONT_CEN'], .010)


def fumaca(t):
    n, por_volta = 17, 6
    s = t * por_volta
    m = malha('fumaca', '#fff6e4', 'fumaca', 0)
    base = V(3.30, YT, TR + 4.05)
    for k in range(5):           # bafo preso na boca da chaminé
        a = 1.257 * k + 6.283 * t * 3
        m.bola(base + V(math.cos(a) * .15 - .05, math.sin(a) * .1, .14 + .05 * math.sin(a * 2)), .24, 18, 12)
    for i in range(n):
        idade = (i + s % 1) / n
        r = random.Random((i - int(s)) % por_volta)
        c = base + V(-13.5 * idade ** 1.12, min(1.5, idade * 26) + r.uniform(-.1, .5), .30 + 1.10 * idade ** .70 + r.uniform(-.12, .16))
        tam = (.20 + 1.05 * idade ** .75) * r.uniform(.88, 1.12)
        for k in range(4):
            d = V(r.uniform(-.7, .7), r.uniform(-.3, .3), r.uniform(-.35, .45)) * tam
            m.bola(c + d, tam * r.uniform(.55, .82), 20, 14)
    m.objeto(g['CONT_CEN'], .016)


# ------------------------------------------------------------------ cavalo
def junta(a, c, l1, l2, s):
    """Posição do joelho entre a e c; s = +1 dobra para a frente."""
    d = c - a
    k = min(d.length, (l1 + l2) * .999)
    u = d.normalized()
    x = (l1 * l1 - l2 * l2 + k * k) / (2 * k)
    h = math.sqrt(max(0, l1 * l1 - x * x))
    return a + u * x + V(-u.z, 0, u.x) * h * s, a + u * k


def passada(p, frente, tras, alto):
    """Trajeto do casco em um galope: apoio curto e volta pelo ar."""
    p %= 1
    ap = .26
    if p < ap:
        q = p / ap
        return frente + (tras - frente) * q, 0, -1 + 0 * q
    s = (p - ap) / (1 - ap)
    e = .5 - .5 * math.cos(math.pi * s)
    return tras + (frente - tras) * e, alto * math.sin(math.pi * s ** .85) ** 1.1, s


def cavalo(X, p):
    pel, crina = malha('cavalo', '#b0642f', 'couro', 0, X, True), malha('crina', '#f3e0b0', 'liso', .06, X, True)
    meia, casco, longe = malha('meias', '#f6ead0', 'liso', 0, X, True), malha('cascos', '#3a2622', 'couro', 0, X, True), malha('cavalo_longe', '#8d4c26', 'liso', 0, X, True)
    sela, manta, ouro = malha('sela', '#6b3320', 'couro', 0, X, True), malha('manta', '#d8402f', 'pano', 0, X, True), malha('fivelas', '#e2b04a', 'metal', 0, X, True)
    olho, preto = malha('olho_c', '#fbf4e4', 'liso', 0, X, True), malha('preto_c', '#160d10', 'liso', 0, X, True)
    w = 2 * math.pi * p
    inc = .085 * math.sin(w + .5)                            # o corpo balança como gangorra
    R = Matrix.Rotation(-inc, 3, 'Y')
    B = lambda x, y, z: R @ V(x, y, z - 1.2) + V(0, 0, 1.2)
    est = .05 * math.sin(w + 2.4)                            # e estica no ar
    pel.tubo([B(-.90 - est, 0, 1.25), B(-.70 - est, 0, 1.27), B(-.30, 0, 1.22), B(.14, 0, 1.19), B(.50 + est, 0, 1.24), B(.76 + est, 0, 1.28)],
             [(.13, .17), (.27, .325), (.265, .285), (.285, .315), (.27, .335), (.15, .21)], seg=36, sub=8, tampa=.7)
    n = .06 * math.sin(w + 1.2)
    baixa = lambda x: max(0, min(1, (x - .46) / .70))
    N = lambda x, y, z: B(x + est + .07 * baixa(x), y, z - .20 * baixa(x)) + V(n * .5, 0, -n) * max(0, (x - .5)) * 1.6
    pel.tubo([N(.46, 0, 1.30), N(.74, 0, 1.58), N(1.00, 0, 1.82), N(1.17, 0, 1.95)], [(.20, .33), (.135, .235), (.105, .170), (.095, .130)], seg=30, sub=8)
    pel.tubo([N(1.08, 0, 2.01), N(1.24, 0, 1.95), N(1.46, 0, 1.79), N(1.64, 0, 1.66), N(1.72, 0, 1.60)],
             [(.095, .125), (.112, .160), (.080, .108), (.074, .088), (.066, .070)], seg=28, sub=8, tampa=.8)
    meia.tubo([N(1.60, 0, 1.68), N(1.67, 0, 1.63), N(1.725, 0, 1.592)], [(.079, .094), (.081, .093), (.073, .078)], seg=26, sub=5, tampa=.8)
    meia.tubo([N(1.24, 0, 2.085), N(1.36, 0, 2.00), N(1.56, 0, 1.80)], [(.030, .035), (.040, .030), (.050, .030)], seg=12, sub=5)
    for l in (-1, 1):
        pel.tubo([N(1.10, l * .058, 2.08), N(1.075, l * .075, 2.20), N(1.05, l * .070, 2.31)], [(.034, .046), (.034, .050), (.004, .006)], seg=12, sub=5)
        olho.bola(N(1.315, l * .088, 1.965), (.050, .028, .046), 18, 12)
        preto.bola(N(1.332, l * .108, 1.960), (.025, .013, .030), 14, 10)
        olho.bola(N(1.342, l * .121, 1.974), (.008, .005, .008), 8, 6)
        pel.tubo([N(1.26, l * .098, 2.018), N(1.32, l * .112, 2.018), N(1.38, l * .090, 1.985)], [.012, .016, .010], seg=8, sub=4)
        preto.bola(N(1.738, l * .052, 1.635), (.014, .012, .020), 10, 8)
        preto.tubo([N(1.60, l * .078, 1.585), N(1.67, l * .076, 1.568), N(1.735, l * .050, 1.572)], [.006, .007, .004], seg=6, sub=4)
    # crina e rabo ao vento
    r = random.Random(5)
    for k in range(17):
        t = k / 16
        o = N(.52 + .64 * t, 0, 1.585 + .505 * t)
        f = math.sin(w * 1 - k * .55)
        c = (.30 + .10 * math.sin(k * 2.1)) * (1.1 - .25 * t)
        y = r.uniform(-.045, .045)
        crina.tubo([o + V(.03, y, -.06), o + V(-c * .42, y * 1.6, .07 + .03 * f), o + V(-c, y * 2, .10 + .075 * f)], [(.036, .072), (.030, .058), (.003, .004)], seg=10, sub=5)
    for k in range(3):
        crina.tubo([N(1.12, 0, 2.12), N(1.22 + .05 * k, -.03 * k, 2.10 - .02 * k), N(1.20 + .07 * k, -.05 - .03 * k, 2.02 - .015 * k)], [(.03, .04), (.03, .032), .004], seg=10, sub=5)
    for k in range(7):
        a = (k - 3) / 3
        f = lambda d: .085 * math.sin(w - d - k * .25)
        crina.tubo([B(-.93 - est, 0, 1.40), B(-1.16, a * .03, 1.50 + f(.5)), B(-1.46, a * .06, 1.44 + .05 * a + f(1.5)), B(-1.80 + .06 * abs(a), a * .08, 1.36 + .11 * a + f(2.6))],
                   [(.045, .055), (.055, .075), (.045, .070), (.003, .004)], seg=12, sub=6)
    # pernas: (fase, lado, traseira?)
    for fase, l, tr in ((.00, 1, True), (.10, -1, True), (.46, 1, False), (.57, -1, False)):
        m = pel if l < 0 else longe
        q = p - fase
        y = l * (.155 if tr else .145)
        if tr:
            quad = B(-.62 - est, y, 1.20)
            x, z, s = passada(q, .62, -.62, .42)
            fb = V(-.62 + x, y * .9, .165 + z)
            v = ((quad - fb).normalized() + V(-.42, 0, .12)).normalized()
            jar = fb + v * .37
            joe, jar = junta(quad, jar, .42, .44, 1)
            fb = jar - v * .37
            m.tubo([quad + V(-.04, 0, .10), quad.lerp(joe, .55), joe, joe.lerp(jar, .5), jar], [(.12, .24), (.135, .215), (.095, .130), (.066, .085), (.050, .068)], seg=20, sub=6)
            m.tubo([jar, jar.lerp(fb, .5), fb], [(.050, .066), (.038, .042), (.044, .048)], seg=16, sub=5)
            base = jar
        else:
            omb = B(.50 + est, y, 1.16)
            x, z, s = passada(q, .74, -.50, .40)
            fb = V(.50 + x, y * .9, .165 + z)
            joe, fb = junta(omb, fb, .50, .50, 1)
            m.tubo([omb + V(-.03, 0, .12), omb.lerp(joe, .4), joe.lerp(omb, .15), joe], [(.10, .19), (.090, .125), (.056, .066), (.054, .062)], seg=20, sub=6)
            m.tubo([joe, joe.lerp(fb, .5), fb], [(.052, .060), (.036, .040), (.044, .048)], seg=16, sub=5)
            base = joe
        # meia branca, quartela e casco
        meia.tubo([base.lerp(fb, .52), fb.lerp(base, .15), fb], [(.040, .044), (.044, .048), (.050, .054)], seg=16, sub=4)
        ang = -58 if s < 0 else -58 - 105 * math.sin(math.pi * min(1, s * 1.05)) ** .9
        d = V(math.cos(math.radians(ang)), 0, math.sin(math.radians(ang)))
        meia.tubo([fb, fb + d * .085], [(.047, .050), (.050, .054)], seg=14, sub=2)
        casco.tubo([fb + d * .080, fb + d * .150], [(.056, .062), (.074, .084)], seg=16, sub=1, tampa=.12)
    # manta, sela, cabresto e rédeas
    def volta(m, x0, x1, desce, folga, nome=None):
        def fn(u, v):
            a = math.radians(-desce + 2 * desce * v)
            x = x0 + (x1 - x0) * u
            c, ry, rz = B(x, 0, 1.205), .272 + folga, .298 + folga
            return c + R @ V(0, math.sin(a) * ry, math.cos(a) * rz)
        m.superficie(fn, 12, 34)
    volta(manta, -.44, .26, 118, .022)
    volta(sela, -.30, .16, 92, .046)
    sela.tubo([B(-.34, -.16, 1.55), B(-.36, 0, 1.68), B(-.34, .16, 1.55)], [(.05, .07)] * 3, seg=12, sub=6, ref=(1, 0, 0))
    sela.tubo([B(.17, 0, 1.53), B(.20, 0, 1.66)], [.055, .035], seg=12, sub=2); ouro.bola(B(.205, 0, 1.70), .042, 12, 8)
    for x in (-.40, .22):
        ouro.superficie(lambda u, v, x=x: B(x + .035 * u, 0, 1.205) + R @ V(0, math.sin(math.radians(-118 + 236 * v)) * .300, math.cos(math.radians(-118 + 236 * v)) * .326), 3, 34)
    sela.tubo([B(-.05, math.sin(k * math.pi / 14) * .292, 1.205 - math.cos(k * math.pi / 14) * .322) for k in range(28)], [(.012, .035)] * 28, seg=6, ref=(1, 0, 0), fechado=True)
    for c, dx, dz, ry, rz in ((N(1.535, 0, 1.735), .055, .075, .083, .106), (N(1.17, 0, 1.985), -.035, .12, .108, .150)):
        e = V(dx, 0, dz).normalized()
        manta.tubo([c + V(0, math.cos(k * math.pi / 12) * ry, 0) + e * math.sin(k * math.pi / 12) * rz for k in range(24)], [(.012, .016)] * 24, seg=6, ref=(0, 1, 0), fechado=True)
    for l in (-1, 1):
        manta.tubo([N(1.535, l * .088, 1.735), N(1.36, l * .108, 1.845), N(1.17, l * .110, 1.94)], [.012] * 3, seg=6, sub=5)
        manta.tubo([N(1.54, l * .088, 1.69), N(1.05, l * .20, 1.62 + .02 * math.sin(w)), B(.62, l * .13, 1.73), B(.36, .09, 1.79)], [.012] * 4, seg=6, sub=8)
        ouro.bola(N(1.535, l * .092, 1.70), .022, 10, 8)
    C, e = g['CONT'], g['ESP_PER']
    preto.objeto(); olho.objeto()
    for m in (pel, crina, meia, casco, longe, ouro):
        m.objeto(C, e)
    for m in (sela, manta):
        m.objeto(C, e, 0, .016)
    return R, B


def poeira(t):
    m = malha('poeira', '#f6dcae', 'fumaca', 0)
    n, volta = 13, 9
    s = t * volta
    for i in range(n):
        a = (i + s % 1) / n
        r = random.Random(40 + (i - int(s)) % volta)
        tam = .24 * math.sin(math.pi * min(1, a * 1.05 + .10)) ** .8 * r.uniform(.7, 1.15)
        c = V(.35 - 4.6 * a, -1.15 + r.uniform(-.3, .3), .07 + .30 * a + r.uniform(0, .08))
        for k in range(3):
            m.bola(c + V(r.uniform(-1, 1), r.uniform(-.4, .4), r.uniform(-.2, .7)) * tam * .8, max(.004, tam * r.uniform(.5, .85)), 16, 10)
    m.objeto(g['CONT_CEN'], .012)


POSE_SELA = dict(
    pernas=[((.0, -.11, .93), (.36, -.33, .74), (.16, -.36, .34), 8), ((.0, .11, .93), (.36, .33, .74), (.16, .36, .34), 8)],
    tronco=[(0, 0, .95), (.02, 0, 1.08), (.10, 0, 1.29), (.13, 0, 1.43), (.17, 0, 1.515)],
    bracos=[((.13, -.215, 1.42), (.38, -.30, 1.36), (.63, -.25, 1.54), (1, .02, .36), True),
            ((.13, .215, 1.42), (.22, .30, 1.17), (.42, .10, 1.10), (1, -.2, -.1), None)], chapeu=6, vento=True)


def cavaleiro(t, tiro):
    p = (t * CICLOS) % 1
    w = 2 * math.pi * p
    X = Matrix.Translation(V(.05, -1.35, .055 + .075 * math.sin(w + 3.6))) @ g['rz'](-7).to_4x4()
    R, B = cavalo(X, p)
    s = X @ B(-.09, 0, 1.60)
    k = .035 * math.sin(w + .4)                              # o corpo do cavaleiro amortece o galope
    q = {**POSE_SELA, 'fase': w}
    q['tronco'] = [V(*a) + V(k * i * .6, 0, -abs(k) * .3) for i, a in enumerate(q['tronco'])]
    q['bracos'] = [(V(*a) + V(k * 2, 0, 0), V(*b) + V(k * 1.4, 0, -k * .4), V(*c) + V(k * .7, 0, 0), d, (tiro if e else e)) for a, b, c, d, e in q['bracos']]
    random.seed(77)
    g['pistoleiro']('heroi', (s.x, s.y, s.z - .93), -7, g['HEROI'], q, barba='bigode')
    if tiro:
        m = g['Malha']('rastro', g['M'].luz('#fff0b0', 1.3))
        o, d = V(s.x + .62, s.y - .34, s.z - .93 + 1.58), V(1, 0, .36).normalized()
        m.tubo([o + d * 1.05, o + d * 1.95], [.004, .020], seg=8, sub=1)
        m.objeto().visible_shadow = False


def bandido(t):
    w = 2 * math.pi * CICLOS * t
    p = {**g['POSE_VILAO'], 'bracos': [((-.03, -.215, 1.36), (.12, -.34, 1.18), (.40, -.30, 1.10), (1, 0, -.42), False),
                                       ((-.04, .215, 1.36), (-.20, .40, 1.44), (-.16, .42, 1.70), (.35, 0, 1), False)]}
    random.seed(78)
    g['pistoleiro']('vilao', (2.42, YT - .20, TR + 2.80 + .012 * math.sin(w)), 192, g['VILAO'], p, chapeu='baixo', capa=False, mascara=True)
    random.seed(79)
    g['pistoleiro']('olheiro', (-5.75, YT - .25, TR + 2.46 + .012 * math.sin(w)), -10, g['OLHEIRO'], g['POSE_VARANDA'], chapeu='baixo', capa=False, barba='cheia')


def montar(nomes):
    global g
    g = nomes
    passa = chao()
    fixo, rodas = trem()
    mov = []

    def quadro(i, total, tiro=None):
        """Coloca a cena no quadro i de total."""
        for o in mov:
            d = o.data
            bpy.data.objects.remove(o)
            if d and d.users == 0:
                (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.lights).remove(d)
        mov.clear()
        t = i / total
        antes = set(bpy.data.objects)
        for o in passa:
            o.location.x = -L * t
        sac = .010 * math.sin(2 * math.pi * CICLOS * 2 * t)
        for o in fixo:
            o.location.z = sac
        for o, v in rodas:
            o.rotation_euler.y = 2 * math.pi * v * t
        bielas(t); fumaca(t); poeira(t)
        cavaleiro(t, (i % (total // CICLOS)) < 2 if tiro is None else tiro)
        bandido(t)
        mov.extend(set(bpy.data.objects) - antes)
    return quadro
