// What stands behind the new menu (twin/menu, menu-map.mjs) in the live scene: the person in front of their own land, sharp, with the land
// out of focus and the flower of life behind them. The land is drawn once, small and softened; after that only the person, the soft picture
// and four thin planes are drawn, so this costs a small part of an ordinary picture, on every device.
import {ring} from './menu/geometry.mjs';

const LAYER = 11, FOV = 30, TAN = Math.tan(FOV*Math.PI/360), GOLD = '#ecd08f', FACE = 2;   // the sun on the person is twice as strong as on the land, as a lamp beside a portrait
/** Where the person stands on the screen: middle and feet as parts of the screen, height as part of its height. Same places as the approved pictures. */
export const PLACES = {circle:[[.225, .945, .7], [.5, .6, .5]], character:[[.675, .915, .745], [.5, .49, .44]], settings:[[.79, .88, .62], [.5, .49, .41]]};
/** How far the camera stands, how high above the feet, and how far to the side, so that someone `tall` metres high stands on [x, y, h]. */
export function shot([x, y, h], tall, aspect){ const d = tall/(h*2*TAN); return {d, up:(2*y-1)*TAN*d, side:(1-2*x)*TAN*aspect*d}; }

function lines(THREE, size, draw){ const c = document.createElement('canvas'); c.width = c.height = size; const x = c.getContext('2d'); x.translate(size/2, size/2); x.scale(size/124, size/124); x.strokeStyle = GOLD; x.lineCap = 'round'; draw(x, (a, b, r, w = .26) => { x.lineWidth = w; x.beginPath(); x.arc(a, b, r, 0, 6.2832); x.stroke(); }); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const flowerOn = (circle, r) => { for (const [a, b] of [[0, 0], ...ring(6, 0, r), ...ring(6, 0, 2*r), ...ring(6, 0, r*Math.sqrt(3), Math.PI/6)]) circle(a, b, r); circle(0, 0, 3*r); circle(0, 0, 3.14*r); };

/** camera is the page's own: while the menu shows the person it stands in front of them, so shadows, ground and light follow it as always. */
export function createStage(host){ const {THREE, renderer, scene, camera:cam, day, visitor} = host;
  const only = new THREE.PerspectiveCamera(), own = new THREE.Scene(), fit = {magFilter:THREE.LinearFilter, minFilter:THREE.LinearFilter, type:THREE.HalfFloatType};
  only.matrixAutoUpdate = false; only.layers.set(LAYER); own.background = null;
  const plane = (map, w, h, o = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({map, transparent:true, depthWrite:false, fog:false, toneMapped:false, ...o})); m.layers.set(LAYER); m.userData.nolight = true; return m; };
  let halo, rim, base, shade, soft, wide, quad, grab = null, made = false, dirty = true, drawnAt = -1e9, cost = 0, mark = '', faded = 0, turn = .28, turning = null, since = 0;
  function make(){ made = true;
    halo = plane(lines(THREE, 1024, (x, c) => flowerOn(c, 16)), 2.62, 2.62, {opacity:0}); rim = plane(lines(THREE, 1024, (x, c) => { c(0, 0, 57); for (const [a, b] of ring(12, 0, 57)) c(a, b, 1.7); }), 2.62, 2.62, {opacity:0});
    base = plane(lines(THREE, 512, (x, c) => { c(0, 0, 58, .7); c(0, 0, 52, .7); for (const [a, b] of [[0, 0], ...ring(6, 0, 26)]) c(a, b, 26, .7); }), 1.5, 1.5, {opacity:0, depthTest:false});
    const g = document.createElement('canvas'); g.width = g.height = 128; const x = g.getContext('2d'), r = x.createRadialGradient(64, 64, 4, 64, 64, 62); r.addColorStop(0, 'rgba(0,0,0,.62)'); r.addColorStop(.5, 'rgba(0,0,0,.24)'); r.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = r; x.fillRect(0, 0, 128, 128); shade = plane(new THREE.CanvasTexture(g), 1.25, .8, {depthTest:false});
    base.rotation.x = shade.rotation.x = -Math.PI/2; shade.renderOrder = 1; base.renderOrder = 2; halo.renderOrder = rim.renderOrder = 0; own.add(halo, rim, base, shade);
    soft = new THREE.WebGLRenderTarget(2, 2, fit); wide = new THREE.WebGLRenderTarget(2, 2, {...fit, depthBuffer:true});
    // a wide, even blur in two passes over the small picture, then drawn over the whole screen; its colours are already the screen's
    const blur = new THREE.ShaderMaterial({depthTest:false, depthWrite:false, uniforms:{t:{value:null}, s:{value:new THREE.Vector2()}}, vertexShader:'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.,1.); }',
      fragmentShader:'varying vec2 u; uniform sampler2D t; uniform vec2 s; void main(){ vec3 c=vec3(0.); float w=0.; for(int i=-7;i<=7;i++){ float k=exp(-float(i*i)/22.); c+=min(texture2D(t,u+s*float(i)).rgb,vec3(6.))*k; w+=k; } gl_FragColor=vec4(c/w,1.); }'});
    const show = new THREE.ShaderMaterial({depthTest:false, depthWrite:false, uniforms:{t:{value:null}}, vertexShader:blur.vertexShader, fragmentShader:'varying vec2 u; uniform sampler2D t; void main(){ gl_FragColor=vec4(texture2D(t,u).rgb*vec3(.953,.934,.893),1.); }'});
    quad = {mesh:new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blur), blur, show, scene:new THREE.Scene(), cam:new THREE.Camera()}; quad.mesh.frustumCulled = false; quad.scene.add(quad.mesh); }
  function aim(part, at, face){ const w = innerWidth, h = innerHeight, tall = visitor.userData.tall || 1.78, s = shot((PLACES[part] || PLACES.character)[w <= 760 ? 1 : 0], tall, w/h), a = face, back = [Math.sin(a), Math.cos(a)];   // the camera looks along -back
    cam.fov = FOV; cam.near = .3; cam.aspect = w/h; cam.position.set(at[0]+back[0]*s.d+back[1]*s.side, at[1]+s.up, at[2]+back[1]*s.d-back[0]*s.side); cam.rotation.set(0, a, 0); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); return s; }
  /** The land behind, small and soft. Once, and again only when something about it changed. It is drawn into a corner of the screen, just as the page draws it,
   *  and taken from there: with other colour handling every material of the land was built a second time, which held a phone still for seconds. */
  function land(hide){ const t0 = performance.now(), w = Math.min(640, innerWidth), h = Math.round(w/cam.aspect); wide.setSize(w, h); soft.setSize(w>>1, h>>1); const seen = visitor.visible; visitor.visible = false; const back = hide();
    const pr = renderer.getPixelRatio(), W = Math.floor(w*pr), H = Math.floor(h*pr), was = renderer.getRenderTarget(), full = renderer.getViewport(new THREE.Vector4());
    if (grab?.image.width !== W || grab.image.height !== H){ grab?.dispose(); grab = new THREE.FramebufferTexture(W, H); grab.minFilter = grab.magFilter = THREE.LinearFilter; }
    try{ renderer.setRenderTarget(null); renderer.setViewport(0, 0, w, h); renderer.clear(); renderer.render(scene, cam); renderer.copyFramebufferToTexture(grab); renderer.setViewport(full); quad.mesh.material = quad.blur; const u = quad.blur.uniforms;
      for (const [from, to, tw, th, sx, sy] of [[grab, soft, w, h, 1.6, 0], [soft.texture, wide, soft.width, soft.height, 0, 1.6], [wide.texture, soft, w, h, 2.6, 0], [soft.texture, wide, soft.width, soft.height, 0, 2.6]]){ u.t.value = from; u.s.value.set(sx/tw, sy/th); renderer.setRenderTarget(to); renderer.render(quad.scene, quad.cam); } }
    finally{ renderer.setViewport(full); renderer.setRenderTarget(was); }
    visitor.visible = seen; back(); cost = performance.now()-t0; }
  return {
    touch(){ dirty = true; }, spin(d){ turn += d; }, face(){ turn = .28; }, get turn(){ return turn; },
    /** One picture. part: circle, character or settings; at: feet in the scene; face: the way the camera looks back from; lines: the golden geometry; pose(dt): moves the person. Returns false when nothing had to be drawn. */
    draw(part, now, dt, {at, face, lines:gold = true, stamp = '', hide = () => () => {}, pose, moving = true}){
      if (!made) make(); const s = aim(part, at, face), m = [part, innerWidth, innerHeight, at.map(v => v.toFixed(2)), face.toFixed(3)].join(); if (m !== mark){ mark = m; dirty = true; drawnAt = -1e9; }
      if (stamp !== since){ since = stamp; dirty = true; }
      const fresh = dirty && now-drawnAt > Math.max(700, cost*8); if (fresh){ day.update(90, now); land(hide); dirty = false; drawnAt = now; }
      const step = Math.min(dt, .1), left = 1-faded; faded = host.still ? 1 : Math.min(1, faded+step/1.1); if (!fresh && !moving && left <= 0) return false;
      if (turning === null) turning = turn; turning += (turn-turning)*(host.still ? 1 : 1-Math.exp(-7*step));
      const was = {visible:visitor.visible, y:visitor.rotation.y, x:visitor.rotation.x, z:visitor.rotation.z, p:visitor.position.clone()}; visitor.visible = true; visitor.position.set(...at); visitor.rotation.set(0, face+Math.PI+turning, 0); pose?.(dt);
      const lit = []; scene.traverseVisible(o => { if (o.isLight && !o.layers.isEnabled(LAYER)) lit.push(o); }); for (const o of lit) o.layers.enable(LAYER); const parts = []; visitor.traverse(o => { if (!o.layers.isEnabled(LAYER)) o.layers.enable(LAYER); if (o.isMesh && o.receiveShadow){ o.receiveShadow = false; parts.push(o); } });
      const y = at[1]+(visitor.userData.tall || 1.78)*.56, bx = -Math.sin(face)*.75, bz = -Math.cos(face)*.75; halo.position.set(at[0]+bx, y, at[2]+bz); rim.position.copy(halo.position); for (const [o, k] of [[halo, 1], [rim, -.7]]){ o.rotation.set(0, face, 0); o.rotateZ(host.still ? 0 : now/1000*k*.02); o.material.opacity = gold && part !== 'settings' ? .85*faded : 0; o.visible = o.material.opacity > 0; }
      const lean = -Math.PI/2+Math.max(0, .2-s.up/s.d); for (const o of [base, shade]) o.rotation.set(lean, face, 0, 'YXZ');   // on a tall screen the eye is low: the ring leans up a little, so it still reads as a ring
      base.position.set(at[0], at[1]+.012, at[2]); base.material.opacity = gold ? .9*faded : 0; base.visible = gold; shade.position.set(at[0], at[1]+.01, at[2]);
      const suns = day.csm?.lights || [], bright = suns.map(l => l.intensity), auto = renderer.autoClear, fog = scene.fog, bg = scene.background; only.projectionMatrix.copy(cam.projectionMatrix); only.projectionMatrixInverse.copy(cam.projectionMatrixInverse); only.matrixWorld.copy(cam.matrixWorld); only.matrix.copy(cam.matrixWorld); only.matrixWorldAutoUpdate = false; only.matrixWorldInverse.copy(cam.matrixWorldInverse);
      try{ renderer.autoClear = false; renderer.setRenderTarget(null); renderer.clear(); quad.mesh.material = quad.show; quad.show.uniforms.t.value = wide.texture; renderer.render(quad.scene, quad.cam); renderer.render(own, only); scene.background = null; for (const l of suns) l.intensity *= FACE; renderer.render(scene, only); }
      finally{ suns.forEach((l, i) => { l.intensity = bright[i]; }); renderer.autoClear = auto; scene.background = bg; scene.fog = fog; for (const o of parts) o.receiveShadow = true; for (const o of lit) o.layers.disable(LAYER); visitor.visible = was.visible; visitor.position.copy(was.p); visitor.rotation.set(was.x, was.y, was.z); }
      return true; },
    leave(){ faded = 0; mark = ''; turning = null; } };
}
