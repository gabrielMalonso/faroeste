"""Os mesmos materiais em três acabamentos: cartum, realista e pixel."""
import math
import bpy


def cor(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)


class Nos:
    def __init__(self, arvore):
        self.t = arvore
        arvore.nodes.clear()

    def no(self, tipo, *ent, saida=0, **props):
        n = self.t.nodes.new('ShaderNode' + tipo)
        for k, v in props.items():
            setattr(n, k, v)
        for i, e in enumerate(ent):
            self.liga(e, n.inputs[i])
        return n.outputs[saida]

    def liga(self, e, s):
        if e is None:
            return
        if isinstance(e, bpy.types.NodeSocket):
            self.t.links.new(e, s)
        elif isinstance(e, tuple) and hasattr(s.default_value, '__len__'):
            e = e[:len(s.default_value)]
            s.default_value = e if len(e) == len(s.default_value) else (*e, 1)
        elif isinstance(e, tuple):
            s.default_value = e[0]
        else:
            s.default_value = e

    def conta(self, op, a, b=None, c=None):
        return self.no('Math', a, b, c, operation=op)

    def vezes(self, a, b):
        return self.no('VectorMath', a, b, operation='MULTIPLY')

    def ruido(self, vet, escala, detalhe=4.0, rug=.55):
        n = self.t.nodes.new('ShaderNodeTexNoise')
        self.liga(vet, n.inputs['Vector'])
        n.inputs['Scale'].default_value = escala
        n.inputs['Detail'].default_value = detalhe
        n.inputs['Roughness'].default_value = rug
        return n.outputs[0]

    def rampa(self, fac, pontos, modo='LINEAR'):
        n = self.t.nodes.new('ShaderNodeValToRGB')
        self.liga(fac, n.inputs[0])
        r = n.color_ramp
        r.interpolation = modo
        while len(r.elements) < len(pontos):
            r.elements.new(.5)
        for e, (p, c) in zip(r.elements, pontos):
            e.position = p
        for e, (p, c) in zip(r.elements, pontos):
            e.color = c if len(c) == 4 else (*c, 1)
        return n.outputs[0]

    def mistura(self, f, a, b):
        n = self.t.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        e = [s for s in n.inputs if s.enabled]
        self.liga(f, e[0]); self.liga(a, e[1]); self.liga(b, e[2])
        return [s for s in n.outputs if s.enabled][0]

    def fim(self, shader, tipo='OutputMaterial'):
        self.t.links.new(shader, self.t.nodes.new('ShaderNode' + tipo).inputs[0])


def g(v):
    return (v, v, v, 1)


class Materiais:
    # tons da sombra ao claro, por estilo
    PASSOS = {
        'cartumtarde': [(0, (.30, .18, .40)), (.09, (.62, .38, .52)), (.30, (1.04, .86, .68)), (.88, (1.24, 1.05, .76))],
        '16bits': [(0, (.36, .28, .54)), (.10, (.66, .54, .68)), (.34, (1.0, .97, .90)), (.90, (1.18, 1.13, .98))],
        'noite': [(0, (.16, .17, .30)), (.045, (.40, .42, .56)), (.16, (.66, .64, .70)), (.42, (.98, .94, .92)), (1.0, (1.35, 1.25, 1.1))],
        'cartum': [(0, (.30, .24, .46)), (.10, (.62, .52, .66)), (.34, (1.0, .97, .90)), (.93, (1.16, 1.12, .98))],
        'pixel': [(0, (.16, .12, .34)), (.07, (.36, .25, .47)), (.20, (.68, .47, .50)), (.42, (1.06, .82, .60)),
                  (.85, (1.45, 1.12, .72))],
    }

    def __init__(self, base, estilo=None):
        self.e, self.v, self.cache = base, estilo or base, {}

    def novo(self, nome):
        m = bpy.data.materials.new(nome)
        m.use_nodes = True
        return m, Nos(m.node_tree)

    def contorno(self, h='#1d1118'):
        m, n = self.novo('contorno')
        n.fim(n.no('Emission', cor(h), 1.0))
        m.use_backface_culling = True
        m.use_backface_culling_shadow = True
        return m

    def luz(self, h, forca=1.0):
        k = ('luz', h, forca)
        if k not in self.cache:
            m, n = self.novo('luz')
            n.fim(n.no('Emission', cor(h), forca))
            self.cache[k] = m
        return self.cache[k]

    def nuvem(self):
        m, n = self.novo('nuvem')
        if self.v == 'anime':
            d = n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfDiffuse', g(1))))
            n.fim(n.no('Emission', n.rampa(d, [(0, cor('#9cc3e4')), (.20, cor('#cfe4f2')), (.42, cor('#ffffff'))], 'EASE'), 1.0))
        else:
            d = n.no('BsdfDiffuse', g(.9))
            n.fim(n.no('AddShader', d, n.no('Emission', cor('#cfe2f5'), .42)))
        return m

    def cortina(self):
        """Janela acesa por dentro: dobras de cortina e luz mais forte embaixo."""
        m, n = self.novo('cortina')
        pos = n.no('NewGeometry', saida=0)
        dobra = n.rampa(n.ruido(n.vezes(pos, (11, 0, .35)), 1.0, 2.0), [(.32, g(.18)), (.68, g(1))])
        mancha = n.rampa(n.ruido(pos, 1.7, 3.0), [(.30, g(.30)), (.70, g(1.1))])
        c = n.vezes(n.vezes(cor('#ff9a3c'), dobra), mancha)
        p = n.t.nodes.new('ShaderNodeBsdfPrincipled')
        p.inputs['Base Color'].default_value = cor('#3a2418')
        p.inputs['Roughness'].default_value = .12
        n.liga(c, p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value = 1.1
        n.fim(p.outputs[0])
        return m

    def __call__(self, h, tipo='liso', var=.25, por_baixo='#7a5a3e', per=False):
        self.per = per
        k = (h, tipo, var, per)
        if k in self.cache:
            return self.cache[k]
        m, n = self.novo(f'{tipo}_{h}')
        rnd = n.no('Attribute', saida=2, attribute_name='rnd')
        gc = n.no('Attribute', saida=1, attribute_name='gc')
        pos = n.no('NewGeometry', saida=0)
        base = n.vezes(cor(h), n.rampa(rnd, [(0, g(1 - var)), (1, g(1 + var * .6))]))
        (self._real if self.e == 'real' else self._tons)(n, base, tipo, gc, pos, cor(por_baixo), rnd)
        self.cache[k] = m
        return m

    def _anime(self, n, c, tipo, gc, pos, baixo):
        """Personagem em dois tons chapados; cenário com cara de guache."""
        dif = n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfDiffuse', g(1))))
        if tipo.startswith('chapado'):
            if tipo.endswith('sombra'):
                c = n.vezes(c, (.66, .50, .56))
        elif self.per:
            sombra = (.66, .50, .56) if tipo == 'pele' else (.47, .42, .62)
            c = n.vezes(c, n.rampa(dif, [(0, sombra), (.24, (1, .985, .95))], 'CONSTANT'))
            f = {'metal': 1.0, 'couro': .34, 'pano': 0}.get(tipo, 0)
            if f:
                br = n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfAnisotropic', g(1), .26)))
                c = n.no('VectorMath', c, n.rampa(br, [(0, g(0)), (.50, g(f))], 'CONSTANT'), operation='ADD')
        else:
            pincel = n.ruido(n.vezes(pos, (1.0, 1.0, 2.2)), 2.3, 5.0, .62)
            if tipo in ('madeira', 'pintada'):
                veio = n.ruido(n.vezes(gc, (1.0, 11, 11)), 1.0, 4.0, .6)
                if tipo == 'pintada':
                    d = n.ruido(n.vezes(gc, (1.5, 7, 7)), 1.0, 5.0)
                    c = n.mistura(n.rampa(d, [(.58, g(0)), (.66, g(.8))]), c, baixo)
                c = n.vezes(c, n.rampa(veio, [(.28, g(.70)), (.52, g(1)), (.75, g(1.16))]))
            if tipo == 'terra':
                v = n.ruido(n.vezes(pos, (.5, 1.7, 1)), 1.8, 7.0, .62)
                c = n.vezes(c, n.rampa(v, [(.30, (.72, .68, .70)), (.52, g(1)), (.70, (1.14, 1.12, 1.04))]))
            c = n.vezes(c, n.rampa(pincel, [(.30, (.80, .82, .90)), (.52, g(1)), (.72, (1.12, 1.08, 1.0))]))
            luz = n.conta('ADD', dif, n.conta('MULTIPLY', n.conta('SUBTRACT', pincel, .5), .16))
            c = n.vezes(c, n.rampa(luz, [(0, (.36, .36, .54)), (.12, (.50, .47, .62)), (.30, (.92, .88, .86)), (.80, (1.08, 1.05, .98))]))
        n.fim(n.no('Emission', c, 1.0))

    def _luz(self, n):
        return n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfDiffuse', g(1))))

    def _quadrinho(self, n, c, tipo, gc, pos, baixo):
        """Cor chapada, sombra em preto e meio-tom de pontinhos, como revista impressa."""
        if tipo in ('madeira', 'pintada'):
            v = n.ruido(n.vezes(gc, (.8, 14, 14)), 1.0, 1.0)
            c = n.vezes(c, n.rampa(v, [(0, g(.10)), (.345, g(1))], 'CONSTANT'))
        if tipo == 'terra':
            v = n.ruido(n.vezes(pos, (.35, 2.4, 1)), 1.6, 2.0)
            c = n.vezes(c, n.rampa(v, [(0, g(.12)), (.335, g(1)), (.62, (1.12, 1.10, 1.0))], 'CONSTANT'))
        l = self._luz(n)
        jan = n.no('TexCoord', saida=5)
        jan = n.no('VectorRotate', n.vezes(jan, (1920 / 10, 1080 / 10, 0)), (0, 0, 0), (0, 0, 1), math.radians(45))
        cel = n.no('VectorMath', n.no('VectorMath', jan, operation='FRACTION'), (.5, .5, 0), operation='SUBTRACT')
        d = n.no('VectorMath', cel, saida=1, operation='LENGTH')
        raio = n.rampa(l, [(0, g(.60)), (.05, g(.40)), (.30, g(.30)), (.42, g(0))])
        # personagens levam sombra chapada: pontinhos atrapalham a leitura do rosto
        tinta = n.conta('LESS_THAN', l, .10) if self.per else n.conta('LESS_THAN', d, raio)
        esc = n.vezes(c, (.40, .28, .42) if self.per else (.20, .13, .26))
        c = n.mistura(tinta, c, esc)
        c = n.mistura(n.conta('LESS_THAN', l, .001 if self.per else .004), c, cor('#1c1018'))
        if tipo in ('metal', 'couro', 'vidro'):
            br = n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfAnisotropic', g(1), .24)))
            c = n.mistura(n.rampa(br, [(0, g(0)), (.5, g(1))], 'CONSTANT'), c, cor('#fff6dc'))
        n.fim(n.no('Emission', c, 1.0))

    def _recorte(self, n, c, tipo, gc, pos, baixo):
        """Formas chapadas sem contorno, com degradê suave subindo do chão."""
        if tipo == 'terra':
            v = n.ruido(n.vezes(pos, (.16, 1.1, 1)), 1.2, 1.0)
            c = n.vezes(c, n.rampa(v, [(0, g(.90)), (.46, g(1)), (.60, g(1.07))], 'CONSTANT'))
        if tipo == 'pintada' and not self.per:
            d = n.ruido(n.vezes(gc, (1.0, 5, 5)), 1.0, 1.0)
            c = n.mistura(n.rampa(d, [(0, g(0)), (.69, g(.55))], 'CONSTANT'), c, baixo)
        c = n.vezes(c, n.rampa(self._luz(n), [(0, (.52, .36, .56)), (.16, (1.0, .97, .93))], 'CONSTANT'))
        if not self.per:
            z = n.conta('DIVIDE', n.no('SeparateXYZ', pos, saida=2), 6.0)
            c = n.mistura(n.rampa(z, [(0, g(.0)), (1, g(.30))]), c, cor('#ffb98a'))
        if tipo in ('metal', 'vidro'):
            br = n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfAnisotropic', g(1), .3)))
            c = n.no('VectorMath', c, n.rampa(br, [(0, g(0)), (.5, g(.35))], 'CONSTANT'), operation='ADD')
        n.fim(n.no('Emission', c, 1.0))

    def _tons(self, n, c, tipo, gc, pos, baixo, rnd):
        if self.v == 'quadrinho':
            return self._quadrinho(n, c, tipo, gc, pos, baixo)
        if self.v == 'recorte':
            return self._recorte(n, c, tipo, gc, pos, baixo)
        if self.v in ('anime', 'anos30'):
            return self._anime(n, c, tipo, gc, pos, baixo)
        if tipo in ('madeira', 'pintada'):
            v = n.ruido(n.vezes(gc, (1.1, 13, 13)), 1.0, 2.0)
            if tipo == 'pintada':
                d = n.ruido(n.vezes(gc, (1.6, 7, 7)), 1.0, 3.0)
                c = n.mistura(n.rampa(d, [(0, g(0)), (.63, g(1))], 'CONSTANT'), c, baixo)
            c = n.vezes(c, n.rampa(v, [(0, g(.74)), (.40, g(1)), (.66, g(1.12))], 'CONSTANT'))
        if tipo in ('terra', 'terra_loop'):
            v = n.ruido(n.vezes(pos, (.55, 1.9, 1)) if tipo == 'terra' else n.vezes(gc, (.8, .8, .9)), 1.5, 3.0)
            c = n.vezes(c, n.rampa(v, [(0, g(.80)), (.42, g(.92)), (.52, g(1)), (.64, g(1.10))], 'CONSTANT'))
        dif = n.no('ShaderToRGB', n.no('BsdfDiffuse', g(1)))
        bw = n.no('RGBToBW', dif)
        passos = self.PASSOS.get(self.v, self.PASSOS[self.e])
        if tipo == 'fumaca':             # fumaça e poeira: sombra clara, para parecer leve
            passos = [(0, (.78, .72, .80)), (.16, (.92, .88, .90)), (.40, (1, 1, 1))]
            if self.v == 'cartumtarde':
                passos = [(0, (.62, .40, .56)), (.12, (.90, .60, .58)), (.34, (1.04, .86, .70))]
        c = n.vezes(c, n.rampa(bw, passos, 'CONSTANT'))
        if self.v == 'noite':            # a cor da luz (lua ou lampião) tinge a cena
            tom = n.no('VectorMath', dif, n.no('CombineXYZ', *[n.conta('MAXIMUM', bw, .004)] * 3), operation='DIVIDE')
            c = n.vezes(c, n.mistura(.85, g(1), tom))
        if tipo in ('metal', 'couro', 'vidro'):
            br = n.no('RGBToBW', n.no('ShaderToRGB', n.no('BsdfGlossy' if hasattr(bpy.types, 'ShaderNodeBsdfGlossy')
                                                           else 'BsdfAnisotropic', g(1), .28)))
            f = {'metal': .9, 'couro': .22, 'vidro': .5}[tipo]
            c = n.no('VectorMath', c, n.rampa(br, [(0, g(0)), (.45, g(f))], 'CONSTANT'), operation='ADD')
        n.fim(n.no('Emission', c, 1.0))

    def _animacao(self, n, c, tipo, gc, pos, baixo):
        """Superfícies limpas e macias, com textura só onde ajuda."""
        rug, metal, alt, dist, extra = .55, 0.0, None, .003, {}
        if tipo in ('madeira', 'pintada'):
            veio = n.ruido(n.vezes(gc, (1.1, 15, 15)), 1.0, 4.0, .55)
            if tipo == 'pintada':
                d = n.ruido(n.vezes(gc, (1.4, 7, 7)), 1.0, 5.0)
                c = n.mistura(n.rampa(d, [(.65, g(0)), (.68, g(1))]), c, baixo)
            c = n.vezes(c, n.rampa(veio, [(.28, g(.72)), (.5, g(1)), (.75, g(1.14))]))
            alt, dist, rug = veio, .006, .58
        elif tipo == 'terra':
            a, b = n.ruido(pos, .8, 5.0), n.ruido(n.vezes(pos, (.8, 2.0, 1)), 6.0, 6.0, .6)
            c = n.vezes(n.vezes(c, n.rampa(a, [(.3, g(.80)), (.7, g(1.10))])), n.rampa(b, [(.3, g(.84)), (.65, g(1.06))]))
            alt, dist, rug = b, .03, .9
        elif tipo == 'pano':
            alt, dist, rug = n.ruido(gc, 260.0, 2.0), .0016, .85
            extra = {'Sheen Weight': .35, 'Sheen Roughness': .4}
        elif tipo == 'couro':
            d = n.ruido(gc, 22.0, 4.0)
            c = n.vezes(c, n.rampa(d, [(.3, g(.82)), (.7, g(1.12))]))
            alt, dist, rug = d, .0014, .38
        elif tipo == 'metal':
            rug, metal = .22, 1.0
        elif tipo == 'pele':
            rug, extra = .42, {'Subsurface Weight': .35, 'Subsurface Scale': .03}
        elif tipo == 'vidro':
            rug = .06
        elif tipo == 'planta':
            rug = .5
        elif tipo == 'liso' and self.per:
            rug, extra = .10, {'Coat Weight': .6}
        p = n.t.nodes.new('ShaderNodeBsdfPrincipled')
        n.liga(c, p.inputs['Base Color'])
        for k, v in {'Roughness': rug, 'Metallic': metal, **extra}.items():
            p.inputs[k].default_value = v
        if alt is not None:
            bp = n.t.nodes.new('ShaderNodeBump')
            n.liga(alt, bp.inputs['Height'])
            bp.inputs['Distance'].default_value = dist
            n.liga(bp.outputs[0], p.inputs['Normal'])
        n.fim(p.outputs[0])

    def _real(self, n, c, tipo, gc, pos, baixo, rnd):
        if self.v == 'animacao':
            return self._animacao(n, c, tipo, gc, pos, baixo)
        rug, metal, alt, dist = .8, 0.0, None, .004
        sujo = n.ruido(pos, 1.3, 7.0, .65)
        if tipo in ('madeira', 'pintada'):
            veio = n.ruido(n.vezes(gc, (1.3, 30, 30)), 1.0, 7.0, .62)
            fenda = n.ruido(n.vezes(gc, (.7, 55, 55)), 1.0, 3.0)
            crua = n.vezes(baixo if tipo == 'pintada' else c,
                           n.rampa(veio, [(.25, g(.45)), (.5, g(.95)), (.75, g(1.35))]))
            if tipo == 'pintada':
                gasta = n.ruido(n.vezes(gc, (1.5, 9, 9)), 1.0, 8.0, .7)
                c = n.mistura(n.rampa(gasta, [(.50, g(0)), (.56, g(1))]), c, crua)
            else:
                c = crua
            c = n.vezes(c, n.rampa(fenda, [(.30, g(.25)), (.40, g(1))]))
            c = n.vezes(c, n.rampa(sujo, [(.3, g(.55)), (.62, g(1.1))]))
            alt, dist = n.conta('ADD', veio, n.rampa(fenda, [(.30, g(0)), (.40, g(1))])), .006
            z = n.no('SeparateXYZ', pos, saida=2)
            po = n.conta('MULTIPLY', n.rampa(z, [(0, g(.75)), (.9, g(0))]), sujo)
            c = n.mistura(po, c, cor('#b98a5c'))
        elif tipo == 'terra':
            a, b = n.ruido(pos, .8, 9.0, .62), n.ruido(n.vezes(pos, (.8, 2.2, 1)), 9.0, 8.0, .7)
            c = n.vezes(c, n.rampa(a, [(.3, g(.62)), (.7, g(1.22))]))
            c = n.vezes(c, n.rampa(b, [(.3, g(.66)), (.65, g(1.15))]))
            alt, dist, rug = b, .035, .95
        elif tipo == 'pano':
            t = n.ruido(gc, 220.0, 2.0)
            d = n.ruido(gc, 14.0, 3.0)
            c = n.vezes(c, n.rampa(d, [(.3, g(.72)), (.7, g(1.12))]))
            alt, dist, rug = n.conta('ADD', n.conta('MULTIPLY', d, 6.0), t), .004, .92
        elif tipo == 'couro':
            d = n.ruido(gc, 35.0, 6.0)
            c = n.vezes(c, n.rampa(d, [(.3, g(.6)), (.7, g(1.25))]))
            alt, dist, rug = d, .003, .48
        elif tipo == 'metal':
            c = n.vezes(c, n.rampa(sujo, [(.3, g(.5)), (.6, g(1))]))
            rug, metal = .34, 1.0
        elif tipo == 'pele':
            alt, dist, rug = n.ruido(gc, 60.0, 4.0), .0015, .55
        elif tipo == 'vidro':
            rug = .12
        elif tipo == 'planta':
            c = n.vezes(c, n.rampa(sujo, [(.3, g(.6)), (.7, g(1.2))]))
        p = n.t.nodes.new('ShaderNodeBsdfPrincipled')
        n.liga(c, p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = rug
        p.inputs['Metallic'].default_value = metal
        if tipo == 'pele':
            p.inputs['Subsurface Weight'].default_value = .12
            p.inputs['Subsurface Scale'].default_value = .02
        if alt is not None:
            bp = n.t.nodes.new('ShaderNodeBump')
            n.liga(alt, bp.inputs['Height'])
            bp.inputs['Distance'].default_value = dist
            bp.inputs['Strength'].default_value = .8
            n.liga(bp.outputs[0], p.inputs['Normal'])
        n.fim(p.outputs[0])
