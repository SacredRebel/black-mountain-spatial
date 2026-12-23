"""L66-04 kit: plain mesh parts, finishes, planting, collision and export. Metres, +x east, +y north, +z up, front to -y.
In the GLB that becomes +X east, +Y up, +Z front, as docs/design/asset-canon.md in lemuria-worlds asks."""
import bpy, math, os, json
import numpy as np
import gn_l66 as N, textures_l66 as TX
from mathutils import Matrix

TAU = 2 * math.pi; F = .30                                     # finished floor over grade
def P(r, a): return r * math.cos(a), r * math.sin(a)
rad = math.radians

# ---- mesh parts: each returns (verts, faces) or (verts, faces, uv per loop)
def prism(poly, z0, z1, top=None):
    """Upright solid on a plan polygon (counter-clockwise). top(x, y) may slope the top."""
    n = len(poly); t = top or (lambda x, y: z1)
    v = [(x, y, z0) for x, y in poly] + [(x, y, t(x, y)) for x, y in poly]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) < 0: v = v[:n][::-1] + v[n:][::-1]
    return v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
def box(x, y, z, sx, sy, sz, rot=0):
    """Box standing at z, centred at x, y."""
    c, s = math.cos(rot), math.sin(rot)
    return prism([(x + a * sx / 2 * c - b * sy / 2 * s, y + a * sx / 2 * s + b * sy / 2 * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z, z + sz)
def sector(r0, r1, a0, a1, z0, z1, seg=24):
    """Ring sector solid; a full ring when the angles span a turn."""
    full = abs(a1 - a0) >= TAU - 1e-6; m = seg if full else seg + 1; v, f = [], []
    for i in range(m):
        a = a0 + (a1 - a0) * i / seg; v += [(*P(r0, a), z0), (*P(r1, a), z0), (*P(r1, a), z1), (*P(r0, a), z1)]
    for i in range(seg):
        p, q = i * 4, ((i + 1) % m) * 4
        f += [(p + 3, p + 2, q + 2, q + 3), (p + 1, p, q, q + 1), (p + 2, p + 1, q + 1, q + 2), (p, p + 3, q + 3, q)]
    if not full: f += [(0, 1, 2, 3), tuple((m - 1) * 4 + k for k in (3, 2, 1, 0))]
    return v, f
def disc(r, z0, z1, seg=64, x=0, y=0): return prism([(x + P(r, TAU * i / seg)[0], y + P(r, TAU * i / seg)[1]) for i in range(seg)], z0, z1)
def lathe(prof, seg=48, x=0, y=0, a0=0, a1=TAU, close=False):
    """Turn a profile [(r, z)] about an upright axis. Carries its own UVs in metres along the surface."""
    full = abs(a1 - a0) >= TAU - 1e-6; m = len(prof); k = seg if full else seg + 1; v, f, uv = [], [], []
    for i in range(k): a = a0 + (a1 - a0) * i / seg; v += [(x + P(r, a)[0], y + P(r, a)[1], z) for r, z in prof]
    s = [0.]; [s.append(s[-1] + math.dist(prof[j], prof[j + 1])) for j in range(m - 1)]; rm = max(r for r, _ in prof)
    for i in range(seg):
        for j in range(m - 1 + close):
            j2 = (j + 1) % m; p, q = i * m, ((i + 1) % k) * m; f.append((p + j, q + j, q + j2, p + j2))
            u0, u1 = a0 + (a1 - a0) * i / seg, a0 + (a1 - a0) * (i + 1) / seg; s2 = s[j2] if j2 else s[-1] + .1; w = .5 * rm + .5 * max(prof[j][0], .3)
            uv += [(u0 * w, s[j]), (u1 * w, s[j]), (u1 * w, s2), (u0 * w, s2)]
    return v, f, uv
def sweep(pts, r, seg=8, closed=False):
    """Round rod along a 3D line."""
    p = np.array(pts, float); n = len(p); v, f = [], []
    for i in range(n):
        d = p[(i + 1) % n] - p[i - 1] if closed else p[min(i + 1, n - 1)] - p[max(i - 1, 0)]; d /= np.linalg.norm(d) or 1
        a = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a)
        rr = r[i] if hasattr(r, '__len__') else r; v += [tuple(p[i] + rr * (math.cos(TAU * k / seg) * a + math.sin(TAU * k / seg) * b)) for k in range(seg)]
    for i in range(n - (not closed)):
        q = (i + 1) % n; f += [(i * seg + k, q * seg + k, q * seg + (k + 1) % seg, i * seg + (k + 1) % seg) for k in range(seg)]
    if not closed: f += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))[::-1]]
    return v, f
def offset(line, d):
    """Parallel of a plan line, to its left for d > 0."""
    p = np.array(line, float); p = p + np.linspace(0, 1e-7, len(p))[:, None]; t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return [tuple(q) for q in p + d * np.stack([-t[:, 1], t[:, 0]], 1)]
def strip(line, w, z0, z1):
    """Wall or kerb of width w along a plan line. z1 may be a function of the fraction along it."""
    L, Rr = offset(line, w / 2), offset(line, -w / 2); n = len(line); h = z1 if callable(z1) else (lambda t: z1); b = z0 if callable(z0) else (lambda t: z0); v, f = [], []
    for i in range(n):
        t = i / (n - 1); v += [(*Rr[i], b(t)), (*L[i], b(t)), (*L[i], h(t)), (*Rr[i], h(t))]
    for i in range(n - 1): p, q = i * 4, i * 4 + 4; f += [(p + 3, q + 3, q + 2, p + 2), (p + 1, q + 1, q, p), (p + 2, q + 2, q + 1, p + 1), (p, q, q + 3, p + 3)]
    return v, f + [(0, 3, 2, 1), tuple((n - 1) * 4 + k for k in (0, 1, 2, 3))]
def arc(r, a0, a1, n=24, x=0, y=0): return [(x + P(r, a0 + (a1 - a0) * i / n)[0], y + P(r, a0 + (a1 - a0) * i / n)[1]) for i in range(n + 1)]
def merge(*parts):
    v, f = [], []
    for q in parts: k = len(v); v += list(q[0]); f += [tuple(i + k for i in c) for c in q[1]]
    return v, f
def move(m, x=0, y=0, z=0, rot=0, s=1):
    c, k = math.cos(rot) * s, math.sin(rot) * s; return ([(x + a * c - b * k, y + a * k + b * c, z + e * s) for a, b, e in m[0]], *m[1:])
def beam(a, b, w, h):
    """Straight timber between two points, upright section."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, (0, 0, 1)); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-3 else np.array((1., 0, 0)); u = np.cross(s, d)
    v = [tuple(p + s * i * w / 2 + u * j * h / 2) for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]

# ---- finishes
FLAT = dict(glass=('#cfe0de', .06, 0), water=('#24483f', .04, 0), bronze_dark=('#3a2a1a', .42, 1), leaf=('#5d6f3a', .8, 0), sage=('#8c9a78', .9, 0), lavender=('#7a6a9a', .9, 0), rush=('#6f7f45', .85, 0), bark=('#5a4a38', .95, 0),
            meadow=('#a39a5c', .95, 0), roof_sod=('#7a8048', .95, 0), cord=('#2a241c', .8, 0), glow=('#ffcf8a', .5, 0), wool=('#9c7a5e', .95, 0), wool2=('#6b7a78', .95, 0), paper=('#f1e7d0', .8, 0))
def lin(h): c = TX.srgb(h); return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.,)
def material(name, tex):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); t = m.node_tree if m.node_tree else None
    if t is None: m.use_nodes = True; t = m.node_tree
    b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        t.nodes.clear(); b = t.nodes.new('ShaderNodeBsdfPrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0])
    if name in TX.SETS:
        def img(s, data):
            n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{tex}/{name}_{s}.jpg', check_existing=True)
            if data: n.image.colorspace_settings.name = 'Non-Color'
            return n
        c, r, q = img('c', 0), img('r', 1), img('n', 1); sp = t.nodes.new('ShaderNodeSeparateColor'); nm = t.nodes.new('ShaderNodeNormalMap')
        t.links.new(c.outputs[0], b.inputs['Base Color']); t.links.new(r.outputs[0], sp.inputs[0]); t.links.new(sp.outputs[1], b.inputs['Roughness']); t.links.new(sp.outputs[2], b.inputs['Metallic']); t.links.new(q.outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], b.inputs['Normal'])
    else:
        h, ro, me = FLAT[name]; b.inputs['Base Color'].default_value = lin(h); b.inputs['Roughness'].default_value = ro; b.inputs['Metallic'].default_value = me; m.diffuse_color = lin(h)
        if name == 'glass': b.inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'
        if name == 'water': b.inputs['Alpha'].default_value = .88; m.surface_render_method = 'BLENDED'
        if name == 'glow': b.inputs['Emission Color'].default_value = lin(h); b.inputs['Emission Strength'].default_value = 4.
    m.use_backface_culling = name not in ('leaf', 'sage', 'lavender', 'rush', 'glass', 'water', 'meadow'); return m


class Space:
    def __init__(s, sid, name, lib, tex, home=None):
        s.id, s.name, s.lib, s.tex = sid, name, lib, tex; s.col = bpy.data.collections.new(sid); bpy.context.scene.collection.children.link(s.col); s.obs = []; s.meta = dict(rooms=[], audio=[], stations=[], colliders=[], cams={}, tour=[]); s.pad = 20; s.k = 0
    def mat(s, n): return material(n, s.tex)
    def add(s, name, m, mat, col=False, smooth=False, bevel=0, solo=False):
        v, f = m[0], m[1]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], f); me.validate()
        if len(m) > 2:
            u = me.uv_layers.new(name='metres'); u.data.foreach_set('uv', np.array(m[2], 'f').ravel())
        me.materials.append(s.mat(mat)); o = bpy.data.objects.new(f'{s.id[-2:]} {name}', me); s.col.objects.link(o); s.obs.append(o); o['mat'] = mat; o['col'] = int(col)
        if smooth: me.shade_smooth() if smooth is True else me.shade_auto_smooth(angle=smooth) if hasattr(me, 'shade_auto_smooth') else me.shade_smooth()
        if bevel:
            b = o.modifiers.new('Edge', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = rad(40)
        o['smooth'] = 1 if smooth else 0; return o
    def gn(s, name, group, mat=None, loc=(0, 0, 0), rot=0, col=False, **inp):
        o = bpy.data.objects.new(f'{s.id[-2:]} {name}', bpy.data.meshes.new(name)); s.col.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot); o['mat'] = mat or ''; o['col'] = int(col); o['gn'] = group
        if mat: inp['material'] = s.mat(mat)
        N.apply(o, s.lib, group, **inp); s.obs.append(o); return o
    def proto(s, name, m, mat, smooth=False, bevel=0):
        """An object only used as the source of instances: lives in a hidden collection."""
        c = bpy.data.collections.get('Prototypes') or bpy.data.collections.new('Prototypes'); me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in m[0]], [], m[1]); me.materials.append(s.mat(mat))
        if len(m) > 2: me.uv_layers.new(name='metres').data.foreach_set('uv', np.array(m[2], 'f').ravel())
        if smooth: me.shade_smooth()
        o = bpy.data.objects.new(f'{s.id[-2:]} proto {name}', me); c.objects.link(o); return o
    def plants(s, name, ground, kinds, **k):
        """Scatter with the node group. In the file these stay live instances."""
        return s.gn(name, 'scatter', plants=plant_collection(s, kinds), ground=ground, **k)
    # meaning
    def room(s, name, area, x, y, note=''): s.meta['rooms'].append(dict(name=name, area_m2=round(area, 1), at=[round(x, 2), round(y, 2)], note=note))
    def sound(s, kind, x, y, z, **k): s.meta['audio'].append(dict(kind=kind, at=glpos(x, y, z), **k))
    def station(s, title, text, x, y, z=1.2): s.meta['stations'].append(dict(title=title, text=text, at=glpos(x, y, z)))
    def cam(s, name, pos, look, lens=28, **k): s.meta['cams'][name] = dict(pos=pos, look=look, lens=lens, **k)
def masked_bed(s, name, inside, lim, kinds, z=.03, step=.3, **k):
    """Planted ground wherever inside(x, y) holds."""
    g = np.arange(-lim, lim, step); xx, yy = np.meshgrid(g, g); ok = np.vectorize(inside)(xx, yy); w = len(g); m = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]; ids, v, f = {}, [], []
    for i, j in zip(*np.nonzero(m)):
        c = []
        for a in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
            if a not in ids: ids[a] = len(v); v.append((xx[a], yy[a], z))
            c.append(ids[a])
        f.append(tuple(c))
    s.add(name, (v, f), 'soil'); s.plants(name + ' plants', s.obs[-1], kinds, **k)
def glpos(x, y, z): return [round(x, 3), round(z, 3), round(-y, 3)]

# ---- planting (generic native-type forms, not surveyed species)
def _blades(n, h, spread, w, seed, lean=.5, seg=2):
    r = np.random.default_rng(seed); v, f = [], []
    for _ in range(n):
        a, q = r.random() * TAU, r.random() * spread * .4; x, y = P(q, a); hh = h * (.6 + .5 * r.random()); L = lean * hh * (.4 + r.random()); b = a + r.normal() * .5; dx, dy = P(1, b); sx, sy = -dy * w / 2, dx * w / 2; k = len(v)
        for j in range(seg + 1): t = j / seg; ww = 1 - t * .85; v += [(x + dx * L * t * t - sx * ww, y + dy * L * t * t - sy * ww, hh * t * (1 - .12 * t)), (x + dx * L * t * t + sx * ww, y + dy * L * t * t + sy * ww, hh * t * (1 - .12 * t))]
        f += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(seg)]
    return v, f
def _leaves(centres, radii, n, size, seed):
    """Leaf cards over a cloud of balls."""
    r = np.random.default_rng(seed); w = np.array(radii) ** 2; c = r.choice(len(centres), n, p=w / w.sum()); d = r.standard_normal((n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2] * .6, d[:, 2])
    p = np.array(centres)[c] + d * (np.array(radii)[c] * (.72 + .3 * r.random(n)))[:, None]; nrm = d + r.standard_normal((n, 3)) * .55; nrm /= np.linalg.norm(nrm, axis=1)[:, None]; t = np.cross(nrm, r.standard_normal((n, 3))); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(nrm, t); s = size * (.7 + .6 * r.random(n))[:, None]
    v = np.stack([p - t * s, p - b * s * .5, p + t * s, p + b * s * .5], 1).reshape(-1, 3); return [tuple(q) for q in v], [tuple(range(i * 4, i * 4 + 4)) for i in range(n)]
def oak(seed, leaves=9000, size=.13):
    """A spreading live-oak form: leaning trunk, forking limbs, leaves on the outside of the crown."""
    r = np.random.default_rng(seed); limbs, cs, rs = [], [], []
    def go(p, d, L, q, lev):
        pts, rr = [p], [q]
        for i in range(4): d = d + r.normal(size=3) * .16 + np.array([0, 0, .03 if lev else .0]); d /= np.linalg.norm(d); p = p + d * L / 4; pts.append(p); rr.append(q * (1 - .1 * (i + 1)))
        limbs.append(sweep(pts, rr, 9 if lev < 2 else 5))
        if lev >= 2: cs.append(p); rs.append(1.05 + .55 * r.random())
        if lev < 3:
            k = 4 if lev == 0 else 3; a0 = r.random() * TAU
            for i in range(k): a = a0 + TAU * i / k + r.normal() * .25; o = np.array([*P(1, a), .45 + .35 * r.random()]); go(p, d * .45 + o * .75, L * (.78 if lev else 1.15) * (.8 + .35 * r.random()), rr[-1] * .68, lev + 1)
    go(np.zeros(3), np.array([.15 * r.normal(), .15 * r.normal(), 1.]), 2.1, .36, 0)
    return merge(*limbs), _leaves(cs, rs, leaves, size, seed + 1)
def _mound(r0, h, n, size, seed): return _leaves([(0, 0, h * .35)], [r0], n, size, seed)
PLANTS = dict(grass=[(_blades(34, .42, .34, .012, 1), 'meadow'), (_blades(28, .3, .3, .012, 2), 'meadow')], green=[(_blades(36, .3, .34, .014, 3), 'rush')], rush=[(_blades(22, .9, .22, .02, 4, .25, 3), 'rush'), (_blades(18, .7, .2, .02, 5, .3, 3), 'rush')],
              sage=[(_mound(.36, .5, 150, .06, 6), 'sage'), (_mound(.3, .45, 120, .055, 7), 'sage')], lavender=[(merge(_blades(46, .5, .3, .02, 8, .3)), 'lavender'), (_mound(.24, .36, 90, .05, 9), 'sage')], shrub=[(_mound(.8, 1.2, 520, .1, 10), 'leaf')])
def plant_collection(s, kinds):
    name = 'Plants ' + ' '.join(kinds); c = bpy.data.collections.get(name)
    if c: return c
    c = bpy.data.collections.new(name)
    for k in kinds:
        if k == 'oak':
            for q in (3, 8, 21):
                w, l = oak(q); v = list(w[0]) + list(l[0]); n = len(w[0]); me = bpy.data.meshes.new(f'oak{q}'); me.from_pydata([tuple(map(float, a)) for a in v], [], list(w[1]) + [tuple(i + n for i in g) for g in l[1]])
                me.materials.append(s.mat('bark')); me.materials.append(s.mat('leaf')); me.polygons.foreach_set('material_index', [0] * len(w[1]) + [1] * len(l[1])); c.objects.link(bpy.data.objects.new(f'oak {q}', me))
        else:
            for i, (m, mt) in enumerate(PLANTS[k]):
                me = bpy.data.meshes.new(f'{k}{i}'); me.from_pydata([tuple(map(float, a)) for a in m[0]], [], m[1]); me.materials.append(s.mat(mt)); c.objects.link(bpy.data.objects.new(f'{k} {i}', me))
    return c

# ---- evaluation: everything as arrays, for export, drawings and tests
def evaluate(obs, bevel=False, skip=()):
    """[(object, verts Nx3 world, tris Mx3, material names per tri, tri normals, uv or None, smooth)]"""
    for o in obs:
        for m in o.modifiers:
            if m.type == 'BEVEL': m.show_viewport = bevel
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in obs:
        if o.get('gn') in skip: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        if not len(me.polygons): e.to_mesh_clear(); continue
        me.calc_loop_triangles(); n = len(me.vertices); co = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
        T = len(me.loop_triangles); tri = np.empty(T * 3, 'i'); me.loop_triangles.foreach_get('vertices', tri); lo = np.empty(T * 3, 'i'); me.loop_triangles.foreach_get('loops', lo); mi = np.empty(T, 'i'); me.loop_triangles.foreach_get('material_index', mi)
        nr = np.empty(len(me.loops) * 3, 'f'); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)[lo] @ M[:3, :3].T; nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
        names = [m.name if m else o.get('mat') for m in me.materials] or [o.get('mat')]
        uv = None
        if me.uv_layers and me.uv_layers[0].name == 'metres': uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[lo]
        out.append(dict(ob=o, co=co, tri=tri.reshape(-1, 3), mat=np.array(names)[np.minimum(mi, len(names) - 1)], nor=nr.reshape(-1, 3, 3), uv=uv)); e.to_mesh_clear()
    return out
def box_uv(co, tri, mat):
    """UV per triangle corner in metres: walls by height, floors by plan, timber along its own length."""
    p = co[tri]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.abs(n); uv = np.empty((len(tri), 3, 2), 'f'); k = a.argmax(1)
    for ax, (u, v) in enumerate(((1, 2), (0, 2), (0, 1))): s = k == ax; uv[s] = np.stack([p[s][..., u], p[s][..., v]], -1)
    if mat in ('timber', 'timber_light'):
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        m = len(co); key = np.unique(np.round(co, 3), axis=0, return_inverse=True)[1].ravel(); t = key[tri]; q = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(m, m)), directed=False)[1][t[:, 0]]
        od = np.argsort(q, kind='stable'); cut = np.flatnonzero(np.diff(q[od])) + 1
        for g in np.split(od, cut):
            c = p[g].reshape(-1, 3); c0 = c.mean(0); w, V = np.linalg.eigh(np.cov((c - c0).T) + np.eye(3) * 1e-9); L, S1, S2 = V[:, 2], V[:, 1], V[:, 0]; d = p[g] - c0; nn = n[g] / (np.linalg.norm(n[g], axis=1)[:, None] + 1e-12); s1 = np.abs(nn @ S1) < np.abs(nn @ S2)
            uv[g] = np.stack([d @ L, np.where(s1[:, None], d @ S1, d @ S2)], -1) + (g[0] * .377 % 1.6, g[0] * .211 % 1.6)
    return uv
def flat_arrays(ev):
    """Join by finish: {material: (pos Nx3, nor, uv)} as triangle soup."""
    out = {}
    for e in ev:
        for m in np.unique(e['mat']):
            s = e['mat'] == m; tri = e['tri'][s]; uv = e['uv'][np.repeat(s, 3)].reshape(-1, 3, 2) if e['uv'] is not None else box_uv(e['co'], tri, m); out.setdefault(str(m), []).append((e['co'][tri].reshape(-1, 3), e['nor'][s].reshape(-1, 3), uv.reshape(-1, 2) / TX.TILE.get(str(m), 1)))
    return {m: tuple(np.concatenate(x) for x in zip(*v)) for m, v in out.items()}
def index(pos, nor, uv):
    q = np.concatenate([np.round(pos, 4), np.round(nor, 2), np.round(uv, 3)], 1).astype('f4'); u, i, inv = np.unique(q.view([('', 'f4')] * 8).ravel(), return_index=True, return_inverse=True); return pos[i], nor[i], uv[i], inv.reshape(-1, 3)

# ---- GLB, written directly so the layout is exactly what the runtime wants
def write_glb(path, name, groups, tex=None, extras=None, collider=None, textures=True):
    J = dict(asset=dict(version='2.0', generator='black-mountain-spatial docs/master-plan/l66-04'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, children=[], extras=extras or {})], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[{}], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]); B = bytearray(); ext = set()
    def view(b, target=None):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), **({'target': target} if target else {}))); B.extend(b); return len(J['bufferViews']) - 1
    def acc(a, ct, ty, target, **k): J['accessors'].append(dict(bufferView=view(a.tobytes(), target), componentType=ct, count=len(a) if ty != 'SCALAR' else a.size, type=ty, **k)); return len(J['accessors']) - 1
    imgs = {}
    def timg(f):
        if f not in imgs: J['images'].append(dict(bufferView=view(open(f, 'rb').read()), mimeType='image/jpeg', name=os.path.basename(f)[:-4])); J['textures'].append(dict(source=len(J['images']) - 1, sampler=0)); imgs[f] = len(J['textures']) - 1
        return dict(index=imgs[f])
    def prim(p, i, **k):
        q = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1).astype('f4'); I = i.astype('u2' if len(p) < 65535 else 'u4').ravel()
        d = dict(attributes=dict(POSITION=acc(q, 5126, 'VEC3', 34962, min=q.min(0).tolist(), max=q.max(0).tolist())), indices=acc(I, 5123 if I.dtype == 'u2' else 5125, 'SCALAR', 34963)); return d
    def node(nm, pr): J['meshes'].append(dict(name=nm, primitives=[pr])); J['nodes'].append(dict(name=nm, mesh=len(J['meshes']) - 1)); J['nodes'][0]['children'].append(len(J['nodes']) - 1)
    for m, (p, n, u) in sorted(groups.items()):
        p, n, u, i = index(p, n, u); pr = prim(p, i); q = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1); q = np.clip(np.round(q * 127), -127, 127).astype('i1'); q = np.concatenate([q, np.zeros((len(q), 1), 'i1')], 1)
        J['accessors'].append(dict(bufferView=view(q.tobytes(), 34962), componentType=5120, normalized=True, count=len(q), type='VEC3')); J['bufferViews'][-1]['byteStride'] = 4; pr['attributes']['NORMAL'] = len(J['accessors']) - 1; ext.add('KHR_mesh_quantization')
        d = dict(name=m, pbrMetallicRoughness={}); g = d['pbrMetallicRoughness']; tx = m in TX.SETS
        if tx and textures:
            pr['attributes']['TEXCOORD_0'] = acc(np.stack([u[:, 0], 1 - u[:, 1]], 1).astype('f4'), 5126, 'VEC2', 34962); g['baseColorTexture'] = timg(f'{tex}/{m}_c.jpg'); g['metallicRoughnessTexture'] = timg(f'{tex}/{m}_r.jpg'); d['normalTexture'] = timg(f'{tex}/{m}_n.jpg')
        elif tx:
            from PIL import Image; c = np.asarray(Image.open(f'{tex}/{m}_c.jpg').resize((1, 1), Image.BOX)).ravel() / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); g.update(baseColorFactor=[*map(float, c), 1.], roughnessFactor=.8, metallicFactor=.6 if m == 'bronze' else 0.)
        else:
            h, ro, me = FLAT[m]; c = [float(x) for x in lin(h)]; g.update(baseColorFactor=c, roughnessFactor=ro, metallicFactor=float(me))
            if m == 'glass': c[3] = .18; d['alphaMode'] = 'BLEND'
            if m == 'water': c[3] = .86; d['alphaMode'] = 'BLEND'
            if m == 'glow': d['emissiveFactor'] = [1., .62, .28]
            if m in ('leaf', 'sage', 'lavender', 'rush', 'meadow', 'glass', 'water'): d['doubleSided'] = True
        J['materials'].append(d); pr['material'] = len(J['materials']) - 1; node(m, pr)
    if collider is not None: node('collider', prim(*collider))
    if ext: J['extensionsUsed'] = J['extensionsRequired'] = sorted(ext)
    for k in ('textures', 'images'):
        if not J[k]: del J[k]
    if 'textures' not in J: del J['samplers']
    while len(B) % 4: B.append(0)
    J['buffers'][0]['byteLength'] = len(B); j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    import struct; open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + bytes(B))
    return dict(triangles=sum(len(g[0]) // 3 for g in groups.values()), draws=len(groups), bytes=os.path.getsize(path))
