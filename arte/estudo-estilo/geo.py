"""Construtor de malhas simples: caixas, tubos e superfícies, com atributos para os materiais."""
import bpy, math, random
from mathutils import Matrix, Vector


def catmull(pts, sub):
    if sub <= 1 or len(pts) < 3:
        return pts
    out = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(ext[-2])
    return out


class Malha:
    """Acumula geometria de um único material e vira um objeto no fim."""

    def __init__(self, nome, material, xf=None, personagem=False):
        self.nome, self.material = nome, material
        self.xf = xf or Matrix.Identity(4)
        self.personagem = personagem
        self.v, self.f, self.rnd, self.gc, self.liso = [], [], [], [], []

    def _add(self, verts, faces, gc=None, liso=False):
        o = len(self.v)
        r = random.random()
        self.v += [self.xf @ Vector(p) for p in verts]
        self.f += [[i + o for i in fc] for fc in faces]
        self.liso += [liso] * len(faces)
        self.rnd += [r] * len(verts)
        d = Vector((random.random() * 50, random.random() * 50, random.random() * 50))
        self.gc += [Vector(g) + d for g in (gc or verts)]

    def caixa(self, c, s, rot=None):
        """Caixa com centro c e tamanho s. O veio da madeira segue o lado mais longo."""
        rot = rot.to_4x4() if rot else Matrix.Identity(4)
        ordem = sorted(range(3), key=lambda i: -s[i])
        vs, gs = [], []
        for x in (-.5, .5):
            for y in (-.5, .5):
                for z in (-.5, .5):
                    p = Vector((x * s[0], y * s[1], z * s[2]))
                    vs.append(Vector(c) + rot @ p)
                    gs.append((p[ordem[0]], p[ordem[1]], p[ordem[2]]))
        self._add(vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], gs)

    def tubo(self, pts, raios, seg=18, sub=4, ref=(0, 1, 0), tampa=.6, fechado=False):
        """Tubo de seção elíptica. raios: número ou (a, b), com a na direção de ref."""
        pts = [Vector(p) for p in pts]
        rr = [Vector((r, r, 0)) if isinstance(r, (int, float)) else Vector((r[0], r[1], 0)) for r in raios]
        if not fechado:
            pts, rr = catmull(pts, sub), catmull(rr, sub)
        n = len(pts)
        aneis = []
        for i, p in enumerate(pts):
            if fechado:
                t = pts[(i + 1) % n] - pts[i - 1]
            else:
                t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            t.normalize()
            u = Vector(ref) - t * Vector(ref).dot(t)
            if u.length < 1e-3:
                u = Vector((1, 0, 0)) - t * t.x
            u.normalize()
            aneis.append((p, u, t.cross(u), t, rr[i]))
        if tampa and not fechado:
            def cap(a, s):
                p, u, w, t, r = a
                m = (r.x + r.y) / 2 * tampa
                return [(p + t * s * m * math.sin(k), u, w, t, r * max(math.cos(k), .04))
                        for k in (.5, .95, 1.3, 1.55)]
            aneis = cap(aneis[0], -1)[::-1] + aneis + cap(aneis[-1], 1)
        vs, gs, comp = [], [], 0
        for i, (p, u, w, t, r) in enumerate(aneis):
            if i:
                comp += (p - aneis[i - 1][0]).length
            for k in range(seg):
                a = 2 * math.pi * k / seg
                vs.append(p + u * math.cos(a) * r.x + w * math.sin(a) * r.y)
                gs.append((comp, a * r.x, 0))
        m = len(aneis)
        fs = []
        for i in range(m if fechado else m - 1):
            j = (i + 1) % m
            for k in range(seg):
                l = (k + 1) % seg
                fs.append((i * seg + k, i * seg + l, j * seg + l, j * seg + k))
        if not fechado:
            fs += [tuple(range(seg))[::-1], tuple((m - 1) * seg + k for k in range(seg))]
        self._add(vs, fs, gs, True)

    def aro(self, c, r, esp, eixo=(0, 0, 1), seg=28, ry=None):
        q = Vector((0, 0, 1)).rotation_difference(Vector(eixo))
        pts = [Vector(c) + q @ Vector((math.cos(2 * math.pi * k / seg) * r,
                                       math.sin(2 * math.pi * k / seg) * (ry or r), 0)) for k in range(seg)]
        self.tubo(pts, [esp] * seg, seg=8, ref=eixo, fechado=True)

    def superficie(self, fn, nu, nv, fecha_u=False, liso=True):
        """fn(u, v) -> ponto, com u e v em [0, 1]."""
        vs = [fn(i / (nu if fecha_u else nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)]
        fs = []
        for j in range(nv - 1):
            for i in range(nu if fecha_u else nu - 1):
                k = (i + 1) % nu
                fs.append((j * nu + i, j * nu + k, (j + 1) * nu + k, (j + 1) * nu + i))
        self._add(vs, fs, None, liso)

    def bola(self, c, r, nu=20, nv=12, fn=None):
        r = (r, r, r) if isinstance(r, (int, float)) else r

        def g(u, v):
            a, b = 2 * math.pi * u, math.pi * (v * .998 + .001)
            p = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), -math.cos(b)))
            if fn:
                p = fn(p)
            return Vector(c) + Vector((p.x * r[0], p.y * r[1], p.z * r[2]))
        self.superficie(g, nu, nv, True)

    def objeto(self, contorno=None, esp=0, bisel=0, solidez=0):
        me = bpy.data.meshes.new(self.nome)
        me.from_pydata(self.v, [], self.f)
        me.polygons.foreach_set('use_smooth', self.liso)
        me.attributes.new('rnd', 'FLOAT', 'POINT').data.foreach_set('value', self.rnd)
        me.attributes.new('gc', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', [c for g in self.gc for c in g])
        me.materials.append(self.material)
        ob = bpy.data.objects.new(self.nome, me)
        bpy.context.scene.collection.objects.link(ob)
        if solidez:
            m = ob.modifiers.new('espessura', 'SOLIDIFY')
            m.thickness, m.offset = solidez, 0
        if bisel:
            m = ob.modifiers.new('bisel', 'BEVEL')
            m.width, m.segments, m.limit_method = bisel, 2, 'ANGLE'
        if contorno and esp:
            me.materials.append(contorno)
            m = ob.modifiers.new('contorno', 'SOLIDIFY')
            m.thickness, m.offset, m.use_flip_normals = esp, 1, True
            m.material_offset, m.use_rim = 1, False
        return ob
