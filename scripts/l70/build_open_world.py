"""The open world's data: one route network, a safe arrival point for every destination, and the movement grid.

Writes twin/data/open-world.json (network, destinations) and twin/data/open-world-grid.png (10 m movement classes).
Reads the pack and the 1 m lidar; moves nothing. Existing roads and tracks come from the mapped record. Where a destination has
no road, the last stretch is a least-cost line over open ground, marked `cross-country`: nobody has built or walked it.

  BMR_TMP=<cache> python scripts/l63/fetch_sources.py && BMR_TMP=<cache> python scripts/l70/build_open_world.py
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'l63'))
import numpy as np, rasterio.features as rf, shapely
from collections import Counter, defaultdict
from PIL import Image
from rasterio.transform import from_origin
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree
from common import ACRE, LIDAR, P, Lidar, ll2pack, read, write

D = Lidar(); W, H, ST = 6250, 4670, 5; NX, NY = W//ST, H//ST
T = read('twin/data/twin.json'); LIVE = read('twin/data/living-earth.json')['layers']; SC = [s['id'] for s in T['scenarios']]
ranch = unary_union([ll2pack(shape(f['geometry'])) for f in read('boundary.geojson')['features']])
rings = lambda fs: [Polygon(p[0], p[1:]).buffer(0) for f in fs if f['g'] == 'poly' for p in f['c']]
ras = lambda gs, st=ST, touch=False: rf.rasterize([(g, 1) for g in gs if not g.is_empty], (H//st, W//st), transform=from_origin(0, (H//st)*st, st, st), all_touched=touch).astype(bool) if len(gs) else np.zeros((H//st, W//st), bool)
def foot(b, m=0):
    c, s = math.cos(b['rot']), math.sin(b['rot']); w, d = b['w']/2+m, b['d']/2+m
    return Polygon([(b['x']+u*c-v*s, b['y']+u*s+v*c) for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))])

# ---- places --------------------------------------------------------------------------------------------------------
places = []
for b in T['buildings']:
    places.append(dict(id=b['id'], uid='bmr:structure:'+b['id'], name=b['label'], kind='structure', status='proposed', s=SC.index(b['scenario']), t=b['territory'], b=b, enter=bool(b.get('enterable')), solid=not b.get('ground')))
rows = [r for r in read('twin/data/placements.json')['placements'] if r.get('site')]
for r in rows:
    q = r['site']; b = dict(x=q['x'], y=q['y'], rot=q['rot'], w=r['footprint'][0], d=r['footprint'][1])
    places.append(dict(id=q['id'], uid='bmr:site:'+q['id'], name=r.get('name') or r['model'], kind='masterwork' if r['type'] == 'masterwork' else 'concept', status='concept', s=SC.index(q['scenario']), t=q['territory'], b=b, solid=True, enter=bool(r.get('walkable') or r.get('walk'))))
have = {p['id'] for p in places}
for q in read('twin/data/concept-sites.json')['sites']:
    if q.get('model_site') in have: continue
    places.append(dict(id=q['id'], uid='bmr:site:'+q['id'], name=q['name'], kind='concept', status='concept', s=1, t=q['territory'], b=q, solid=True, enter=False))
for f in LIVE['existing_buildings']:
    g = rings([f])[0]; e = np.array(g.minimum_rotated_rectangle.exterior.coords); a, b_ = e[1]-e[0], e[2]-e[1]
    places.append(dict(id=f['p']['id'], uid='bmr:'+f['p']['id'].replace('existing-', 'existing:'), name=f"Existing building, {f['p']['footprint_sf']:,} sf", kind='existing', status='existing', s=0, t='',
        b=dict(x=g.centroid.x, y=g.centroid.y, rot=math.atan2(a[1], a[0]), w=float(np.hypot(*a)), d=float(np.hypot(*b_))), solid=True, enter=False))
ponds = [(g, f['p']) for f in LIVE['water_status'] if f['p']['status'].startswith('existing') for g in rings([f])]
for i, (g, p) in enumerate(ponds):
    places.append(dict(id=f'water-{i+1}', uid=f'bmr:water:{i+1}', name=p['name'], kind='water', status='existing', s=0, t='', b=dict(x=g.centroid.x, y=g.centroid.y, rot=0, w=g.bounds[2]-g.bounds[0], d=g.bounds[3]-g.bounds[1]), solid=False, enter=False, ring=g))
for i, t in enumerate(T['tours']):
    places.append(dict(id=f'stop-{i+1}', uid=f'bmr:viewpoint:{i+1}', name=t['name'], kind='viewpoint', status='existing' if i in (0, 5) else 'proposed', s=0, t='', b=dict(x=t['at'][0], y=t['at'][1], rot=0, w=1, d=1), solid=False, enter=False, heading=t['heading']))
for v in T['vision']:
    if v.get('x') is not None: places.append(dict(id='area-'+v['letter'].lower(), uid='bmr:area:'+v['letter'], name=f"{v['letter']} · {v['name']}", kind='area', status='proposed', s=0, t=v['letter'], b=dict(x=v['x'], y=v['y'], rot=0, w=1, d=1), solid=False, enter=False))
assert len({p['uid'] for p in places}) == len(places), 'every destination needs its own identity'

# ---- ground classes on the 5 m grid ----------------------------------------------------------------------------------
j, i = np.meshgrid(np.arange(NX), np.arange(NY)); X, Y = (j+.5)*ST, (NY-i-.5)*ST; Z = D.at(X, Y, 5)
gy, gx = np.gradient(Z, ST); slope = np.hypot(gx, gy)
on = ras([ranch]); water = ras([g.buffer(2) for g, _ in ponds], touch=True)
wet = ras(rings(T['layers']['wetlands']), touch=True); cons = ras(rings([f for f in T['layers']['territories'] if f['p'].get('letter') == 'R']))|ras(rings(T['layers']['critical_habitat']))
solids = [foot(p['b'], 1.2) for p in places if p['solid']]; built = ras(solids, touch=True); solid_tree = STRtree(solids)
B = open(P('twin/data/trees.bin'), 'rb').read(); n = len(B)//8; raw = np.frombuffer(B, 'u1').reshape(n, 8)
tx = (raw[:, 0]+raw[:, 1]*256.)/10; ty = (raw[:, 2]+raw[:, 3]*256.)/10; th = raw[:, 4]/8.; stem = raw[:, 6] != 2
from scipy.spatial import cKDTree
trees = cKDTree(np.c_[tx[stem], ty[stem]]); tr_r = .25+th[stem]*.022

# ---- arrival points ----------------------------------------------------------------------------------------------------
def ground_slope(x, y):
    a = D.at([x-2, x+2, x, x], [y, y, y-2, y+2], 3); return float(np.hypot(a[1]-a[0], a[3]-a[2])/4)
def why_not(x, y):
    if not (6 < x < W-6 and 6 < y < H-6): return 'off the map'
    p = Point(x, y)
    if not ranch.contains(p): return 'off the ranch'
    if any(solids[k].contains(p) for k in solid_tree.query(p)): return 'inside a structure'
    if any(g.buffer(2).contains(p) for g, _ in ponds): return 'in water'
    k = trees.query_ball_point([x, y], 3.2)
    if any(math.hypot(trees.data[q][0]-x, trees.data[q][1]-y) < tr_r[q]+.5 for q in k): return 'in a tree'
    if ground_slope(x, y) > .45: return 'too steep to stand'
trouble = []
for p in places:
    b = p['b']; c, s = math.cos(b['rot']), math.sin(b['rot']); best = None
    if p['kind'] == 'water': ring = p['ring']; cand = [ring.buffer(r).exterior.interpolate(t, normalized=True) for r in (4, 8, 14) for t in np.linspace(0, 1, 24, endpoint=False)]; cand = [(q.x, q.y) for q in cand]
    elif p['solid']:                          # in front of the door first, then round the sides, then further out
        cand = [(b['x']+(b['w']/2+m)*0*c-(-b['d']/2-m)*s, b['y']+(-b['d']/2-m)*c) for m in (3, 4.5, 6.5, 9)]
        for m in (3, 5, 8, 12, 18, 28, 42): cand += [(b['x']+(b['w']/2+m)*math.sin(a)*c+(b['d']/2+m)*math.cos(a)*s, b['y']+(b['w']/2+m)*math.sin(a)*s-(b['d']/2+m)*math.cos(a)*c) for a in np.linspace(0, 2*math.pi, 24, endpoint=False)[np.argsort(-np.cos(np.linspace(0, 2*math.pi, 24, endpoint=False)), kind='stable')]]
    else: cand = [(b['x'], b['y'])]+[(b['x']+r*math.sin(a), b['y']+r*math.cos(a)) for r in (3, 6, 10, 15, 25, 40, 70, 110) for a in np.linspace(0, 2*math.pi, 12, endpoint=False)]
    for x, y in cand:
        x, y = round(float(x), 1), round(float(y), 1)
        if not why_not(x, y): best = (x, y); break
    if not best: trouble.append((p['id'], p['name'], why_not(*cand[0]))); p['at'] = None; continue
    p['at'] = best; p['heading'] = p.get('heading') if p.get('heading') is not None and best == cand[0] else round(math.degrees(math.atan2(b['x']-best[0], b['y']-best[1])) % 360) if best != (round(b['x'], 1), round(b['y'], 1)) else 0
print(len(places), 'places;', 'no safe arrival point:', trouble)

# ---- route network -----------------------------------------------------------------------------------------------------------
KEEP = {'highway': 'highway', 'local road': 'road', 'service road': 'road', 'track': 'track', 'trail': 'trail', 'unknown': 'track'}
src = []                                       # (line, kind, first scenario, name)
def add(g, *a): src.extend((q, *a) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > 1)
frame = box(8, 8, W-8, H-8)
for f in read('circulation.geojson')['features']:
    if f['geometry']['type'] != 'Point': add(ll2pack(shape(f['geometry'])).intersection(frame), KEEP[f['properties']['kind']], 0, f['properties']['name'])
mapped = unary_union([q[0] for q in src])
for f in read('county.geojson')['features']:   # county record where the public map has nothing
    if f['properties'].get('kind') in ('county', 'private'):
        g = ll2pack(shape(f['geometry'])).intersection(frame).difference(mapped.buffer(25))
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type == 'LineString' and q.length > 60 and q.intersects(ranch.buffer(100)): add(q, 'road', 0, f['properties'].get('name') or '')
for d in T['drives']: add(LineString(d['p']), 'drive', SC.index(d['scenario']), f"Proposed drive, {d['territory']}")
add(LineString(T['walk_route']['p']), 'path', 2, 'Arrival to ceremonial bench (proposed walk)')
def reach(line, others, far):
    """Run a loose end on until it crosses the nearest other line."""
    c = list(line.coords)
    for e in (0, -1):
        p = Point(c[e]); k = min(((o.distance(p), q) for q, o in enumerate(others)), default=(9e9, 0)); 
        if .01 < k[0] <= far:
            o = others[k[1]]; q = o.interpolate(o.project(p)); L = k[0]; ext = (q.x+(q.x-p.x)/L*.4, q.y+(q.y-p.y)/L*.4); c = [ext]+c if e == 0 else c+[ext]
    return LineString(c)
lines = [q[0] for q in src]; src = [(reach(q[0], [o for m, o in enumerate(lines) if m != k and src[m][2] <= q[2]], 35 if q[1] in ('drive', 'path') else 12), *q[1:]) for k, q in enumerate(src)]

# last stretch: cheapest line over open ground from the network to each arrival point, once direct and once gentle
idx = -np.ones(on.shape, int); free = on & ~water & ~built & (slope < .9); idx[free] = np.arange(free.sum()); N = int(free.sum())
hard = np.where(wet, 8., 1.)*np.where(cons, 3., 1.)*np.where(slope > .45, 4., 1.)
def field(sources, gentle):
    I, J, V = [], [], []
    for di, dj in [(0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)]:
        a = (slice(0, NY-di), slice(max(0, -dj), NX-max(0, dj))); b = (slice(di, NY), slice(max(0, dj), NX-max(0, -dj)))
        ok = (idx[a] >= 0) & (idx[b] >= 0); L = math.hypot(di, dj)*ST; g = abs(Z[a]-Z[b])/L
        w = L*(1+(g/.0833)**3*2 if gentle else 1+(g/.16)**2)*(hard[a]+hard[b])/2*(1+np.maximum(slope[a], slope[b])**2)
        ok &= g < .6; I.append(idx[a][ok]); J.append(idx[b][ok]); V.append(w[ok])
    G = sparse.coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (N, N)).tocsr()
    return dijkstra(G, directed=False, indices=np.unique(sources), min_only=True, return_predecessors=True)
def joined(ls):
    """Split lines into the connected main piece and the loose ones."""
    t = STRtree(ls); a, b = t.query(ls, predicate='dwithin', distance=.05); lab = sparse.csgraph.connected_components(sparse.coo_matrix((np.ones(len(a)), (a, b)), (len(ls), len(ls))), directed=False)[1]
    ln = np.bincount(lab, [g.length for g in ls]); m = int(ln.argmax()); return [g for g, k in zip(ls, lab) if k == m], [unary_union([g for g, k in zip(ls, lab) if k == q]) for q in range(len(ln)) if q != m]
def loose_end(g, lv, net):
    """A mapped piece that touches nothing is reached like a place: from the spot on it closest to the rest."""
    g = g.intersection(ranch)
    if g.length < 60: return
    pts = [q.interpolate(d) for q in getattr(g, 'geoms', [g]) if q.length > 0 for d in np.arange(0, q.length+1, 15)]; q = min(pts, key=net.distance); return dict(id='piece', at=(round(q.x, 1), round(q.y, 1)), s=lv, piece=True)
cx, cy = X[free], Y[free]; cells = cKDTree(np.c_[cx, cy]); links = []; far = []
for sc, who in ((0, [p for p in places if p['s'] == 0]), (3, [p for p in places if p['s'] > 0])):
    base, loose = joined([q[0] for q in src if q[2] <= sc]); net = unary_union(base)
    who = who+[q for q in (loose_end(g, min(q[2] for q in src if q[0].distance(g.interpolate(.5, normalized=True) if g.geom_type == 'LineString' else g) < .1 and q[2] <= sc), net) for g in loose) if q and (sc == 0 or q['s'] > 0)]
    for k, p in enumerate(who):
        if p.get('piece'): p['id'] = f'piece-{sc}-{k}'
    print('scenario', sc, 'loose pieces tied in:', sum(1 for p in who if p.get('piece')))
    for gentle in (False, True):
        dist, pred, _ = field(idx[free & ras([g.buffer(4) for g in base])], gentle); used = {}; ends = {}
        for p in who:
            if not p['at']: continue
            if net.distance(Point(p['at'])) < 6: ends[p['id']] = ('net', p); continue
            for d, k in zip(*cells.query(p['at'], 40)):
                if np.isfinite(dist[k]): break
            else: far.append((p['id'], 'no line over open ground')); continue
            ends[p['id']] = (int(k), p) if pred[k] >= 0 else ('net', p); lvl = max(p['s'], 0)
            while k >= 0 and pred[k] >= 0:
                old = used.get((int(k), int(pred[k]))); used[(int(k), int(pred[k]))] = min(lvl, old) if old is not None else lvl; k = pred[k]
        nxt = {a: b for a, b in used}; into = Counter(b for _, b in used); stops = {k for k, _ in ends.values() if k != 'net'}
        for a in nxt:                            # chains between junctions
            if into[a] == 1 and a not in stops: continue
            c, k, lv = [a], a, used[(a, nxt[a])]
            while k in nxt:
                k = nxt[k]; c.append(k)
                if into[k] != 1 or k in stops: break
            pts = [(cx[q], cy[q]) for q in c]; end = Point(pts[-1])
            g = LineString(pts).simplify(1.6) if len(pts) > 1 else None
            if g is None: continue
            if c[-1] not in nxt: g = reach(g, [net], 40) if net.distance(end) > .01 else g
            links.append((g, 'cross-country', lv, 'gentle' if gentle else 'direct'))
        for k, p in ends.values():
            a = p['at']
            if k == 'net': q = nearest_points(net, Point(a))[0]; L = math.hypot(q.x-a[0], q.y-a[1]) or 1; q = (q.x+(q.x-a[0])/L*.6, q.y+(q.y-a[1])/L*.6)   # a little past, so they cross
            else: q = (cx[k], cy[k])
            if a != q: links.append((LineString([a, q]), 'cross-country', p['s'], 'door'))
print('links', len(links), round(sum(g[0].length for g in links)/1000, 1), 'km; unreachable', far)

allsrc = src+links; geo = [shapely.set_precision(q[0], .1) for q in allsrc]
noded = unary_union(geo); tree = STRtree(geo); nodes = {}; edges = []; dup = set()
key = lambda c: (round(c[0]*2), round(c[1]*2))
def node(c):
    for dx in (0, -1, 1):
        for dy in (0, -1, 1):
            k = nodes.get((key(c)[0]+dx, key(c)[1]+dy))
            if k is not None: return k
    nodes[key(c)] = len(nodes); return len(nodes)-1
ORDER = ['highway', 'road', 'track', 'trail', 'drive', 'path', 'cross-country']
for g in noded.geoms:
    m = g.interpolate(.5, normalized=True); hits = [k for k in tree.query(m.buffer(.4)) if geo[k].distance(m) < .3]
    if not hits: continue
    k = min(hits, key=lambda k: (allsrc[k][2], ORDER.index(allsrc[k][1]))); _, kind, sc, name = allsrc[k]
    a, b = node(g.coords[0]), node(g.coords[-1])
    if a == b and g.length < 5: continue
    c = np.array(shapely.segmentize(g, 12).coords); sig = (min(a, b), max(a, b), round(g.length))
    if sig in dup: continue
    dup.add(sig); z = D.at(np.clip(c[:, 0], 6, W-6), np.clip(c[:, 1], 6, H-6), 5); edges.append([a, b, kind, sc, name if kind != 'cross-country' else '', c, z])
# keep the part of the network people can use: everything joined to the ranch's main piece
def pieces(es):
    m = sparse.coo_matrix((np.ones(len(es)), ([e[0] for e in es], [e[1] for e in es])), (len(nodes), len(nodes))); return sparse.csgraph.connected_components(m, directed=False)[1]
lab = pieces(edges); weight = Counter()
for e in edges: weight[lab[e[0]]] += LineString(e[5]).length
main = weight.most_common(1)[0][0]; lost = [(e[2], e[4], round(LineString(e[5]).length)) for e in edges if lab[e[0]] != main]; edges = [e for e in edges if lab[e[0]] == main]
deg = Counter(k for e in edges for k in e[:2]); door = {node(p['at']) for p in places if p['at']}
edges = [e for e in edges if not (LineString(e[5]).length < 1.2 and (deg[e[0]] == 1 and e[0] not in door or deg[e[1]] == 1 and e[1] not in door))]
def runs(c, z):
    """Steepest 20 m, and the length above each limit, along one edge."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; L = float(d[-1]); n = max(1, int(round(L/20))); q = np.linspace(0, L, n+1); h = np.interp(q, d, z)
    g = abs(np.diff(h))/(L/n)*100 if L > 3 else np.zeros(1); return L, float(g.max()), [float((g > k).sum()*L/n) for k in (5, 8.33, 12, 20)], float(np.clip(np.diff(h), 0, None).sum()), float(np.clip(-np.diff(h), 0, None).sum())
renum = {}; N2 = lambda k: renum.setdefault(k, len(renum)); names = ['']; out = []; protected = shapely.prepared.prep(unary_union(rings([f for f in T['layers']['territories'] if f['p'].get('letter') == 'R'])))
for a, b, kind, sc, name, c, z in edges:
    L, steep, over, up, down = runs(c, z)
    if name not in names: names.append(name)
    mid = Point(c[len(c)//2]); flags = (1 if ranch.contains(mid) else 0)+(2 if protected.contains(mid) else 0)
    out.append([N2(a), N2(b), ORDER.index(kind), sc, names.index(name), flags, round(L, 1), round(steep, 1), *[round(o) for o in over], round(up, 1), round(down, 1), [round(float(v)*2) for p in c for v in p], [round(float(v)*10) for v in z]])
inv = {v: k for k, v in renum.items()}; xy = {v: k for k, v in nodes.items()}
for p in places:
    k = node(p['at']) if p['at'] else None; p['node'] = renum.get(k, -1) if k is not None else -1
print(len(out), 'edges', len(renum), 'nodes; dropped', len(lost), 'loose pieces', sorted(lost, key=lambda q: -q[2])[:6]); print('off the network:', [p['id'] for p in places if p['node'] < 0])
km = defaultdict(float)
for e in out:
    if e[5] & 1: km[ORDER[e[2]]] += e[6]/1000
print('km inside the ranch', {k: round(v, 1) for k, v in km.items()})

# ---- 10 m movement grid: 0 closed, 85 open, 170 keep to the track (conservation, wetland), 255 road or track today -----------------
a = lambda m: m[:NY//2*2, :NX//2*2].reshape(NY//2, 2, NX//2, 2)
g = np.where(a(on & ~water & (slope < .6)).mean((1, 3)) > .5, 85, 0); g[(a(cons | wet).mean((1, 3)) > .5) & (g > 0)] = 170
road = ras([q[0].buffer(3) for q in src if q[2] == 0], touch=False); g[a(road).any((1, 3))] = 255
Image.fromarray(g.astype('uint8')).save(P('twin/data/open-world-grid.png'), optimize=True)

short = lambda p: dict(id=p['id'], uid=p['uid'], name=p['name'], kind=p['kind'], status=p['status'], s=p['s'], t=p['t'], x=round(p['b']['x'], 1), y=round(p['b']['y'], 1), at=p['at'], heading=p.get('heading'), node=p['node'], enter=p['enter'])
write('twin/data/open-world.json', dict(schema='bmr-open-world/1', property=T['id'], generator='scripts/l70/build_open_world.py', ground=f'USGS 3DEP 1 m lidar, {LIDAR}', attribution='Roads and tracks © OpenStreetMap contributors, ODbL 1.0, via Overture Maps; county road record',
    note='Existing roads and tracks are mapped, not field checked; legal access is unknown. Drives and paths of later scenarios are proposals. Cross-country stretches are computed lines, not paths. Grades come from the ground, never a certified accessible route.',
    size=[W, H], kinds=ORDER, names=names, fields='a,b,kind,first scenario,name,flags(1 on ranch,2 conservation),length m,steepest 20 m %,m over 5/8.33/12/20 %,climb m,descent m,xy half-metres,z decimetres',
    grid=dict(file='open-world-grid.png', step=10, nx=NX//2, ny=NY//2, ytop=(NY//2)*10, classes={'0': 'closed', '85': 'open', '170': 'keep to the track', '255': 'road or track'}),
    counts=dict(Counter(p['status'] for p in places), destinations=len(places)), km_inside={k: round(v, 2) for k, v in km.items()}, places=[short(p) for p in places], edges=out))
print(os.path.getsize(P('twin/data/open-world.json')), Counter(p['kind'] for p in places))
