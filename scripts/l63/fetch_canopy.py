"""Highest lidar return above bare ground, 1 m cells, for the whole map. Writes $BMR_TMP/canopy1m.npz; nothing raw is committed.

Source: USGS 3DEP point cloud of the same 2018 survey as the ground (public domain), from USGS's public Entwine bucket.
Run fetch_sources.py first. pip install "laspy[lazrs]" numpy pyproj scipy
"""
import io, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np, laspy
from pyproj import Transformer
from common import C, F, UTM, Lidar

ROOT = 'https://usgs-lidar-public.s3.amazonaws.com/USGS_LPC_CA_SoCal_Wildfires_B3_2018_LAS_2019/'
SPACING = float(os.environ.get('BMR_SPACING', '.6'))   # finest octree level used, metres between points
def get(p):
    for k in range(5):
        try: return urllib.request.urlopen(ROOT+p, timeout=60).read()
        except Exception:
            if k == 4: raise
            time.sleep(2**k)

ept = json.loads(get('ept.json')); B = ept['bounds']; side = B[3]-B[0]
L = Lidar(); H, W = L.z.shape
to_m = Transformer.from_crs(UTM, 'EPSG:3857', always_xy=True).transform
e = np.array([to_m(x, y) for x in (L.x0, L.x0+W/2, L.x0+W) for y in (L.y1-H, L.y1-H/2, L.y1)])
box = (e[:, 0].min(), e[:, 1].min(), e[:, 0].max(), e[:, 1].max())
def nodes():
    out, todo = [], ['0-0-0-0']; seen = set()
    with ThreadPoolExecutor(32) as ex:
        while todo:
            nxt = []
            for h in ex.map(lambda k: json.loads(get(f'ept-hierarchy/{k}.json')), todo):
                for k, n in h.items():
                    d, x, y, _ = map(int, k.split('-')); s = side/2**d
                    if B[0]+x*s > box[2] or B[0]+(x+1)*s < box[0] or B[1]+y*s > box[3] or B[1]+(y+1)*s < box[1]: continue
                    if side/ept['span']/2**d < SPACING*.6: continue
                    if n == -1:
                        if k not in seen: seen.add(k); nxt.append(k)
                    elif n > 0: out.append((k, n))
            todo = nxt
    return dict(out)

def one(k):
    p = laspy.read(io.BytesIO(get(f'ept-data/{k}.laz')))
    x, y, z = np.asarray(p.x), np.asarray(p.y), np.asarray(p.z, 'f4'); c = np.asarray(p.classification)
    m = (x > box[0]) & (x < box[2]) & (y > box[1]) & (y < box[3]) & ~np.isin(c, (7, 18))
    if not m.any(): return None
    X, Y = Transformer.from_crs('EPSG:3857', UTM, always_xy=True).transform(x[m], y[m])
    r, q = np.floor(L.y1-Y).astype(int), np.floor(X-L.x0).astype(int); ok = (r >= 0) & (q >= 0) & (r < H) & (q < W)
    r, q, z, c = r[ok], q[ok], z[m][ok], c[m][ok]; h = z-L.z[r, q]; i = r*W+q
    return i.astype('i4'), h.astype('f4'), c

if __name__ == '__main__':
    N = nodes(); print('nodes', len(N), 'points', sum(N.values()), 'classes known: 2 ground, 6 building', flush=True)
    if '--plan' in sys.argv: raise SystemExit
    top = np.full(H*W, -1, 'f4'); hits = np.zeros(H*W, 'u2'); above = np.zeros(H*W, 'u2'); hist = np.zeros(256, int); t0 = time.time()
    with ProcessPoolExecutor(8) as ex:
        for n, r in enumerate(ex.map(one, sorted(N), chunksize=4)):
            if n % 200 == 0: print(n, round(time.time()-t0), flush=True)
            if r is None: continue
            i, h, c = r; hist += np.bincount(c, minlength=256); np.add.at(hits, i, 1)
            g = (h < 45) & (h > -2) & (c != 6); np.maximum.at(top, i[g], h[g]); np.add.at(above, i[g & (h > 1.2)], 1)
    np.savez_compressed(C('canopy1m.npz'), top=top.reshape(H, W), hits=hits.reshape(H, W), above=above.reshape(H, W), x0=L.x0, y1=L.y1)
    print('cells hit %.1f %%' % (100*(hits > 0).mean()), 'classes', {int(k): int(hist[k]) for k in np.nonzero(hist)[0]})
