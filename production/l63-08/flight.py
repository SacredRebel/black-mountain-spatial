import moderngl as gl, numpy as np,sys,subprocess,io,math
from glb import read,Image
ctx=gl.create_standalone_context(backend='egl')
aid=sys.argv[-1];house='SG' in aid
a,b=read('models/'+aid+'/model.glb')
def view(i):
 v=a['bufferViews'][i];s=v.get('byteOffset',0);return b[s:s+v['byteLength']]
def acc(i):
 c=a['accessors'][i];return np.frombuffer(view(c['bufferView']),dtype={5126:'f',5125:'I',5123:'H',5121:'B'}[c['componentType']],offset=c.get('byteOffset',0)).reshape(c['count'],-1)
opaque=[];glass=[]
for n in a['nodes']:
 if 'mesh' not in n:continue
 for p in a['meshes'][n['mesh']]['primitives']:
  v=p['attributes'];m=a['materials'][p['material']]['name'];x=acc(v['POSITION'])+n.get('translation',[0,0,0])
  tag=1 if m=='glass' else 2 if m=='warm_light' else 3 if m=='water' else 0
  z=np.c_[x,acc(v['NORMAL']),acc(v['TEXCOORD_0']) if 'TEXCOORD_0' in v else np.zeros((len(x),2)),np.full(len(x),tag)]
  (glass if tag==1 else opaque).append(z[acc(p['indices']).ravel()])
opaque.append(np.array([[x,-.2,y,0,1,0,0,0,4] for x,y in [(-250,-250),(250,250),(250,-250),(-250,-250),(-250,250),(250,250)]]))
im=Image.open(io.BytesIO(view(a['images'][0]['bufferView']))).convert('RGB')
tex=ctx.texture(im.size,3,im.tobytes());tex.build_mipmaps();tex.use(0)
def unit(x):return x/np.linalg.norm(x)
def look(eye,target):
 z=unit(np.array(eye)-target);x=unit(np.cross([0,1,0],z));y=np.cross(z,x);M=np.eye(4);M[:3,:3]=[x,y,z];M[:3,3]=-M[:3,:3]@eye;return M
def uniform(p,n,M):p[n].write(M.T.copy().astype('f').tobytes())
light=np.array([-24,29,21]);L=np.diag([1/32,1/32,-1/60,1])@look(light,[0,0,0]);L[2,3]-=.72
pr=ctx.program(vertex_shader="""#version 330
in vec3 pos,nor;in vec2 uv;in float kind;uniform mat4 vp,light;
out vec3 P,N,S;out vec2 t;out float tag;
void main(){gl_Position=vp*vec4(pos,1);P=pos;N=nor;S=(light*vec4(pos,1)).xyz*.5+.5;t=uv;tag=kind;}
""",fragment_shader="""#version 330
in vec3 P,N,S;in vec2 t;in float tag;out vec4 color;uniform sampler2D pal;uniform sampler2DShadow depth;uniform vec3 eye;
void main(){
 vec3 n=normalize(N); vec3 v=normalize(eye-P);if(dot(n,v)<0)n=-n;
 vec3 al=texture(pal,t).rgb;
 if(tag>3.5)al=vec3(.58,.56,.395)+.027*sin(P.x*4+sin(P.z*5))+.033*cos(P.z*1.4+P.x);
 if(abs(tag-3.)<.1)al=vec3(.18,.63,.68)+.035*sin(P.x*17+sin(P.z*12));
 float vis=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)vis+=texture(depth,vec3(S.xy+vec2(i,j)/2048.,S.z-.00055))/9.;
 vec3 dir=normalize(vec3(-24,29,21));
 float diffuse=max(0.,dot(dir,n));
 float ao=.79+.21*smoothstep(0.,.8,P.y);
 vec3 c=al*(vec3(.67,.69,.735)+vec3(.60,.50,.38)*diffuse*vis+.1*n.y)*ao;
 c+=.09*pow(max(dot(n,normalize(v+dir)),0.),32.)*vis;
 c+=vec3(.13,.084,.032)*max(0.,1.-length(P.xz)/10.);
 if(abs(tag-2.)<.1)c=vec3(1.,.855,.52);
 c=mix(c,vec3(.83,.855,.85),smoothstep(32.,120.,length(eye-P)));
 color=abs(tag-1.)<.1?vec4(.40,.66,.73,.27+.35*pow(1.-abs(dot(v,n)),3.)):vec4(c,1.);
}""")
sp=ctx.program(vertex_shader="""#version 330
in vec3 pos;uniform mat4 light;void main(){gl_Position=light*vec4(pos,1);}""",fragment_shader="""#version 330
void main(){}""")
buffers=[ctx.buffer(np.vstack(data).astype('f').tobytes()) for data in [opaque,glass]]
va=[ctx.vertex_array(pr,[(buf,'3f 3f 2f 1f','pos','nor','uv','kind')]) for buf in buffers]
dep=ctx.depth_texture((2048,2048));dep.repeat_x=False;dep.repeat_y=False;sm=ctx.framebuffer(depth_attachment=dep);sm.use();sm.clear(depth=1);ctx.enable(gl.DEPTH_TEST)
uniform(sp,'light',L);ctx.vertex_array(sp,[(buffers[0],'3f 24x','pos')]).render()
dep.use(1);tex.use(0);pr['depth']=1;pr['pal']=0;uniform(pr,'light',L)
W,H=960,540;fb=ctx.simple_framebuffer((W,H));fb.use()
out=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','vflip','-c:v','libx264','-threads','1','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','L10/'+aid+'.mp4'],stdin=subprocess.PIPE)
for i in range(192):
 if i<72:
  f=i/71;ang=.55-.65*f;r=(39 if house else 55)-f*6
  eye=[r*math.sin(ang),(13 if house else 20)-f*6,r*math.cos(ang)];aim=[0,2.4,4];lens=1.8
 else:
  f=(i-72)/119;eye=[0,1.6,(12.6 if house else 18)*(1-f)+(2.25 if house else 3.1)*f];aim=[0,1.6+(.5 if house else 2.6)*f**3,-2];lens=1.05
 proj=np.array([[lens*H/W,0,0,0],[0,lens,0,0],[0,0,-1.0004,-.12],[0,0,-1,0]])
 uniform(pr,'vp',proj@look(eye,aim));pr['eye'].value=eye
 fb.clear(.75,.84,.91,1);ctx.disable(gl.BLEND);va[0].render();ctx.enable(gl.BLEND);va[1].render()
 out.stdin.write(fb.read(components=3,alignment=1))
out.stdin.close();assert out.wait()==0
