"""Rostos dos estilos 'animacao' e 'anime'. Olham para +x; tudo em unidades de cabeça (K)."""
import math
from mathutils import Vector


def cabeca(estilo, H, K, m, barba, mascara, heroi):
    """m: dicionário de malhas (pele, olho, preto, iris, brilho, cabelo, lenco, boca)."""
    anime = estilo == 'anime'
    R = Vector((.100, .087, .130)) if anime else Vector((.106, .096, .122))

    def forma(p):
        q, t = p.copy(), max(0, -p.z)
        if anime:                       # queixo fino e maçã do rosto marcada
            q.y *= 1 - .50 * t ** 1.5
            q.x = p.x * (1 - .16 * t) + .17 * t
        else:                           # rosto redondo com queixo largo
            q.y *= 1 - .16 * t * t
            q.x = p.x * (1 - .10 * t) + .13 * t
        return q

    def P(az, el, k=1.0):
        d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
        q = forma(d)
        return H + Vector((q.x * R.x, q.y * R.y, q.z * R.z)) * K * k
    f = lambda x, y, z: H + Vector((x, y, z)) * K
    if estilo in ('recorte', 'anos30'):
        return simples(estilo, H, K, m, barba, mascara, heroi, f)
    pele, cab = m['pele'], m['cabelo']
    rosto = m['rosto'] if anime else pele
    rosto.bola(H, tuple(R * K), 48, 32, forma)
    for l in (-1, 1):
        rosto.bola(f(-.016, l * R.y * .98, -.006), (.022 * K, .012 * K, .034 * K), 16, 12)

    def curva(malha, pts, r, k=1.02, **a):
        malha.tubo([P(az, el, k) for az, el in pts], [x * K for x in r], seg=10, sub=6, **a)

    if anime:
        for l in (-1, 1):
            topo = lambda s: .105 + .080 * s - .085 * s * s        # s: -1 canto interno, 1 externo
            base = lambda s: -.170 + .020 * s + .110 * s * s
            az = lambda s: l * (.43 + .255 * s)
            m['olho'].superficie(lambda u, v: P(az(2 * u - 1), base(2 * u - 1) + (topo(2 * u - 1) - base(2 * u - 1)) * v, 1.012), 20, 8)

            def iris(u, v, r=1.0, k=1.020, dx=0, dz=0):
                s = -.12 + dx + .40 * r * (2 * u - 1)
                h = .200 * r * math.sqrt(max(0, 1 - (2 * u - 1) ** 2))
                e = -.022 + dz + h * (2 * v - 1)
                return P(az(s), min(max(e, base(s)), topo(s)), k)
            m['preto'].superficie(iris, 16, 8)
            m['brilho'].superficie(lambda u, v: iris(u, v, .34, 1.030, .13, .075), 10, 6)
            curva(m['preto'], [(az(s), topo(s) + .010) for s in (-1.12, -.5, .2, .8, 1.20)], [.0028, .0052, .0068, .0075, .002], 1.022)
            curva(m['preto'], [(az(s), base(s)) for s in (.15, .6, 1.02)], [.001, .0028, .004], 1.016)
            curva(m['tinta'], [(l * a, e) for a, e in ((.09, .215), (.30, .300), (.58, .480), (.90, .400))], [.0085, .0150, .0140, .002], 1.030)
        rosto.tubo([f(.092, 0, .022), f(.114, 0, -.012), f(.130, 0, -.033), f(.104, 0, -.043)], [.003 * K, .008 * K, .0085 * K, .005 * K], seg=12)
        # sombras desenhadas: debaixo da aba do chapéu e embaixo do queixo
        m['sombra'].superficie(lambda u, v: P(-1.7 + 3.4 * u, (.47 + .05 * math.sin(u * 19) * (1 - v)) * (1 - v) + 1.0 * v, 1.006), 60, 10)
        m['sombra'].superficie(lambda u, v: P(-1.6 + 3.2 * u, -1.5 + (.42 + .10 * math.cos((u - .5) * 6)) * v, 1.006), 40, 8)
        m['sombra'].superficie(lambda u, v: P(-.02 - .20 * v * u, -.30 + .20 * u - .10 * v, 1.012), 8, 6)
        curva(m['preto'], [(-.10, -.385), (-.02, -.405)], [.0018, .0018], 1.05)
        if not (mascara or barba == 'cheia'):          # sorriso confiante, de um lado só
            cima = lambda u: -.62 + .055 * (2 * u - 1) ** 2 - .11 * u
            def dente(u, v):
                a = -.46 + .74 * u
                g = .115 * math.sin(math.pi * min(1, u * 1.02)) ** .7 * (1.15 - .55 * u)
                return P(a, -.575 - .06 * u - g * (1 - v), 1.018)
            m['olho'].superficie(dente, 20, 6)
            lados = [(-.46 + .74 * u, -.575 - .06 * u) for u in (0, .25, .5, .75, 1)]
            curva(m['preto'], [(-.52, -.53)] + lados, [.002, .0042, .0036, .0034, .003, .0018], 1.024)
            curva(m['preto'], [(-.46 + .74 * u, -.575 - .06 * u - .115 * math.sin(math.pi * min(1, u * 1.02)) ** .7 * (1.15 - .55 * u)) for u in (0, .15, .35, .6, .85, 1)],
                  [.0025, .0034, .0032, .003, .0026, .0018], 1.024)
    else:
        olhar = Vector((.96, -.22 if heroi else -.05, -.02)).normalized()
        for l in (-1, 1):
            c, r = f(.070, l * .039, .020), .0345 * K
            m['olho'].bola(c, r, 32, 20)
            u0 = olhar.cross(Vector((0, 0, 1))).normalized()
            v0 = u0.cross(olhar)

            def calota(ang, k):
                def fn(u, v):
                    a, b = 2 * math.pi * u, ang * v
                    return c + (olhar * math.cos(b) + (u0 * math.cos(a) + v0 * math.sin(a)) * math.sin(b)) * r * k
                return fn
            m['iris'].superficie(calota(.56, 1.012), 28, 8, True)
            m['preto'].superficie(calota(.30, 1.024), 24, 6, True)
            g = c + (olhar + u0 * .22 + v0 * .30).normalized() * r * 1.03
            m['brilho'].bola(g, .0042 * K, 10, 8)

            def palpebra(u, v, l=l):                    # pálpebra de cima, meio fechada
                a = math.pi * (u - .5) * 1.10
                e = math.radians(24 + 70 * v) - .10 * l * math.sin(a) * (1 if heroi else -1.8)
                return c + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * r * 1.075
            pele.superficie(palpebra, 24, 12)

            def bolsa(u, v):
                a = math.pi * (u - .5) * 1.05
                e = math.radians(-34 - 56 * v)
                return c + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * r * 1.06
            pele.superficie(bolsa, 24, 10)
            s = 0 if heroi else .018
            m['tinta'].tubo([f(.112, l * .012, .054 - s), f(.109, l * .040, .063 - s * .2), f(.084, l * .070, .050 + s * .4)], [.009 * K, .0125 * K, .006 * K], seg=14, sub=6)
        pele.tubo([f(.094, 0, .022), f(.122, 0, -.006), f(.138, 0, -.022), f(.118, 0, -.036)], [.013 * K, .018 * K, .0235 * K, .012 * K], seg=20, sub=6)
        for l in (-1, 1):
            pele.bola(f(.117, l * .016, -.027), .0125 * K, 14, 10)
        if not (mascara or barba == 'cheia'):
            def boca(u, v):
                a = -.50 + 1.0 * u
                w = math.sin(math.pi * u) ** .6
                return P(a, -.60 + .10 * abs(2 * u - 1) ** 2 - .16 * w * v, 1.012)
            m['boca'].superficie(boca, 24, 8)
            m['olho'].superficie(lambda u, v: P(-.38 + .76 * u, -.60 + .10 * abs(1.52 * u - .76) ** 2 - .060 * math.sin(math.pi * u) ** .5 * v, 1.022), 22, 5)
            curva(pele, [(a, -.60 + .10 * abs(a / .5) ** 2 - .19 * max(0, math.cos(a * math.pi)) ** .6) for a in (-.52, -.3, 0, .3, .52)], [.004, .007, .009, .007, .004], 1.02)
        if barba == 'bigode':
            for l in (-1, 1):
                cab.tubo([f(.132, l * .002, -.044), f(.128, l * .030, -.048), f(.104, l * .062, -.058), f(.088, l * .086, -.044), f(.086, l * .094, -.030)],
                         [.013 * K, .0165 * K, .012 * K, .006 * K, .002 * K], seg=16, sub=6)

    # cabelo
    if anime:
        cab.bola(f(-.020, 0, .020), (.094 * K, .090 * K, .108 * K), 24, 16)
        pontas = [(1.02, .46, .080), (.78, .54, .055), (-.80, .54, .060), (-1.04, .46, .085)]        # franja sob a aba
        for a, e, t in pontas:
            o = P(a, e, .96)
            cab.tubo([o, o + Vector((.018, a * .02, -.35 * t)) * K * 1.4, o + Vector((.030, a * .05, -t * 1.45)) * K], [.021 * K, .015 * K, .001 * K], seg=10, sub=5, tampa=.2)
        for l in (-1, 1):
            for a, e, dx, dz, t, r in ((1.42, .16, .20, -1.0, .095, .018), (1.70, .02, -.25, -.95, .100, .022), (2.05, -.12, -.75, -.55, .125, .026),
                                       (2.35, -.02, -.95, -.15, .135, .028), (2.70, -.28, -.95, -.45, .120, .026), (2.45, -.50, -.70, -.75, .095, .022)):
                o = P(l * a, e, .92)
                d = Vector((dx, l * .30, dz)).normalized()
                cab.tubo([o, o + (d * t * .5 + Vector((0, l * .010, .006))) * K, o + (d * t + Vector((0, 0, .018))) * K], [r * K, r * .72 * K, .001 * K], seg=10, sub=5, tampa=.2)
    else:
        cab.bola(f(-.026, 0, .018), (.098 * K, .097 * K, .108 * K), 32, 20)
        for l in (-1, 1):
            cab.tubo([f(.012, l * .092, .055), f(.018, l * .095, .005), f(.024, l * .088, -.038)], [(.013 * K, .024 * K), (.011 * K, .021 * K), (.005 * K, .009 * K)], seg=14, ref=(0, 1, 0))
            for k in range(4):
                a = 1.95 + k * .30
                cab.tubo([P(l * a, -.15, .95), P(l * a, -.48, 1.04), P(l * a, -.72, 1.10)], [.022 * K, .020 * K, .007 * K], seg=14)
    if barba == 'cheia':
        if anime:
            for k in range(9):
                a = -1.35 + k * .3375
                o = P(a, -.42 - .16 * math.cos(a), .97)
                cab.tubo([o, o + Vector((math.cos(a) * .016, math.sin(a) * .012, -.045)) * K, o + Vector((math.cos(a) * .028, math.sin(a) * .006, -.085)) * K], [.026 * K, .019 * K, .001 * K], seg=10, sub=5)
        cab.bola(f(.022, 0, -.074), (.096 * K, .083 * K, .070 * K), 28, 18)
        cab.tubo([f(.112, -.050, -.052), f(.130, 0, -.040), f(.112, .050, -.052)], [.012 * K, .016 * K, .012 * K], seg=14)
    if mascara:
        def pano(p):
            return Vector((p.x, p.y * (1 - .25 * max(0, -p.z)), p.z * (1.65 if p.z < 0 else .75)))
        m['lenco'].bola(f(.016, 0, -.056), (.118 * K, .099 * K, .076 * K), 36, 22, pano)


def simples(estilo, H, K, m, barba, mascara, heroi, f):
    """Rostos de poucas formas: 'recorte' (geométrico) e 'anos30' (olho de pizza, bigode enrolado)."""
    a30 = estilo == 'anos30'
    R = Vector((.112, .106, .124)) if a30 else Vector((.104, .096, .130))
    pele, cab, preto = m['pele'], m['cabelo'], m['preto']

    def forma(p):
        q, t = p.copy(), max(0, -p.z)
        q.y *= 1 + (.02 if a30 else .10) * t
        q.x += (.10 if a30 else .16) * t
        if not a30:                     # queixo quadrado
            q.z = max(q.z, -.90)
        return q

    def P(az, el, k=1.0):
        q = forma(Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))))
        return H + Vector((q.x * R.x, q.y * R.y, q.z * R.z)) * K * k

    def disco(malha, az, el, ra, re, k, corte=None):
        malha.superficie(lambda u, v: P(az + ra * v * math.cos(2 * math.pi * u), el + re * v * math.sin(2 * math.pi * u), k), 32, 6, True)
    pele.bola(H, tuple(R * K), 40, 28, forma)
    for l in (-1, 1):
        pele.bola(f(-.010, l * R.y * .99, -.005), (.026 * K, .014 * K, .034 * K), 16, 12)
        if a30:
            az, el = l * .36, .10
            disco(preto, az, el, .262, .345, 1.012)
            disco(m['olho'], az, el, .225, .305, 1.026)
            disco(preto, az - .05 * l + .03, el - .06, .125, .195, 1.040)
            m['olho'].superficie(lambda u, v: P(az - .05 * l + .03 + .13 * v, el - .06 + (.02 + .19 * u) * v, 1.054), 4, 4)     # fatia de pizza
            b = [(l * .10, .48 if heroi else .36), (l * .36, .60 if heroi else .50), (l * .62, .50 if heroi else .62)]
        else:
            disco(preto, l * .40, .06, .085, .165, 1.018)
            b = [(l * .16, .30 if heroi else .24), (l * .42, .38 if heroi else .38), (l * .70, .30 if heroi else .44)]
        m['tinta'].tubo([P(a, e, 1.035) for a, e in b], [.008 * K, .014 * K if a30 else .017 * K, .007 * K], seg=12, sub=6)
    if a30:
        pele.bola(f(.136, 0, -.018), (.030 * K, .028 * K, .026 * K), 20, 14)
    else:
        pele.tubo([f(.098, 0, .030), f(.135, 0, -.012), f(.146, 0, -.030), f(.110, 0, -.036)], [.012 * K, .020 * K, .020 * K, .012 * K], seg=14, sub=5)
    cab.bola(f(-.028, 0, .020), (.098 * K, .100 * K, .104 * K), 28, 18)
    for l in (-1, 1):
        cab.tubo([f(.012, l * .101, .050), f(.018, l * .106, .0), f(.024, l * .100, -.036)], [(.010 * K, .024 * K), (.010 * K, .020 * K), (.004 * K, .008 * K)], seg=12, ref=(0, 1, 0))
        if barba == 'bigode' and a30:
            cab.tubo([f(.140, l * .002, -.046), f(.134, l * .036, -.052), f(.112, l * .078, -.050), f(.104, l * .108, -.030), f(.108, l * .110, -.008), f(.116, l * .094, -.008)],
                     [.013 * K, .015 * K, .010 * K, .007 * K, .006 * K, .003 * K], seg=12, sub=6)
        elif barba == 'bigode':
            cab.tubo([f(.138, l * .002, -.046), f(.132, l * .036, -.054), f(.104, l * .080, -.078), f(.092, l * .098, -.104)],
                     [.020 * K, .025 * K, .018 * K, .003 * K], seg=12, sub=6)
    if a30 and not (mascara or barba == 'cheia'):
        m['boca'].superficie(lambda u, v: P(-.55 + 1.1 * u, -.50 + .14 * abs(2 * u - 1) ** 2 - .34 * math.sin(math.pi * u) ** .7 * v, 1.014), 24, 8)
        m['olho'].superficie(lambda u, v: P(-.40 + .8 * u, -.50 + .14 * abs(1.45 * u - .725) ** 2 - .10 * math.sin(math.pi * u) ** .5 * v, 1.026), 20, 4)
    if barba == 'cheia':
        cab.bola(f(.030, 0, -.076), (.104 * K, .100 * K, .080 * K), 28, 18)
        cab.tubo([f(.118, -.060, -.052), f(.142, 0, -.040), f(.118, .060, -.052)], [.012 * K, .018 * K, .012 * K], seg=12)
    if mascara:
        m['lenco'].bola(f(.022, 0, -.060), (.124 * K, .110 * K, .080 * K), 32, 20,
                        lambda p: Vector((p.x, p.y * (1 - .20 * max(0, -p.z)), p.z * (1.55 if p.z < 0 else .70))))
