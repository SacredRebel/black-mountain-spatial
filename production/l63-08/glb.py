import json,struct,io
from PIL import Image
from pathlib import Path
def read(path):
 b=Path(path).read_bytes();n=int.from_bytes(b[12:16],'little');return json.loads(b[20:20+n]),b[28+n:]
def clean(path):
 a,data=read(path)
 if not a.get('textures') or 'L63-08' in a['asset']['generator']:return
 a['asset']['generator']+=' + L63-08'
 for m in a['materials']:
  m.pop('normalTexture',None)
  t=m.get('pbrMetallicRoughness',{}).get('baseColorTexture')
  if t:t['index']=0
 a['textures']=a['textures'][:1]
 assert len(a['images'])==1
 vi=a['images'][0]['bufferView'];b=bytearray()
 for i,v in enumerate(a['bufferViews']):
  start=v.get('byteOffset',0);chunk=data[start:start+v['byteLength']]
  if i==vi and ('LS' in path.parent.name or path.stem=='lod1'):
   im=Image.open(io.BytesIO(chunk));out=io.BytesIO();im.resize((512,256),Image.Resampling.LANCZOS).save(out,'JPEG',quality=85);chunk=out.getvalue()
  v['byteOffset']=len(b);v['byteLength']=len(chunk);b.extend(chunk);b.extend(bytes(-len(b)%4))
 a['buffers'][0]['byteLength']=len(b)
 j=json.dumps(a,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(b),len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
if __name__=='__main__':
 for path in Path('models').glob('*/*.glb'):
  if (path.parent/'collision.glb').exists():clean(path)
