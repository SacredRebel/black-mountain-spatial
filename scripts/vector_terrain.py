
"""Bench polygons and 100-ft contours from the pack grids (light: one contour call each)."""
import json, math, numpy as np
from scipy import ndimage
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.geometry import Polygon, LineString, mapping
from shapely.ops import transform
B = '/tmp/bmr/'; P = B + 'pack/'; G = P + 'analysis/grids/'
fr = json.load(open(B+'frame.json')); F = fr['frame']; OL, OA, MX, MY = F['origin_lng'], F['origin_lat'], F['metres_per_deg_lng'], F['metres_per_deg_lat']
meta = json.load(open(G+'slope.json')); CELL = meta['cell_m']; ncols, nrows = meta['ncols'], meta['nrows']
slope = np.load(G+'slope.npz')['slope']; dem = np.load(G+'dem.npz')['dem']
east = (np.arange(ncols)+0.5)*CELL; north = (np.arange(nrows)+0.5)*CELL
def en_to_ll(x, y, z=None): return (OL + x/MX, OA + y/MY)
m20 = slope < 20; lab, n = ndimage.label(m20); sizes = ndimage.sum(m20, lab, range(1, n+1))*(CELL*CELL)/4046.8564224
keep = np.isin(lab, [i+1 for i, a in enumerate(sizes) if a >= 2.0])
cs = plt.contour(east, north, keep.astype(float), levels=[0.5]); feats = []
for seg in cs.allsegs[0]:
    if len(seg) < 4: continue
    poly = Polygon(seg)
    if not poly.is_valid: poly = poly.buffer(0)
    if poly.is_empty or poly.area < 4046.86*2: continue
    rp = poly.representative_point(); j = int(rp.x // CELL); i = int(rp.y // CELL)
    if not (0 <= i < nrows and 0 <= j < ncols) or lab[i, j] == 0: continue   # a hole ring, not a bench
    acres = float(sizes[lab[i, j]-1])
    feats.append({'type':'Feature','properties':{'bench_id': int(lab[i, j]), 'acres': round(acres, 1), 'kind': 'bench', 'rule': 'contiguous slope < 20 %, 2 ac or more', 'authority':'derived','evidence':'modelled'}, 'geometry': mapping(transform(en_to_ll, poly.simplify(2.5)))})
plt.close('all'); del cs
json.dump({'type':'FeatureCollection','features': feats}, open(P+'benches.geojson','w'))
FT = 3.28084; zs = ndimage.gaussian_filter(dem*FT, 1.2); levels = np.arange(600, 2800, 100)
cs = plt.contour(east, north, zs, levels=levels); cf = []
for lev, segs in zip(cs.levels, cs.allsegs):
    for seg in segs:
        if len(seg) < 3: continue
        ln = LineString(seg).simplify(3.0)
        if ln.length < 60: continue
        cf.append({'type':'Feature','properties':{'elev_ft': int(lev), 'elev_m': round(float(lev)/FT, 1), 'index': bool(int(lev) % 500 == 0), 'authority': 'derived', 'evidence': 'measured'}, 'geometry': mapping(transform(en_to_ll, ln))})
plt.close('all')
json.dump({'type':'FeatureCollection','features': cf}, open(P+'contours.geojson','w'))
print('benches', len(feats), 'contours', len(cf), 'grid', ncols, nrows)
