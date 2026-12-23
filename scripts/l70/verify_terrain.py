"""Checks every ground square the map can show, and everything that stands on the ground. Writes nothing to the map; exits 1 on a failure.

  BMR_TMP=<cache with dem1m.npz> python scripts/l70/verify_terrain.py [report.json]
The lidar comparison is independent of the squares: it samples the 1 m source through a full map projection, not through the pack frame.
"""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'l63'))
import numpy as np, shapely
from PIL import Image
from pyproj import Geod, Transformer
from scipy.ndimage import map_coordinates
from shapely.geometry import shape
from shapely.ops import unary_union
from common import P, ll2pack, read

R, T, OW, LAND = (read('twin/data/'+f) for f in ('regions.json', 'twin.json', 'open-world.json', 'open-world-land.json')); TR, FR = T['terrain'], T['frame']
fails, rep = [], {}
def check(name, ok, detail): rep[name] = {'pass': bool(ok), **detail}; fails.extend([] if ok else [name]); print('PASS' if ok else 'FAIL', name, detail)

z = np.load(os.path.join(os.environ['BMR_TMP'], 'dem1m.npz')); Z, zx, zy = z['z'], int(z['x0']), int(z['y1']); to = Transformer.from_crs(4326, 26911, always_xy=True)
def lidar(x, y):
    e, n = to.transform(FR['origin_lng']+np.asarray(x)/FR['metres_per_deg_lng'], FR['origin_lat']+np.asarray(y)/FR['metres_per_deg_lat'])
    return map_coordinates(Z, [zy-n-.5, e-zx-.5], order=1, mode='constant', cval=np.nan)

def tile(r, lv):
    st = R['levels'][lv]; a = np.asarray(Image.open(P('twin/data/'+R['path'].format(level=lv, id=r['id']))).convert('RGB')).astype(float); return r['z'][lv]+(a[..., 0]*256+a[..., 1])*R['quantum'], st, a
rng = np.random.default_rng(70)
for lv, limit in (('1', .3), ('2', .1)):
    got = {}; bad = []; diff = []; steps = 0; spikes = 0
    for r in R['regions']:
        a, st, raw = tile(r, lv); nx, ny = round(r['w']/st)+3, round(r['h']/st)+3
        if a.shape != (ny, nx): bad.append([r['id'], a.shape, (ny, nx)]); continue
        if not np.isfinite(a).all() or a.min() < 150 or a.max() > 900: bad.append([r['id'], float(a.min()), float(a.max())])
        got[r['c'], r['r']] = (r, a); X, Y = rng.uniform(r['x'], r['x']+r['w'], 400), rng.uniform(r['y'], r['y']+r['h'], 400); L = lidar(X, Y)
        # row 0 is the apron north of the square; sample 1,1 is its north-west corner
        zz = map_coordinates(a, [(r['y']+r['h']-Y)/st+1, (X-r['x'])/st+1], order=1); diff.append((zz-L)[np.isfinite(L)])
        lap = np.abs(a[1:-1, 1:-1]-(a[:-2, 1:-1]+a[2:, 1:-1]+a[1:-1, :-2]+a[1:-1, 2:])/4); spikes += int((lap > 12).sum())
    seam = 0.
    for (c, q), (r, a) in got.items():
        for d in ((1, 0), (0, 1)):
            o = got.get((c+d[0], q+d[1]))
            if o: b = o[1]; seam = max(seam, float(np.abs(a[1:-1, -2]-b[1:-1, 1]).max() if d[0] else (np.abs(a[1, 1:-1]-b[-2, 1:-1]).max() if o[0]['y'] > r['y'] else np.abs(a[-2, 1:-1]-b[1, 1:-1]).max())))
    d = np.concatenate(diff); check(f'squares, level {lv}', not bad and len(got) == R['cols']*R['rows'] == 130, {'squares': len(got), 'bad': bad[:5]})
    check(f'seams, level {lv}', seam <= .021, {'largest step between neighbours, m': round(seam, 3)}); check(f'spikes, level {lv}', spikes == 0, {'samples over 12 m from their neighbours': spikes})
    check(f'height against 1 m lidar, level {lv}', math.sqrt((d**2).mean()) < limit and abs(d.mean()) < .02, {'points': len(d), 'rms_m': round(math.sqrt((d**2).mean()), 3), 'mean_m': round(float(d.mean()), 3), 'p99_m': round(float(np.quantile(abs(d), .99)), 2), 'max_m': round(float(abs(d).max()), 2)})
base = np.asarray(Image.open(P('twin/data/'+TR['file10'])).convert('RGB')).astype(float); base = TR['zmin']+(base[..., 0]*256+base[..., 1])/65535*(TR['zmax']-TR['zmin']); X, Y = rng.uniform(20, 6230, 20000), rng.uniform(20, 4650, 20000)
d = map_coordinates(base, [(TR['ytop']-Y)/10, (X-TR['x0'])/10], order=1)-lidar(X, Y); d = d[np.isfinite(d)]; check('base mesh against 1 m lidar', math.sqrt((d**2).mean()) < 1.6, {'rms_m': round(math.sqrt((d**2).mean()), 2), 'mean_m': round(float(d.mean()), 3)})

# coordinates: the flat frame against distances on the ellipsoid
g = Geod(ellps='WGS84'); lng = lambda x: FR['origin_lng']+x/FR['metres_per_deg_lng']; lat = lambda y: FR['origin_lat']+y/FR['metres_per_deg_lat']; worst = 0
for _ in range(2000):
    a, b = rng.uniform([0, 0], [6250, 4670]), rng.uniform([0, 0], [6250, 4670]); t = g.inv(lng(a[0]), lat(a[1]), lng(b[0]), lat(b[1]))[2]; worst = max(worst, abs(t-math.hypot(*(a-b))))
check('scale', worst < 4, {'largest distance error over up to 7.8 km, m': round(worst, 2)})
ranch = unary_union([ll2pack(shape(f['geometry'])) for f in read('boundary.geojson')['features']]); ll = unary_union([shape(f['geometry']) for f in read('boundary.geojson')['features']]); ac = abs(g.geometry_area_perimeter(ll)[0])/4046.8564224
check('ranch area', abs(ac-3366.2) < 1, {'acres on the ellipsoid': round(ac, 1), 'km2': round(ac*.0040468564, 2), 'acres in the frame': round(ranch.area/4046.8564224, 1)})
far = np.asarray(Image.open(P('twin/data/far.png')).convert('RGB')); check('distant mountains', far.shape[0] > 100, {'cells': list(far.shape[:2])})

# things on the ground. ground(): the 2 m squares, as drawn close up
tiles = {(r['c'], r['r']): (r, a) for r, a in ((r, tile(r, '2')[0]) for r in R['regions'])}; rows = sorted({r['y']: r['r'] for r in R['regions']}.items())
by = {(int(r['x']//500), int(r['y']//500)): v for v in tiles.values() for r in [v[0]]}
def ground(x, y):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); out = np.full(len(x), np.nan)
    for k in set(zip((x//500).astype(int), (y//500).astype(int))):
        if k not in by: continue
        r, a = by[k]; m = (x//500 == k[0]) & (y//500 == k[1]); out[m] = map_coordinates(a, [(r['y']+r['h']-y[m])/2+1, (x[m]-r['x'])/2+1], order=1)
    return out
t = np.frombuffer(open(P('twin/data/trees.bin'), 'rb').read(), np.uint8).reshape(-1, 8); xy = t[:, :4].copy().view('<u2')/10; gz = ground(xy[:, 0], xy[:, 1])
check('trees', np.isfinite(gz).all(), {'trees': len(t), 'off the ground squares': int((~np.isfinite(gz)).sum())})
rk = np.array(LAND['layers']['rocks']); gz = ground(rk[:, 0], rk[:, 1]); check('rocks', np.isfinite(gz).all() and shapely.contains_xy(ranch.buffer(1), rk[:, 0], rk[:, 1]).all(), {'rocks': len(rk)})
lo, hi, name = [], [], []
for b in T['buildings']:
    c, s = math.cos(b['rot']), math.sin(b['rot']); q = np.array([(u*b['w']/2, v*b['d']/2) for u in np.linspace(-1, 1, 7) for v in np.linspace(-1, 1, 7)]); gz = ground(b['x']+q[:, 0]*c-q[:, 1]*s, b['y']+q[:, 0]*s+q[:, 1]*c); lo.append(b['base_z']-gz.min()); hi.append(gz.max()-b['pad_z']); name.append(b['id'])
lo, hi = np.array(lo), np.array(hi); lo -= np.array([0 if b['ground'] else .85 for b in T['buildings']]); solid = np.array([not b['ground'] for b in T['buildings']])   # a plinth is drawn 0.85 m deeper than base_z
rep['structures: note'] = 'Gardens, courts and other ground records are draped on the land, so only buildings can float or be buried.'
check('no structure floats', (lo[solid] <= .15).all(), {'buildings': int(solid.sum()), 'worst gap under a plinth corner, m': round(float(lo[solid].max()), 2)})
check('no structure is buried', (hi[solid] <= .8).all(), {'worst ground above a floor, m': round(float(hi[solid].max()), 2), 'over 0.1 m (known: pads-on-lidar)': [[n, round(float(v), 2)] for n, v, k in zip(name, hi, solid) if k and v > .1]})
P0 = OW['places']; gz = ground([p['at'][0] for p in P0], [p['at'][1] for p in P0]); on = shapely.contains_xy(ranch, [p['at'][0] for p in P0], [p['at'][1] for p in P0])
sl = np.hypot(ground([p['at'][0]+1 for p in P0], [p['at'][1] for p in P0])-ground([p['at'][0]-1 for p in P0], [p['at'][1] for p in P0]), ground([p['at'][0] for p in P0], [p['at'][1]+1 for p in P0])-ground([p['at'][0] for p in P0], [p['at'][1]-1 for p in P0]))/2
check('arrival points', np.isfinite(gz).all() and on.all() and sl.max() < .9, {'points': len(P0), 'off the ranch': int((~on).sum()), 'steepest ground, %': round(float(sl.max()*100))})
E_ = OW['edges']; ends = {}; gap = 0; dz = []
for e in E_:
    q = np.array(e[14]).reshape(-1, 2)/2; far_ = (q < 0).any() or (q > [6250, 4670]).any()
    if far_ and not e[5] & 1: continue   # a road that runs off the map, outside the ranch
    dz.append(np.array(e[15])/10-ground(q[:, 0], q[:, 1]))
    for n, i in ((e[0], 0), (e[1], -1)): gap = max(gap, math.dist(ends.setdefault(n, q[i]), q[i]))
dz = np.concatenate(dz); lost = int((~np.isfinite(dz)).sum()); dz = dz[np.isfinite(dz)]
adj = {}; [(adj.setdefault(e[0], []).append(e[1]), adj.setdefault(e[1], []).append(e[0])) for e in E_]; seen, todo = {P0[0]['node']}, [P0[0]['node']]
while todo:
    for m in adj[todo.pop()]:
        if m not in seen: seen.add(m); todo.append(m)
check('routes', gap < 1.6 and len(seen) == len(adj) and not lost and np.quantile(abs(dz), .99) < 1.5, {'edges': len(E_), 'junctions': len(adj), 'cut off': len(adj)-len(seen), 'largest gap at a junction, m': round(gap, 2), 'points off the ground squares': lost, 'height against the ground, p99 m': round(float(np.quantile(abs(dz), .99)), 2)})
if len(sys.argv) > 1: json.dump({'schema': 'bmr-l70-terrain-check/1', 'pass': not fails, 'checks': rep}, open(sys.argv[1], 'w'), indent=1)
print('FAILED' if fails else 'ALL PASS', fails); sys.exit(bool(fails))
