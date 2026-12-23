from kit_l63 import *
from PIL import Image
g=np.random.default_rng(6308)
N=256
A=np.zeros((4*N,8*N,3),np.uint8)
y,x=np.indices((N,N))
for i,(name,m) in enumerate(MATERIALS.items()):
 t=g.normal(0,.035,x.shape)
 if name in ['oak_floor','cedar','glulam','bark']:
  t+=.07*np.sin(.7*y+3*np.sin(x/45+y/14))+.10*np.cos((y//32)*4)-.32*(y%32==0)-.16*((x+y//32*73)%178==0)
 if name=='rammed_earth': t+=.1*np.sin(y*.3+.3*np.sin(x/40))+.07*np.sin(y*.6)+.06*g.normal(size=(N,1))
 if name in ['limestone','terracotta','travertine']:t-=.23*((y%40<2)|((x+40*(y//40))%80<2))
 if name in ['zinc','copper']: t-=.25*(x%24<2)
 if 'leaf' in name or name in ['sedum','meadow','gravel']:t+=g.normal(0,.15,x.shape)
 a=i%8*N;b=(3-i//8)*N
 A[b:b+N,a:a+N]=np.clip(255*np.array(m['base'])*(1+t[:,:,None]),0,255)
Image.fromarray(A).save('palette.jpg',quality=86,subsampling=0)
