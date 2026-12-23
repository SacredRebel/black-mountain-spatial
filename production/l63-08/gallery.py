from pathlib import Path
import sys,os
from PIL import Image,ImageDraw,ImageFont
from landscape import names
import json
# Render a single review angle of each GLB using the same material/shadow pipeline as the film.
code=Path('flight.py').read_text().replace('opaque.append(np.array([[x,-.2','cloud=np.vstack(opaque)[:,:3];lo=cloud.min(0);hi=cloud.max(0);mid=(lo+hi)/2;size=np.linalg.norm(hi-lo);opaque.append(np.array([[x,min(-.04,lo[1]),').replace('lo[1]),,y','lo[1]),y').replace('for data in [opaque,glass]','for data in [opaque,glass] if data').replace('2048','768').replace('W,H=960,540','W,H=540,360')
code=code[:code.index('out=subprocess')] + '''
eye=mid+unit(np.array([.56,.56,1.]))*size*1.045
lens=2.22
proj=np.array([[lens*H/W,0,0,0],[0,lens,0,0],[0,0,-1.0002,-.026],[0,0,-1,0]])
uniform(pr,'vp',proj@look(eye,mid));pr['eye'].value=eye
fb.clear(.78,.84,.86,1);ctx.disable(gl.BLEND);va[0].render();ctx.enable(gl.BLEND)
if len(va)>1:va[1].render()
photo=Image.frombytes('RGB',(W,H),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
ctx.release()
'''
font='/usr/share/fonts/truetype/dejavu/DejaVuSans'
for cat,cols,num,title in [('L63',4,24,'Architecture'),('LS',5,50,'Landscape')]:
 sheet=Image.new('RGB',(cols*440+48,num//cols*340+123),'#f6f3eb');draw=ImageDraw.Draw(sheet)
 draw.text((34,25),'LEMURIA    /    '+title,fill='#194838',font=ImageFont.truetype(font+'-Bold.ttf',36))
 draw.text((35,74),'L63–08     •     CONCEPT REVIEW     /     LOCAL ORIGINS     /     VIEWS AT INDIVIDUAL SCALES',fill='#596361',font=ImageFont.truetype(font+'.ttf',16))
 for i,p in enumerate(sorted(Path('models').glob(cat+'*'))):
  sys.argv[-1]=p.name;env={};exec(code,env);im=env['photo'];x=34+i%cols*440;y=118+i//cols*340
  sheet.paste(im.resize((420,280),Image.Resampling.LANCZOS),(x,y))
  name=names[i] if cat=='LS' else json.load(open('spec/'+p.name+'.json'))['name']
  draw.text((x,y+290),p.name+'   /   '+name,fill='#143829',font=ImageFont.truetype(font+'-Bold.ttf',16))
  print(p.name,flush=True)
 sheet.save(title+'.jpg',quality=93)
