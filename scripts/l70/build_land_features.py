"""Cliffs, gullies, rock and soil evidence, and the USGS water record. Writes twin/data/open-world-land.json and hydrography.geojson.

Everything here is measured from the 1 m lidar or copied from the USGS National Hydrography Dataset. Shapes say what the ground
looks like, not what it is made of: a face of 45 degrees may be rock, clay or a road cut until someone looks.

  BMR_TMP=<cache with dem1m.npz> NHD_ZIP=<NHD_H_18070101_HU8_Shape.zip> python scripts/l70/build_land_features.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'l63'))
import geopandas as gpd, numpy as np, rasterio.features as rf, shapely
from collections import Counter
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import LineString, mapping, shape
from shapely.ops import linemerge, unary_union
from skimage.morphology import skeletonize
from common import ACRE, F, LIDAR, UTM, Lidar, ll2pack, ll2utm, read, write
from pyproj import Transformer

D = Lidar(); z = D.z.astype('f4'); tr = from_origin(D.x0, D.y1, 1, 1); back = Transformer.from_crs(UTM, 'EPSG:4326', always_xy=True).transform
u2p = lambda g: ll2pack(shapely.transform(g, lambda a: np.c_[back(a[:, 0], a[:, 1])]))
ras = lambda gs: rf.rasterize([(g, 1) for g in gs], z.shape, transform=tr).astype(bool)
ranch = unary_union([ll2utm(shape(f['geometry'])) for f in read('boundary.geojson')['features']]); on = ras([ranch])
roads = ras([ll2utm(shape(f['geometry'])).buffer(7) for f in read('circulation.geojson')['features'] if f['geometry']['type'] != 'Point'])
s = ndimage.gaussian_filter(z, 1.2); gy, gx = np.gradient(s); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
line = lambda g, p: dict(g='line', c=[[[round(x, 1), round(y, 1)] for x, y in q.coords] for q in getattr(g, 'geoms', [g])], p=p)
def polys(mask, least, tol):
    lab, n = ndimage.label(mask); size = ndimage.sum(mask, lab, range(1, n+1)); keep = np.isin(lab, np.flatnonzero(size >= least)+1)
    return [shape(g).buffer(0) for g, v in rf.shapes(lab.astype('int32'), mask=keep, transform=tr) if v], size[size >= least]
def patch(g, p, tol):
    q = u2p(g.simplify(tol)); return dict(g='poly', c=[[[[round(x, 1), round(y, 1)] for x, y in r.coords] for r in (k.exterior, *k.interiors)] for k in getattr(q, 'geoms', [q])], p=p)
layers = {}
steep = ndimage.binary_opening(ndimage.binary_closing((slope > 45) & on, iterations=1), iterations=1)
gs, _ = polys(steep, 80, 1); gs.sort(key=lambda g: -g.area)
def rise(g):
    x0, y0, x1, y1 = g.bounds; w = z[int(D.y1-y1):int(D.y1-y0)+1, int(x0-D.x0):int(x1-D.x0)+1]; return float(w.max()-w.min())
layers['cliffs'] = [patch(g, dict(area_m2=round(g.area), rise_m=round(rise(g)), status='ground steeper than 45°, from lidar; rock, soil or old cut not known'), 1) for g in gs]
# gullies: narrow lines cut at least 1 m below the ground 20 m around them, not beside a road
rel = s-ndimage.gaussian_filter(z, 9); cut = ndimage.binary_closing((rel < -.9) & on & ~roads); lab, n = ndimage.label(skeletonize(cut), np.ones((3, 3))); box = ndimage.find_objects(lab); g_out = []
import networkx as nx
for k, b in enumerate(box):
    rr, cc = np.nonzero(lab[b] == k+1)
    if len(rr) < 60: continue
    at = set(zip((rr+b[0].start).tolist(), (cc+b[1].start).tolist())); G = nx.Graph(((r, c), (r+a, c+q)) for r, c in at for a, q in ((0, 1), (1, 0), (1, 1), (1, -1)) if (r+a, c+q) in at)
    hub = {v for v, d in G.degree if d != 2}; seen = set()
    for h in hub:
        for m in G[h]:
            if (h, m) in seen: continue
            path = [h, m]
            while path[-1] not in hub: path.append(next(v for v in G[path[-1]] if v != path[-2]))
            seen |= {(h, m), (path[-1], path[-2])}
            if len(path) > 45: g_out.append((LineString([(D.x0+c+.5, D.y1-r-.5) for r, c in path]), float(-np.median([rel[p] for p in path]))))
layers['gullies'] = [line(u2p(g.simplify(1.5)), dict(length_m=round(g.length), depth_m=round(d, 1), status='cut into the ground, from lidar; whether it is still eroding is not known')) for g, d in g_out]
# upright small shapes the ground filter kept: likely boulders and outcrops
bump = z-ndimage.median_filter(z, 9); lab, n = ndimage.label((bump > .55) & on & ~roads & (slope > 14)); size = ndimage.sum(lab > 0, lab, range(1, n+1)); top = ndimage.maximum(bump, lab, range(1, n+1)); com = ndimage.center_of_mass(lab > 0, lab, range(1, n+1))
rocks = []
for (r, c), a, h in zip(com, size, top):
    if 4 <= a <= 90 and .6 < h < 5: rocks.append((h, u2p(shapely.Point(D.x0+c+.5, D.y1-r-.5)), a))
rocks.sort(key=lambda q: -q[0]*q[2]); rocks = rocks[:2600]
layers['rocks'] = [[round(p.x, 1), round(p.y, 1), round(float(np.sqrt(a/np.pi)), 1), round(float(h), 1)] for h, p, a in rocks]

# old tracks the ground shape suggests (find_track_candidates.py)
layers['candidates'] = [line(ll2pack(shape(f['geometry'])), {k: f['properties'][k] for k in ('id', 'length_m', 'mean_grade_pct', 'status')}) for f in read('track-candidates.geojson')['features']]

# USGS National Hydrography Dataset
zp = '/vsizip/'+os.path.abspath(os.environ['NHD_ZIP'])+'/Shape/'; bb = (F['origin_lng'], F['origin_lat'], F['origin_lng']+6255/F['metres_per_deg_lng'], F['origin_lat']+4675/F['metres_per_deg_lat'])
import warnings; warnings.filterwarnings('ignore')
FLOW = {46003: 'intermittent stream', 46007: 'ephemeral stream', 46006: 'perennial stream', 55800: 'artificial path', 33600: 'canal or ditch'}
near = unary_union([shape(f['geometry']) for f in read('boundary.geojson')['features']]); feats = []; km = Counter(); layers['nhd'] = []
fl = gpd.read_file(zp+'NHDFlowline.shp', bbox=bb).to_crs(4326)
for name, g, code, pid in zip(fl['gnis_name'], fl.geometry, fl['fcode'], fl['permanent_']):
    g = shapely.force_2d(g).intersection(near)
    if g.is_empty or g.geom_type not in ('LineString', 'MultiLineString'): continue
    kind = FLOW.get(code, f'code {code}'); m = ll2utm(g).length; km[kind] += m/1000; nm = name if isinstance(name, str) else ''
    p = dict(id='nhd-'+str(pid), kind=kind, name=nm, length_m=round(m), status='USGS record; not visited, and no flow was measured', authority='USGS National Hydrography Dataset', evidence='mapped')
    feats.append(dict(type='Feature', geometry=mapping(shapely.set_precision(g, 1e-6)), properties=p)); layers['nhd'].append(line(ll2pack(g).simplify(.8), dict(kind=kind, name=nm, status=p['status'])))
wb = gpd.read_file(zp+'NHDWaterbody.shp', bbox=bb).to_crs(4326); wb = wb[wb.intersects(near)]
for g, code, pid in zip(wb.geometry, wb['fcode'], wb['permanent_']):
    g = shapely.force_2d(g); ac = ll2utm(g).area/ACRE
    feats.append(dict(type='Feature', geometry=mapping(shapely.set_precision(g, 1e-6)), properties=dict(id='nhd-'+str(pid), kind='reservoir' if code//100 == 436 else f'code {code}', name='', acres=round(ac, 2), status='USGS record of the ranch pond; the "lake" of the sale listings', authority='USGS National Hydrography Dataset', evidence='mapped')))
write('hydrography.geojson', dict(type='FeatureCollection', schema='bm-hydrography/1', generator='scripts/l70/build_land_features.py', source='USGS NHD High Resolution, HU8 18070101 (public domain)', inside_ranch_km={k: round(v, 2) for k, v in km.items()}, features=feats))
sm = dict(cliffs=len(layers['cliffs']), cliff_ac=round(sum(g.area for g in gs)/ACRE, 1), gullies=len(g_out), gully_km=round(sum(g.length for g, _ in g_out)/1000, 1), rocks=len(rocks), nhd_km={k: round(v, 2) for k, v in km.items()}, reservoirs_ac=[f['properties']['acres'] for f in feats if 'acres' in f['properties']])
write('twin/data/open-world-land.json', dict(schema='bmr-open-world-land/1', generator='scripts/l70/build_land_features.py', source=f'USGS 3DEP 1 m lidar, {LIDAR}; USGS NHD High Resolution', evidence='measured shapes; material not observed', rocks_note='x, y, radius m, height m of small upright shapes in the bare-earth lidar. Likely boulders and outcrops; drawn as plain rock.', summary=sm, layers=layers))
print(sm, os.path.getsize(os.path.join(os.path.dirname(__file__), '../../twin/data/open-world-land.json')))
