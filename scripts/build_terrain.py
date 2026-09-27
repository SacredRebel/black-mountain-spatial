
"""Bake terrarium terrain tiles (z13-z16) for the Black Mountain AOI from USGS 3DEP.

Each zoom is one exportImage request in EPSG:3857 sized to whole tiles, so the tiles are
USGS's own resampling and align exactly with the Web Mercator grid the world walks on.
Writes terrain/{z}/{x}/{y}.png + terrain/index.json. Public-domain source (USGS 3DEP).
"""
import json, math, os, sys, time, io
import numpy as np, requests
from PIL import Image
B = '/tmp/bmr/'; OUT = B + 'pack/terrain/'
fr = json.load(open(B+'frame.json')); W, S, E, N = fr['aoi']['bbox']
URL = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
R = 6378137.0
def lnglat_to_merc(lng, lat):
    return R*math.radians(lng), R*math.log(math.tan(math.pi/4 + math.radians(lat)/2))
def tile_of(lng, lat, z):
    n = 2**z; x = (lng+180)/360*n
    y = (1 - math.log(math.tan(math.radians(lat)) + 1/math.cos(math.radians(lat)))/math.pi)/2*n
    return int(x), int(y)
def tile_bounds_merc(x, y, z):
    n = 2**z; size = 2*math.pi*R/n
    return (-math.pi*R + x*size, math.pi*R - (y+1)*size, -math.pi*R + (x+1)*size, math.pi*R - y*size)
def terrarium(z):
    v = (z + 32768.0).astype('float32'); out = np.empty(v.shape + (3,), dtype='uint8')
    fl = np.floor(v); out[..., 0] = np.floor(fl/256.0).astype('uint8'); out[..., 1] = (fl - np.floor(fl/256.0)*256.0).astype('uint8')
    out[..., 2] = np.floor((v - fl)*256.0).clip(0, 255).astype('uint8'); del v, fl
    return out
index = {'schema': 1, 'note': 'USGS 3DEP elevation for the Black Mountain AOI, terrarium-encoded, baked from exportImage in EPSG:3857 one zoom at a time so tiles align with the Web Mercator grid.',
         'source': 'USGS 3DEP ImageServer (exportImage, F32 GeoTIFF, bboxSR/imageSR 3857)', 'encoding': 'terrarium', 'tileSize': 256, 'generated': time.strftime('%Y-%m-%d'),
         'minzoom': 13, 'maxzoom': 16, 'areas': [{'pid': 'black-mountain', 'bbox': [W, S, E, N], 'tiles': 0}]}
total = 0
ZOOMS = [int(a) for a in sys.argv[1:]] or list(range(13, 17))
MAXW = 5   # tiles per request column-chunk; the USGS server fails above ~2048 px wide
jobs = []
for z in ZOOMS:
    X0, Y0 = tile_of(W, N, z); X1, Y1 = tile_of(E, S, z)
    for cx0 in range(X0, X1+1, MAXW):
        jobs.append((z, cx0, min(cx0+MAXW-1, X1), Y0, Y1))
for (z, x0, x1, y0, y1) in jobs:
    nx, ny = x1-x0+1, y1-y0+1
    bx0, by0, _, _ = tile_bounds_merc(x0, y1, z); _, _, bx1, by1 = tile_bounds_merc(x1, y0, z)
    size = (nx*256, ny*256)
    print(f'z{z}: tiles x{x0}-{x1} y{y0}-{y1} -> {nx}x{ny} = {nx*ny} tiles, image {size}', flush=True)
    p = dict(bbox=f'{bx0},{by0},{bx1},{by1}', bboxSR=3857, imageSR=3857, size=f'{size[0]},{size[1]}', format='tiff', pixelType='F32', noData=-9999, interpolation='RSP_BilinearInterpolation', f='image')
    for attempt in range(3):
        try:
            r = requests.get(URL, params=p, timeout=170); r.raise_for_status(); break
        except Exception as ex:
            print('retry', attempt, ex, flush=True); time.sleep(5)
    im = Image.open(io.BytesIO(r.content)); arr = np.asarray(im, dtype='float32')
    print('  got', arr.shape, float(np.nanmin(arr)), float(np.nanmax(arr)), flush=True)
    arr = np.where(arr < -1000, np.nan, arr)
    # fill nodata with nearest valid via simple iterative dilation (rare at edges)
    if np.isnan(arr).any():
        from scipy import ndimage
        mask = np.isnan(arr); idx = ndimage.distance_transform_edt(mask, return_distances=False, return_indices=True); arr = arr[tuple(idx)]
    rgb = terrarium(arr); del arr
    for j in range(ny):
        for i in range(nx):
            tx, ty = x0+i, y0+j; d = f'{OUT}{z}/{tx}/'; os.makedirs(d, exist_ok=True)
            Image.fromarray(rgb[j*256:(j+1)*256, i*256:(i+1)*256]).save(f'{d}{ty}.png', optimize=True); total += 1
    del rgb, im, r
    print(f'  wrote z{z}', flush=True)
index['areas'][0]['tiles'] = sum(len(fs) for _, _, fs in os.walk(OUT)) - 1
os.makedirs(OUT, exist_ok=True); json.dump(index, open(OUT+'index.json','w'), indent=1)
print('DONE tiles', total, flush=True)
