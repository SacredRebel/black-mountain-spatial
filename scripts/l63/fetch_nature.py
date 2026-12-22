"""Inputs for the natural ground: wide-area heights and vegetation greenness. Writes to $BMR_TMP; nothing raw is committed.

- USGS 3DEP 1 arc-second DEM (public domain): the mountains around the ranch.
- Copernicus Sentinel-2 L2A, two clear days (spring, late summer): red, near-infrared and short-wave bands, used only as
  numbers (greenness, bareness and an average colour per vegetation class). No picture is kept.
pip install rasterio pyproj numpy
"""
import json, re, urllib.request
import numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from common import C, UTM, Lidar

L = Lidar(); H, W = L.z.shape
env = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIRANGE='YES', AWS_NO_SIGN_REQUEST='YES')
with rasterio.Env(**env):
    N, cell = 480, 90                                   # 43 km square centred on the map
    cx, cy = L.x0+W/2, L.y1-H/2; tr = from_origin(cx-N*cell/2, cy+N*cell/2, cell, cell); far = np.full((N, N), np.nan, 'f4')
    for t in ('n35w120', 'n35w119'):
        with rasterio.open(f'/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/{t}/USGS_1_{t}.tif') as s:
            a = np.full((N, N), np.nan, 'f4'); reproject(rasterio.band(s, 1), a, dst_transform=tr, dst_crs=UTM, dst_nodata=np.nan, resampling=Resampling.average)
            far = np.where(np.isnan(far), a, far)
    far = np.nan_to_num(far, nan=0.); np.savez(C('far.npz'), z=far, x0=cx-N*cell/2, y1=cy+N*cell/2, cell=cell); print('far', far.min(), far.max())

    base = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/'
    def best(year, months):
        out = []
        for m in months:
            s = urllib.request.urlopen(f'{base}?list-type=2&delimiter=/&prefix=sentinel-s2-l2a-cogs/11/S/KU/{year}/{m}/', timeout=30).read().decode()
            for p in re.findall('<Prefix>([^<]*L2A/)</Prefix>', s):
                j = json.load(urllib.request.urlopen(base+p+p.split('/')[-2]+'.json', timeout=30)); out.append((j['properties'].get('eo:cloud_cover', 99), p))
        return sorted(out)
    res = {}
    for name, months in (('spring', (3, 4)), ('dry', (8, 9))):
        for cloud, p in best(2024, months)[:6]:
            w = lambda b: rasterio.open('/vsicurl/'+base+p+b+'.tif')
            bb = (L.x0, L.y1-H, L.x0+W, L.y1); shape = (H//10, W//10)
            def rd(b):
                with w(b) as s: return s.read(1, window=from_bounds(*bb, s.transform), out_shape=shape, boundless=True, fill_value=0, resampling=Resampling.bilinear).astype('f4')
            scl = rd('SCL')
            if np.isin(np.round(scl), (0, 1, 3, 8, 9, 10)).mean() > .01: continue
            res.update({f'{name}_{b}': rd(b) for b in ('B02', 'B03', 'B04', 'B08', 'B11')}); print(name, p, cloud); break
    np.savez(C('s2.npz'), **res)
