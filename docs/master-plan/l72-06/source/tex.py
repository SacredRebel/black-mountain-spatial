# small tileable textures, generated from noise; metres per tile in brackets
import numpy as np,sys,os
from PIL import Image,ImageFilter
o=sys.argv[1];os.makedirs(o,exist_ok=True);N=512;R=np.random.default_rng(72)
def noise(fx,fy,s):
    r=np.random.default_rng(s);f=np.fft.fft2(r.normal(size=(N,N)));u=np.fft.fftfreq(N)[:,None]*N;v=np.fft.fftfreq(N)[None]*N
    m=np.exp(-((v/fx)**2+(u/fy)**2));a=np.fft.ifft2(f*m).real;return (a-a.mean())/a.std()
def save(n,c,h=None,q=80):
    Image.fromarray(np.clip(c*255,0,255).astype('uint8')).save(f'{o}/{n}.jpg',quality=q)
    if h is not None:
        k=h;dx=np.roll(k,-1,1)-np.roll(k,1,1);dy=np.roll(k,-1,0)-np.roll(k,1,0);z=np.ones_like(k);l=np.sqrt(dx*dx+dy*dy+1);Image.fromarray(((np.dstack([-dx/l,dy/l,z/l])*.5+.5)*255).astype('uint8')).resize((512,512)).save(f'{o}/{n}_n.jpg',quality=82)
col=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)])/255
y,x=np.mgrid[0:N,0:N]/N
def stone(n,c,a,rows,cols,j=.012,var=.05,seed=1):
    base=1+a*(.5*noise(4,4,seed)+.35*noise(16,16,seed+1)+.4*noise(90,90,seed+2));h=.25*noise(60,60,seed+3)+.25*noise(20,20,seed+4)
    if rows:
        ry=y*rows;r=np.floor(ry);cx=x*cols+.5*(r%2);cc=np.floor(cx)%cols;f=np.random.default_rng(seed).normal(size=(rows,cols));base*=1+var*f[r.astype(int)%rows,cc.astype(int)]
        d=np.minimum(np.minimum(ry%1,1-ry%1)/rows,np.minimum(cx%1,1-cx%1)/cols);g=np.clip(d/j,0,1);base*=.72+.28*g;h=h+3.2*g
    save(n,col(c)[None,None]*base[...,None],h)
stone('sandstone','#d3b68c',.035,4,2,.006,.045,1);stone('limestone','#e6dcc6',.025,0,0,seed=9);stone('paving','#d2c6ad',.03,4,4,.007,.05,20);stone('plaster','#e4d6bd',.018,0,0,seed=30);stone('dark','#4c4844',.06,0,0,seed=40);stone('roofstone','#c0a37c',.05,6,6,.01,.07,50)
s=noise(1.1,70,60);s2=noise(.8,22,61);b=1+.035*s+.045*s2+.05*noise(110,110,62)+.02*noise(5,5,64)
save('rammed',col('#c39367')[None,None]*b[...,None],.25*s+.5*noise(70,70,63)+.4*s2)
for n,c,sd in(('timber','#8a5a36',70),('timber2','#a97c50',75)):
    g=noise(2.2,48,sd)+.7*noise(1.2,110,sd+1);save(n,col(c)[None,None]*(1+.09*g+.05*noise(3,6,sd+2))[...,None],.5*g)
g=np.sin(2*np.pi*x*64)*np.sin(2*np.pi*y*64);save('felt',col('#a7ab98')[None,None]*(1+.05*g+.04*noise(60,60,80)+.03*noise(5,5,81))[...,None],.4*noise(90,90,82)+.3*g)
save('gravel',col('#c3b594')[None,None]*(1+.11*noise(46,46,90)+.06*noise(6,6,91))[...,None],1.3*noise(46,46,90))
r=y*8;f=(r%1);k=np.floor(r);c2=x*10+.5*(k%2);save('shingle',col('#8f7257')[None,None]*(.72+.3*f+.05*noise(3,50,95)*1)[...,None]*(1-.35*((c2%1)<.05))[...,None],2.5*f)
print(sum(os.path.getsize(o+'/'+q) for q in os.listdir(o)),len(os.listdir(o)))
