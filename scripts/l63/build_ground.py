"""Continuous ground for the whole AOI from the 1 m lidar: corrected base grids plus a streamed region pyramid.

Why the base is rebaked: the 2026-12-06 twin grids sit about 6 m off the source lidar (4.6 m east, 3.9 m south) and their outer
~200 m band is edge fill, not ground. The pack's own Web Mercator tiles agree with the lidar, so the twin grids were wrong.
Grid positions, sizes and encoding are unchanged; only the heights are corrected. No building, pad, road or site is moved.

Regions: 500 m squares from the pack-frame origin. Level 1 = 5 m cells, level 2 = 2 m cells. Each tile carries one extra cell
on every side for seamless normals. PNG RGB, north row first: z = z0 + (R*256 + G) * 0.02.
"""
import io, json, os, re, shutil, subprocess
import numpy as np
from PIL import Image
from common import F, LIDAR, P, Lidar, read, write

D = Lidar(); twin_path = P('twin/data/twin.json'); raw = open(twin_path, encoding='utf-8').read(); T = json.loads(raw); t = T['terrain']
BEFORE = '92831d8'   # main before L63: the grids being corrected, read from history so a second run reports the same comparison
def git(path): return subprocess.run(['git', '-C', P(), 'show', f'{BEFORE}:{path}'], check=True, capture_output=True).stdout
t0 = json.loads(git('twin/data/twin.json'))['terrain']
def old(name):
    a = np.asarray(Image.open(io.BytesIO(git('twin/data/'+name)))).astype(int); return t0['zmin'] + (a[..., 0]*256+a[..., 1])/65535*(t0['zmax']-t0['zmin'])
def png(v):
    b = io.BytesIO(); Image.fromarray(np.dstack([v >> 8, v & 255, np.zeros_like(v)]).astype('uint8')).save(b, 'PNG', optimize=True); return b.getvalue()

# base grids -------------------------------------------------------------------------------------------------
grids = {}
for name, nx, ny, x0, yt, st in ((t['file10'], t['nx'], t['ny'], t['x0'], t['ytop'], t['step']), (t['file20'], t['nx20'], t['ny20'], t['x020'], t['ytop20'], t['step20'])):
    i, j = np.mgrid[0:ny, 0:nx]; grids[name] = (D.at(x0+j*st, yt-i*st, st), old(name))
zmin = float(np.floor(min(g.min() for g, _ in grids.values())*1000)/1000); zmax = float(np.ceil(max(g.max() for g, _ in grids.values())*1000)/1000)
report = {}
for name, (g, o) in grids.items():
    e = o-g; report[name] = dict(before_rms_m=round(float(np.sqrt((e**2).mean())), 2), before_max_m=round(float(abs(e).max()), 1))
    open(P('twin/data', name), 'wb').write(png(np.round((g-zmin)/(zmax-zmin)*65535).astype(int)))
for k, v in (('zmin', zmin), ('zmax', zmax)): raw, n = re.subn(rf'("{k}": ?){re.escape(str(t[k]))}', rf'\g<1>{v}', raw, count=1); assert n == 1
open(twin_path, 'w', encoding='utf-8', newline='\n').write(raw)

# region pyramid ---------------------------------------------------------------------------------------------
SIZE, W, H, Q = 500, 6250, 4670, .02
out = P('twin/data/regions'); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
cols, rows = int(np.ceil(W/SIZE)), int(np.ceil(H/SIZE)); regions = []; total = {1: 0, 2: 0}
for r in range(rows):
    for c in range(cols):
        x0, y0 = c*SIZE, r*SIZE; w, h = min(SIZE, W-x0), min(SIZE, H-y0); e = dict(id=f'r{c:02d}{r:02d}', c=c, r=r, x=x0, y=y0, w=w, h=h, z={})
        for lv, cell in ((1, 5), (2, 2)):
            nx, ny = w//cell+3, h//cell+3; i, j = np.mgrid[0:ny, 0:nx]
            g = D.at(x0+(j-1)*cell, y0+h-(i-1)*cell, cell); z0 = float(np.floor(g.min()*10)/10); v = np.round((g-z0)/Q).astype(int); assert v.max() < 65536
            b = png(v); os.makedirs(os.path.join(out, str(lv)), exist_ok=True); open(os.path.join(out, str(lv), e['id']+'.png'), 'wb').write(b); total[lv] += len(b); e['z'][lv] = z0
        regions.append(e)
write('twin/data/regions.json', dict(schema='bm-ground-regions/1', property=T['id'], authority='derived', evidence='measured', units='m, NAVD88',
    source=f'USGS 3DEP 1 m bare-earth lidar DEM, {LIDAR} (public domain)', generator='scripts/l63/build_ground.py', size=SIZE, extent=[W, H], cols=cols, rows=rows,
    levels={'1': 5, '2': 2}, quantum=Q, path='regions/{level}/{id}.png', bytes={str(k): v for k, v in total.items()}, correction=report, regions=regions))
print(report, zmin, zmax, len(regions), 'regions', total)

# pads against the corrected ground: reported, never adjusted
low = []
for b in T['buildings']:
    u, v = np.meshgrid(np.linspace(-b['w']/2, b['w']/2, 15), np.linspace(-b['d']/2, b['d']/2, 15)); c, s = np.cos(b['rot']), np.sin(b['rot'])
    g = D.at(b['x']+u*c-v*s, b['y']+u*s+v*c, 2); top = float(g.max())
    if not b['ground'] and top-b['pad_z'] > .1: low.append((b['id'], b['type'], round(top-b['pad_z'], 2)))
print('pads below the highest ground under the footprint:', low)
