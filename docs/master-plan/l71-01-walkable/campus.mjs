// L71-01 v0.2. Original procedural architecture; local metres Y-up. No site placement or medical claims.
function buildCampus(){
 const shapes=[],solid=[],rooms=[],seats=[],pi=Math.PI;
 const mats={sand:'#c4a47c',ivory:'#e6d4b7',dark:'#8e7154',bronze:'#ae7e35',wood:'#70442b',water:'#438f97',grass:'#667b46',leaf:'#465e35',leaf2:'#839452',earth:'#a98a65',glass:'#9ab8ac',glow:'#ffc06a',cloth:'#ae9578',night:'#444b70'};
 const add=(kind,mat,p,size,rot=[0,0,0],extra={})=>{shapes.push({kind,mat,p,size,rot,...extra});};
 const box=(mat,x,y,z,w,h,d,yaw=0,block=false,pitch=0)=>{add('box',mat,[x,y,z],[w,h,d],[pitch,yaw,0]);if(block)solid.push({x,z,w,d,yaw,min:y-h/2,max:y+h/2});};
 const cyl=(mat,x,y,z,rt,rb,h,n=24,block=false)=>{add('cyl',mat,[x,y,z],[rt,rb,h,n]);if(block)solid.push({x,z,w:rb*2,d:rb*2,yaw:0,min:y-h/2,max:y+h/2});};
 const line=(mat,a,b,w,h,block=false)=>{let dx=b[0]-a[0],dz=b[2]-a[2];box(mat,(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,Math.hypot(dx,dz),h,w,Math.atan2(-dz,dx),block);};
 const rod=(mat,a,b,r)=>add('rod',mat,a,[r],undefined,{b});
 const ring=(mat,x,y,z,r,w,n=48)=>{for(let i=0;i<n;i++){let a=2*pi*i/n,b=2*pi*(i+1)/n;line(mat,[x+r*Math.cos(a),y,z+r*Math.sin(a)],[x+r*Math.cos(b),y,z+r*Math.sin(b)],w,.035);}};
 const angle=(a,b)=>Math.abs(Math.atan2(Math.sin(a-b),Math.cos(a-b)));
 const column=(x,z,y,h,scale=1)=>{cyl('dark',x,y+.11,z,.56*scale,.63*scale,.22,8,true);cyl('ivory',x,y+.31,z,.47*scale,.55*scale,.18,12);cyl('sand',x,y+h/2,z,.31*scale,.35*scale,h-.65,16,true);for(let i=0;i<8;i++){let a=i*pi/4;cyl('ivory',x+Math.cos(a)*.31*scale,y+h/2,z+Math.sin(a)*.31*scale,.035*scale,.042*scale,h-.8,6);}cyl('bronze',x,y+h-.26,z,.48*scale,.32*scale,.24,16);box('ivory',x,y+h-.1,z,1.1*scale,.2,1.1*scale);};
 const shell=(mat,x,z,y,profile)=>add('shell',mat,[x,y,z],[1],undefined,{profile});
 function pavilion(id,name,x,z,r,h,y,doors,open=false){
  rooms.push({id,name,x,z,y,r:r-2});
  cyl('ivory',x,y-.075,z,r,r,.15,64);
  for(let k=0;k<3;k++)ring(k===1?'bronze':'dark',x,y+.026+k*.003,z,r*(.36+k*.17),.065,64);
  for(let i=0;i<16;i++){const a=i*pi/8;line('bronze',[x+Math.cos(a)*r*.2,y+.031,z+Math.sin(a)*r*.2],[x+Math.cos(a)*r*.7,y+.031,z+Math.sin(a)*r*.7],.035,.018);}
  const n=32,wr=r-1.3,cr=r-.55;
  for(let i=0;i<n;i++){
   let a=i*2*pi/n,b=(i+1)*2*pi/n,mid=(a+b)/2,door=doors.some(d=>angle(mid,d)<.28),pillar=doors.some(d=>angle(a,d)<.24);
   const pt=(t,yy,rr=wr)=>[x+rr*Math.cos(t),y+yy,z+rr*Math.sin(t)];
   if(i%2===0&&!pillar)column(x+cr*Math.cos(a),z+cr*Math.sin(a),y,h,.78);
   if(!open&&!door){
    line('sand',pt(a,.48),pt(b,.48),.44,.96,true);
    line('ivory',pt(a,h-.36),pt(b,h-.36),.55,.72,true);
    line('sand',pt(a,(h+.96)/2),pt(b,(h+.96)/2),.12,h-.96-.72,true); // solid backing with applied lattice relief
    for(let j=1;j<=3;j++){let t=a+(b-a)*j/4;rod('ivory',pt(t,1.03),pt(t,h-.76),.043);}
    for(let k=0;k<3;k++){let lo=1.1+k*(h-2)/3,hi=lo+(h-2)/3;rod('bronze',pt(a,lo,wr-.1),pt(b,hi,wr-.1),.04);rod('bronze',pt(b,lo,wr-.1),pt(a,hi,wr-.1),.04);}
   }
   line('ivory',pt(a,h-.03,r),pt(b,h-.03,r),1,.22);
  }
  // hollow tiered outer roof, visible timber ribs and open oculus
  shell('sand',x,z,y+h,[[r+.45,0],[r+.45,.26],[r*.88,.53],[r*.83,.53],[r*.82,.85],[r*.68,h*.23],[r*.65,h*.23+.25],[r*.52,h*.34],[r*.49,h*.34+.22],[r*.34,h*.44],[r*.30,h*.44+.16],[r*.13,h*.54]]);
  for(let i=0;i<24;i++){let a=i*pi/12;const p=(rr,yy)=>[x+rr*Math.cos(a),y+h+yy,z+rr*Math.sin(a)];rod('wood',p(r*.94,.1),p(r*.66,h*.19),.105);rod('wood',p(r*.66,h*.19),p(r*.35,h*.4),.105);rod('wood',p(r*.35,h*.4),p(r*.13,h*.53),.09);}
  cyl('bronze',x,y+h*1.54+.13,z,r*.15,r*.18,.26,32);
  // seating arc leaves radial access clear; meditation seats are surface anchors, not collision obstacles.
  for(let i=0;i<12;i++){let a=i*pi/6+pi/12;if(doors.some(d=>angle(a,d)<.38))continue;let px=x+r*.56*Math.cos(a),pz=z+r*.56*Math.sin(a);cyl('cloth',px,y+.10,pz,.46,.49,.2,16);seats.push({id:id+'-'+i,room:id,x:px,y,z:pz});}
  if(id==='grand'||id==='resonance'){let gx=x,gz=z-r*.24;rod('wood',[gx-1.15,y,gz],[gx-1.15,y+2.9,gz],.08);rod('wood',[gx+1.15,y,gz],[gx+1.15,y+2.9,gz],.08);rod('wood',[gx-1.15,y+2.9,gz],[gx+1.15,y+2.9,gz],.08);add('gong','bronze',[gx,y+1.75,gz],[.88,.09]);for(let k=0;k<5;k++)cyl('bronze',gx-1.8+k*.9,y+.19,gz+1.7,.32,.23,.27,24);}
  if(id==='celestial'||id==='observatory'){for(let i=0;i<30;i++){let a=i*2.39996,rr=r*.75*Math.sqrt((i+.5)/30);cyl('glow',x+rr*Math.cos(a),y+.035,z+rr*Math.sin(a),.06,.06,.025,8);}}
 }
 // ground is actually cut around the open ramp and lower sanctuary courtyard.
 const xs=[-86,-56,-47,-41,-32,86],zs=[-94,30,54,84,94];
 for(let i=0;i<xs.length-1;i++)for(let j=0;j<zs.length-1;j++){let x=(xs[i]+xs[i+1])/2,z=(zs[j]+zs[j+1])/2;if((x>-56&&x<-32&&z>30&&z<54)||(x>-47&&x<-41&&z>54&&z<84))continue;box('grass',x,-.14,z,xs[i+1]-xs[i],.28,zs[j+1]-zs[j]);}
 box('earth',-44,-6.14,42,24,.28,24);
 const pitch=-Math.atan2(6,30);box('ivory',-44,-3.09,69,6,.18,Math.hypot(30,6),0,false,pitch);
 for(const x of [-47.15,-40.85]){line('dark',[x,-2.9,54],[x,-2.9,84],.3,6.2,true);rod('bronze',[x,-4.9,54],[x,1.1,84],.075);}
 for(const x of [-56.15,-31.85])line('dark',[x,-2.8,30],[x,-2.8,54],.3,6.4,true);
 line('dark',[-56,-2.8,29.85],[-32,-2.8,29.85],.3,6.4,true);
 for(const [a,b] of [[-56,-47],[-41,-32]])line('dark',[a,-2.8,54.15],[b,-2.8,54.15],.3,6.4,true);
 // paved arrival and pools, unobstructed 6 m central axis.
 box('ivory',0,.015,49,6,.03,74);
 for(const x of [-8,8]){box('dark',x,.12,42,8.8,.24,25,0,true);box('water',x,.27,42,8,.05,24,0,true);for(const dx of [-4.15,4.15])box('ivory',x+dx,.33,42,.24,.18,25);for(const dz of [-12.2,12.2])box('ivory',x,.33,42+dz,8.4,.18,.24);}
 for(const x of [-5.5,5.5]){column(x,79,0,9,1.65);box('sand',x,1,79,2.2,2,2.2,0,true);}
 for(let j=0;j<5;j++)box(j%2?'ivory':'sand',0,9.2+j*.47,79,13-j*1.55,.52,2.5-j*.22);
 for(let j=0;j<8;j++){for(const x of [-3.65,3.65]){let z=19+j*7.6;cyl('dark',x,.3,z,.42,.48,.6,8,true);box('glow',x,.79,z,.34,.42,.34);cyl('bronze',x,1.08,z,.15,.32,.16,8);}}
 pavilion('grand','Grand Temple',0,0,16,12,0,[0,pi/2,pi,3*pi/2]);
 shell('ivory',0,0,18.48,[[7,0],[6.8,.35],[5.7,.7],[5.5,1.2],[4.3,1.5],[4.1,2.1],[3,2.45],[2.8,3.1],[1.4,4.15],[.55,5.1]]);
 cyl('bronze',0,23.9,0,.05,.35,.8,24);
 const chambers=[['earth','Earth',-52,-10,8,6],['water','Water',-45,-40,8,6],['solar','Solar',-20,-58,8,7],['air','Air',20,-58,8,6],['resonance','Resonance',47,-38,10,8],['celestial','Celestial',52,-6,9,8],['silence','Silence',40,28,7,5]];
 for(const [id,n,x,z,r,h] of chambers){let a=Math.atan2(-z,-x),q=Math.hypot(x,z);line('ivory',[x/q*17,.026,z/q*17],[x+Math.cos(a)*r,.026,z+Math.sin(a)*r],3,.05);pavilion(id,n,x,z,r,h,0,[a],id==='air');}
 ring('ivory',0,.025,0,27.5,3,80);
 pavilion('underground','Underground Sanctuary',-44,42,10,4.5,-6,[pi/2,3*pi/2]);
 pavilion('observatory','Celestial Observatory',73,-48,6,5,0,[Math.atan2(48,-73)],true);
 rooms.push({id:'amphitheatre',name:'Musical Amphitheatre',x:58,z:59,y:0,r:6},{id:'garden',name:'Contemplative Garden',x:-68,z:19,y:0,r:9},{id:'arrival',name:'Ceremonial Entrance',x:0,z:86,y:0,r:5});
 cyl('wood',58,.035,59,5,5,.07,48);
 for(let j=0;j<6;j++)for(let i=0;i<20;i++){let a=i*pi/20,b=(i+1)*pi/20,r=7+j*1.5,yy=.16+j*.26;line('sand',[58+r*Math.cos(a),yy,59+r*Math.sin(a)],[58+r*Math.cos(b),yy,59+r*Math.sin(b)],1.15,.3+j*.52,true);}
 for(let j=0;j<4;j++)for(let i=0;i<32;i++){if(i%16<5||i%16>=14)continue;let a=i*pi/16,b=(i+1)*pi/16,r=2.2+j*2.1;line('leaf2',[-68+r*Math.cos(a),.25,19+r*Math.sin(a)],[-68+r*Math.cos(b),.25,19+r*Math.sin(b)],.32,.5,true);}
 // deterministic edge planting, outside visitor routes.
 for(let i=0;i<74;i++){let a=i*2.399963,rad=78+(i%4)*2.1,x=rad*Math.cos(a),z=rad*Math.sin(a);if(Math.abs(x)>83||Math.abs(z)>91||Math.abs(x)<14&&z>63||x<-29&&x>-59&&z>24||x>38&&z>43||x>61&&z<-33)continue;let h=3.1+(i%5)*.36;cyl('wood',x,h*.43,z,.19,.32,h*.86,9,true);add('sphere',i%3?'leaf':'leaf2',[x,h,z],[2.15,1.65,2.3]);add('sphere','leaf2',[x+.9,h-.45,z+.6],[1.4,1.2,1.6]);}
 const solidGrid=new Map();for(const b of solid){const co=Math.abs(Math.cos(b.yaw)),si=Math.abs(Math.sin(b.yaw)),rx=(co*b.w+si*b.d)/2+.31,rz=(si*b.w+co*b.d)/2+.31;for(let i=Math.floor((b.x-rx)/4);i<=Math.floor((b.x+rx)/4);i++)for(let j=Math.floor((b.z-rz)/4);j<=Math.floor((b.z+rz)/4);j++){const key=i+','+j;if(!solidGrid.has(key))solidGrid.set(key,[]);solidGrid.get(key).push(b);}}
 return {solidGrid,schema:'lemuria-resonance-campus/2',id:'L71-01-TOR',placement:null,spawn:[0,0,86],mats,shapes,solid,rooms,seats};
}

function ground(x,z){if(x<-86||x>86||z<-94||z>94)return null;if(x>-56&&x<-32&&z>30&&z<54)return -6;if(x>-47&&x<-41&&z>=54&&z<=84)return -6+(z-54)*.2;return 0;}

function stand(c,x,z,oldY){const y=ground(x,z);if(y===null||Math.abs(y-oldY)>.42)return null;for(const b of (c.solidGrid?.get(Math.floor(x/4)+','+Math.floor(z/4))??[])){if(b.max<y+.12||b.min>y+1.8)continue;const dx=x-b.x,dz=z-b.z,co=Math.cos(b.yaw),si=Math.sin(b.yaw),u=co*dx-si*dz,v=si*dx+co*dz;if(Math.abs(u)<b.w/2+.29&&Math.abs(v)<b.d/2+.29)return null;}return y;}

function walk(c,p,dx,dz){if(![...p,dx,dz].every(Number.isFinite))return c.spawn.slice();let [x,y,z]=p,n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.15));for(let i=0;i<n;i++){for(const [a,b] of [[dx/n,dz/n],[dx/n,0],[0,dz/n]]){if(!a&&!b)continue;const f=stand(c,x+a,z+b,y);if(f!==null){x+=a;z+=b;y=f;break;}}}return [x,y,z];}

function reachable(c){const start=c.spawn,seen=new Set([start[0]+','+start[2]]),q=[start];for(let h=0;h<q.length;h++){const [x,y,z]=q[h];for(const [a,b] of [[1,0],[-1,0],[0,1],[0,-1]]){let k=(x+a)+','+(z+b);if(seen.has(k))continue;let p=walk(c,[x,y,z],a,b);if(Math.hypot(p[0]-x-a,p[2]-z-b)>.001)continue;seen.add(k);q.push([x+a,p[1],z+b]);}}return seen;}
export {buildCampus,ground,stand,walk,reachable};
