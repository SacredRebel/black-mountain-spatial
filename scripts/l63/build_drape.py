"""twin/data/drape.jpg with its shading taken from the 1 m lidar.

Runs scripts/build_twin.py unchanged except for the one line that feeds the drape's hillshade, in a scratch copy, and keeps only
the picture. Every other output of that run is thrown away, so no building, road, route or scenario can move.
"""
import os, shutil, subprocess, sys, tempfile
import numpy as np
from common import P, Lidar
tmp = tempfile.mkdtemp(prefix='bmr-drape-'); work = os.path.join(tmp, 'pack')
shutil.copytree(P(), work, ignore=shutil.ignore_patterns('.git', 'docs', 'terrain', 'regions'))
src = open(P('scripts/build_twin.py'), encoding='utf-8').read()
old = 'Image.fromarray(dem5.astype(np.float32), mode=\'F\')'
assert src.count(old) == 1, 'build_twin.py changed: check the drape line'
W, H = 1251, 935                                   # the 5 m grid the drape expects, cell centres, north row first
i, j = np.mgrid[0:H, 0:W]; x = np.minimum(2.5+j*5, 6254); y = np.maximum((H-.5)*5-i*5, 1)
np.save(os.path.join(tmp, 'z.npy'), Lidar().at(x, y, 5).astype('f4'))
open(os.path.join(work, 'scripts/build_twin.py'), 'w', encoding='utf-8').write(src.replace(old, f"Image.fromarray(np.load({os.path.join(tmp, 'z.npy')!r}), mode='F')"))
subprocess.run([sys.executable, 'scripts/build_twin.py'], cwd=work, check=True, stdout=subprocess.DEVNULL)
shutil.copy(os.path.join(work, 'twin/data/drape.jpg'), P('twin/data/drape.jpg')); 
if '--keep' in sys.argv: print(work)
else: shutil.rmtree(tmp)
