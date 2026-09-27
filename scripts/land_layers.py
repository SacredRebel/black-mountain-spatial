
"""Land layers for the Black Mountain pack: 5 m grids in the pack frame (dem, slope, aspect, hillshade, landforms, benches),
uint16 PNG + npz + sidecar per the pack raster contract, RGBA display PNGs, contours and bench polygons as GeoJSON.

Source DEM: USGS 3DEP export (5 m, EPSG:3310) at /tmp/bmr/dem.npy — see scripts/fetch_dem.py. Pack frame per pack.json.
"""
import json, os, math, time
import numpy as np
from scipy import ndimage
from PIL import Image
from pyproj import Transformer
from shapely.geometry import mapping, shape, Polygon, LineString
from shapely.ops import transform, unary_union
B = '/tmp/bmr/'; P = B + 'pack/'; G = P + 'analysis/grids/'; D = P + 'analysis/display/'
os.makedirs(G, exist_ok=True); os.makedirs(D, exist_ok=True)
fr = json.load(open(B+'frame.json')); F = fr['frame']; W, S, E, N = fr['aoi']['bbox']
MX, MY = F['metres_per_deg_lng'], F['metres_per_deg_lat']; OL, OA = F['origin_lng'], F['origin_lat']
CELL = 5.0
ncols = int(math.ceil((E-OL)*MX/CELL)); nrows = int(math.ceil((N-OA)*MY/CELL))
east = (np.arange(ncols)+0.5)*CELL; north = (np.arange(nrows)+0.5)*CELL   # row 0 = south
lng = OL + east/MX; lat = OA + north/MY
LNG, LAT = np.meshgrid(lng, lat)
to3310 = Transformer.from_crs('EPSG:4326','EPSG:3310', always_xy=True)
X, Y = to3310.transform(LNG, LAT)
dm = json.load(open(B+'dem_meta.json')); dem_src = np.load(B+'dem.npy').astype('float32')   # row 0 = north (y1)
col = (X - dm['x0'])/dm['res']; row = (dm['y1'] - Y)/dm['res']
dem = ndimage.map_coordinates(dem_src, [row, col], order=1, mode='nearest').astype('float32'); del dem_src, X, Y, col, row
gy, gx = np.gradient(dem, CELL)            # gy along north (row), gx along east
slope = np.hypot(gx, gy)*100.0
aspect = (np.degrees(np.arctan2(gx, gy)) + 360.0) % 360.0   # 0 = north, clockwise (aspect = downslope direction)
aspect = (aspect + 180.0) % 360.0
sl = np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
az, alt = math.radians(315), math.radians(45)
hs = np.clip(math.sin(alt)*np.cos(sl) + math.cos(alt)*np.sin(sl)*np.cos(math.radians(360-315+90) - asp), 0, 1).astype('float32')
# landforms: TPI (150 m) classes 1..6 (Weiss): 1 valley, 2 lower slope, 3 flat, 4 middle slope, 5 upper slope, 6 ridge
r = int(150/CELL); k = np.zeros((2*r+1, 2*r+1)); yy, xx = np.ogrid[-r:r+1, -r:r+1]; k[(xx*xx+yy*yy) <= r*r] = 1; k /= k.sum()
tpi = dem - ndimage.convolve(dem, k, mode='nearest'); sd = float(tpi.std())
lf = np.full(dem.shape, 3, dtype='uint8')
lf[tpi <= -sd] = 1; lf[(tpi > -sd) & (tpi <= -0.5*sd)] = 2
lf[(tpi > -0.5*sd) & (tpi < 0.5*sd) & (slope >= 6)] = 4
lf[(tpi >= 0.5*sd) & (tpi < sd)] = 5; lf[tpi >= sd] = 6
# benches: contiguous ground under 20 % slope, 2 ac or more; value = acres of the bench
m20 = slope < 20; lab, n = ndimage.label(m20); sizes = ndimage.sum(m20, lab, range(1, n+1))*(CELL*CELL)/4046.8564224
bench = np.zeros(dem.shape, dtype='float32')
keep = [i+1 for i, a in enumerate(sizes) if a >= 2.0]
for i in keep: bench[lab == i] = float(sizes[i-1])
bounds = [OL, OA, round(OL + ncols*CELL/MX, 7), round(OA + nrows*CELL/MY, 7)]
def publish(name, arr, units, what, method, nodata_mask=None):
    a = arr.astype('float64'); vmin, vmax = float(np.nanmin(a)), float(np.nanmax(a))
    pix = np.round((a - vmin)/(vmax - vmin)*65534.0).astype('uint16') if vmax > vmin else np.zeros(a.shape, 'uint16')
    if nodata_mask is not None: pix[nodata_mask] = 65535
    Image.fromarray(np.flipud(pix)).save(G + name + '.png', optimize=True)   # PNG row 0 = north
    np.savez_compressed(G + name + '.npz', **{name: arr.astype('float32')})
    meta = {'id': name, 'kind': 'grid', 'units': units, 'what': what, 'method': method, 'ncols': ncols, 'nrows': nrows, 'cell_m': CELL,
            'origin_east_m': 0.0, 'origin_north_m': 0.0, 'bounds_lnglat': bounds, 'axes': 'row = north ascending (south at index 0), col = east ascending',
            'row_order': 'north_to_south', 'encoding': 'uint16 greyscale PNG', 'nodata': 65535, 'value_min': vmin, 'value_max': vmax,
            'decode': 'value = value_min + (pixel / 65534) * (value_max - value_min); 65535 = nodata', 'raster': f'analysis/grids/{name}.png', 'npz': f'analysis/grids/{name}.npz',
            'authority': 'derived', 'evidence': 'measured' if name == 'dem' else 'modelled', 'generator': 'scripts/land_layers.py', 'source': 'USGS 3DEP (5 m export, EPSG:3310) resampled bilinear to the pack frame', 'generated': time.strftime('%Y-%m-%d')}
    json.dump(meta, open(G + name + '.json', 'w'), indent=1)
    return meta
metas = {}
metas['dem'] = publish('dem', dem, 'm', 'ground elevation', 'USGS 3DEP 5 m, bilinear to pack frame')
metas['slope'] = publish('slope', slope, 'percent', 'slope', '3x3 gradient on the 5 m grid')
metas['aspect'] = publish('aspect', aspect, 'degrees clockwise from north (downslope direction)', 'aspect', 'atan2 of the gradient')
metas['hillshade'] = publish('hillshade', hs, 'normalised 0-1', 'hillshade, sun az 315 alt 45', 'Horn hillshade')
metas['landforms'] = publish('landforms', lf.astype('float32'), 'class 1-6', 'TPI landform class (1 valley, 2 lower slope, 3 flat, 4 mid slope, 5 upper slope, 6 ridge)', 'TPI radius 150 m, Weiss classes with 6 % slope split')
metas['benches'] = publish('benches', bench, 'acres of the bench (0 = not a bench)', 'contiguous ground under 20 % slope, 2 acres or more', 'connected components of slope < 20 %')
# display PNGs (RGBA, north up)
def rgba(img): Image.fromarray(np.flipud(img)).save
grey = (hs*255).astype('uint8'); terr = np.dstack([grey, grey, grey, np.full(grey.shape, 225, 'uint8')]); Image.fromarray(np.flipud(terr)).save(D+'terrain.png', optimize=True)
cls = np.where(slope < 15, 0, np.where(slope < 30, 1, 2)); lut = np.array([[89,184,89,170],[242,217,89,170],[219,107,89,170]], 'uint8'); Image.fromarray(np.flipud(lut[cls])).save(D+'slope_classes.png', optimize=True)
llut = np.array([[0,0,0,0],[49,130,189,170],[158,202,225,170],[247,247,247,90],[253,208,162,170],[230,85,13,170],[165,15,21,170]], 'uint8'); Image.fromarray(np.flipud(llut[lf])).save(D+'landforms.png', optimize=True)
bimg = np.zeros(dem.shape+(4,), 'uint8'); bimg[bench > 0] = [255,255,255,150]; Image.fromarray(np.flipud(bimg)).save(D+'benches.png', optimize=True)
# vectors: bench polygons + 100 ft contours
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
FT = 3.28084
def en_to_ll(x, y, z=None): return (OL + x/MX, OA + y/MY)
benches = []
for i in keep:
    m = (lab == i)
    cs = plt.contour(east, north, m.astype(float), levels=[0.5])
    for seg in cs.allsegs[0]:
        if len(seg) < 4: continue
        poly = Polygon(seg)
        if not poly.is_valid or poly.area < 4046.86*2: continue
        poly = poly.simplify(2.5)
        benches.append({'type':'Feature','properties':{'bench_id': int(i), 'acres': round(float(sizes[i-1]), 1), 'kind': 'bench', 'authority':'derived','evidence':'modelled'}, 'geometry': mapping(transform(en_to_ll, poly))})
    plt.close('all')
json.dump({'type':'FeatureCollection','features': benches}, open(P+'benches.geojson','w'))
zs = ndimage.gaussian_filter(dem*FT, 1.2); levels = np.arange(600, 2800, 100)
cs = plt.contour(east, north, zs, levels=levels); feats = []
for lev, segs in zip(cs.levels, cs.allsegs):
    for seg in segs:
        if len(seg) < 3: continue
        ln = LineString(seg).simplify(3.0)
        if ln.length < 60: continue
        feats.append({'type':'Feature','properties':{'elev_ft': int(lev), 'elev_m': round(float(lev)/FT, 1), 'index': bool(int(lev) % 500 == 0)}, 'geometry': mapping(transform(en_to_ll, ln))})
plt.close('all')
json.dump({'type':'FeatureCollection','features': feats}, open(P+'contours.geojson','w'))
print('grid', ncols, nrows, 'benches', len(benches), 'contours', len(feats), 'dem', float(dem.min()), float(dem.max()))
json.dump({'bounds_lnglat': bounds, 'ncols': ncols, 'nrows': nrows, 'cell_m': CELL, 'tpi_sd': sd}, open(P+'analysis/grids/index.json','w'), indent=1)
