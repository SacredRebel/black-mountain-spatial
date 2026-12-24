"""Look for unmapped bench-cut tracks in the 1 m lidar ground. Writes track-candidates.geojson.

A track cut into a hillside leaves a band 3 to 6 m wide that is flatter than the ground on both sides, runs nearly level,
and is neither a gully floor nor a ridge crest. This finds such bands, links them, and drops anything already mapped.
It is a search aid, not a trail map: the same shape is left by old ranch terraces, fuel breaks and landslide benches, and a
path under 2 m wide or on gentle ground leaves nothing to find. The score against the mapped tracks is written with the result.

  BMR_TMP=<cache> python scripts/l63/fetch_sources.py && BMR_TMP=<cache> python scripts/l70/find_track_candidates.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'l63'))
import numpy as np, networkx as nx, rasterio.features as rf, shapely
from rasterio.transform import from_origin
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, mapping, shape
from shapely.ops import unary_union
from skimage.filters import apply_hysteresis_threshold, sato
from skimage.morphology import skeletonize
from common import LIDAR, Lidar, ll2utm, read, write, _utm, UTM
from pyproj import Transformer

HIGH, LOW, HILL, MIN_LEN, MAX_GRADE = 4., 2., 12., 120., 22.
D = Lidar(); z = D.z.astype('f4'); tr = from_origin(D.x0, D.y1, 1, 1)
back = Transformer.from_crs(UTM, 'EPSG:4326', always_xy=True).transform
ras = lambda gs: rf.rasterize([(g, 1) for g in gs], z.shape, transform=tr).astype(bool)
ranch = unary_union([ll2utm(shape(f['geometry'])) for f in read('boundary.geojson')['features']])
roads = [ll2utm(shape(f['geometry'])) for f in read('circulation.geojson')['features'] if f['geometry']['type'] != 'Point']
county = [ll2utm(shape(f['geometry'])) for f in read('county.geojson')['features'] if f['properties'].get('kind') in ('county', 'private')]
inr = ras([ranch]); known = unary_union([g.buffer(14) for g in roads+county]); line = ras(roads) & inr

s = ndimage.gaussian_filter(z, 1.); gy, gx = np.gradient(s); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
hill = ndimage.gaussian_filter(slope, 9); band = sato(slope, sigmas=[1.5, 2.5], black_ridges=True)
rel = s-ndimage.gaussian_filter(z, 14)                                   # above or below the 30 m neighbourhood
mask = apply_hysteresis_threshold(np.where(hill > HILL, band, 0), LOW, HIGH) & (abs(rel) < 2.2)
sk = skeletonize(mask); lab, n = ndimage.label(sk, np.ones((3, 3)))
size = ndimage.sum(sk, lab, range(1, n+1)); boxes = ndimage.find_objects(lab)

def longest(px):
    """Longest path through one skeleton piece."""
    G = nx.Graph(); idx = {p: i for i, p in enumerate(px)}
    for (r, c) in px:
        for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
            if (r+a, c+b) in idx: G.add_edge((r, c), (r+a, c+b), w=np.hypot(a, b))
    if not G: return []
    a = max(nx.single_source_dijkstra_path_length(G, px[0], weight='w').items(), key=lambda k: k[1])[0]
    d, path = nx.single_source_dijkstra(G, a, weight='w'); e = max(d, key=d.get); return path[e]
found = []
for i in np.flatnonzero(size >= 40):
    r0, c0 = boxes[i][0].start, boxes[i][1].start; rr, cc = np.nonzero(lab[boxes[i]] == i+1)
    p = longest(list(zip((rr+r0).tolist(), (cc+c0).tolist())))
    if len(p) < 40: continue
    g = LineString([(D.x0+c+.5, D.y1-r-.5) for r, c in p]).simplify(1.5)
    h = s[tuple(np.array(p[::10]).T)]; step = 11.
    if np.percentile(abs(np.diff(h))/step*100, 80) > MAX_GRADE: continue   # follows a gully or a fall line
    if LineString([g.coords[0], g.coords[-1]]).length < .35*g.length: continue
    found.append(g)
# join pieces whose ends face each other across a gap of up to 25 m
def direction(g, end):
    a = np.array(g.coords[0 if end == 0 else -1]); b = np.array(g.interpolate(15 if end == 0 else g.length-15).coords[0]); d = a-b; return a, d/(np.hypot(*d) or 1)
merged = True
while merged:
    merged = False; ends = [(i, e, *direction(g, e)) for i, g in enumerate(found) for e in (0, 1)]; best = None
    pts = np.array([x[2] for x in ends]); tree = cKDTree(pts); used = set(); joins = []
    for u, v in sorted(tree.query_pairs(25), key=lambda k: np.hypot(*(pts[k[0]]-pts[k[1]]))):
        a, b = ends[u], ends[v]
        if a[0] == b[0] or a[0] in used or b[0] in used: continue
        gap = b[2]-a[2]; L = np.hypot(*gap) or 1
        if a[3]@b[3] < -.6 and a[3]@(gap/L) > .5: joins.append((a, b)); used |= {a[0], b[0]}
    if joins:
        new = []
        for a, b in joins:
            p = list(found[a[0]].coords)[::1 if a[1] else -1]; q = list(found[b[0]].coords)[::-1 if b[1] else 1]; new.append(LineString(p+q))
        found = [g for i, g in enumerate(found) if i not in used]+new; merged = True

strong = [g for g in found if g.length >= MIN_LEN]
hit = ras([g.buffer(8) for g in strong]); steep = hill > HILL; recall = float((line & steep & hit).sum()/(line & steep).sum())
feats = []
for g in strong:
    for q in getattr(g.difference(known).intersection(ranch), 'geoms', [g.difference(known).intersection(ranch)]):
        if q.geom_type != 'LineString' or q.length < MIN_LEN: continue
        pts = [q.interpolate(d) for d in np.arange(0, q.length, 20)]; h = [s[int(D.y1-p.y), int(p.x-D.x0)] for p in pts]; gr = abs(np.diff(h))/20*100
        ll = shapely.set_precision(shapely.transform(q, lambda a: np.c_[back(a[:, 0], a[:, 1])]), 1e-6)
        feats.append((q.length, dict(type='Feature', geometry=mapping(ll), properties=dict(kind='track candidate', length_m=round(q.length), mean_grade_pct=round(float(gr.mean()), 1),
            touches_mapped=bool(q.distance(known) < 15), status='possible old track seen in the ground shape; not verified, not a route', authority=f'derived from USGS 3DEP {LIDAR}', evidence='derived'))))
feats.sort(key=lambda f: -f[0]); km = sum(f[0] for f in feats)/1000
for i, (_, f) in enumerate(feats): f['properties'] = dict(id=f'candidate-{i+1:03d}', **f['properties'])
write('track-candidates.geojson', dict(type='FeatureCollection', schema='bm-track-candidates/1', generator='scripts/l70/find_track_candidates.py', source=f'USGS 3DEP 1 m bare-earth lidar, {LIDAR}',
    inside_ranch_km=round(km, 2), method=dict(hillside_over_deg=HILL, min_length_m=MIN_LEN, max_grade_p80_pct=MAX_GRADE),
    score=dict(mapped_track_on_hillsides_km=round(float((line & steep).sum())*1.1/1000, 1), share_refound=round(recall, 2), what='Share of the already mapped tracks on hillsides that the same search finds without being told where they are.'),
    note='Leads for a field walk. Terraces, fuel breaks and landslide benches leave the same shape. No route in the map uses these lines.', features=[f for _, f in feats]))
print(len(feats), 'candidates', round(km, 2), 'km; refound', round(recall, 2), 'longest', [round(f[0]) for f in feats[:8]])
