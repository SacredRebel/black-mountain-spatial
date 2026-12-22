"""The natural look of the land, from measurements: trees where the 2018 lidar found them, and what covers the ground between.

Writes twin/data/
- trees.bin      8 bytes a plant: x, y (uint16, decimetres/10 of the map: metres*10), height (uint8, m*8), crown radius (uint8, m*16), kind, tint
- cover.jpg      2.5 m, R = tree and brush cover, G = bare earth and rock, B = worn road or track
- ground.jpg     2.5 m natural colour: class averages x greenness x slope, no photograph
- far.png        the mountains around the map, 90 m cells, 16 bit
- nature.json    how to read them, with counts and sources
Run fetch_sources.py, fetch_canopy.py and fetch_nature.py first.   pip install numpy scipy scikit-image pillow pyproj shapely
"""
import json
import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy import ndimage as nd
from skimage.segmentation import watershed
from common import C, F, P, UTM, Lidar

T = json.load(open(P('twin/data/twin.json'), encoding='utf-8')); LE = json.load(open(P('twin/data/living-earth.json'), encoding='utf-8'))['layers']
WID, HEI = T['terrain']['width'], T['terrain']['height']; rng = np.random.default_rng(63)
L = Lidar(); cz = np.load(C('canopy1m.npz')); top = np.where(cz['hits'] > 0, cz['top'], np.nan); H, W = top.shape
back = Transformer.from_crs(UTM, 'EPSG:4326', always_xy=True).transform
def to_pack(r, c):
    lng, lat = back(L.x0+c+.5, L.y1-r-.5); return (lng-F['origin_lng'])*F['metres_per_deg_lng'], (lat-F['origin_lat'])*F['metres_per_deg_lat']
def raster(polys, cell, w, h, lines=0):          # map-frame shapes to a grid, north row first
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); q = lambda p: (p[0]/cell, (HEI-p[1])/cell)
    for rings in polys:
        if lines: d.line([q(p) for p in rings], fill=255, width=max(1, round(lines/cell)), joint='curve')
        else:
            d.polygon([q(p) for p in rings[0]], fill=255)
            for hole in rings[1:]: d.polygon([q(p) for p in hole], fill=0)
    return np.asarray(im)/255.

# ---- height above ground, holes filled from their neighbours
hole = np.isnan(top); top = np.where(hole, 0, np.clip(top, 0, 40))
fill = nd.maximum_filter(top, 3); top = np.where(hole, fill*.8, top)
# a cable or a pole is one or two cells wide and tall; a crown is not
solid = nd.median_filter(top, 3); chm = np.where((top > 3) & (solid < top*.35), solid, top)
smooth = nd.gaussian_filter(chm, .9)

# ---- class of each spot, from the 2008 vegetation record, softened by distance
CLS = ['oak', 'riparian', 'chaparral', 'scrub', 'grassland', 'cropland', 'developed', 'unclassified', 'water']
cg, ch = int(np.ceil(WID/5)), int(np.ceil(HEI/5)); veg = np.zeros((len(CLS), ch, cg), 'f4')
for f in T['layers']['vegetation']: veg[CLS.index(f['v'])] = np.maximum(veg[CLS.index(f['v'])], raster(f['c'], 5, cg, ch))
def cls_at(x, y): return veg[:, np.clip(((HEI-y)/5).astype(int), 0, ch-1), np.clip((x/5).astype(int), 0, cg-1)]

# ---- crowns
def crowns(lo, hi, dist, sig):
    s = nd.gaussian_filter(chm, sig); pk = np.argwhere((s >= nd.maximum_filter(s, 2*dist+1)) & (s > lo))
    mk = np.zeros(s.shape, 'i4'); mk[tuple(pk.T)] = np.arange(1, len(pk)+1)
    lab = watershed(-s, mk, mask=s > lo*.55); area = np.bincount(lab.ravel(), minlength=len(pk)+1)[1:]
    h = nd.maximum_filter(chm, 3)[tuple(pk.T)]; keep = (h < hi) & (area >= 4); return pk[keep], h[keep], np.sqrt(area[keep]/np.pi)
tp, th, tr = crowns(2.6, 40, 2, 1.1)
big = nd.binary_dilation(smooth > 2.6, iterations=1)
sp, sh, sr = crowns(.75, 3.2, 2, .8); k = ~big[tuple(sp.T)]; sp, sh, sr = sp[k], sh[k], sr[k]
bld = raster([c for f in LE['existing_buildings'] for c in f['c']], 1, WID, HEI); bld = nd.binary_dilation(bld > 0, iterations=3)
rows = []
for pts, h, r, shrub in ((tp, th, tr, 0), (sp, sh, sr, 1)):
    x, y = to_pack(pts[:, 0], pts[:, 1]); ok = (x > 2) & (y > 2) & (x < WID-2) & (y < HEI-2); x, y, h, r = x[ok], y[ok], h[ok], r[ok]
    ok = ~bld[np.clip((HEI-y).astype(int), 0, HEI-1), np.clip(x.astype(int), 0, WID-1)]; x, y, h, r = x[ok], y[ok], h[ok], r[ok]
    v = cls_at(x, y); kind = np.full(len(x), 2 if shrub else 0)
    if not shrub: kind[(v[CLS.index('riparian')] > 0) | (h > 15)] = 1
    rows.append(np.c_[x, y, h, np.clip(r, .5, 9), kind, rng.integers(0, 256, len(x))])
A = np.concatenate(rows)
A = A[np.lexsort((-A[:, 2], A[:, 1]//500, A[:, 0]//500))]
out = np.zeros(len(A), dtype=[('x', '<u2'), ('y', '<u2'), ('h', 'u1'), ('r', 'u1'), ('k', 'u1'), ('t', 'u1')])
out['x'] = np.round(A[:, 0]*10); out['y'] = np.round(A[:, 1]*10); out['h'] = np.clip(A[:, 2]*8, 1, 255); out['r'] = np.clip(A[:, 3]*16, 1, 255); out['k'] = A[:, 4]; out['t'] = A[:, 5]
open(P('twin/data/trees.bin'), 'wb').write(out.tobytes())
count = {n: int((A[:, 4] == i).sum()) for i, n in enumerate(('oak and other broadleaf', 'riparian or tall', 'shrub'))}

# ---- ground, 2.5 m
cell = 2.5; w, h = int(WID/cell), int(HEI/cell); jj, ii = np.meshgrid(np.arange(w), np.arange(h)); X = (jj+.5)*cell; Y = HEI-(ii+.5)*cell
from common import _utm
U, V = _utm(F['origin_lng']+X/F['metres_per_deg_lng'], F['origin_lat']+Y/F['metres_per_deg_lat']); R, Q = L.y1-V-.5, U-L.x0-.5
samp = lambda a, s=1: nd.map_coordinates(a, [R/s-(s-1)/2/s, Q/s-(s-1)/2/s], order=1, mode='nearest')
cover = samp(nd.uniform_filter((chm > .8).astype('f4'), 3)); tall = samp(nd.uniform_filter((chm > 2.6).astype('f4'), 3))
S = np.load(C('s2.npz')); s2 = {k: samp(S[k], 10) for k in S.files}
nir = lambda t: (s2[t+'_B08']-s2[t+'_B04'])/(s2[t+'_B08']+s2[t+'_B04']+1); g_dry, g_spr = nir('dry'), nir('spring')
bsi = ((s2['dry_B11']+s2['dry_B04'])-(s2['dry_B08']+s2['dry_B02']))/((s2['dry_B11']+s2['dry_B04'])+(s2['dry_B08']+s2['dry_B02']))
z = L.smooth(3); gy, gx = np.gradient(z); slope = samp(np.hypot(gx, gy)); curv = samp(nd.gaussian_filter(z, 2)-nd.gaussian_filter(z, 9)); hollow = np.clip(-curv/1.2, 0, 1); crest = np.clip(curv/1.2, 0, 1)
# bare: little spring growth, steeper, and on crests; everything 0..1
step = lambda a, lo, hi: np.clip((a-lo)/(hi-lo), 0, 1)
bare = np.clip(step(g_spr, .42, .16)*.75+step(bsi, .05, .2)*.35+step(slope, .55, 1.1)*.45+crest*.2-.15, 0, 1)*(1-cover*.85)
tracks = [(f, 3.2 if 'track' in json.dumps(f['p']) else 5.5) for f in LE['tracks']]
road = np.maximum.reduce([np.zeros((h, w))]+[raster([l for f, ww in tracks if ww == k for l in f['c']], cell/2, w*2, h*2, k).reshape(h, 2, w, 2).mean((1, 3)) for k in (3.2, 5.5)])
road = nd.gaussian_filter(road, .5)
Image.fromarray((np.clip(np.dstack([nd.gaussian_filter(cover, .7), nd.gaussian_filter(bare, .8), road]), 0, 1)*255).astype('u1')).save(P('twin/data/cover.jpg'), quality=58, subsampling=0)

# average colour of each cover type on the dry-season day, gamma-encoded; a number per class, not a picture
rgb = np.dstack([s2['dry_B04'], s2['dry_B03'], s2['dry_B02']])/10000.
pick = {'crown': tall > .9, 'brush': (cover > .8) & (tall < .05), 'dry grass': (cover < .02) & (g_dry < .25) & (bare < .3) & (road < .05), 'green ground': (cover < .05) & (g_dry > .5), 'bare': bare > .7}
pal = {k: np.median(rgb[m], axis=0) for k, m in pick.items() if m.sum() > 500}; print({k: (np.round(v, 3).tolist(), int(pick[k].sum())) for k, v in pal.items()}, count)
pal['dry grass'] = pal['dry grass']*np.array([1.2, 1.3, .96]); pal['bare'] = pal['bare']*np.array([1.25, 1.27, 1.08])   # sunlit surface, between the shadows a 10 m cell averages in
mix = lambda a, b, t: a*(1-t[..., None])+b*t[..., None]
noise = sum(nd.gaussian_filter(rng.standard_normal((h, w)), s)*s*k for s, k in ((1.2, .5), (4, .8), (14, 1.1))); noise /= noise.std()
col = np.broadcast_to(pal['dry grass'], rgb.shape).astype(float)
col = mix(col, pal['green ground'], step(g_dry, .27, .55)*.9)
col = mix(col, pal['bare']*np.array([1.08, 1.03, .97]), bare)
col = mix(col, (pal['brush']+pal['dry grass'])/2, np.clip(cover*1.1, 0, 1)*.75); col = mix(col, pal['crown']*.9, tall*.8)
col = mix(col, np.array([.27, .225, .165]), np.clip(road, 0, 1)*.85)
col *= (1+.07*noise-.1*hollow+.05*crest)[..., None]
srgb = np.where(col <= .0031308, 12.92*col, 1.055*np.clip(col, 1e-6, None)**(1/2.4)-.055)
Image.fromarray((np.clip(srgb, 0, 1)*255).astype('u1')).save(P('twin/data/ground.jpg'), quality=88, subsampling=0)

# ---- the mountains around: pack-frame grid so the page needs no projection
f = np.load(C('far.npz')); N, st, half = 420, 100, 21000; xs = WID/2-half+(np.arange(N)+.5)*st; ys = HEI/2+half-(np.arange(N)+.5)*st; XX, YY = np.meshgrid(xs, ys)
U, V = _utm(F['origin_lng']+XX/F['metres_per_deg_lng'], F['origin_lat']+YY/F['metres_per_deg_lat'])
fz = nd.map_coordinates(f['z'], [(f['y1']-V)/f['cell']-.5, (U-f['x0'])/f['cell']-.5], order=1, mode='nearest'); q = np.clip(np.round(fz/2200*65535), 0, 65535).astype('u2')
Image.fromarray(np.dstack([q >> 8, q & 255, np.zeros_like(q)]).astype('u1')).save(P('twin/data/far.png'), optimize=True)
hexof = lambda v: '#%02x%02x%02x' % tuple(int(round(255*(12.92*c if c <= .0031308 else 1.055*c**(1/2.4)-.055))) for c in np.clip(v, 0, 1))
existing = {}
for f in LE['existing_buildings']:                 # median height of what the lidar saw inside each recorded outline
    m = raster(f['c'], 1, WID, HEI) > 0; m = nd.binary_erosion(m, iterations=1) if m.sum() > 60 else m; i, j = np.nonzero(m)
    u, v = _utm(F['origin_lng']+(j+.5)/F['metres_per_deg_lng'], F['origin_lat']+(HEI-i-.5)/F['metres_per_deg_lat'])
    hh = nd.map_coordinates(chm, [L.y1-v-.5, u-L.x0-.5], order=0); med = float(np.median(hh)) if len(hh) else 0
    if med > 1.8: existing[f['p']['id']] = round(med, 1)
print('existing building heights', existing)
json.dump({'schema': 'bmr-nature/1', 'trees': {'file': 'trees.bin', 'count': len(A), 'stride': 8, 'kinds': ['oak', 'riparian', 'shrub'], 'by_kind': count,
    'basis': 'crowns measured in the USGS 2018 lidar point cloud: position, height and width; the species group is inferred from the 2008 vegetation record and height, not observed'},
  'ground': {'colour': 'ground.jpg', 'cover': 'cover.jpg', 'cell': cell, 'palette': {'dry': hexof(pal['dry grass']), 'brush': hexof((pal['brush']+pal['crown'])/2), 'rock': hexof(pal['bare'])}, 'basis': 'lidar cover, slope and Sentinel-2 greenness 2024; modelled colour, not a photograph'},
  'far': {'file': 'far.png', 'n': N, 'step': st, 'x0': float(xs[0]), 'ytop': float(ys[0]), 'zmax': 2200, 'basis': 'USGS 3DEP 1 arc-second'},
  'existing': existing, 'existing_basis': 'median lidar height inside the mapped outline; no building has been inspected',
  'attribution': 'Trees and ground: USGS 3DEP. Greenness: contains modified Copernicus Sentinel data 2024'}, open(P('twin/data/nature.json'), 'w'), indent=1)
