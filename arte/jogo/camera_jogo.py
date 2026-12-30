"""Câmera do jogo: ortográfica e levemente de cima, igual para fase e personagens."""
import math
from mathutils import Matrix, Vector

PX_M = 150                       # pixels por metro
ANG = math.radians(8)
RUA_Y = -1.4                     # linha onde os personagens pisam
FRENTE, CIMA = Vector((0, math.cos(ANG), -math.sin(ANG))), Vector((0, math.sin(ANG), math.cos(ANG)))


def enquadra(co, x, larg, alt, chao):
    """Mostra larg x alt metros; o ponto (x, RUA_Y, 0) fica a 'chao' metros da borda de baixo."""
    co.data.type = 'ORTHO'
    co.data.ortho_scale = max(larg, alt)
    co.location = Vector((x, RUA_Y, 0)) + CIMA * (alt / 2 - chao) - FRENTE * 40
    co.matrix_world = Matrix.Translation(co.location) @ Matrix((Vector((1, 0, 0)), CIMA, -FRENTE)).transposed().to_4x4()
