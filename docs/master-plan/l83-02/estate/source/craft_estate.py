"""L83-02: Lemuria Signature Estate 1.2.0, rooms finished by hand. Reads the pinned compact model, takes out named pieces and sets
better-made ones in the same place. Plan, walls, doors, node names, collision and room list are not touched.
    python3 craft_estate.py <lod-1.glb> <out.glb> [report.json]        only numpy and scipy are needed; same input, same bytes"""
import json, struct, sys, os
from collections import Counter
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import *

TYPES = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}

def read(path):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:]
    def get(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        return np.frombuffer(data, TYPES[a['componentType']], a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    nodes = []
    for q in j['nodes']:
        soup = {}
        for p in j['meshes'][q['mesh']]['primitives']:
            I = get(p['indices']).astype(int).reshape(-1, 3); m = j['materials'][p['material']]['name']
            soup.setdefault(m, []).append(Soup(get(p['attributes']['POSITION']).astype(float), get(p['attributes']['NORMAL']).astype(float), I))
        nodes.append({**{k: v for k, v in q.items() if k != 'mesh'}, 'soup': soup})
    return j, nodes

class Soup:
    """One surface of one node, split into pieces that touch."""
    def __init__(s, P, N, F):
        s.P, s.N, s.F = P, N, F; u, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); inv = inv.ravel(); f = inv[F]; k = len(u)
        _, lab = connected_components(coo_matrix((np.ones(2 * len(f)), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (k, k)), False)
        s.tri = lab[f[:, 0]]; s.weld, s.f = u, f; s.parts = {}
        for c in np.unique(s.tri): q = u[f[s.tri == c]].reshape(-1, 3); s.parts[int(c)] = (q.min(0), q.max(0), int((s.tri == c).sum()))
        s.gone = set()

class House:
    def __init__(s, path):
        s.json, s.nodes = read(path); s.by = {n['name']: n for n in s.nodes}; s.new = {}; s.log = Counter()
    def pieces(s, node, mat, test=lambda a, b, n: True):
        return [(q, c, a, b) for q in s.by[node]['soup'].get(mat, []) for c, (a, b, n) in q.parts.items() if c not in q.gone and test(a, b, n)]
    def take(s, node, mats, lo, hi, test=lambda a, b, n: True):
        """Remove every piece of these surfaces that lies wholly inside a box."""
        lo, hi = np.asarray(lo) - 1e-3, np.asarray(hi) + 1e-3; n = 0
        for m in mats:
            for q, c, a, b in s.pieces(node, m, lambda a, b, k: (a >= lo).all() and (b <= hi).all() and test(a, b, k)): q.gone.add(c); n += 1
        return n
    def put(s, node, mat, shape, what):
        assert any(m['name'] == mat for m in s.json['materials']), mat
        s.new.setdefault(node, {}).setdefault(mat, []).append(shape); s.log[what] += len(shape[2])
    def save(s, path):
        views, acc, meshes, out, data, size = [], [], [], [], [], 0; mats = [m['name'] for m in s.json['materials']]; total = 0
        def add(arr, kind, comp, target):
            nonlocal size
            b = arr.tobytes(); views.append({'buffer': 0, 'byteOffset': size, 'byteLength': len(b), 'target': target}); pad = -len(b) % 4; data.append(b + b'\0' * pad); size += len(b) + pad
            a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(arr), 'type': kind}
            if kind == 'VEC3' and target == 34962 and comp == 5126: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
            acc.append(a); return len(acc) - 1
        for n in s.nodes:
            prims = []
            for m in list(dict.fromkeys([*n['soup'], *s.new.get(n['name'], {})])):
                P, N, F, k = [], [], [], 0
                for q in n['soup'].get(m, []):
                    f = q.F[~np.isin(q.tri, list(q.gone))]
                    if len(f): P.append(q.P[f].reshape(-1, 3)); N.append(q.N[f].reshape(-1, 3)); F.append(np.arange(len(f) * 3).reshape(-1, 3) + k); k += len(f) * 3
                for p, nn, f in s.new.get(n['name'], {}).get(m, []): P.append(p); N.append(nn); F.append(f + k); k += len(p)
                if not k: continue
                P, N, F = np.concatenate(P).astype(np.float32), np.concatenate(N).astype(np.float32), np.concatenate(F)
                key, first, inv = np.unique(np.c_[np.round(P, 5), np.round(N, 3)], axis=0, return_index=True, return_inverse=True); P, N, F = P[first], N[first], inv.ravel()[F]
                flat = np.linalg.norm(N, axis=1) < .5                                                                      # a corner whose faces cancel out: give it the normal of its largest face
                if flat.any():
                    e = np.cross(P[F[:, 1]].astype(float) - P[F[:, 0]], P[F[:, 2]].astype(float) - P[F[:, 0]])
                    for v in np.where(flat)[0]: t = np.where((F == v).any(1))[0]; N[v] = e[t[np.linalg.norm(e[t], axis=1).argmax()]] if len(t) else (0, 1, 0)
                N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); total += len(F); big = len(P) > 65535
                prims.append({'attributes': {'POSITION': add(P, 'VEC3', 5126, 34962), 'NORMAL': add(N, 'VEC3', 5126, 34962)}, 'indices': add(F.ravel().astype(np.uint32 if big else np.uint16), 'SCALAR', 5125 if big else 5123, 34963), 'material': mats.index(m)})
            meshes.append({'name': n['name'], 'primitives': prims}); out.append({**{k: v for k, v in n.items() if k != 'soup'}, 'mesh': len(meshes) - 1})
        j = {**s.json, 'asset': {'version': '2.0', 'generator': 'L83-02 on L69-B on L66 | Signature Estate 1.2.0, rooms finished'}, 'nodes': out, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': size}]}
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); blob = b''.join(data)
        with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + size) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', size, 0x004E4942) + blob)
        return total

ROOMS = lambda h: [n['name'] for n in h.nodes if n['name'].startswith('ROOM_')]

def lighter(h):
    """Pay for the rooms: wood of the trees at a third, lamp globes at 40 %, tubular window rings as flat bar."""
    for node, mat, share, test in [('SITE_trees', 'bark', .32, lambda a, b, n: n > 8)] + [(r, m, .4, lambda a, b, n: n > 300) for r in ROOMS(h) for m in ('glow', 'glow-soft')] + [('69_Frame', 'glow-soft', .5, lambda a, b, n: n > 300), ('69_Lantern', 'glow', .5, lambda a, b, n: n > 300)]:
        for q, c, a, b in h.pieces(node, mat, test):
            f = q.f[q.tri == c]; u, inv = np.unique(f, return_inverse=True); P, F = simplify(q.weld[u], inv.reshape(-1, 3), share); q.gone.add(c); h.put(node, mat, _smooth(P, F), 'simplified')
    for q, c, a, b in h.pieces('69_Frame', 'bronze', lambda a, b, n: n == 336):
        P = q.weld[np.unique(q.f[q.tri == c])]; mid = P.mean(0); n = np.linalg.svd(P - mid, full_matrices=False)[2][2]; R = np.linalg.norm(P - mid, axis=1).max(); q.gone.add(c)
        h.put('69_Frame', 'bronze', place(ring(R, .02, .02, 20), mid, np.degrees(np.arctan2(n[0], n[2]))), 'window rings')

def _smooth(P, F):
    from shapes import _finish
    return _finish(P, F)

def seat(h, node, W, origin, turn, mat, places, arms):
    """Sofa (upholstered arms) or armchair (oak frame), W wide. `origin` is the middle of its back on the floor; it looks along `turn` (0 is +z)."""
    put = lambda m, s, what: h.put(node, m, place(s, origin, turn), what); what = 'sofas' if arms else 'armchairs'; seed = int(abs(origin[0] * 100) + abs(origin[2] * 10)) % 997
    if arms:
        D, a = .87, .155; inner = W - 2 * a
        put('oak', block((-W / 2 + .05, .105, .04), (W / 2 - .05, .15, D - .05), .005), what)
        for sx in (-1, 1):
            for z in (.09, D - .1): put('brushed-bronze', block((sx * (W / 2 - .1) - .014, 0, z - .014), (sx * (W / 2 - .1) + .014, .105, z + .014), .003), what)
            put(mat, place(cushion(a, .47, D - .01, .06, .022, .02, 4, 1, .012, seed=seed), (sx * (W - a) / 2, .15, D / 2)), what)
        put(mat, place(cushion(inner + .02, .19, D - .03, .03, 0, .016, 3, 1, 0), (0, .15, D / 2)), what)
        put(mat, place(cushion(inner + .02, .62, .15, .05, .02, .02, 4, 1, .008), (0, .15, .085)), what); top, sw, sd, z0, th, bh = .335, inner / places, .70, .155, .145, .43
    else:
        D = .73; inner = W - .1; top, sw, sd, z0, th, bh = .31, inner, .56, .13, .135, .45
        for sx in (-1, 1):
            x = sx * (W / 2 - .02)
            put('oak', block((x - .018, 0, .05), (x + .018, .70, .086), .005), what); put('oak', block((x - .018, 0, D - .09), (x + .018, .57, D - .054), .005), what)
            put('oak', block((x - .03, .57, .03), (x + .03, .595, D - .03), .007), what); put('oak', block((x - .012, .22, .086), (x + .012, .27, D - .09), .004), what)
        for z in (.06, D - .1): put('oak', block((-inner / 2, .21, z), (inner / 2, .26, z + .03), .004), what)
        put('oak', block((-inner / 2, .60, .05), (inner / 2, .67, .075), .005), what)
        put(mat, place(cushion(inner - .02, .06, sd, .03, 0, .012, 3, 1, 0), (0, .25, z0 + sd / 2)), what)
    for k in range(places):
        x = -inner / 2 + sw * (k + .5); used = .018 + .006 * ((seed + k) % 3)
        put(mat, place(cushion(sw - .008, th, sd, .055, .035, .018, 4, 3, .01, [(.04 * (-1) ** k, .02, used, .2)], seed + k), (x, top, z0 + sd / 2)), what)
        put(mat, place(welt(sw - .012, sd - .004, top + th - .008, .055, 4), (x, 0, z0 + sd / 2)), what)
        put(mat, place(cushion(sw - .02, .13, bh, .07, .05, .022, 4, 3, .012, [(0, -.03, .02, .16)], seed + 9 + k, True), (x, top + th + .19, z0 + .035), 0, 78), what)

def furniture(h):
    for r in ROOMS(h):
        for mat in ('linen', 'wool'):
            for _, _, a, b in h.pieces(r, mat, lambda a, b, n: .14 < a[1] < .17 and .34 < b[1] < .36 and b[0] - a[0] > .6):
                m = (a + b) / 2; tall = [(p[2] + p[3]) / 2 - m for p in h.pieces(r, mat, lambda c, d, n: .22 < c[1] < .26 and .78 < d[1] < .82)]; tall = [d for d in tall if np.hypot(d[0], d[2]) < .5]
                if len(tall) != 1: raise SystemExit(f'{r}: {len(tall)} backs for the seat at {m}')
                t = 0 if abs(tall[0][0]) > abs(tall[0][2]) else 2; sign = -int(np.sign(tall[0][t])); turn = {(2, 1): 0, (2, -1): 180, (0, 1): 90, (0, -1): -90}[(t, sign)]; arms = mat == 'linen'
                W = (b - a)[2 - t] + (.03 if arms else .01); o = m.copy(); o[1] = 0; o[t] = a[t] if sign > 0 else b[t]; n = max(1, round((W - .31) / .85)) if arms else 1
                lo, hi = a - .1, b + .1; lo[1], hi[1] = 0, .86
                loose = [(m2, (p[2] + p[3]) / 2) for m2 in ('wool-clay', 'wool-sage') for p in h.pieces(r, m2, lambda c, d, n: (c >= lo).all() and (d <= hi).all() and d[1] - c[1] > .3)]
                h.take(r, ['linen', 'wool', 'wool-clay', 'wool-sage', 'oak', 'brushed-bronze'], lo, hi); seat(h, r, W, o, turn, mat, n, arms)
                for k, (m2, c) in enumerate(loose):
                    at = c.copy(); at[1] = .505; at[t] = o[t] + sign * .475; right = 1 if (c - m)[2 - t] * (sign if t == 2 else -sign) > 0 else -1
                    h.put(r, m2, place(pillow(.46, .44, .16, 7, 6, k + 3), at, turn - 14 * right, -17), 'loose pillows')

def beds(h):
    for r in ROOMS(h):
        for _, _, a, b in h.pieces(r, 'oak', lambda a, b, n: abs(a[1] - .12) < .01 and abs(b[1] - .28) < .01 and b[2] - a[2] > 1.9):
            x, z = (a[0] + b[0]) / 2, a[2]; put = lambda m, s: h.put(r, m, place(s, (x, 0, z)), 'beds')
            h.take(r, ['linen', 'wool-clay', 'wool-sage'], (a[0] - .1, .25, a[2] - .06), (b[0] + .1, 1.12, b[2] + .1), lambda p, q, n: not (abs(p[1] - .27) < .01))
            # headboard: eight stuffed channels, sewn between, rounded over the top
            u = np.concatenate([np.linspace(k, k + 1, 5)[:-1] for k in range(8)] + [[8]]); prof = np.abs(np.sin(np.pi * u)) ** .6 * .05; X = (u / 8 - .5) * 1.62; rows = [(.40, 1), (1.0, 1), (1.06, .8), (1.09, .35), (1.095, -.6)]
            put('linen', sheet([[(xx, y, .015 + p * max(k, 0) + .025 * (k > 0) - .03 * (k < 0)) for y, k in rows] for xx, p in zip(X, prof)], (0, 0, 1)))
            # duvet: lies over the mattress, hangs in folds at both sides and the foot
            g = np.random.default_rng(int(abs(x * 10))); top, w = .575, .80; c = [(-w - .055, .30), (-w - .05, .40), (-w - .035, .50), (-w + .02, .565)] + [(t, top) for t in np.linspace(-w + .16, w - .16, 12)] + [(w - .02, .565), (w + .035, .50), (w + .05, .40), (w + .055, .30)]
            zs = list(np.linspace(.72, 1.94, 13)) + [2.02, 2.055, 2.065]; ys = [0] * 13 + [-.03, -.13, -.25]; G = []
            for i, (cx, cy) in enumerate(c):
                row = []
                for k, (cz, dy) in enumerate(zip(zs, ys)):
                    flat = abs(cx) < w - .1; y = cy + (.022 * abs(np.sin(np.pi * (i - 4) / 3.67)) * abs(np.sin(np.pi * k / 3.0)) + g.normal(0, .004) if flat else 0); wave = 0 if flat else .016 * np.sin(k * 1.9 + (cx > 0)) * np.clip((.56 - cy) / .26, 0, 1)
                    foot = .015 * np.sin(i * 1.7) * (-dy / .25); row.append((cx + np.sign(cx) * wave, min(y, max(top + dy, .30)) if dy else y, cz + foot))
                G.append(row)
            put('linen', sheet(G, (0, 1, 0)))
            put('wool', place(cushion(1.70, .05, .30, .025, .012, .018, 3, 1, .006, seed=4), (0, .555, .69)))       # the turned-back edge shows its lining
            T = [[(cx * 1.012, cy + .022 + .004 * (k % 2), zz + (0 if abs(cx) < w else .008 * np.sin(k))) for k, zz in enumerate(np.linspace(1.40, 1.86, 9))] for cx, cy in [(-w - .062, .33), (-w - .05, .47)] + [(t, .59 if abs(t) < w - .05 else .565) for t in np.linspace(-w + .01, w - .01, 9)] + [(w + .05, .47), (w + .062, .33)]]
            put('wool-sage', sheet(T, (0, 1, 0)))
            for sx in (-1, 1):
                for k in range(12): zz = 1.41 + k * .0395; put('wool-sage', sheet([[(sx * (w + .078), .356, zz), (sx * (w + .078), .356, zz + .02)], [(sx * (w + .082), .285, zz + .004), (sx * (w + .082), .285, zz + .016)]], (sx, 0, 0)))
            for k, sx in enumerate((-1, 1)):
                put('linen', place(pillow(.72, .48, .19, 9, 7, k), (sx * .39, .545, .185), 2 * sx, -24)); put('linen', place(pillow(.66, .42, .17, 9, 7, k + 5), (sx * .37 + .02, .555, .33), -3 * sx, -38))
            put('wool-clay', place(pillow(.50, .32, .15, 8, 6, 8), (.04, .575, .50), 5, -34))

def cabinets(h):
    """Every flat cabinet leaf becomes a framed one, on the same face line, so the pulls still sit on it."""
    for r in ROOMS(h):
        oak = h.pieces(r, 'oak')
        for q, c, a, b in oak:
            s = b - a; t = 0 if s[0] < .026 else 2 if s[2] < .026 else -1
            if t < 0 or s[1] < .15 or s[2 - t] < .2 or s[2 - t] > 1: continue
            m = (a + b) / 2; body = [p for p in oak if p[1] != c and (p[3] - p[2])[t] > .3 and p[2][2 - t] - .03 <= m[2 - t] <= p[3][2 - t] + .03 and p[2][1] <= m[1] <= p[3][1] and min(abs(p[3][t] - a[t]), abs(p[2][t] - b[t])) < .03]
            if not body: continue
            out = 1 if abs(body[0][3][t] - a[t]) < .03 else -1; at = m.copy(); at[t] = b[t] if out > 0 else a[t]; turn = {(2, 1): 0, (2, -1): 180, (0, 1): 90, (0, -1): -90}[(t, out)]; q.gone.add(c)
            h.put(r, 'oak', place(front(s[2 - t] - .005, s[1] - .005, .062 if s[1] > .3 else .03), at, turn), 'cabinet leaves')

def kitchen(h):
    r = 'ROOM_LS-KIT'; what = 'kitchen'
    h.take(r, ['stone-solid'], (-2.2, 0, -18.02), (.3, .93, -16.98)); put = lambda m, s: h.put(r, m, s, what)
    put('stone-solid', block((-2.16, .86, -18.0), (.25, .92, -17.0), .008))                                            # honed top, 8 mm eased edge
    for z0, z1 in ((-18.0, -17.94), (-17.06, -17.0)):                                                                       # legs of the island in four slabs, 3 mm joints
        for k in range(4): x = -2.16 + 2.41 * k / 4; put('stone-solid', block((x + .0015, 0, z0), (x + .601, .858, z1), .005))
    h.take(r, ['stone-solid'], (1.15, .88, -16.65), (1.9, .93, -13.9)); put('stone-solid', block((1.20, .888, -16.62), (1.84, .92, -13.94), .008))
    h.take(r, ['stone-solid'], (-1.6, .89, -21.1), (1.8, .915, -20.4)); put('stone-solid', block((-1.56, .888, -21.09), (1.76, .92, -20.45), .008))
    put('ceramic', place(tiles(3.30, .69, .132, .115, .004, .008, 11, True), (.1, 1.27, -21.071)))                          # hand-made tiles between top and shelf
    # leaves of the back run: six, over a shadow line under the top; the hob bay is two deep drawers
    h.take(r, ['oak'], (-1.6, .07, -20.485), (1.8, .88, -20.47)); h.take(r, ['brushed-bronze'], (-1.6, .1, -20.50), (1.8, .885, -20.40))
    for k in range(6):
        x = -1.55 + .55 * (k + .5)
        for y0, y1 in (((.085, .46), (.465, .84)) if k in (2, 3) else ((.085, .84),)): put('oak', place(front(.545, y1 - y0, .055), (x, (y0 + y1) / 2, -20.472))); put('brushed-bronze', block((x - .11, y1 - .034, -20.463), (x + .11, y1 - .022, -20.450), .003)); [put('brushed-bronze', block((x + d - .006, y1 - .034, -20.474), (x + d + .006, y1 - .022, -20.462), .002)) for d in (-.095, .095)]
    put('charcoal', block((-1.54, .845, -20.489), (1.74, .886, -20.484), .001))

def baths(h):
    put = lambda r, m, s: h.put(r, m, s, 'baths')
    put('ROOM_LS-PRIB', 'travertine', block((-20.64, 0, -9.53), (-19.14, 2.1, -9.52), .002)); put('ROOM_LS-PRIB', 'ceramic', place(tiles(1.5, 2.08, .125, .30, .004, .008, 5), (-19.89, 1.055, -9.53), 180))
    put('ROOM_LS-GS1B', 'travertine', block((15.51, 0, -3.92), (15.52, 2.1, -2.42), .002)); put('ROOM_LS-GS1B', 'ceramic', place(tiles(1.5, 2.08, .125, .30, .004, .008, 6), (15.52, 1.055, -3.17), 90))
    for r, x, y, z, turn in (('ROOM_LS-PRIB', -18.15, .80, -12.6, 90), ('ROOM_LS-GS1B', 17.19, 1.0, -4.53, 0), ('ROOM_LS-GS2B', 19.32, 1.0, -4.53, 0), ('ROOM_LS-GS3B', 20.17, 1.0, -20.685, 0)):
        deep = .26 if r.endswith('PRIB') else .11
        for k in range(3): put(r, ('linen', 'wool', 'linen')[k], place(cushion(.36 - .01 * k, .036, deep, .017, .006, .012, 3, 1, .004, seed=k), (x, y + .043 * k, z), turn + 2 * k))
    # a bath towel over the rim of the tub: 0.5 m wide, four soft folds, longer outside than in
    line = [(-20.520, .22), (-20.520, .40), (-20.522, .54), (-20.535, .584), (-20.565, .594), (-20.60, .582), (-20.63, .50), (-20.655, .42)]
    put('ROOM_LS-PRIB', 'wool', sheet([[(x + .008 * (1 + np.sin(k * 1.35)) * (1 if i < 3 else .1), y, -12.9 + .5 * k / 13) for k in range(14)] for i, (x, y) in enumerate(line)], (1, .3, 0)))

def curtains(h):
    """Linen on a bronze rod at five windows. Pinched at the head, fuller at the hem; at most 0.17 m from the wall."""
    n = 25; t = np.linspace(0, 1, n)
    for r, side, z0, z1 in (('ROOM_LS-PRI', -1, -20.09, -17.79), ('ROOM_LS-GS1', 1, -.78, 1.52), ('ROOM_LS-GS2', 1, -7.86, -5.56), ('ROOM_LS-GS3', 1, -17.4, -15.1), ('ROOM_LS-LIB', 1, -12.63, -10.33)):
        x = side * 21.80; h.put(r, 'brushed-bronze', block((x - .009, 2.511, z0 - .2), (x + .009, 2.529, z1 + .2), .004), 'curtains')
        for z in (z0 - .15, z1 + .15): h.put(r, 'brushed-bronze', block((min(x, side * 21.9), 2.512, z - .008), (max(x, side * 21.9), 2.528, z + .008), .003), 'curtains')
        for e, s in ((z0, 1), (z1, -1)):
            for back in (0, 1):
                G = [[(x + side * .008 * back + amp * np.sin(t[k] * np.pi * 9 + .6 * np.sin(y * 2 + k)) * (1 if 0 < k < n - 1 else .4), y, e + s * (-.14 + wide * t[k])) for y, amp, wide in ((2.505, .016, .40), (2.38, .032, .42), (.015, .042, .47))] for k in range(n)]
                h.put(r, 'linen', sheet(G, (side * (1 if back else -1), 0, 0)), 'curtains')

def details(h):
    for q, c, a, b in h.pieces('69_Salon', '69-|-Shell-limestone', lambda a, b, n: n == 12): q.gone.add(c); h.put('69_Salon', '69-|-Shell-limestone', block(a, b, .012), 'chimney blocks')      # dressed 12 mm arris, open joints
    for r in ROOMS(h):
        for _, _, a, b in h.pieces(r, 'rug', lambda a, b, n: n == 12 and b[0] - a[0] > .7):                               # fringe at both short ends
            t = 0 if b[0] - a[0] > b[2] - a[2] else 2; u = 2 - t; n = int((b - a)[u] / .055); P, F = [], []
            for end, s in ((a[t], -1), (b[t], 1)):
                for k in range(n):
                    m = a[u] + (k + .5) * (b - a)[u] / n; lean = .008 * np.sin(k * 2.3); i = len(P)
                    for d, o in ((0, -.014), (0, .014), (.06, .011 + lean), (.06, -.011 + lean)): p = [0, b[1] * .6 + .0025, 0]; p[t] = end + s * d; p[u] = m + o; P.append(p)
                    f = [(i, i + 1, i + 2), (i, i + 2, i + 3)]; e = np.cross(np.subtract(P[i + 1], P[i]), np.subtract(P[i + 2], P[i])); F += f if e[1] > 0 else [x[::-1] for x in f]
            h.put(r, 'rug', (np.array(P), np.tile([0., 1, 0], (len(P), 1)), np.array(F)), 'rug fringe')

def main(src, out, report=None):
    h = House(src); before = sum(n for q in h.nodes for s in q['soup'].values() for p in s for *_, n in p.parts.values())
    for step in (lighter, furniture, beds, cabinets, kitchen, baths, curtains, details): step(h)
    after = h.save(out); print('triangles', before, '->', after, dict(h.log), os.path.getsize(out), 'bytes')
    if report: json.dump({'before': before, 'after': after, 'built': dict(h.log)}, open(report, 'w'), indent=1)
if __name__ == '__main__': main(*sys.argv[1:4])
