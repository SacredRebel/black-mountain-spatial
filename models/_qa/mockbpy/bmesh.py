import numpy as np
class _V:
    def __init__(self, co): self.co = co
class BM:
    def __init__(self): self.verts = []; self.faces = []
    def to_mesh(self, mesh): mesh.from_pydata([tuple(v.co) for v in self.verts], [], self.faces)
    def free(self): pass
def new(): return BM()
class ops:
    @staticmethod
    def create_icosphere(bm, subdivisions=2, radius=1.0):
        from mathutils import Vector
        t = (1 + 5 ** .5) / 2
        V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        F = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
        V = [np.array(v, float) / np.linalg.norm(v) for v in V]
        for _ in range(subdivisions):
            cache = {}; nf = []
            def mid(a, b):
                k = (min(a, b), max(a, b))
                if k not in cache:
                    m = V[a] + V[b]; V.append(m / np.linalg.norm(m)); cache[k] = len(V) - 1
                return cache[k]
            for a, b, c in F:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
                nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            F = nf
        bm.verts = [_V(Vector(v * radius)) for v in V]; bm.faces = F
