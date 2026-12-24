"""Rebuilds only the 2 m ground squares, half a metre back to where the lidar has them (see Lidar.at in scripts/l63/common.py).

The 5 m squares were right. The 10 m and 20 m far grids carry the same half metre; at that distance it cannot be seen, and the heights
in twin.json are read from them, so they are left for the next full run of scripts/l63/build_ground.py. Nothing on the ground is moved.

  BMR_TMP=<cache with dem1m.npz> python scripts/l70/rebuild_close_ground.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'l63'))
import numpy as np
from PIL import Image
from common import P, Lidar, read, write

D, R, Q, cell, total = Lidar(), read('twin/data/regions.json'), .02, 2, 0
for e in R['regions']:
    i, j = np.mgrid[0:e['h']//cell+3, 0:e['w']//cell+3]; g = D.at(e['x']+(j-1)*cell, e['y']+e['h']-(i-1)*cell, cell)
    z0 = float(np.floor(g.min()*10)/10); v = np.round((g-z0)/Q).astype(int); assert v.max() < 65536; e['z']['2'] = z0
    f = P('twin/data/regions/2', e['id']+'.png'); Image.fromarray(np.dstack([v >> 8, v & 255, np.zeros_like(v)]).astype('uint8')).save(f, 'PNG', optimize=True); total += os.path.getsize(f)
R['bytes']['2'] = total; write('twin/data/regions.json', R); print(len(R['regions']), 'squares', total, 'bytes')
