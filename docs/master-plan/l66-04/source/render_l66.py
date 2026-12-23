"""L66-04 renders. Cycles on CPU, physical sky with the sun where it stands at this latitude, on the ranch's own 10 m terrain.
The ground within the pad is levelled and eased into the real slope: that grading is an assumption, not a design.
  python render_l66.py <slug> <camera|film> --out DIR [--res 3840x2160] [--spp 96] [--tex DIR]"""
import bpy, math, sys, os, json, argparse, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene_l66 as C, kit_l66 as K, geometry_l66 as X
from PIL import Image
REPO = os.path.abspath(f'{HERE}/../../../..')

def dem():
    T = json.load(open(f'{REPO}/twin/data/twin.json'))['terrain']; a = np.asarray(Image.open(f"{REPO}/twin/data/{T['file10']}").convert('RGB')).astype(float); z = T['zmin'] + (a[..., 0] * 256 + a[..., 1]) / 65535 * (T['zmax'] - T['zmin'])
    def h(x, y):
        fi = np.clip((T['ytop'] - y) / T['step'], 0, z.shape[0] - 1.001); fj = np.clip((x - T['x0']) / T['step'], 0, z.shape[1] - 1.001); i, j = fi.astype(int), fj.astype(int); u, v = fi - i, fj - j
        return z[i, j] * (1 - u) * (1 - v) + z[i, j + 1] * (1 - u) * v + z[i + 1, j] * u * (1 - v) + z[i + 1, j + 1] * u * v
    return h
def terrain(s):
    h = dem(); x0, y0 = s.site['x'], s.site['y']; z0 = float(h(np.array([x0]), np.array([y0]))[0]); pad = s.pad; trail = s.id.endswith('12')
    r = np.unique(np.r_[np.linspace(0, 40, 41), 40 * 1.045 ** np.arange(0, 190)]); n = 240; a = np.linspace(0, K.TAU, n, endpoint=False)
    rx = (lambda t: 26 * 18.6 / np.hypot(18.6 * np.cos(t), 26 * np.sin(t))) if trail else (lambda t: np.full_like(t, pad)); R0 = rx(a) - .02
    rr = R0[None, :] + r[:, None]; X_, Y_ = rr * np.cos(a), rr * np.sin(a); Z = h(x0 + X_, y0 + Y_) - z0; k = np.clip(r / 22, 0, 1)[:, None]; k = k * k * (3 - 2 * k); Z = Z * k - .02 * (1 - k)
    v = np.dstack([X_, Y_, Z]).reshape(-1, 3); m = len(r); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); f = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n], -1).reshape(-1, 4)
    me = bpy.data.meshes.new('Ranch terrain'); me.from_pydata(v.tolist(), [], f.tolist()); me.shade_smooth(); o = bpy.data.objects.new('Ranch terrain', me); bpy.context.collection.objects.link(o); me.materials.append(ground_mat())
    def z(x, y): q = math.hypot(x, y); t = np.clip((q - float(rx(np.array([math.atan2(y, x)]))[0])) / 22, 0, 1); t = t * t * (3 - 2 * t); return (float(h(np.array([x0 + x]), np.array([y0 + y]))[0]) - z0) * t
    return o, z, h, z0, rx
def ground_mat():
    m = bpy.data.materials.new('Hillside'); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = .1
    g = t.nodes.new('ShaderNodeNewGeometry'); 
    def noise(sc, det): n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; t.links.new(g.outputs['Position'], n.inputs['Vector']); return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[0]
    def ramp(f, stops):
        r = t.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = K.lin(c)
        t.links.new(f, r.inputs[0]); return r.outputs[0]
    def mix(a, b_, f): x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; i = [q for q in x.inputs if q.enabled]; t.links.new(f, i[0]); t.links.new(a, i[1]); t.links.new(b_, i[2]); return next(q for q in x.outputs if q.enabled)
    grass = ramp(noise(.35, 8), [(.3, '#8f8452'), (.5, '#a99c62'), (.72, '#7f8250')]); brush = ramp(noise(1.6, 6), [(.35, '#3f4a2b'), (.65, '#66703f')]); patch = ramp(noise(.022, 5), [(.46, '#000000'), (.56, '#ffffff')])
    # air: past the ranch the ground fades into haze, so the end of the terrain file never reads as a view that is not there
    cd = t.nodes.new('ShaderNodeCameraData'); mt = lambda op, a, v: (lambda n: (setattr(n, 'operation', op), t.links.new(a, n.inputs[0]), setattr(n.inputs[1], 'default_value', v), n.outputs[0])[-1])(t.nodes.new('ShaderNodeMath')); hz = mt('MULTIPLY', cd.outputs['View Distance'], -1 / 4200); ex = t.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; t.links.new(hz, ex.inputs[0])
    em = t.nodes.new('ShaderNodeEmission'); em.name = 'Haze'; em.inputs[0].default_value = (.62, .68, .74, 1); mx = t.nodes.new('ShaderNodeMixShader'); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); t.links.new(ex.outputs[0], mx.inputs[0]); t.links.new(em.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])
    t.links.new(mix(grass, brush, patch), b.inputs['Base Color']); bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .25; t.links.new(noise(2.2, 9), bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal']); return m

def landscape(s, ter, quality=1.):
    """Oaks, brush and grass over the hillside: instances, generic native-type forms, not a survey."""
    o, zf, h, z0, rx = ter; r = np.random.default_rng(int(s.id[-2:]) * 7 + 1); cams = [np.array(c['pos'][:2]) for c in s.meta['cams'].values()] + [np.array(p[:2]) for p, _ in s.meta['tour']]; looks = [np.array(c['look'][:2]) for c in s.meta['cams'].values()]
    from mathutils.bvhtree import BVHTree; V, F = [], []
    for q in bpy.data.objects:                                          # what is built, seen from above: nothing grows through a pool or a floor
        if q.name.endswith(' render') and q.type == 'MESH': n = len(V); V += [tuple(v.co) for v in q.data.vertices]; F += [tuple(n + i for i in p.vertices) for p in q.data.polygons]
    built = BVHTree.FromPolygons(V, F)
    def clear(x, y, d):
        if built.ray_cast((x, y, 60.), (0, 0, -1.))[0] is not None: return False
        p = np.array([x, y])
        if d < 2: return all(np.linalg.norm(p - c) > 1.7 for c in cams)
        for c in cams:
            if np.linalg.norm(p - c) < d: return False
        for c in (s.meta['cams']['exterior'],):
            a, b = np.array(c['pos'][:2]), np.array(c['look'][:2]); u = b - a; t = np.clip(np.dot(p - a, u) / np.dot(u, u), 0, 1); w = 2 + 12 * t
            if np.linalg.norm(p - (a + t * u)) < w + d * .4: return False
        if s.id.endswith('06') and abs((math.degrees(math.atan2(x, y)) - s.site['open_view_deg'] + 540) % 360 - 180) < 42: return False
        return True
    def pts(n, r0, r1, d, pw=1.6):
        out = []
        for _ in range(n * 3):
            a = r.random() * K.TAU; q = r0 + (r1 - r0) * r.random() ** pw; x, y = q * math.cos(a), q * math.sin(a); e = float(rx(np.array([a]))[0]) + (1.5 if d > 2 else .25)
            if q > e + d * .35 and clear(x, y, d): out.append((x, y))
            if len(out) >= n: break
        return out
    def cloud(name, P, kinds, lo, hi, sink=0.):
        me = bpy.data.meshes.new(name); me.from_pydata([(x, y, zf(x, y) - sink) for x, y in P], [], []); q = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(q); t = pt_scatter(); m = q.modifiers.new('Plants', 'NODES'); m.node_group = t[0]; I = m.properties.inputs
        for k, v in dict(Plants=K.plant_collection(s, kinds), Small=lo, Large=hi).items(): getattr(I, t[1][k]).value = v
    near = float(s.pad)
    cloud('Oaks near', pts(16, near + 5, near + 48, 8.5), ['oak'], .8, 1.35, .1); cloud('Oaks far', pts(int(420 * quality), near + 50, 900, 0, 1.3), ['oak'], .8, 1.5, .1)
    cloud('Brush', pts(int(900 * quality), near + 1.5, 150, 2.2), ['shrub', 'sage', 'sage'], .7, 1.8); cloud('Brush far', pts(int(5000 * quality), 100, 700, 0, 1.2), ['shrub'], 1.2, 3.0); cloud('Grass', pts(int(26000 * quality), near - .5, near + 34, .9, 1.25), ['grass'], .8, 1.7)
_pt = []
def pt_scatter():
    if _pt and _pt[0][0].name: return _pt[0]
    g = K.N.G('L66 Point Plants', 'One plant at random on every vertex.', [('Points', 'geo', None, ''), ('Plants', 'col', None, ''), ('Small', 'float', .7, ''), ('Large', 'float', 1.3, '')]); c = g.n('GeometryNodeCollectionInfo', Collection=g['Plants'], Separate_Children=True, Reset_Children=True); a = g.n('FunctionNodeRandomValue', Min=0., Max=K.TAU, Seed=3); z = g.n('FunctionNodeRandomValue', Min=g['Small'], Max=g['Large'], Seed=5)
    t = g.done(g.n('GeometryNodeInstanceOnPoints', Points=g['Points'], Instance=c, Pick_Instance=True, Rotation=g.n('FunctionNodeEulerToRotation', Euler=g.xyz(0, 0, a)), Scale=g.xyz(z, z, z))); _pt.clear(); _pt.append((t, g.ids)); return _pt[0]

SUN = dict(default=(-8, 16.6), **{'temple-of-sound': (0, 8.3), 'central-sanctuary': (-23.4, 9.9), 'meditation-pavilions': (10, 16.8), 'mountain-observation': (0, 16.4), 'water-garden': (12, 8.4), 'amphitheatre': (18, 16.9), 'gathering-sanctuary': (-10, 9.0), 'botanical-labyrinth': (5, 8.2), 'celestial-pavilion': (0, 15.0), 'geometry-trail': (8, 8.3)})
INNER = {'temple-of-sound': (20, 10.4), 'central-sanctuary': (23.4, 11.0), 'meditation-pavilions': (12, 10.5), 'mountain-observation': (10, 17.2), 'gathering-sanctuary': (12, 10.0), 'celestial-pavilion': (14, 14.0), 'geometry-trail': (8, 10.5), 'botanical-labyrinth': (5, 9.3)}
def sky(decl, hour):
    v = np.array(X.sun_vector(decl, hour)); el = math.asin(v[2]); az = math.atan2(v[0], v[1]); w = bpy.data.worlds.new('Sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; k = t.nodes.new('ShaderNodeTexSky'); k.sky_type = 'MULTIPLE_SCATTERING'; k.sun_elevation = max(el, .01); k.sun_rotation = az; k.altitude = 450; k.aerosol_density = 1.4; k.sun_size = rad(.9); b = next(n for n in t.nodes if n.type == 'BACKGROUND'); t.links.new(k.outputs[0], b.inputs[0]); b.inputs[1].default_value = .12
    hz = bpy.data.materials['Hillside'].node_tree.nodes['Haze']; hz.inputs[1].default_value = .55 + 2.2 * math.sin(max(el, .05)); return k
rad = math.radians
def render_materials(tex):
    for m in bpy.data.materials:
        t = m.node_tree; b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None) if t else None
        if not b: continue
        if m.name in ('leaf', 'sage', 'lavender', 'rush', 'meadow'):                       # thin leaves pass some light, and no two are the same green
            inf = t.nodes.new('ShaderNodeObjectInfo'); hs = t.nodes.new('ShaderNodeHueSaturation'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = .6; mr.inputs[4].default_value = 1.35; t.links.new(inf.outputs['Random'], mr.inputs[0]); hs.inputs['Color'].default_value = b.inputs['Base Color'].default_value; t.links.new(mr.outputs[0], hs.inputs['Value']); t.links.new(hs.outputs[0], b.inputs['Base Color']); b.inputs['Transmission Weight'].default_value = 0
            tr = t.nodes.new('ShaderNodeBsdfTranslucent'); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .28; t.links.new(hs.outputs[0], tr.inputs[0]); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])
        if m.name == 'glass': b.inputs['Alpha'].default_value = 1; b.inputs['Base Color'].default_value = (1, 1, 1, 1); thin(t, b, .92)
        if m.name == 'water':
            b.inputs['Alpha'].default_value = 1; b.inputs['Base Color'].default_value = K.lin('#1d3a34'); b.inputs['Roughness'].default_value = .015; n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.4; g = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(g.outputs['Position'], n.inputs['Vector']); bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .03; t.links.new(n.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
        if m.name == 'glow': b.inputs['Emission Strength'].default_value = 14
def thin(t, b, k):
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 1 - k; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])
def uvs(s):
    """Give every textured part metre UVs for Cycles, so renders and GLBs share one mapping: bake to plain meshes, bevels on."""
    ev = K.evaluate([o for o in s.obs if o.get('gn') != 'scatter'], bevel=True)
    for e in ev:
        ms = list(dict.fromkeys(e['mat'].tolist())); me = bpy.data.meshes.new(e['ob'].name + ' render'); T = e['tri']; me.from_pydata(e['co'].tolist(), [], T.tolist()); u = np.zeros((len(T), 3, 2), 'f')
        for m in ms: q = e['mat'] == m; u[q] = (e['uv'][np.repeat(q, 3)].reshape(-1, 3, 2) if e['uv'] is not None else K.box_uv(e['co'], T[q], m)) / K.TX.TILE.get(m, 1)
        me.uv_layers.new(name='uv').data.foreach_set('uv', u.ravel()); [me.materials.append(s.mat(m)) for m in ms]; me.polygons.foreach_set('material_index', [ms.index(m) for m in e['mat']]); me.polygons.foreach_set('use_smooth', [True] * len(T)); me.normals_split_custom_set(e['nor'].reshape(-1, 3).tolist()); o = bpy.data.objects.new(e['ob'].name + ' render', me); bpy.context.collection.objects.link(o); e['ob'].hide_render = True; e['ob'].hide_viewport = True
def camera(pos, look, lens):
    c = bpy.data.cameras.get('Eye') or bpy.data.cameras.new('Eye'); o = bpy.data.objects.get('Eye')
    if not o: o = bpy.data.objects.new('Eye', c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; c.clip_end = 400000; c.clip_start = .05
    from mathutils import Vector; o.location = pos; o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); c.lens = lens; return o
def settings(w, h, spp, thr=.02):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 7; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
def expose(path, target=.40):
    """Meter like a camera: a tiny render, then set exposure so the picture's middle grey sits at `target`."""
    sc = bpy.context.scene; w, h, sp = sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples; sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 192, 108, 24; sc.view_settings.exposure = 0
    for _ in range(3):
        sc.render.filepath = path + '.meter.jpg'; bpy.ops.render.render(write_still=True); a = np.asarray(Image.open(path + '.meter.jpg').convert('L')) / 255.; k = float(np.mean(np.clip(a, .02, .98))); sc.view_settings.exposure += np.clip(math.log2(target / max(k, .01)) * 1.5, -3, 4)
        if abs(k - target) < .025: break
    os.remove(path + '.meter.jpg'); sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = w, h, sp; return sc.view_settings.exposure
def prepare(slug, tex, quality=1.):
    s = C.load([slug], tex)[0]; uvs(s); ter = terrain(s); landscape(s, ter, quality); render_materials(tex); return s, ter
def spline(P, u):
    """Catmull-Rom through the tour points, u = 0..1, evenly paced by distance."""
    P = np.array(P, float); Q = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1) + .6)]; t = np.interp(u * d[-1], d, np.arange(len(P))); i = min(int(t), len(P) - 2); f = t - i; a, b, c, e = Q[i:i + 4]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - e) * f * f + (3 * b - a - 3 * c + e) * f ** 3)
def film(s, ter, a, w, h):
    """One walk through a space. Exposure is metered at five points and eased between them, like an eye adapting."""
    N = a.frames; T = s.meta['tour']; PT = [np.r_[p, l] for p, l in T]; u0, u1 = map(float, a.span.split(',')); ez = lambda t: u0 + (u1 - u0) * t; key = []; sc = bpy.context.scene; d, hr = INNER.get(a.slug, SUN.get(a.slug, SUN['default'])); sky(d, hr)
    def pose(u):
        q = spline(PT, ez(u)); r = math.hypot(q[0], q[1]); lift = ter[1](q[0], q[1]) if r > s.pad else 0; camera((q[0], q[1], q[2] + max(lift, 0)), tuple(q[3:]), 19)
    for u in np.linspace(0, 1, 5): pose(u); key.append((u, expose(f'{a.out}/m', .42)))
    ids = [int(x) for x in a.only.split(',')] if a.only else range(N)
    for i in ids:
        f = f'{a.out}/{a.slug}-{i:04d}.jpg'
        if os.path.exists(f): continue                                 # a stopped run picks up where it left off
        pose(i / max(N - 1, 1)); sc.view_settings.exposure = float(np.interp(i / max(N - 1, 1), *zip(*key))); sc.cycles.seed = 7; sc.render.filepath = f; t = time.time(); bpy.ops.render.render(write_still=True)
        if i % 20 == 0: print(f'{a.slug} frame {i}/{N} {time.time() - t:.1f}s', flush=True)
def main():
    p = argparse.ArgumentParser(); p.add_argument('slug'); p.add_argument('cams'); p.add_argument('--out', required=True); p.add_argument('--res', default='960x540'); p.add_argument('--spp', type=int, default=48); p.add_argument('--tex', required=True); p.add_argument('--decl', type=float); p.add_argument('--hour', type=float); p.add_argument('--suffix', default=''); p.add_argument('--thr', type=float, default=.02); p.add_argument('--span', default='0,1', help='film: the part of the walk to show, 0..1'); p.add_argument('--frames', type=int, default=120); p.add_argument('--only'); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    t0 = time.time(); s, ter = prepare(a.slug, a.tex); w, h = map(int, a.res.split('x')); settings(w, h, a.spp, a.thr)
    if a.cams == 'film': return film(s, ter, a, w, h)
    for cam in a.cams.split(','):
        q = s.meta['cams'][cam]; d, hr = (INNER if cam != 'exterior' else SUN).get(a.slug, SUN.get(a.slug, SUN['default'])); d = d if a.decl is None else a.decl; hr = hr if a.hour is None else a.hour; sky(d, hr); pos = list(q['pos'])
        if cam == 'exterior': pos[2] += ter[1](pos[0], pos[1]) 
        camera(pos, q['look'], q['lens']); f = f'{a.out}/{a.slug}-{cam}{a.suffix}.jpg'; e = expose(f); t = time.time(); bpy.context.scene.render.filepath = f; bpy.ops.render.render(write_still=True); print(f'{f} {w}x{h} spp{a.spp} ev{e:.2f} setup{t - t0:.0f}s render{time.time() - t:.0f}s', flush=True)
if __name__ == '__main__': main()
