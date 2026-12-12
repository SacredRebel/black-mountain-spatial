"""Record-only bpy stand-in. Captures collections, mesh data and object transforms so a
Black Mountain generator's *master state* (everything before save_as_mainfile) can be
inspected without Blender. Modifiers (bevel, weighted normals) are recorded, not applied."""
import numpy as np
from mathutils import Vector, Euler

class _Any:
    """Absorbs any attribute/call/item access (node trees, render settings, ops)."""
    def __init__(self, name="any"): object.__setattr__(self, "_n", name); object.__setattr__(self, "_d", {})
    def __getattr__(self, k):
        d = object.__getattribute__(self, "_d")
        if k not in d: d[k] = _Any(k)
        return d[k]
    def __setattr__(self, k, v): self._d[k] = v
    def __call__(self, *a, **k): return _Any()
    def __getitem__(self, k): return self.__getattr__(str(k))
    def __setitem__(self, k, v): self._d[str(k)] = v
    def __iter__(self): return iter([])
    def __len__(self): return 0
    def __bool__(self): return True
    def get(self, k, default=None): return self.__getattr__(str(k))

class _Poly:
    def __init__(self, v): self.vertices = v; self.use_smooth = False; self.material_index = 0

class _ColorAttrData:
    def __init__(self, n, name="attr"): self.data = [_Any() for _ in range(n)]; self.name = name

class _ColorAttrs:
    def __init__(self, mesh): self.mesh = mesh; self.active_color = None
    def new(self, name, type, domain): return _ColorAttrData(len(self.mesh.vertices), name)

class Mesh:
    def __init__(self, name): self.name = name; self.vertices = np.zeros((0, 3)); self.faces = []; self.polygons = []; self.materials = []; self.users = 1; self.color_attributes = _ColorAttrs(self)
    def from_pydata(self, v, e, f):
        self.vertices = np.array([list(x) for x in v], float).reshape(-1, 3); self.faces = [tuple(x) for x in f]; self.polygons = [_Poly(x) for x in self.faces]
    def update(self): pass

class Obj:
    def __init__(self, name, data):
        self.name = name; self.data = data; self.location = Vector((0, 0, 0)); self._rot = Euler(); self.scale = Vector((1, 1, 1))
        self.users_collection = []; self.modifiers = _Mods(); self.type = "MESH" if isinstance(data, Mesh) else "OTHER"; self.hide_render = False
    rotation_euler = property(lambda s: s._rot, lambda s, e: setattr(s, "_rot", e if isinstance(e, Euler) else Euler(tuple(e))))
    def hide_set(self, v): self.hidden = v
    def select_set(self, v): pass
    def matrix(self):
        m = np.eye(4); m[:3, :3] = self._rot.matrix() @ np.diag(list(self.scale)); m[:3, 3] = list(self.location); return m
    def world_vertices(self):
        v = self.data.vertices; m = self.matrix(); return v @ m[:3, :3].T + m[:3, 3]

class _Mods(list):
    def new(self, name, kind):
        m = _Any(name); m.kind = kind; self.append(m); return m

class _CollObjects(list):
    def __init__(self, owner): super().__init__(); self.owner = owner
    def link(self, obj): self.append(obj); obj.users_collection.append(self.owner)
    def unlink(self, obj): self.remove(obj); obj.users_collection.remove(self.owner)

class Collection:
    def __init__(self, name): self.name = name; self.objects = _CollObjects(self); self.children = _Children(); self.hide_render = False; self.hide_viewport = False
    @property
    def all_objects(self): return list(self.objects)

class _Children(list):
    def link(self, c): self.append(c)

class _Store(dict):
    def __init__(self, factory): super().__init__(); self.factory = factory
    def new(self, name, *a, **k):
        o = self.factory(name, *a, **k); base, i = name, 1
        while name in self: name = "%s.%03d" % (base, i); i += 1
        o.name = name; self[name] = o; return o
    def __iter__(self): return iter(list(self.values()))

def _curve(name):
    c = _Any(name); c.materials = []; return c

def _material(name):
    m = _Any(name); m.name = name; m.use_nodes = False; return m

class _Data:
    def __init__(self):
        self.collections = _Store(Collection); self.meshes = _Store(Mesh); self.materials = _Store(_material)
        self.objects = _Store(lambda name, data: Obj(name, data)); self.lights = _Store(lambda n, k: _Any(n)); self.cameras = _Store(lambda n: _Any(n)); self.worlds = _Store(lambda n: _Any(n)); self.curves = _Store(lambda n, k: _curve(n)); self.screens = []; self.images = []

data = _Data()

class _Scene(_Any):
    pass
_scene = _Scene("scene"); _scene.collection = Collection("Scene Collection"); _scene.name = "Scene"

class _Context(_Any): pass
context = _Context("context"); context.scene = _scene

class _Ops(_Any):
    pass
ops = _Ops("ops")
class SaveCalled(Exception): pass
def _save(**k): raise SaveCalled(k.get("filepath"))
ops.wm.save_as_mainfile = _save

import math as _m
def _prim(name, V, F, location):
    me = data.meshes.new(name); me.from_pydata(V, [], F)
    ob = data.objects.new(name, me); _scene.collection.objects.link(ob); ob.location = Vector(location); context.object = ob; return ob
def _cyl(vertices=32, radius=1, depth=2, location=(0, 0, 0), **k):
    V = [(radius * _m.cos(i * _m.tau / vertices), radius * _m.sin(i * _m.tau / vertices), z) for z in (-depth / 2, depth / 2) for i in range(vertices)]
    F = [tuple(reversed(range(vertices))), tuple(range(vertices, 2 * vertices))] + [(i, (i + 1) % vertices, (i + 1) % vertices + vertices, i + vertices) for i in range(vertices)]
    return _prim("Cylinder", V, F, location)
def _ico(subdivisions=2, radius=1, location=(0, 0, 0), **k):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    return _prim("Icosphere", [tuple(v.co) for v in bm.verts], bm.faces, location)
ops.mesh.primitive_cylinder_add = _cyl
ops.mesh.primitive_ico_sphere_add = _ico
