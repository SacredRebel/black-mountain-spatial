"""Shared helpers for the L63 generators: pack frame, lidar sampling, cache folder. Nothing here writes to the pack."""
import json, os
import numpy as np
import shapely
from pyproj import Transformer
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.environ.get('BMR_TMP', '/tmp/bmr')
ACRE = 4046.8564224
LIDAR = 'CA_SoCal_Wildfires_B3_2018'
OVERTURE = '2026-12-16.0'
UTM = 'EPSG:26911'   # NAD83 / UTM 11N, the lidar product's own grid; heights NAVD88 metres
P = lambda *a: os.path.join(ROOT, *a)
C = lambda *a: os.path.join(CACHE, *a)
pack = json.load(open(P('pack.json'), encoding='utf-8'))
F = pack['frame']
_utm = Transformer.from_crs('EPSG:4326', UTM, always_xy=True).transform

def read(name): return json.load(open(P(name), encoding='utf-8'))
def write(name, obj):
    with open(P(name), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(',', ':')); fh.write('\n')
def ll2utm(g): return shapely.transform(g, lambda a: np.c_[_utm(a[:, 0], a[:, 1])])
def ll2pack(g): return shapely.transform(g, lambda a: np.c_[(a[:, 0]-F['origin_lng'])*F['metres_per_deg_lng'], (a[:, 1]-F['origin_lat'])*F['metres_per_deg_lat']])
def pack2ll(g): return shapely.transform(g, lambda a: np.c_[F['origin_lng']+a[:, 0]/F['metres_per_deg_lng'], F['origin_lat']+a[:, 1]/F['metres_per_deg_lat']])

class Lidar:
    """1 m bare-earth DEM window. Pixel centres sit at half metres: hence the -0.5 (the 5 m grids of 2026-09 missed it)."""
    def __init__(self):
        z = np.load(C('dem1m.npz')); self.z, self.x0, self.y1 = z['z'], int(z['x0']), int(z['y1'])
        self._s = {}
    def smooth(self, cell):
        """Box mean over one output cell, so a coarser grid carries the ground and not single-pixel noise."""
        k = max(1, int(round(cell)))
        if k not in self._s: self._s[k] = self.z if k == 1 else ndimage.uniform_filter(self.z, k, mode='nearest')
        return self._s[k]
    def at(self, x, y, cell=1):
        """Heights at pack-frame metres."""
        X, Y = _utm(F['origin_lng']+np.asarray(x, float)/F['metres_per_deg_lng'], F['origin_lat']+np.asarray(y, float)/F['metres_per_deg_lat'])
        r, c = self.y1-Y-.5, X-self.x0-.5
        if int(round(cell)) % 2 == 0: r, c = r+.5, c+.5   # an even window of pixels is centred between two of them
        if r.min() < 0 or c.min() < 0 or r.max() > self.z.shape[0]-1 or c.max() > self.z.shape[1]-1: raise ValueError('outside the lidar window')
        return ndimage.map_coordinates(self.smooth(cell), [r, c], order=1)
