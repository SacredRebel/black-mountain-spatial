"""Download the L63 sources to $BMR_TMP (default /tmp/bmr). Nothing raw is committed.

- USGS 3DEP 1 m bare-earth lidar DEM, project CA_SoCal_Wildfires_B3_2018 (public domain), windowed from USGS's public bucket.
- Overture Maps transportation / buildings / base (OpenStreetMap ODbL, Microsoft ML footprints ODbL), filtered to the AOI box.
pip install rasterio pyarrow pyproj numpy
"""
import os
from urllib.parse import urlparse
import numpy as np, rasterio, pyarrow.dataset as ds, pyarrow.fs as pafs, pyarrow.parquet as pq
from rasterio.warp import transform_bounds
from rasterio.windows import Window
from common import CACHE, C, LIDAR, OVERTURE, UTM, pack

os.makedirs(CACHE, exist_ok=True)
bb = pack['aoi']['bbox']
b = transform_bounds('EPSG:4326', UTM, *bb, densify_pts=50)
x0, y0, x1, y1 = int(b[0])-30, int(b[1])-30, int(b[2])+31, int(b[3])+31
out = np.full((y1-y0, x1-x0), np.nan, 'f4')
url = '/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/{p}/TIFF/USGS_one_meter_{t}_{p}.tif'
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIRANGE='YES'):
    for t in ('x29y381', 'x29y382'):
        with rasterio.open(url.format(p=LIDAR, t=t)) as s:
            assert s.crs.to_epsg() == 26911 and s.res == (1, 1)
            L, B, R, T = [round(v) for v in s.bounds]; l, r, lo, hi = max(L, x0), min(R, x1), max(B, y0), min(T, y1)
            a = s.read(1, window=Window(l-L, T-hi, r-l, hi-lo)).astype('f4'); a[a < -500] = np.nan
            o = out[y1-hi:y1-lo, l-x0:r-x0]; m = np.isnan(o) & ~np.isnan(a); o[m] = a[m]
assert not np.isnan(out).any(), 'holes in the lidar window'
np.savez(C('dem1m.npz'), z=out, x0=x0, y1=y1); print('lidar', out.shape, out.min(), out.max())

px = urlparse(os.environ.get('HTTPS_PROXY') or '')
fs = pafs.S3FileSystem(anonymous=True, region='us-west-2', **({'proxy_options': {'scheme': px.scheme, 'host': px.hostname, 'port': px.port}} if px.hostname else {}))
f = lambda k: ds.field('bbox', k)
box = (f('xmin') < bb[2]) & (f('xmax') > bb[0]) & (f('ymin') < bb[3]) & (f('ymax') > bb[1])
for th, ty in (('transportation', 'segment'), ('buildings', 'building'), ('base', 'water'), ('base', 'infrastructure')):
    t = ds.dataset(f'overturemaps-us-west-2/release/{OVERTURE}/theme={th}/type={ty}/', filesystem=fs, format='parquet').to_table(filter=box)
    pq.write_table(t, C(f'ov_{ty}.parquet')); print(ty, t.num_rows)
