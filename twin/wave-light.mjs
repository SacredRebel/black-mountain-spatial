// The light of the opening wave (wave.mjs), drawn in a thread of its own: the page may be busy reading the land, the light keeps turning.
// It lies over the real map as one sheet: night where the wave has not been, clear where it has passed. Plain WebGL 2, no library.
// The pure parts (the camera's way, the ground under each point of the screen, the course of time) are tested in tests/wave.test.mjs.
const TAU = Math.PI*2, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a+(b-a)*t, smooth = (a, b, v) => { v = clamp((v-a)/(b-a)); return v*v*(3-2*v); };
export const FLOWER = 150, DRAW = 3, RUN = 2, TURN = 18.5;   // metres; seconds for the flower, seconds for the wave; how far its tip turns
const FAR = .07;   // rays flatter than this meet the ground "at the horizon": about 30 km out

/** Where everything stands at `t` seconds. `near`: the land draws its first picture; the wave sets out, and holds back before it would show anything. `open`: the picture is there. Both null while the land is read.
    The flower hurries if the land is early; the spiral waits as long as it takes. */
export function course(t, near, open){
  const start = near === null ? Infinity : Math.max(near, Math.min(DRAW, near+.45)), hold = t => t <= start ? 0 : .25*(1-Math.exp((start-t)/.54)), from = open === null ? Infinity : Math.max(open, start), q = clamp(t < from ? hold(t) : hold(from)+(t-from)/RUN), f = Math.min(1, t/DRAW);
  return {q, flower:near === null || near >= DRAW ? f : Math.min(1, mix(f, 1, clamp((t-near)/.45))), phi:q ? q/.84*TURN : -1, tip:Math.min(14, (t-DRAW)*2.4), turn:Math.max(0, t-DRAW)*.32, lift:smooth(.6, .97, q)*36000, glow:1-smooth(.84, 1, q), done:q >= 1};
}
/** The camera from straight above the flower (m = 0) to the start view of the map (m = 1), as {eye, x, y, z}: place and axes, seen from the flower's heart. */
export function stand(end, m, aspect){
  const [ex, ey, ez] = end.eye, d1 = Math.hypot(ex, ey, ez), p1 = Math.acos(ey/d1), a1 = Math.atan2(ex, ez), d = mix(FLOWER*8.9*Math.max(1, 1.15/aspect)**.75, d1, m), p = mix(.02, p1, m), a = a1*m;
  const eye = [d*Math.sin(p)*Math.sin(a), d*Math.cos(p), d*Math.sin(p)*Math.cos(a)], z = eye.map(v => v/d), l = Math.hypot(z[0], z[2]), x = [z[2]/l, 0, -z[0]/l], y = [z[1]*x[2]-z[2]*x[1], z[2]*x[0]-z[0]*x[2], z[0]*x[1]-z[1]*x[0]]; return {eye, x, y, z};
}
/** The real ground under a grid of points on the screen, in the start view: east, south, height, light. From the heart, in metres. */
export function groundUnder({H, nx, ny, x0, ytop, step, zmin, range, cx, cy}, heart, cam, tan, aspect, w, h){
  const at = (x, z) => { const u = clamp((ytop-(cy-z-heart[2]))/step, 0, ny-1.001), v = clamp((x+heart[0]+cx-x0)/step, 0, nx-1.001), i = u|0, j = v|0, a = u-i, b = v-j, k = i*nx+j; return zmin+((H[k]*(1-b)+H[k+1]*b)*(1-a)+(H[k+nx]*(1-b)+H[k+nx+1]*b)*a)/65535*range-heart[1]; };
  const out = new Float32Array(w*h*4), {eye:e, x, y, z} = cam;
  for (let r = 0, o = 0; r < h; r++) for (let c = 0; c < w; c++, o += 4){ const u = ((c+.5)/w*2-1)*tan*aspect, v = ((r+.5)/h*2-1)*tan, l = Math.hypot(u, v, 1), dx = (x[0]*u+y[0]*v-z[0])/l, dy = (x[1]*u+y[1]*v-z[1])/l, dz = (x[2]*u+y[2]*v-z[2])/l;
    let t = 0, hit = false; for (let k = 0; k < 90 && t < 24000; k++){ const gap = e[1]+dy*t-at(e[0]+dx*t, e[2]+dz*t); if (gap < 2){ hit = true; break; } t += Math.max(4, gap*.7); }
    if (!hit) t = Math.max(t, e[1]/Math.max(-dy, FAR)); const X = e[0]+dx*t, Z = e[2]+dz*t, g = at(X, Z), sx = at(X+15, Z)-g, sz = at(X, Z+15)-g, n = Math.hypot(sx, 15, sz); out[o] = X; out[o+1] = Z; out[o+2] = g; out[o+3] = hit ? Math.max(0, (sx*.62+15*.5-sz*.42)/n/.9) : 0; }
  return out;
}

const COMMON = `#version 300 es
precision highp float; uniform float phi, tip, turn, lift, glow, time, eyePx; uniform vec3 eye, ax, ay, az; uniform vec2 tans;
const float K=.155, TAU=6.2831853, R=${FLOWER}., RING=R*3.14; const vec3 warm=vec3(.925,.816,.561), cool=vec3(.455,.878,.831);
float angleOf(vec2 q){ return mod(atan(q.x,-q.y)+turn+TAU*4.,TAU); }
float arm(float x){ return RING*exp(K*x)*mix(smoothstep(0.,2.4,phi),1.,smoothstep(-1.,0.,x)); }
float front(float a){ float b=mod(phi-a,TAU); return mix(arm(phi-b-TAU),arm(phi-b),smoothstep(0.,.75,b))+lift; }
vec3 prism(float v){ return mix(vec3(.9,.97,1.),.55+.45*cos(TAU*(v+vec3(0.,.33,.67))),.42); }
vec4 shining(vec3 c){ return vec4(c,clamp(max(c.r,max(c.g,c.b)),0.,1.)); }
vec4 seen(vec3 p){ vec3 q=p-eye; float d=-dot(q,az); return vec4(dot(q,ax)/tans.x,dot(q,ay)/tans.y,d*.999-.01,d); }
`;
const SHEET = COMMON+`uniform sampler2D ground; uniform float grip, flower; uniform vec2 size; uniform vec3 seed[19]; out vec4 colour;
float line(float v, float wide){ float w=max(fwidth(v),1e-5); return (1.-smoothstep(wide*.5,wide*.5+1.,abs(fract(v-.5)-.5)/w))*smoothstep(.55,.2,w); }
float lattice(vec2 p, float r, float px){ vec2 s=vec2(1.,1.7320508)*r, q=p-s*floor(p/s+.5); float m=1e5; for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++){ vec2 c=vec2(float(i),float(j))*s; m=min(m,abs(length(q-c)-r)); m=min(m,abs(length(q-c-s*.5)-r)); } return 1.-smoothstep(.5,1.7,m/px); }
vec3 night(){ vec2 g=gl_FragCoord.xy/eyePx/34., i=floor(g), o=fract(g)-.5; vec3 q=fract(vec3(i.xyx)*vec3(.1031,.103,.0973)); q+=dot(q,q.yzx+33.33); q=fract((q.xxy+q.yzz)*q.zyx); o-=(q.xy-.5)*.7; float l=length(o)*34., tw=.6+.4*sin(time*(1.+q.x*3.)+q.y*40.);
  vec2 n=gl_FragCoord.xy/size; float veil=.5+.25*sin(n.x*5.+time*.11+2.*sin(n.y*3.1+time*.07))+.25*sin(n.y*6.-n.x*3.+time*.09); return mix(warm,vec3(.85,.95,1.),q.y)*step(.62,q.z)*tw*(exp(-l*l*1.6)*.75*q.x+exp(-l*.9)*.1)+mix(cool,vec3(.45,.5,.95),n.x)*veil*veil*.045; }
vec3 crystal(vec2 p, float px){ float over=0., near=1e5; vec3 c=vec3(0.); vec2 n=vec2(0.);
  for(int i=0;i<19;i++){ vec3 o=seed[i]; vec2 v=p-o.xy; float l=length(v), s=l-R, a=o.z; if(i==0) a*=smoothstep(0.,.06,flower/.15-mod(atan(v.x,-v.y)+TAU,TAU)/TAU);
    float w=px*.66; vec3 split=vec3(s+px*.36,s,s-px*.36)/w; c=max(c,a*exp(-split*split*.8)); near=min(near,abs(s)+(1.-a)*R*3.); over+=a*smoothstep(px,-px,s); n+=a*v/max(l,1.)*exp(-abs(s)/(R*.13)); }
  vec3 N=normalize(vec3(n*.85,.75)), L=normalize(vec3(cos(time*1.1-1.),sin(time*1.1-1.),.9)); float gleam=pow(max(dot(N,L),0.),14.), cut=mod(floor(over+.5),2.); vec3 col=prism(dot(p,vec2(.7,.5))/(R*3.4)+dot(N.xy,vec2(.3))+time*.06);
  return c*mix(col,vec3(1.,.9,.66),.5)*1.05+col*smoothstep(0.,1.,over)*(.03+.075*cut+.42*gleam)+mix(warm,col,.55)*exp(-near/(px*5.))*.2; }
float star(vec2 v, float s){ float l=length(v)/s, a=atan(v.y,v.x); return exp(-l*l*9.)+exp(-l*2.2)*pow(abs(cos(a*3.)),60.)*.8+exp(-l*3.)*.35; }
void main(){ vec2 uv=gl_FragCoord.xy/size, n=(uv*2.-1.)*tans; vec3 ray=normalize(ax*n.x+ay*n.y-az); float far=eye.y/max(-ray.y,${FAR}); vec4 g=texture(ground,uv); vec2 p=mix(eye.xz+ray.xz*far,g.xy,grip);
  float d=length(p), a=angleOf(p), small=length(vec3(p.x,0.,p.y)-eye)*tans.y*2./size.y, px=clamp(length(fwidth(p))*.72,small*.7,small*5.), near=smoothstep(15000.,2500.,length(eye.xz-p));
  float b=phi<0.?-20000.:front(a)-d, k=smoothstep(-30.,620.,b), day=smoothstep(520.,1500.,b); vec3 split=prism(b/520.+a*.32), hue=mix(mix(warm,vec3(1.),.25),cool,smoothstep(120.,900.,b));
  vec3 deep=vec3(.014,.05,.056), c=mix(deep+night(),deep*(.8+1.5*g.w)+cool*.06*g.w,k)*(1.-day), light=vec3(0.);
  if(k>.001&&day<.999) light+=mix(hue,split,.3)*max(line(g.z/20.,.8)*.5,line(g.z/100.,1.3)*.95)*k*near*(1.-day)*grip;
  if(d<R*3.3&&phi<9.) light+=crystal(p,px)*(1.-smoothstep(-40.,520.,b));
  if(tip>-TAU){ float x=log(max(d,1.)/RING)/K, at=a+TAU*floor((x-a)/TAU+.5); if(tip<=0.||at<0.){ at=a-TAU; x=at+(d-RING)/(K*RING); }
    float off=(x-at)*K*d, end=max(tip,phi), wake=exp(-max(phi-at,0.)*.2)*step(0.,phi-at), lit=smoothstep(0.,.12,end-at)*(.62*exp(-max(at,0.)*.07)+.5*wake)*(1.-smoothstep(5000.,11000.,d))*(1.-day*.75), w=px*.8+max(max(phi,0.),min(max(at,0.),3.))*.36;
    vec3 thread=exp(-pow(vec3(off+w*.45,off,off-w*.45)/w,vec3(2.))); light+=lit*(thread*mix(prism(at*.35),vec3(1.,.95,.82),.35)*1.1+mix(warm,cool,.35)*exp(-abs(off)/(w*7.))*.3);
    light+=lit*exp(-pow((abs(off)-R*.14-w*4.)/(px*.7),2.))*mix(warm,vec3(1.),.4)*.35*step(phi,3.);
    float lead=phi<0.?tip:phi, far2=RING*exp(K*max(lead,0.)), t2=lead-turn; light+=star(p-far2*vec2(sin(t2),-cos(t2)),max(px*30.,far2*.11))*mix(vec3(1.),warm,.3)*1.3*smoothstep(-TAU,-TAU+.5,lead)*(1.-smoothstep(6000.,10000.,far2)); }
  float born=smoothstep(0.,.05,flower)*(1.-smoothstep(.12,.42,flower)*.72)*(1.-smoothstep(0.,1.5,phi)); if(d<R*2.&&born>0.) light+=star(p,max(px*34.,R*.35))*born*vec3(1.,.97,.9);
  float trail=smoothstep(20.,260.,b)*(1.-smoothstep(520.,1250.,b)); if(trail>.01&&d<9000.) light+=mix(hue,split,.55)*lattice(p,R*2.,px*.75)*.36*trail*near;
  if(phi>0.){ float s=(front(a+.02)-front(a-.02))/.04/max(d,1.), e=b/sqrt(1.+s*s), w=max(3.4,px*1.1); light+=smoothstep(0.,.8,phi)*mix(.25,1.,near)*(vec3(exp(-abs(e+w*1.1)/w),exp(-abs(e)/w),exp(-abs(e-w*1.1)/w))*.95+split*exp(-abs(e)/52.)*.34+split*exp(-pow((e-60.)/(w*.8),2.))*.35+split*exp(-pow((e-104.)/(w*.7),2.))*.2); }
  c+=light*glow; colour=vec4(min(c,1.),clamp(max(1.-day,max(c.r,max(c.g,c.b))),0.,1.)); }`;
// Crystals stand up along the spiral as its tip goes by, and melt into light again.
const CRYSTAL = COMMON+`in vec3 position; in vec4 at; out vec3 vP; out float vA, vY, vT; void main(){ float age=phi-at.x-.35, up=clamp(age/.55,0.,1.), gone=smoothstep(2.2,4.4,age); up=1.-pow(1.-up,3.); float d=RING*exp(K*at.x)*(.93+.12*(at.y-.5)), size=min(d*.085,250.)*(.3+.9*at.z*at.z)*up, q=at.x-turn; vec2 o=vec2(sin(q),-cos(q));
  vec3 p=position*vec3(size*.2,size*(1.-gone*.4),size*.2); float s=at.w*6.; p.xz=mat2(cos(s),-sin(s),sin(s),cos(s))*p.xz; p.xz+=(o*(.3*at.y-.1)+vec2(-o.y,o.x)*(at.w-.5)*.7)*p.y*.6; vY=position.y; vT=at.x*.35+at.w; vA=step(.001,up)*(1.-gone); vP=vec3(o.x*d,at.w*20.,o.y*d)+p; gl_Position=vA<.001?vec4(2.,2.,2.,1.):seen(vP); }`;
const CRYSTAL_LIGHT = COMMON+`in vec3 vP; in float vA, vY, vT; out vec4 colour; void main(){ vec3 n=normalize(cross(dFdx(vP),dFdy(vP))), v=normalize(eye-vP); float rim=pow(1.-abs(dot(n,v)),2.), gleam=pow(max(dot(reflect(-v,n),normalize(vec3(-.5,.7,.4))),0.),10.); colour=shining(prism(vT+n.x*.4)*(.16+.6*rim+1.1*gleam+.2*vY)*vA*glow); }`;
const SPARK = COMMON+`in vec3 position; out float vA; out vec3 vC; void main(){ float lag=position.y*position.y*560., an=mod(position.x,TAU), d=max(front(mod(an+turn,TAU))-lag,0.); vec2 o=vec2(sin(an),-cos(an)); vec4 v=seen(vec3(o.x*d,110.*(1.-position.y)+lag*.42*position.z+20.,o.y*d)); vA=(1.-position.y*.8)*(.5+.5*sin(time*(6.+position.z*9.)+an*3.))*smoothstep(0.,1.2,phi)*smoothstep(9000.,3500.,d); vC=mix(vec3(1.,.97,.88),position.z>.5?cool:warm,.45); gl_PointSize=(1.5+position.z*3.2)*eyePx*clamp(2600./max(v.w,1.),.6,2.4); gl_Position=v; }`;
const SPARK_LIGHT = COMMON+`in float vA; in vec3 vC; out vec4 colour; void main(){ vec2 q=abs(gl_PointCoord-.5)*2.; float s=max(0.,1.-(q.x+q.y)); colour=shining(vC*(s*s*.8+exp(-(q.x+q.y)*9.))*vA*glow); }`;

/** The light on one canvas. `tell` hears: none (this device draws it too slowly), done. */
export function createLight(canvas, {phone, force, tell}){
  const gl = canvas.getContext('webgl2', {alpha:true, premultipliedAlpha:true, antialias:false, depth:false, failIfMajorPerformanceCaveat:!force, powerPreference:'high-performance'}); const soft = gl && !force && /swiftshader|llvmpipe|softpipe|software rasterizer|microsoft basic render/i.test(gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER)); if (!gl || soft) return void tell({say:'none'});   // no graphics chip (the same rule as the map's light mode): the start stays as it was
  const program = (v, f) => { const p = gl.createProgram(); for (const [type, text] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]){ const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(p, s); } gl.linkProgram(p); return p; };
  const names = {}, U = (p, n) => (names[n] ??= new Map()).get(p) ?? (names[n].set(p, gl.getUniformLocation(p, n)), names[n].get(p)), slow = gl.getExtension('KHR_parallel_shader_compile'), made = p => !slow || gl.getProgramParameter(p, slow.COMPLETION_STATUS_KHR);
  const full = program('#version 300 es\nvoid main(){ gl_Position=vec4(vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.),0.,1.); }', SHEET), crystals = program(CRYSTAL, CRYSTAL_LIGHT), sparks = program(SPARK, SPARK_LIGHT), empty = gl.createVertexArray(), N = phone ? 90 : 190, S = phone ? 220 : 560; let shapes = null;
  const buffer = (p, name, data, n, each) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); const l = gl.getAttribLocation(p, name); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, 0, 0); if (each) gl.vertexAttribDivisor(l, 1); };
  function shape(){ const body = [], six = (i, r, y) => [r*Math.sin(i*TAU/6), y, r*Math.cos(i*TAU/6)]; for (let i = 0; i < 6; i++){ const a = six(i, 1, 0), b = six(i+1, 1, 0), c = six(i, .62, 1), d = six(i+1, .62, 1); body.push(...a, ...b, ...c, ...c, ...b, ...d, ...c, ...d, 0, 1.62, 0); }
    const one = gl.createVertexArray(); gl.bindVertexArray(one); buffer(crystals, 'position', new Float32Array(body), 3); buffer(crystals, 'at', Float32Array.from({length:N*4}, (_, k) => { const i = k>>2; return [.25+i/N*17.5, i*.618034%1, i*.754877%1, (i*3+1)*.618034%1][k&3]; }), 4, true);
    const two = gl.createVertexArray(); gl.bindVertexArray(two); buffer(sparks, 'position', Float32Array.from({length:S*3}, (_, k) => { const i = k/3|0; return [i*2.399963, i*.618034%1, i*.754877%1][k%3]; }), 3); shapes = [one, two]; }
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, 1, 1, 0, gl.RGBA, gl.FLOAT, new Float32Array(4));
  let w = 1, h = 1, ratio = 1, scale = phone ? .85 : 1, tan = Math.tan(27.5*Math.PI/180), end = {eye:[1600, 2000, 2400]}, land = null, t = 0, last = 0, nearly = null, open = null, over = false, long = 0; const times = [];
  const fit = () => { canvas.width = Math.max(1, Math.round(w*ratio*scale)); canvas.height = Math.max(1, Math.round(h*ratio*scale)); };
  const under = () => { if (!land) return; const c = stand(end, 1, w/h), W = w > h ? 448 : 224, HH = Math.round(W*h/w); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, W, HH, 0, gl.RGBA, gl.FLOAT, groundUnder(land, land.heart, c, tan, w/h, W, HH)); };
  function draw(){ const c = course(t, nearly, open), m = smooth(.06, .94, c.q), cam = stand(end, m, w/h), f = c.flower, out = v => 1-(1-v)**3, one = out(clamp((f-.15)/.33)), two = out(clamp((f-.38)/.37)), spin = (1-out(f))*-.9, seed = new Float32Array(57);
    for (let i = 0; i < 19; i++){ let a = 0, d = 0, on = 1; if (i && i < 7){ a = i*Math.PI/3-(1-one)*1.7; d = one; on = smooth(.15, .21, f); } else if (i){ const j = i-7; a = j*Math.PI/6-(1-two)*1.1; d = mix(1, j%2 ? Math.sqrt(3) : 2, two); on = smooth(.38, .46, f); } seed.set([Math.sin(a+spin)*d*FLOWER, -Math.cos(a+spin)*d*FLOWER, on], i*3); }
    const use = p => { gl.useProgram(p); for (const [n, v] of Object.entries({phi:c.phi, tip:Math.max(c.tip, -7), turn:c.turn, lift:c.lift, glow:c.glow, time:t, eyePx:ratio*scale, grip:land ? smooth(.35, .94, m) : 0, flower:f})) gl.uniform1f(U(p, n), v); gl.uniform3fv(U(p, 'eye'), cam.eye); gl.uniform3fv(U(p, 'ax'), cam.x); gl.uniform3fv(U(p, 'ay'), cam.y); gl.uniform3fv(U(p, 'az'), cam.z); gl.uniform2f(U(p, 'tans'), tan*w/h, tan); };
    gl.viewport(0, 0, canvas.width, canvas.height); gl.disable(gl.BLEND); use(full); gl.uniform2f(U(full, 'size'), canvas.width, canvas.height); gl.uniform3fv(U(full, 'seed'), seed); gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (c.q > 0 && c.q < 1 && made(crystals) && made(sparks)){ shapes || shape(); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); use(crystals); gl.bindVertexArray(shapes[0]); gl.drawArraysInstanced(gl.TRIANGLES, 0, 54, N); use(sparks); gl.bindVertexArray(shapes[1]); gl.drawArrays(gl.POINTS, 0, S); }
    if (c.done && !over){ over = true; tell({say:'done', times, scale}); } }
  function frame(now){ if (over) return; if (!made(full)) return void requestAnimationFrame(frame); if (last){ const dt = now-last; times.push(Math.round(dt)); t += Math.min(dt, 70)/1000; long = Math.max(0, long+(dt > 40 ? 1 : -.05)); if (long >= 8 && scale > .5){ long = 0; scale = scale > .7 ? .7 : .5; fit(); } } last = now; draw(); requestAnimationFrame(frame); }   // slow device: fewer points, the same picture
  canvas.addEventListener('webglcontextlost', () => { if (!over){ over = true; tell({say:'done', times, scale}); } }); requestAnimationFrame(frame);
  return {hear(m){ if (m.size){ [w, h, ratio] = m.size; ratio = Math.min(ratio, phone ? 1.25 : 1); fit(); } if (m.land) land = m.land; if (m.view){ tan = m.view.tan; end = {eye:m.view.eye}; } if (m.view || m.size) under(); if ((m.near || m.open) && nearly === null) nearly = t; if (m.open && open === null) open = t; if (m.stop){ over = true; gl.getExtension('WEBGL_lose_context')?.loseContext(); } }, times};
}
if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope){ let light = null; onmessage = ({data}) => { if (data.canvas) light = createLight(data.canvas, {...data, tell:m => postMessage(m)}); light?.hear(data); }; }
