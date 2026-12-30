"""Folhas de quadros dos personagens. Cada quadro é uma pose calculada, vista pela câmera do jogo."""
import json, math, os, random
import bpy
from mathutils import Vector
from camera_jogo import PX_M, RUA_Y, enquadra
from trem import junta

LQ, AQ, PE = 3.2, 3.0, .30        # quadro em metros e altura dos pés


def V(x, z, y=0.0):
    return Vector((x, y, z))


def perna(quad, torn, y, pe=0):
    q = V(quad[0], quad[1], y)
    j, t = junta(q, V(torn[0], torn[1], y * 1.35), .43, .43, 1)
    return (q, j, t, pe)


def braco(T, a, lado, arma=True):
    """Braço mirando no ângulo a (graus). lado -1 é o de perto da câmera."""
    d = V(math.cos(math.radians(a)), math.sin(math.radians(a)))
    baixo = V(d.z, -d.x)
    o = T[3] + V(0, -.01, lado * .215)
    if lado < 0:
        return (o, o + d * .26 + baixo * .07 + V(0, 0, -.06), o + d * .50 + V(0, 0, -.03), d, False if arma else None)
    return (o, o + d * .20 + baixo * .14 + V(0, 0, .12), o + d * .42 + baixo * .12 + V(0, 0, .07), d, False if arma else None)


def solto(T, x, z, lado, mira=(.3, 0, -1)):
    """Braço livre, com a mão em (x, z) relativa ao ombro."""
    o = T[3] + V(0, -.01, lado * .215)
    p = o + V(x, z, lado * .10)
    c, p = junta(o, p, .29, .27, -1)
    return (o, c + V(0, 0, lado * .05), p, mira, None)


def tronco(x, z, incl):
    """Quadril em (x, z); incl é a inclinação para a frente, em graus."""
    k = math.radians(incl)
    f = lambda h, q: V(x + math.sin(k * q) * h, z + math.cos(k * q) * h)
    return [f(.03, 1), f(.16, .7), f(.38, .9), f(.53, 1), f(.62, 1.05)]


def pose(nome, i, n, a, duas):
    """Devolve a pose do quadro i de n da animação nome, mirando em a."""
    p = i / max(n, 1)
    olha = dict(chapeu=6 - a * .18, cabeca=(.03 - a * .0004, 0, .115))
    bracos = lambda T, ang=a: [braco(T, ang, -1), braco(T, ang, 1) if duas else solto(T, .10, -.42, 1)]
    if nome == 'parado':
        s = .012 * math.sin(2 * math.pi * p)
        T = tronco(0, .885 + s, 6 - a * .08)
        return dict(pernas=[perna((-.02, .86 + s), (-.24, .125), -.10), perna((.02, .86 + s), (.24, .125), .10)], tronco=T, bracos=bracos(T), vento=.12, fase=2 * math.pi * p, **olha)
    if nome == 'correr':
        def pe(q):
            q %= 1
            if q < .36:
                return (.34 - .74 * q / .36, .125), -18 * q / .36
            s = (q - .36) / .64
            return (-.40 + .74 * (.5 - .5 * math.cos(math.pi * s)), .125 + .36 * math.sin(math.pi * s ** .75)), -62 * math.sin(math.pi * min(1, s * 1.12)) + 14 * s
        sobe = .035 * math.cos(4 * math.pi * (p - .30))
        T = tronco(.02, .87 + sobe, 17 - a * .12)
        (f1, g1), (f2, g2) = pe(p), pe(p + .5)
        f = lambda t: (t[0], t[1] + max(0, sobe) * .8)
        return dict(pernas=[perna((-.02, .85 + sobe), f(f1), -.10, g1), perna((.02, .85 + sobe), f(f2), .10, g2)], tronco=T, bracos=bracos(T), vento=.55, fase=4 * math.pi * p, **olha)
    if nome == 'pular':
        T = tronco(0, .93, 10 - a * .10)
        pes = ((-.22, .42), (.24, .52)) if i == 0 else ((-.30, .24), (.20, .34))
        return dict(pernas=[perna((-.02, .90), pes[0], -.10, -38), perna((.02, .90), pes[1], .10, -22)], tronco=T, bracos=bracos(T), vento=.25 if i == 0 else .85, fase=i * 2, **olha)
    if nome == 'agachado':
        T = tronco(-.02, .50 + .01 * i, 20)
        return dict(pernas=[perna((-.05, .49), (-.32, .125), -.12, -10), perna((0, .49), (.26, .125), .12)], tronco=T, bracos=bracos(T, 0), vento=.60, fase=i * 2, chapeu=8)
    if nome == 'deslizar':
        T = tronco(-.12, .30, -38)
        return dict(pernas=[perna((-.10, .29), (.70, .17), -.11, 48), perna((-.08, .30), (.34, .15), .11, 10)], tronco=T, bracos=bracos(T, 0), vento=.45, fase=1, chapeu=-6)
    if nome == 'morrer':
        gira = (-10, -34, -64, -86, -90)[i]
        T = tronco(0, .88, (-14, -20, -14, -6, 0)[i])
        ab = (.4, .8, 1, 1, 1)[i]
        return dict(pernas=[perna((-.02, .86), (.10 + .10 * ab, .16 + .05 * i * (i < 3)), -.12, 20), perna((.02, .86), (-.04, .13), .12, 10)], tronco=T,
                    bracos=[solto(T, .30 * ab, .30 * ab, -1, (.4, 0, 1)), solto(T, -.10, .42 * ab, 1, (0, 0, 1))], chapeu=-10, vento=-.42 * min(1, i / 2) or 0,
                    gira=(gira, .06, (.16 * i, 0, (.0, .10, .20, .15, .11)[i])))
    if nome == 'cair':
        T = tronco(0, .90, 12)
        return dict(pernas=[perna((-.02, .88), (-.30, .30), -.12, -30), perna((.02, .88), (.22, .36), .12, -10)], tronco=T,
                    bracos=[solto(T, .38, .26, -1, (1, 0, .6)), solto(T, .20, .42, 1, (.4, 0, 1))], gira=((25, 70)[i], 1.0, (0, 0, 0)))
    if nome == 'arremesso':
        T = tronco(0, .885, (-12, 2, 20)[i])
        mao = ((-.34, .26), (.02, .50), (.46, .06))[i]
        return dict(pernas=[perna((-.02, .86), (-.26, .125), -.10), perna((.02, .86), (.26, .125), .10)], tronco=T,
                    bracos=[solto(T, *mao, -1, (mao[0], 0, mao[1])), solto(T, (.36, .20, -.10)[i], (.05, -.2, -.40)[i], 1)], chapeu=4)
    if nome == 'vitoria':
        T = tronco(0, .885, -4)
        return dict(pernas=[perna((-.02, .86), (-.26, .125), -.10), perna((.02, .86), (.26, .125), .10)], tronco=T,
                    bracos=[braco(T, 78, -1), braco(T, 100, 1)], vento=.2, chapeu=-6)
    raise ValueError(nome)


HEROI = ([(f'parado{a}', 'parado', 2, a) for a in (0, 45, 90)] + [(f'correr{a}', 'correr', 8, a) for a in (0, 45, 90)]
         + [(f'pular{a}', 'pular', 2, a) for a in (0, 45, 90, -45, -90)] + [('agachado', 'agachado', 2, 0), ('deslizar', 'deslizar', 1, 0), ('morrer', 'morrer', 5, 0), ('vitoria', 'vitoria', 1, 0)])
BANDIDO = ([(f'parado{a}', 'parado', 2, a) for a in (0, 45, -45)] + [('correr0', 'correr', 8, 0), ('pular0', 'pular', 2, 0), ('morrer', 'morrer', 5, 0), ('cair', 'cair', 2, 0), ('arremesso', 'arremesso', 3, 0)])


def renderizar(nomes):
    g = nomes
    H, W, O = g['HEROI'], g['VILAO'], g['OLHEIRO']
    atores = {
        'bigode': (HEROI, H, dict(barba='bigode'), True),
        'barba': (HEROI, dict(calca='#46505e', bota='#33231d', camisa='#e9dcc0', colete='#5c3a28', casaco='#c4622d', pele='#e0ab82', lenco='#2f6fa8', chapeu='#54433f',
                              fita='#c9a24a', cinto='#4b2a1b', cabelo='#c98a3a'), dict(barba='cheia'), True),
        'pistoleiro': (BANDIDO, W, dict(chapeu='baixo', capa=False, mascara=True), False),
        'olheiro': (BANDIDO, O, dict(chapeu='baixo', capa=False, barba='cheia'), False),
        'dinamiteiro': (BANDIDO, dict(calca='#4d4a52', bota='#33231d', camisa='#6f8a3f', colete='#4a3324', casaco='#4a3324', pele='#c98d65', lenco='#c8403a', chapeu='#c9a25a',
                                      fita='#4a2a1c', cinto='#6a4025', cabelo='#2a1a14'), dict(chapeu='baixo', capa=False, mascara=True), False),
    }
    nome = g['A'].ator
    lista, cores, extra, duas = atores[nome]
    saida = os.path.join(os.path.abspath(g['A'].saida), nome)
    os.makedirs(saida, exist_ok=True)
    rd = g['cena'].render
    rd.film_transparent, rd.resolution_percentage = True, 100
    rd.resolution_x, rd.resolution_y = round(LQ * PX_M), round(AQ * PX_M)
    g['cena'].eevee.taa_render_samples = 32
    enquadra(g['co'], 0, LQ, AQ, PE)
    k, anims = 0, {}
    for chave, anim, n, a in lista:
        anims[chave] = []
        for i in range(n):
            antes = set(bpy.data.objects)
            random.seed(77)
            g['pistoleiro'](nome, (0, RUA_Y, 0), -14, cores, pose(anim, i, n, a, duas), **extra)
            rd.filepath = os.path.join(saida, f'{k:03d}.png')
            bpy.ops.render.render(write_still=True)
            for o in set(bpy.data.objects) - antes:
                d = o.data
                bpy.data.objects.remove(o)
                if d.users == 0:
                    (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.lights).remove(d)
            anims[chave].append(k)
            k += 1
    json.dump(dict(largura=rd.resolution_x, altura=rd.resolution_y, pe=PE / AQ, colunas=8, total=k, anims=anims), open(os.path.join(saida, 'folha.json'), 'w'))
