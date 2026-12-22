"""Founder review page: gallery of the 60 L63 concepts with renders, 3D models, sheets and specs, plus the landscape map."""
import json, re, shutil
from pathlib import Path
import cv2
import build_l63 as B
HERE = Path(__file__).resolve().parent; R = HERE / "review"
J = lambda p: json.loads(Path(p).read_text())


def main():
    if R.exists(): shutil.rmtree(R)
    for d in ("img", "glb", "sheets"): (R / d).mkdir(parents=True)
    items = []
    for c in B.CO.REG:
        f = B.folder(c); s = J(f / "spec-l63.json"); aid = c["aid"]
        imgs = {}
        for k, n, w in (("hero", "render-hero.jpg", 1200), ("interior", "render-interior.jpg", 900), ("elev", "elevation-south.jpg", 1200)):
            if (f / n).exists():
                im = cv2.imread(str(f / n)); im = cv2.resize(im, (w, int(w * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
                cv2.imwrite(str(R / "img" / f"{aid}-{k}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 80]); imgs[k] = f"img/{aid}-{k}.jpg"
        shutil.copy(f / "model-l63.glb", R / "glb" / f"{aid}.glb")
        for sh in ("A-100", "A-500"):
            t = (f / f"{sh}.svg").read_text()
            t = t.replace('xlink:href="render-hero.jpg"', f'xlink:href="../img/{aid}-hero.jpg"').replace('xlink:href="render-interior.jpg"', f'xlink:href="../img/{aid}-interior.jpg"').replace('xlink:href="elevation-south.jpg"', f'xlink:href="../img/{aid}-elev.jpg"')
            (R / "sheets" / f"{aid}-{sh}.svg").write_text(t)
        items.append(dict(id=aid, name=c["name"], cat=c["category"], catLabel=B.CATS[c["category"]], fn=c["function"], geo=c["geometry"], ext=c["exterior"], int=c["interior"], land=c["landscape"],
                          struct=s["structural_design_assumptions"], mats=[m["name"] for m in s["materials"]], sum=s["summary"], params={k: f"{v['value']} {v['unit'] if v['unit'] != '-' else ''}".strip() for k, v in s["sacred_geometry_construction"]["parameters"].items()},
                          access=s["accessibility"], env=s["environmental_strategy"], reg=s["regulatory_and_engineering_review"], place=s["proposed_placement_status"],
                          near=s["deduplication"]["nearest_registered"], distinct=s["deduplication"]["why_distinct"], imgs=imgs))
    im = cv2.imread(str(HERE / "MP-L63-LANDSCAPE.png")); cv2.imwrite(str(R / "img" / "landscape.jpg"), cv2.resize(im, (2400, int(2400 * im.shape[0] / im.shape[1]))), [cv2.IMWRITE_JPEG_QUALITY, 82])
    land = J(HERE / "landscape-l63-summary.json"); reg = J(HERE / "collection-register-l63.json")
    data = dict(items=items, cats=B.CATS, land=dict(acres=land["acres"], lengths=land["lengths_m"], principles=land["principles"], basis=land["area_basis"]),
                reg=dict(counts=reg["counts"], missing=reg["missing_masters"], dups=reg["duplicates_and_overlaps"], newdec=reg["new_decisions_l63"], open=[d["id"] for d in reg["open_decisions"]]))
    (R / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    (R / "index.html").write_text(PAGE)
    return len(items)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lemuria L63: sacred architecture collection</title>
<style>
:root{--ink:#1d1b18;--mute:#6f6a61;--line:#e4dfd4;--paper:#faf8f3;--accent:#9c3b22;--chip:#efe9dc}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 Georgia,"Iowan Old Style",serif;color:var(--ink);background:var(--paper)}
header{padding:28px 20px 10px;max-width:1240px;margin:auto}h1{font-size:28px;margin:0 0 6px;font-weight:600;letter-spacing:-.01em}
.sub{color:var(--mute);font-family:system-ui,sans-serif;font-size:14px;max-width:820px}
.banner{margin:14px 0 0;padding:9px 12px;background:#f3e3dc;border-left:3px solid var(--accent);font:13px/1.45 system-ui,sans-serif}
nav{position:sticky;top:0;z-index:5;background:rgba(250,248,243,.96);border-bottom:1px solid var(--line);padding:10px 20px;overflow-x:auto;white-space:nowrap;font-family:system-ui,sans-serif}
nav button{border:1px solid var(--line);background:#fff;border-radius:16px;padding:6px 12px;margin-right:6px;font-size:13px;cursor:pointer;color:var(--ink)}
nav button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
main{max-width:1240px;margin:auto;padding:16px 20px 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px}
.card{background:#fff;border:1px solid var(--line);border-radius:6px;overflow:hidden;cursor:pointer;transition:transform .15s}
.card:hover{transform:translateY(-2px)}.card img,.card .ph{width:100%;aspect-ratio:16/10;object-fit:cover;display:block;background:#e9e4d8}
.card .t{padding:10px 12px 12px}.id{font:600 11px system-ui,sans-serif;color:var(--accent);letter-spacing:.04em}
.card h3{margin:2px 0 4px;font-size:17px;font-weight:600}.card p{margin:0;font:13px/1.4 system-ui,sans-serif;color:var(--mute)}
section.land{margin-top:42px}section.land img{width:100%;border:1px solid var(--line);border-radius:6px;background:#fff}
h2{font-size:22px;margin:0 0 8px;font-weight:600}.kv{font:13px/1.6 system-ui,sans-serif;columns:2 260px;color:var(--ink)}
dialog{border:0;padding:0;width:min(1100px,100vw);max-width:100vw;max-height:100vh;height:100%;background:var(--paper);margin:auto;inset:0}
@media(min-width:900px){dialog{height:auto;max-height:92vh;border-radius:8px}}
dialog::backdrop{background:rgba(20,18,15,.55)}
.dh{position:sticky;top:0;background:var(--paper);padding:14px 18px 8px;border-bottom:1px solid var(--line);z-index:2}
.dh h2{margin:0}.close{position:absolute;right:14px;top:12px;border:0;background:var(--ink);color:#fff;border-radius:50%;width:34px;height:34px;font-size:18px;cursor:pointer}
.tabs{margin-top:8px;font-family:system-ui,sans-serif}.tabs button{border:0;background:none;padding:6px 10px;font-size:14px;cursor:pointer;color:var(--mute);border-bottom:2px solid transparent}
.tabs button.on{color:var(--ink);border-color:var(--accent)}
.db{padding:16px 18px 30px;overflow:auto}.db img{width:100%;border-radius:4px;margin-bottom:10px;background:#e9e4d8}
.cols{display:grid;grid-template-columns:1fr;gap:18px}@media(min-width:800px){.cols{grid-template-columns:1fr 1fr}}
.blk h4{margin:14px 0 4px;font:600 12px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}
.blk p,.blk li{font:14px/1.5 system-ui,sans-serif;margin:0 0 6px}.blk ul{padding-left:18px;margin:0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;font-family:system-ui,sans-serif;margin:6px 0 12px}
.stats div{background:#fff;border:1px solid var(--line);border-radius:4px;padding:8px}.stats b{display:block;font-size:17px}.stats span{font-size:11px;color:var(--mute)}
#v3{width:100%;height:62vh;background:#dcd7cc;border-radius:4px;touch-action:none}.note{font:12px system-ui,sans-serif;color:var(--mute)}
a{color:var(--accent)}
</style></head><body>
<header><h1>Lemuria sacred architecture: sixty new concepts</h1>
<div class="sub">L63-06 for Black Mountain Ranch. Each concept is set out from a stated geometric rule and comes with dimensioned plans, a section cut from its 3D model, an elevation, a material palette, a glTF model and a specification. The earlier collection is kept intact beside it.</div>
<div class="banner"><b>Concept design only.</b> Nothing here is placed on the land, permit-ready, engineered or structurally certified. Renders come from the Lemuria L06 path tracer, not Blender. No healing or medical claims are made.</div></header>
<nav id="nav"></nav>
<main><div class="grid" id="grid"></div>
<section class="land" id="land"></section>
<section class="land" id="reg"></section></main>
<dialog id="dlg"><div class="dh"><button class="close" onclick="dlg.close()" aria-label="Close">×</button><div class="id" id="did"></div><h2 id="dname"></h2>
<div class="tabs" id="tabs"></div></div><div class="db" id="db"></div></dialog>
<script type="module">
const D = await (await fetch('data.json')).json();
const nav=document.getElementById('nav'),grid=document.getElementById('grid'),dlg=document.getElementById('dlg');
window.dlg=dlg;let cat='all';
const cats=[['all','All 60'],...Object.entries(D.cats)];
nav.innerHTML=cats.map(([k,v])=>`<button data-k="${k}" class="${k==='all'?'on':''}">${v}${k==='all'?'':' ('+D.items.filter(i=>i.cat===k).length+')'}</button>`).join('');
nav.onclick=e=>{const b=e.target.closest('button');if(!b)return;cat=b.dataset.k;[...nav.children].forEach(x=>x.classList.toggle('on',x===b));draw()};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function draw(){grid.innerHTML=D.items.filter(i=>cat==='all'||i.cat===cat).map(i=>`<div class="card" data-id="${i.id}">${i.imgs.hero?`<img loading="lazy" src="${i.imgs.hero}" alt="${esc(i.name)} concept render">`:'<div class="ph"></div>'}
<div class="t"><div class="id">${i.id} · ${esc(i.catLabel)}</div><h3>${esc(i.name)}</h3><p>${esc(i.fn)}</p></div></div>`).join('')}
draw();grid.onclick=e=>{const c=e.target.closest('.card');if(c)open(D.items.find(i=>i.id===c.dataset.id))};
let cur,tab='design';
function open(i){cur=i;tab='design';document.getElementById('did').textContent=i.id+' · '+i.catLabel;document.getElementById('dname').textContent=i.name;tabs();body();dlg.showModal();dlg.scrollTop=0}
function tabs(){const T=[['design','Design'],['model','3D model'],['sheets','Sheets'],['review','Reviews']];document.getElementById('tabs').innerHTML=T.map(([k,v])=>`<button class="${k===tab?'on':''}" data-k="${k}">${v}</button>`).join('')}
document.getElementById('tabs').onclick=e=>{const b=e.target.closest('button');if(!b)return;tab=b.dataset.k;tabs();body()};
const ul=a=>'<ul>'+a.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>';
function body(){const i=cur,db=document.getElementById('db'),s=i.sum;
if(tab==='design'){db.innerHTML=`${i.imgs.hero?`<img src="${i.imgs.hero}" alt="Exterior concept render">`:''}
<div class="stats"><div><b>${s.gfa_m2||'—'} m²</b><span>enclosed floor area</span></div><div><b>${s.extent_m[0]} × ${s.extent_m[1]} m</b><span>extents</span></div><div><b>+${s.height_m} m</b><span>top, ${s.levels} level${s.levels>1?'s':''}</span></div></div>
<div class="cols"><div class="blk"><h4>Function</h4><p>${esc(i.fn)}</p><h4>Sacred geometry construction</h4><p>${esc(i.geo)}</p><h4>Parameters</h4>${ul(Object.entries(i.params).map(([k,v])=>k.replace(/_/g,' ')+': '+v))}
<h4>Exterior</h4><p>${esc(i.ext)}</p><h4>Interior</h4><p>${esc(i.int)}</p></div>
<div class="blk">${i.imgs.interior?`<img src="${i.imgs.interior}" alt="Interior study">`:''}${i.imgs.elev?`<img src="${i.imgs.elev}" alt="South elevation">`:''}
<h4>Landscape</h4><p>${esc(i.land)}</p><h4>Materials</h4>${ul(i.mats)}<h4>Placement</h4><p>${esc(i.place)}</p><h4>Compared with the existing collection</h4><p>Nearest: ${esc(i.near)}. ${esc(i.distinct)}</p></div></div>`}
else if(tab==='model'){db.innerHTML=`<div id="v3"></div><p class="note">Drag to orbit, pinch or scroll to zoom. Concept massing at true scale in metres; landscape trees omitted. The glTF file is in the Drive package.</p>`;view3d(i.id)}
else if(tab==='sheets'){db.innerHTML=`<p class="blk">Two A1 sheets per concept: <a href="sheets/${i.id}-A-100.svg" target="_blank">A-100 drawings</a> (plans, section, elevation, setting-out) and <a href="sheets/${i.id}-A-500.svg" target="_blank">A-500 design data</a> (palette, accessibility, environment, reviews).</p><img src="sheets/${i.id}-A-100.svg" alt="Sheet A-100" style="background:#fff">`}
else{db.innerHTML=`<div class="cols"><div class="blk"><h4>Structural assumptions</h4><p>${esc(i.struct)}</p><h4>Accessibility</h4>${ul(i.access)}<h4>Environmental strategy</h4>${ul(i.env)}</div><div class="blk"><h4>Regulatory and engineering review required</h4>${ul(i.reg)}</div></div>`}}
let THREE,GLTF,Orbit,renderer;
async function view3d(id){THREE=THREE||await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');
GLTF=GLTF||(await import('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/loaders/GLTFLoader.js')).GLTFLoader;
Orbit=Orbit||(await import('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js')).OrbitControls;
const el=document.getElementById('v3');if(!el)return;if(renderer){renderer.setAnimationLoop(null);renderer.dispose()}
renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.setSize(el.clientWidth,el.clientHeight);el.appendChild(renderer.domElement);
renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.shadowMap.enabled=true;
const sc=new THREE.Scene();sc.background=new THREE.Color(0xdcd7cc);const cam=new THREE.PerspectiveCamera(40,el.clientWidth/el.clientHeight,.1,3000);
sc.add(new THREE.HemisphereLight(0xf4f1ea,0x8a7f6a,1.6));const sun=new THREE.DirectionalLight(0xfff1dc,2.4);sun.position.set(-40,60,40);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sc.add(sun);
const g=await new GLTF().loadAsync('glb/'+id+'.glb');g.scene.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;if(o.material.transparent)o.material.depthWrite=false}});sc.add(g.scene);
const b=new THREE.Box3().setFromObject(g.scene),c=b.getCenter(new THREE.Vector3()),r=b.getSize(new THREE.Vector3()).length();
const gr=new THREE.Mesh(new THREE.CircleGeometry(r*2,64),new THREE.MeshStandardMaterial({color:0xcfc6a8,roughness:1}));gr.rotation.x=-Math.PI/2;gr.position.y=b.min.y-.01;gr.receiveShadow=true;sc.add(gr);
const s=sun.shadow.camera;s.left=s.bottom=-r;s.right=s.top=r;s.far=400;sun.target.position.copy(c);sc.add(sun.target);
cam.position.set(c.x-r*.7,c.y+r*.45,c.z+r*.8);const ctl=new Orbit(cam,renderer.domElement);ctl.target.copy(c);ctl.enableDamping=true;ctl.update();
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;renderer.setAnimationLoop(()=>{if(!document.getElementById('v3')){renderer.setAnimationLoop(null);return}ctl.update();renderer.render(sc,cam)})}
dlg.addEventListener('close',()=>{if(renderer){renderer.setAnimationLoop(null)}});
const L=D.land;document.getElementById('land').innerHTML=`<h2>Sanctuary landscape for the whole ranch</h2><p class="sub">Habitat corridors along every stream and the ridgelines, food forests only on gentle benches, accessible routes near arrival, water kept in the land, and the Conservation Sanctuary as the core. The 63 parcels total ${L.basis.county_gis_acres.toLocaleString()} acres (the brief's ~3,600 acres is a founder decision, L63-D30).</p>
<a href="img/landscape.jpg" target="_blank"><img src="img/landscape.jpg" alt="Landscape concept map of the ranch"></a>
<div class="kv">${Object.entries(L.acres.zones).map(([k,v])=>`${k.replace(/_/g,' ')}: ${v.toLocaleString()} ac`).join('<br>')}<br>food forest candidate: ${L.acres.food_forest_candidate} ac<br>accessible community land: ${L.acres.accessible_community_candidate} ac<br>on mapped landslides: ${L.acres.on_landslide.toLocaleString()} ac<br>archaeologically sensitive: ${L.acres.archaeologically_sensitive.toLocaleString()} ac<br>${Object.entries(L.lengths).map(([k,v])=>k.replace(/_m$/,'').replace(/_/g,' ')+': '+(v/1000).toFixed(1)+' km').join('<br>')}</div>
<div class="blk">${ul(L.principles)}</div>`;
const R=D.reg;document.getElementById('reg').innerHTML=`<h2>The existing collection is preserved</h2><p class="sub">${R.counts.registered_concepts} registered concepts, ${R.counts.drawn_types} drawn types, ${R.counts.instances} instances, ${R.counts.founding_estates} founding estates and ${R.counts.originals} original images are listed unchanged. ${R.open.length} earlier decisions stay open.</p>
<div class="cols"><div class="blk"><h4>Still missing</h4>${ul(R.missing)}</div><div class="blk"><h4>New founder decisions</h4>${ul(R.newdec.map(d=>d.id+': '+d.question))}<h4>Overlaps noted, never merged</h4>${ul(R.dups.map(d=>d.items.join(' / ')+': '+d.note))}</div></div>`;
</script></body></html>"""

if __name__ == "__main__": print(main())
