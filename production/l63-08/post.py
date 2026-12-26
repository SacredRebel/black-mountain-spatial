import oidn as o, numpy as np
from PIL import Image
from pathlib import Path
dev=o.NewDevice();o.CommitDevice(dev)
for p in [*Path('L10').glob('*-cycles.png'),*Path('L10').glob('*-hall.png')]:
 dst=Path(str(p).replace('-cycles','-final').replace('-hall.png','-hall-final.png'))
 if dst.exists():continue
 a=np.asarray(Image.open(p).convert('RGB'),dtype='f')/255
 b=np.empty_like(a)
 f=o.NewFilter(dev,'RT')
 for n,t in [('color',a),('output',b)]:o.SetSharedFilterImage(f,n,t,o.FORMAT_FLOAT3,t.shape[1],t.shape[0])
 o.CommitFilter(f);o.ExecuteFilter(f);print(o.GetDeviceError(dev));o.ReleaseFilter(f)
 Image.fromarray(np.uint8(np.clip(b,0,1)*255)).save(dst)
o.ReleaseDevice(dev)
