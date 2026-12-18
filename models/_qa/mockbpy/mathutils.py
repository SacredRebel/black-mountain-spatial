"""Minimal mathutils stand-in: enough for the Black Mountain generators' scene construction."""
import math
import numpy as np

class Vector:
    def __init__(self, v=(0, 0, 0)):
        self._v = np.array(list(v), float)
    def __iter__(self): return iter(self._v.tolist())
    def __len__(self): return len(self._v)
    def __getitem__(self, i): return self._v[i]
    def __setitem__(self, i, x): self._v[i] = x
    x = property(lambda s: s._v[0], lambda s, a: s._v.__setitem__(0, a))
    y = property(lambda s: s._v[1], lambda s, a: s._v.__setitem__(1, a))
    z = property(lambda s: s._v[2], lambda s, a: s._v.__setitem__(2, a))
    def _o(self, o): return o._v if isinstance(o, Vector) else np.asarray(o, float)
    def __add__(self, o): return Vector(self._v + self._o(o))
    __radd__ = __add__
    def __sub__(self, o): return Vector(self._v - self._o(o))
    def __rsub__(self, o): return Vector(self._o(o) - self._v)
    def __mul__(self, k):
        if isinstance(k, Vector): return float(self._v @ k._v)
        return Vector(self._v * k)
    __rmul__ = __mul__
    def __truediv__(self, k): return Vector(self._v / k)
    def __neg__(self): return Vector(-self._v)
    def __matmul__(self, o): return float(self._v @ self._o(o))
    @property
    def length(self): return float(np.linalg.norm(self._v))
    def normalized(self):
        n = np.linalg.norm(self._v); return Vector(self._v / n if n else self._v)
    def normalize(self):
        n = np.linalg.norm(self._v)
        if n: self._v /= n
    def cross(self, o): return Vector(np.cross(self._v, self._o(o)))
    def dot(self, o): return float(self._v @ self._o(o))
    def copy(self): return Vector(self._v)
    def to_track_quat(self, track="Z", up="Y"):
        return _Track(self._v, track)
    def __repr__(self): return "Vector(%s)" % self._v.tolist()

def _rot_to(src, dst):
    a = src / np.linalg.norm(src); b = dst / np.linalg.norm(dst)
    v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1, -1, -1.])
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k * (1 / (1 + c))

class _Track:
    def __init__(self, v, track):
        axis = {"Z": (0, 0, 1), "-Z": (0, 0, -1), "Y": (0, 1, 0), "X": (1, 0, 0)}[track]
        self.m = _rot_to(np.array(axis, float), np.asarray(v, float))
    def to_euler(self):
        e = Euler(); e.matrix_override = self.m; return e

class Euler:
    def __init__(self, xyz=(0, 0, 0)):
        self.x, self.y, self.z = xyz; self.matrix_override = None
    def __setattr__(self, k, v):
        if k in ("x", "y", "z") and getattr(self, "matrix_override", None) is not None:
            object.__setattr__(self, "matrix_override", None)   # editing an angle drops a track override
        object.__setattr__(self, k, v)
    def matrix(self):
        if self.matrix_override is not None: return self.matrix_override
        cx, sx, cy, sy, cz, sz = math.cos(self.x), math.sin(self.x), math.cos(self.y), math.sin(self.y), math.cos(self.z), math.sin(self.z)
        rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        return rz @ ry @ rx
