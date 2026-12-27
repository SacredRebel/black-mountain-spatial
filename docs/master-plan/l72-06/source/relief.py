# L83-02: one carved-stone picture and its normal map, a 2 x 2 atlas. python3 relief.py textures
# Cell 0 (top left) is a round plate, drawn with the formula of the Resonance floor in Mark's L71-01 generator.
# Cells 1 to 3 are the still lines of a square plate, cos(n x)cos(m y) + cos(m x)cos(n y). No sign of any living tradition.
import sys,numpy as np,cv2
o=sys.argv[1];C=512;S=2 # drawn at twice the size, then reduced
n=C*S;y,x=(np.mgrid[0:n,0:n]+.5)/n*2-1
def ridge(f,w): # raised where the plate stands still: flat top, sloped sides, the same width everywhere
    gy,gx=np.gradient(f,2/n);d=np.abs(f)/np.maximum(np.hypot(gx,gy),1.2);return np.clip((w-d)/(w*.55),0,1)
u,a=np.hypot(x,y),np.arctan2(x,-y)
rd=ridge(np.sin(u*13)*np.cos(a*6)+.35*np.cos(u*9),.034)*(u<.93)*np.clip((u-.10)/.02,0,1)
rd=np.maximum(rd,np.clip((.10-u)/.03,0,1))
cells=[np.where(u>.94,.55,rd)]
edge=np.maximum(np.abs(x),np.abs(y));rim=np.clip((edge-.93)/.03,0,1)
for p,q in ((2,4),(1,5),(3,5)):
    X,Y=(x+1)*np.pi/2,(y+1)*np.pi/2;cells.append(np.maximum(ridge(np.cos(p*X)*np.cos(q*Y)+np.cos(q*X)*np.cos(p*Y),.036),rim))
h=np.vstack([np.hstack(cells[:2]),np.hstack(cells[2:])]).astype('float32')
h=cv2.GaussianBlur(h,(0,0),2.2) # worn edges, about 2 mm on a 1.3 m panel
r=np.random.default_rng(83);N=h.shape[0];grain=lambda s:cv2.GaussianBlur(r.normal(size=(N,N)).astype('float32'),(0,0),s)
g=lambda s:(lambda q:q/q.std())(grain(s));tool=cv2.GaussianBlur(r.normal(size=(N,N)).astype('float32'),(0,0),sigmaX=9,sigmaY=1.3);tool/=tool.std()
H=h+.018*tool*(1-h)+.006*g(1.6) # tooth-chisel lines stay in the sunk ground; the raised faces are rubbed smooth
cav=np.clip(cv2.GaussianBlur(h,(0,0),16)-h,0,1) # dust and lichen where the cut is deep: no direction, so no baked shadow
base=np.array([0xe2,0xd6,0xbd],'float32')/255;v=(1+.025*g(40)+.02*g(3)-.42*cav-.10*(1-h))[...,None];col=base*v*np.dstack([np.ones_like(h),1-.03*cav,1-.10*cav])
k=H*26;dx=(np.roll(k,-1,1)-np.roll(k,1,1))/2;dy=(np.roll(k,-1,0)-np.roll(k,1,0))/2;l=np.sqrt(dx*dx+dy*dy+1);nm=np.dstack([-dx/l,dy/l,1/l])
small=lambda m:cv2.resize(m,(2*C,2*C),interpolation=cv2.INTER_AREA);nm=small(nm.astype('float32'));nm/=np.linalg.norm(nm,axis=2,keepdims=True)
w=lambda f,m,q:cv2.imwrite(f'{o}/{f}.jpg',(np.clip(m,0,1)*255+.5).astype('uint8')[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q])
w('relief',cv2.resize(small(col.astype('float32')),(C,C),interpolation=cv2.INTER_AREA),84) # colour changes slowly, so half the size is enough
w('relief_n',nm*.5+.5,70)
