"""L66-04 build: models, drawings, specs and the editable Blender master.
  python build_l66.py --tex DIR512 [--blend FILE] [slug ...]      DIR512 comes from textures_l66.py DIR 512"""
import bpy, sys, os, json, math, argparse, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(HERE)
import scene_l66 as C, kit_l66 as K, geometry_l66 as X
STATUS = 'Concept design. Not surveyed, not engineered, not permitted, not built. Site is a candidate found by script.'
KIND = {'L66-MW-04': ('development', 'Develops L63-SA-01 Sanctuary of Stillness. Plan, dome span, dome rise, oculus and seat rings are kept as recorded; the springing is 1.4 m lower so the top stays under 35 ft.')}
NEW = ('new concept', 'New in L66-04. No earlier drawing or model of it was found in the repositories or the shared folder.')

LITE = dict(meadow=K._blades(6, .42, .36, .05, 1), rush=K._blades(6, .75, .24, .05, 4, .3), sage=K._leaves([(0, 0, .16)], [.32], 20, .13, 6), lavender=K._blades(9, .5, .3, .05, 8, .3), leaf=K._leaves([(0, 0, .45)], [.75], 46, .24, 10))
def planting(s, cap=950):
    """The scattered plants as light stand-ins at the very same points, evenly thinned to `cap`."""
    dg = bpy.context.evaluated_depsgraph_get(); names = {o.name for o in s.obs if o.get('gn') == 'scatter'}; P = {}
    for i in dg.object_instances:
        if i.is_instance and i.parent and i.parent.original.name in names: P.setdefault(i.object.original.data.materials[0].name, []).append(np.array(i.matrix_world))
    n = sum(map(len, P.values())); step = max(1, n / cap); out = {}
    for m, M in P.items():
        v, f = LITE[m]; v = np.array(v); t = np.array([(a, b, c) for q in f for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]); M = [M[int(k)] for k in np.arange(0, len(M), step)]; g = min(1.35, step ** .25)
        A = np.stack(M); p = np.einsum('nij,vj->nvi', A[:, :3, :3] * g, v) + A[:, None, :3, 3]; q = p[:, t].reshape(-1, 3, 3); nr = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9; nr = nr * .4 + (0, 0, .8); nr /= np.linalg.norm(nr, axis=1)[:, None]
        out[m] = (q.reshape(-1, 3), np.repeat(nr, 3, 0), np.zeros((len(q) * 3, 2)))
    return out, n
def lod1(groups, target=9000):
    """Far copy: two draws (solid with colour per corner, and clear), thinned by Blender's decimator."""
    from PIL import Image; out = {}; tex = ARGS.tex
    for nm, ms in (('solid', [m for m in groups if m not in ('glass', 'water')]), ('clear', [m for m in groups if m in ('glass', 'water')])):
        if not ms: continue
        P = np.concatenate([groups[m][0] for m in ms]); col = []
        for m in ms:
            if m in K.TX.SETS: c = np.asarray(Image.open(f'{tex}/{m}_c.jpg').resize((1, 1), Image.BOX)).ravel() / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
            else: c = np.array(K.lin(K.FLAT[m][0])[:3])
            col.append(np.repeat(c[None], len(groups[m][0]) // 3, 0))
        col = np.concatenate(col); u, inv = np.unique(np.round(P, 3), axis=0, return_inverse=True); T = inv.reshape(-1, 3); ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, col = T[ok], col[ok]
        me = bpy.data.meshes.new('lod'); me.from_pydata(u.tolist(), [], T.tolist()); pal, ci = np.unique(np.round(col, 4), axis=0, return_inverse=True); [me.materials.append(bpy.data.materials.new('p')) for _ in pal]
        if len(me.polygons) == len(T): me.polygons.foreach_set('material_index', ci.ravel())
        o = bpy.data.objects.new('lod', me); bpy.context.collection.objects.link(o); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, target / len(T)); md.use_collapse_triangulate = True; e = K.evaluate([o])[0]
        dg = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); mm = dg.to_mesh(); mm.calc_loop_triangles(); mi = np.array([t.material_index for t in mm.loop_triangles]); q = e['co'][e['tri']]; nr = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
        out[nm] = (q.reshape(-1, 3), np.repeat(nr, 3, 0), np.repeat(pal[np.minimum(mi, len(pal) - 1)], 3, 0)); bpy.data.objects.remove(o)
    return out
def write_lod1(path, name, g):
    """Minimal GLB: position, normal, colour."""
    import struct; B = bytearray(); J = dict(asset=dict(version='2.0', generator='black-mountain-spatial docs/master-plan/l66-04'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, children=[])], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[{}]); n = 0
    def acc(a, ct, ty, tgt, stride=None, **k):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=tgt, **({'byteStride': stride} if stride else {}))); B.extend(a.tobytes()); J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=ct, count=a.size if ty == 'SCALAR' else len(a), type=ty, **k)); return len(J['accessors']) - 1
    for m, (p, nr, c) in g.items():
        q = np.concatenate([np.round(p, 3), np.round(nr, 1), np.round(c, 3)], 1).astype('f4'); _, i, inv = np.unique(q.view([('', 'f4')] * 9).ravel(), return_index=True, return_inverse=True); p, nr, c = p[i], nr[i], c[i]; n += len(inv) // 3
        yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); q = yup(p).astype('f4'); N8 = np.concatenate([np.round(yup(nr) * 127), np.zeros((len(p), 1))], 1).astype('i1'); C8 = np.concatenate([np.clip(np.round(c * 255), 0, 255), np.full((len(c), 1), 255)], 1).astype('u1'); I = inv.astype('u2' if len(p) < 65535 else 'u4')
        a = dict(POSITION=acc(q, 5126, 'VEC3', 34962, min=q.min(0).tolist(), max=q.max(0).tolist()), NORMAL=acc(N8, 5120, 'VEC3', 34962, 4, normalized=True), COLOR_0=acc(C8, 5121, 'VEC4', 34962, 4, normalized=True)); d = dict(name=m, doubleSided=True, pbrMetallicRoughness=dict(roughnessFactor=.85 if m == 'solid' else .1, metallicFactor=0, baseColorFactor=[1, 1, 1, 1 if m == 'solid' else .5]))
        if m == 'clear': d['alphaMode'] = 'BLEND'
        J['materials'].append(d); J['meshes'].append(dict(name=m, primitives=[dict(attributes=a, indices=acc(I, 5123 if I.dtype == 'u2' else 5125, 'SCALAR', 34963), material=len(J['materials']) - 1)])); J['nodes'].append(dict(name=m, mesh=len(J['meshes']) - 1)); J['nodes'][0]['children'].append(len(J['nodes']) - 1)
    while len(B) % 4: B.append(0)
    J['buffers'][0]['byteLength'] = len(B); j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + bytes(B)); return dict(triangles=n, draws=len(g), bytes=os.path.getsize(path))

# ---- drawings cut from the model itself
def cut(ev, axis, at):
    """Segments where the solids cross a plane."""
    out = []; o = [i for i in range(3) if i != axis]
    for e in ev:
        if e['ob'].get('mat') in ('soil', 'gravel') and axis == 2: continue
        p = e['co'][e['tri']]; d = p[..., axis] - at; s = d > 0; m = s.any(1) & ~s.all(1)
        for q, dd in zip(p[m], d[m]):
            pt = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if (dd[a] > 0) != (dd[b] > 0): t = dd[a] / (dd[a] - dd[b]); pt.append((q[a] + (q[b] - q[a]) * t)[o])
            if len(pt) == 2: out.append((*pt[0], *pt[1]))
    return out
def edges(ev, axis, keep, ang=.82):
    """Sharp edges of what lies beyond the cut, seen flat."""
    out = []; o = [i for i in range(3) if i != axis]
    for e in ev:
        if e['ob'].get('gn') in ('phyllotaxis', 'gyroid') and len(e['tri']) > 9000 or e['ob'].get('mat') == 'soil': continue
        k = np.unique(np.round(e['co'], 3), axis=0, return_inverse=True)[1].ravel(); T = k[e['tri']]; co = np.zeros((k.max() + 1, 3)); co[k] = e['co']; p = co[T]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); own = np.tile(np.arange(len(T)), 3); od = np.lexsort((E[:, 1], E[:, 0])); E, own = E[od], own[od]; same = (E[1:] == E[:-1]).all(1); i = np.flatnonzero(same); sharp = np.abs((n[own[i]] * n[own[i + 1]]).sum(1)) < ang; q = co[E[i[sharp]]]
        m = keep(q.mean(1)); out += [tuple(np.r_[a[0][o], a[1][o]]) for a in q[m]]
    return out
def path(S, f, dec=2): return ''.join(f'M{f(a, b)[0]:.{dec}f} {f(a, b)[1]:.{dec}f}L{f(c, d)[0]:.{dec}f} {f(c, d)[1]:.{dec}f}' for a, b, c, d in {tuple(np.round(q, 3)) for q in S} if math.hypot(a - c, b - d) > .03)
def drawings(s, ev, out):
    lo = np.min([e['co'].min(0) for e in ev], 0); hi = np.max([e['co'].max(0) for e in ev], 0); zc = K.F + 1.2 if not s.id.endswith('08') else 1.5; m = 26; W = (hi[0] - lo[0]) * 10 + 2 * m; H = (hi[1] - lo[1]) * 10 + 2 * m + 34
    f = lambda x, y: ((x - lo[0]) * 10 + m, (hi[1] - y) * 10 + m); esc = lambda t: t.replace('&', '&amp;'); st = '<style>text{font:5.2px Georgia,serif;fill:#2c261d}.c{stroke:#1d1812;stroke-width:1.5;fill:none;stroke-linecap:round}.e{stroke:#9a8f7c;stroke-width:.35;fill:none}.t{font-size:9px}.s{font-size:4.2px;fill:#6b6252}</style>'
    ed = edges(ev, 2, lambda c: c[:, 2] < zc); room = ''.join(f'<text x="{f(*r["at"])[0]:.1f}" y="{f(*r["at"])[1]:.1f}" text-anchor="middle" style="paint-order:stroke;stroke:#fbf8f1;stroke-width:2">{esc(r["name"])} · {r["area_m2"]:.0f} m²</text>' for r in s.meta['rooms'])
    bar = lambda y: f'<path class="c" style="stroke-width:.8" d="M{m} {y}h100M{m} {y - 2}v4M{m + 50} {y - 2}v4M{m + 100} {y - 2}v4"/><text x="{m + 103}" y="{y + 2}">10 m</text>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}"><rect width="100%" height="100%" fill="#fbf8f1"/>{st}<path class="e" d="{path(ed, f)}"/><path class="c" d="{path(cut(ev, 2, zc), f)}"/>{room}<g transform="translate({W - 22} {m + 6})"><path class="c" style="stroke-width:.7" d="M0 14V-4M-3 2L0 -4L3 2"/><text x="0" y="-7" text-anchor="middle">N</text></g>{bar(H - 22)}<text class="t" x="{m + 135}" y="{H - 19}">{s.id} {esc(s.name)} · plan, cut {zc:.1f} m above grade</text><text class="s" x="{m}" y="{H - 8}">{STATUS}</text></svg>'; open(f'{out}/plan.svg', 'w').write(svg)
    x0 = .03; H2 = (hi[2] + 1.2) * 10 + 2 * m + 34; g = lambda y, z: ((y - lo[1]) * 10 + m, (hi[2] + .6 - z) * 10 + m); W2 = (hi[1] - lo[1]) * 10 + 2 * m; ed = edges(ev, 0, lambda c: c[:, 0] < x0); lv = ''.join(f'<path class="e" style="stroke:#8a5a2b" d="M{m - 14} {g(0, z)[1]:.1f}h10"/><text x="{m - 15}" y="{g(0, z)[1] - 1.5:.1f}" font-size="4">{z:+.2f}</text>' for z in (0, round(s.meta['height'], 2)))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W2:.0f} {H2:.0f}"><rect width="100%" height="100%" fill="#fbf8f1"/>{st}<path class="e" d="{path(ed, g)}"/><path class="c" d="M{m} {g(0, 0)[1]:.1f}h{W2 - 2 * m:.1f}" style="stroke-width:.5"/><path class="c" d="{path(cut(ev, 0, x0), g)}"/>{lv}{bar(H2 - 22)}<text class="t" x="{m + 135}" y="{H2 - 19}">{s.id} {esc(s.name)} · section, looking west</text><text class="s" x="{m}" y="{H2 - 8}">{STATUS}</text></svg>'; open(f'{out}/section.svg', 'w').write(svg)

def acoustics(s):
    """Reverberation at 500 Hz from volume and assumed absorption. Only for the enclosed rooms."""
    A = dict(earth=.04, stone=.02, timber=.09, plaster=.04, glass=.04, person=.44, cushion=.35)
    if s.id.endswith('02'): V = 280 * 4.45 + math.pi * 4.55 * (3 * 100 + 4.55 ** 2) / 6 - 64 * -.9; S = [(8 * 6.3 * 4.1, A['earth']), (380, .10), (255, .05), (24, A['glass'])]; occ = 40
    elif s.id.endswith('04'): V = 432 * 4.32 + 223 * 2.8 + math.pi * 5.67 * (3 * 144 + 5.67 ** 2) / 6; S = [(11 * 7.3 * 3, A['earth']), (11 * 3 * 3 * 2, A['earth']), (520, A['plaster']), (432, A['stone']), (223, A['timber']), (60, A['glass']), (90, A['timber'])]; occ = 120
    elif s.id.endswith('09'): V = sum(2 * X.vesica_half(y, 16) * (1.34 + .62 * X.vesica_half(y, 16) * .9) for y in np.linspace(-11.6, 11.6, 200)) * 23.2 / 200; S = [(470, A['timber']), (260, A['timber']), (60, A['earth']), (45, A['glass'])]; occ = 50
    else: return None
    o = lambda n: round(X.eyring(V, S + ([(n * .6, .7)] if n else [])), 1); return dict(volume_m3=round(V), rt60_500hz_s_empty=o(0), rt60_500hz_s_occupied=o(occ), occupied_people=occ, method='Eyring formula with textbook absorption coefficients', status='A computed estimate. Not measured, not a promise of how it will sound; an acoustic consultant must model the real construction.')

def build(s, tex):
    out = f'{ROOT}/concepts/{s.slug}'; os.makedirs(out, exist_ok=True); ev = K.evaluate([o for o in s.obs if o.get('gn') != 'scatter']); g = K.flat_arrays(ev); far = {k: v for k, v in g.items()}
    c = [e for e in ev if e['ob'].get('col')]; cp = np.concatenate([e['co'][e['tri']].reshape(-1, 3) for e in c]); ci = np.arange(len(cp)); u, inv = np.unique(np.round(cp, 3), axis=0, return_inverse=True); inv = inv.reshape(-1, 3); inv = inv[(inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])]
    plants, n = planting(s); drawings(s, ev, out)
    for m, v in plants.items(): g[m] = tuple(np.concatenate([a, b]) for a, b in zip(g[m], v)) if m in g else v
    M = s.meta; gl = lambda p: K.glpos(*p); sp, lk = M['spawn']; run = dict(schema='l66-04-interaction/1', spawn=gl(sp), look=gl(lk), pad_m=s.pad, audio=M['audio'], stations=M['stations'], tour=[[gl(a), gl(b)] for a, b in M['tour']], rooms=M['rooms'], hours=M.get('hours'), latitude=X.LAT, north=[0, 0, -1])
    a = K.write_glb(f'{out}/{s.slug}.glb', s.slug, g, tex, dict(interaction=run), (u, inv)); b = write_lod1(f'{out}/{s.slug}-lod1.glb', s.slug + '-lod1', lod1(far)); lo = np.min([e['co'].min(0) for e in ev], 0); hi = np.max([e['co'].max(0) for e in ev], 0)
    kind, note = KIND.get(s.id, NEW); sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
    spec = dict(schema='l66-04-space/1', asset_id=s.id, slug=s.slug, name=s.name, status=STATUS, origin=kind, origin_note=note, summary=dict(extent_m=[round(float(hi[0] - lo[0]), 1), round(float(hi[1] - lo[1]), 1)], map_footprint_m=[s.site['w'], s.site['d']], top_m=round(M['height'], 2), seats_counted=M.get('seats'), rooms=M['rooms']), geometry=M.get('params'), node_groups=sorted({o['gn'] for o in s.obs if o.get('gn')}), materials=sorted(k for k in g if k != 'collider'),
                **{k: M[k] for k in ('tubes', 'seat_profile', 'path', 'water', 'bearings') if k in M}, acoustics=acoustics(s), site={k: v for k, v in s.site.items() if k not in ('skyline',)}, model=dict(lod0=dict(file=f'{s.slug}.glb', sha256=sha(f'{out}/{s.slug}.glb'), collider_triangles=len(inv), **a), lod1=dict(file=f'{s.slug}-lod1.glb', sha256=sha(f'{out}/{s.slug}-lod1.glb'), **b), frame='metres, +Y up, +Z front (south), origin at grade'), drawings=['plan.svg', 'section.svg'], planting=dict(drawn=n, note='Generic native-type forms. No species list has been checked by a botanist.'))
    json.dump(spec, open(f'{out}/spec.json', 'w'), indent=1, default=float); print(s.slug, a, b, 'collider', len(inv), 'plants', n, spec['acoustics'] and [spec['acoustics'][k] for k in ('volume_m3', 'rt60_500hz_s_empty', 'rt60_500hz_s_occupied')], flush=True)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('slugs', nargs='*'); p.add_argument('--tex', required=True); p.add_argument('--blend'); ARGS = p.parse_args()
    if ARGS.blend:                                              # the master: every space live, 90 m apart, plus the node library
        S = C.load(ARGS.slugs, ARGS.tex)
        for i, s in enumerate(S):
            e = bpy.data.objects.new(f'{s.id} {s.name}', None); s.col.objects.link(e); e.location = ((i % 5) * 90, -(i // 5) * 90, 0); e.empty_display_size = 4
            for o in s.obs: o.parent = e
        for im in bpy.data.images: im.pack()
        bpy.context.scene['about'] = STATUS; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(ARGS.blend), compress=True); print(ARGS.blend, os.path.getsize(ARGS.blend))
    else:
        for _, slug, _, _ in C.S.ALL:
            if not ARGS.slugs or slug in ARGS.slugs: s = C.load([slug], ARGS.tex)[0]; build(s, ARGS.tex)
