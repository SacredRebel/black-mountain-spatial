"""USGS 3DEP 5 m elevation export for the AOI (EPSG:3310, F32 GeoTIFF) -> /tmp/bmr/dem.npy + dem_meta.json.

The grid builder (land_layers.py) resamples this to the pack frame. Public domain source.
"""
import json, os, io, numpy as np, requests
from PIL import Image
from pyproj import Transformer
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.environ.get('BMR_TMP', '/tmp/bmr'); os.makedirs(OUT, exist_ok=True)
W, S, E, N = json.load(open(os.path.join(ROOT, 'pack.json')))['aoi']['bbox']
t = Transformer.from_crs('EPSG:4326', 'EPSG:3310', always_xy=True)
xs, ys = zip(*[t.transform(x, y) for x, y in [(W, S), (E, S), (E, N), (W, N)]])
x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys); RES = 5.0
Wpx, Hpx = int((x1-x0)/RES), int((y1-y0)/RES)
url = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
p = dict(bbox=f'{x0},{y0},{x1},{y1}', bboxSR=3310, imageSR=3310, size=f'{Wpx},{Hpx}', format='tiff', pixelType='F32', noData=-9999, interpolation='RSP_BilinearInterpolation', f='image')
r = requests.get(url, params=p, timeout=170); r.raise_for_status()
arr = np.asarray(Image.open(io.BytesIO(r.content)), dtype='float32'); arr = np.where(arr < -1000, np.nan, arr)
np.save(os.path.join(OUT, 'dem.npy'), arr)
json.dump({'x0': x0, 'y0': y1 - Hpx*RES, 'x1': x0 + Wpx*RES, 'y1': y1, 'res': RES, 'W': Wpx, 'H': Hpx, 'crs': 'EPSG:3310', 'row0': 'north'}, open(os.path.join(OUT, 'dem_meta.json'), 'w'))
print('dem', arr.shape, float(np.nanmin(arr)), float(np.nanmax(arr)))
