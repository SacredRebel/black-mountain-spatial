const {chromium,devices} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const {mkdirSync,writeFileSync} = require('node:fs');
const {join} = require('node:path');
const output=process.env.STUDY_EVIDENCE || '../v21b-delivery/gameplay';
const captureOnly=process.env.STUDY_CAPTURE_ONLY==='1';
const base=process.env.STUDY_URL || 'http://127.0.0.1:3000/twin/';
mkdirSync(output,{recursive:true});
const tests=[];
async function toggleRendering(page, enabled) {
  if (!captureOnly) return;
  await page.evaluate(enabled => {
    const renderer=window.__twin.renderer;
    window.studyOriginalRender ??= renderer.render;
    renderer.render=enabled ? window.studyOriginalRender : ()=>{};
  },enabled);
}
async function configureCapture(page) {
  await page.route('https://fonts.googleapis.com/**',route=>route.abort());
  await page.addInitScript(()=>{
    const schedule=window.requestAnimationFrame.bind(window);
    let paused=true, deferred=null;
    window.requestAnimationFrame=callback=>{
      if (paused && callback.name==='frame') {
        deferred=callback;
        return 0;
      }
      return schedule(time=>{
        if (paused && callback.name==='frame') deferred=callback;
        else callback(time);
      });
    };
    window.stepCaptureFrame=()=>new Promise(resolve=>schedule(time=>{
      if (deferred) {
        const frame=deferred;
        deferred=null;
        frame(time);
      }
      resolve();
    }));
    window.setCapturePause=value=>{
      paused=value;
      if(!paused&&deferred){schedule(deferred);deferred=null;}
    };
  });
}
const snapshots=[];
const failures=[];
const log=(name,detail={})=>{tests.push({name,...detail}); console.log(name,JSON.stringify(detail));};
const captures=async(page,name)=>{
  await page.evaluate(()=>window.stepCaptureFrame());
  if (process.env.STUDY_SKIP_CAPTURES !== '1') {
    try { await page.screenshot({path:join(output,name+'.png'),timeout:20000}); }
    catch(error) { console.warn('Screenshot '+name+' failed: '+error.message); }
  }
  const counts=await page.evaluate(()=>{
    const t=window.__twin;
    return {study:t.study,camera:t.camera.position.toArray(),calls:t.renderer.info.render.calls,
      triangles:t.renderer.info.render.triangles,geometries:t.renderer.info.memory.geometries,textures:t.renderer.info.memory.textures,
      webgl:t.renderer.getContext().getParameter(t.renderer.getContext().RENDERER)};
  });
  snapshots.push({name,...counts});
};
async function enter(page,id,lod){
  await page.evaluate(({id,lod})=>{
    document.querySelector('#study-ui').open=true;
    const select=document.querySelector('#study-destination');
    document.querySelector('#study-quality').value=lod===0?'detailed':'auto';
    select.selectedIndex=[...select.options].findIndex(o=>o.textContent.includes(id));
    if(select.selectedIndex<0) throw Error('Unavailable: '+id);
    document.querySelector('#study-enter').click();
  },{id,lod});
  await page.waitForFunction(lod=>window.__twin?.study?.lod===lod ||
    document.querySelector('#study-status').textContent.startsWith('Study unavailable'),lod,{timeout:45000,polling:200});
  assert.equal(await page.evaluate(()=>window.__twin.study?.lod),lod,await page.locator('#study-status').textContent());
  assert.equal(await page.evaluate(()=>window.__twin.renderer.shadowMap.enabled),lod===0);
}
async function keyWalk(page,key,predicate,timeout=45000){
  await page.keyboard.down('Shift');
  await page.keyboard.down(key);
  await toggleRendering(page,false);
  await page.evaluate(()=>window.setCapturePause(false));
  try {await page.waitForFunction(predicate,null,{timeout,polling:100});}
  finally {await page.keyboard.up(key); await page.keyboard.up('Shift'); await page.evaluate(()=>window.setCapturePause(true)); await toggleRendering(page,true);}
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,
  args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const errors=[];
 try {
  const page=await browser.newPage({viewport:{width:960,height:640}});
  page.on('pageerror',e=>errors.push(e.message));
  const checkDiagnostics=message=>{
    const detail=message.text();
    if (/THREE\.WebGLProgram|Study daylight unavailable/.test(detail)) errors.push(detail);
    if (message.type()==='warning') console.warn(detail);
  };
  page.on('console',checkDiagnostics);
  await configureCapture(page);
  await page.goto(base,{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__twin && !document.querySelector('#study-ui').hidden,null,{timeout:45000,polling:200});
  assert.equal(await page.evaluate(()=>document.querySelector('#scen button').getAttribute('aria-pressed')), 'true');
  log('Recorded terrain loaded with scenario zero');

  const oak=await page.locator('#study-destination option').allTextContents();
  if(oak.some(name=>name.includes('Oak'))){
    await enter(page,'Oak',0);
    await captures(page,'oak-arrival');
    await keyWalk(page,'w',()=>window.__twin.study.position[2]<6.9);
    await captures(page,'oak-interior');
    log('Oak entrance crossed with keyboard',await page.evaluate(()=>window.__twin.study));
    await page.evaluate(()=>{
      document.querySelector('#study-anchor').value='upper-landing';
      document.querySelector('#study-jump').click();
      document.querySelector('#study-eye').click();
      document.querySelector('#study-turn').click();
    });
    await page.evaluate(()=>window.stepCaptureFrame());
    const upstairs=await page.evaluate(()=>({position:window.__twin.study.position,camera:window.__twin.camera.position.toArray()}));
    assert.ok(upstairs.position[1]>3.4);
    assert.ok(Math.abs(upstairs.camera[1]-upstairs.position[1]-1.2)<.02);
    log('Verified navigation point and seated height at Oak upper landing',upstairs);
    await page.keyboard.press('Digit2');
    await page.waitForFunction(()=>!window.__twin.study&&document.querySelector('#scen button:nth-child(2)').getAttribute('aria-pressed')==='true',null,{polling:200});
    assert.equal(await page.evaluate(()=>window.__twin.renderer.shadowMap.enabled),false);
    log('Oak interior rollback returned to geographic terrain and switched scenario');
  }
  await enter(page,'Majestic',0);
  await captures(page,'majestic-arrival');
  await keyWalk(page,'w',()=>window.__twin.study.position[2]<8.3);
  await keyWalk(page,'a',()=>window.__twin.study.position[0]<4.5);
  await captures(page,'majestic-soundstage');
  log('Majestic entrance and soundstage doorway crossed',await page.evaluate(()=>window.__twin.study));
  await enter(page,'Living Water',0);
  await captures(page,'water-arrival');
  await keyWalk(page,'w',()=>window.__twin.study.position[2]<7.5,75000);
  await captures(page,'water-pavilion');
  log('Living Water causeway and pavilion threshold crossed',await page.evaluate(()=>window.__twin.study));
  await page.locator('#study-ui summary').click();
  await page.locator('#study-return').click();
  assert.equal(await page.evaluate(()=>window.__twin.study),null);
  await captures(page,'landscape-after-return');

  await page.evaluate(()=>{
    document.querySelector('#study-quality').value='auto';
    document.querySelector('#study-enter').click();
  });
  await page.waitForFunction(()=>window.__twin.study?.lod===1,null,{polling:200});
  log('Auto selected compact geometry on software graphics');
  await page.evaluate(()=>{
    document.querySelector('#study-return').click();
    document.querySelector('#study-quality').value='detailed';
  });
  let failedRequest=false;
  await page.route('**/models/study-packs/models/living-water/lod-0.glb',route=>{
    failedRequest=true;
    return route.fulfill({headers:{'Cache-Control':'no-store'},body:'deliberately invalid payload'});
  });
  await page.evaluate(()=>document.querySelector('#study-enter').click());
  await page.waitForFunction(()=>document.querySelector('#study-status').textContent.includes('Study unavailable.'),null,{polling:200});
  assert.equal(await page.evaluate(()=>window.__twin.study),null);
  assert.ok(failedRequest);
  await page.unroute('**/models/study-packs/models/living-water/lod-0.glb');
  await enter(page,'Living Water',0);
  log('Corrupt asset rejected and retry recovered');

  const mobile=await browser.newPage({...devices['Pixel 5'],viewport:{width:390,height:844}});
  mobile.on('pageerror',e=>errors.push(e.message));
  mobile.on('console',checkDiagnostics);
  await configureCapture(mobile);
  await mobile.goto(new URL('?community=synthetic',base).href,{waitUntil:'domcontentloaded'});
  await mobile.waitForFunction(()=>window.__twin && !document.querySelector('#study-ui').hidden,null,{polling:200});
  await enter(mobile,'Living Water',1);
  const start=await mobile.evaluate(()=>window.__twin.study.position[2]);
  const stick=await mobile.locator('#joy').boundingBox();
  const cdp=await mobile.context().newCDPSession(mobile);
  const px=stick.x+stick.width/2, py=stick.y+stick.height/2-43;
  await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:px,y:py}]});
  await mobile.evaluate(()=>window.setCapturePause(false));
  await mobile.waitForFunction(start=>window.__twin.study.position[2]<start-.25,start,{timeout:30000,polling:100});
  await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  await mobile.evaluate(()=>window.setCapturePause(true));
  await captures(mobile,'synthetic-community-mobile');
  log('Second community fixture loaded compact LOD and responded to touch',await mobile.evaluate(()=>window.__twin.study));
  assert.deepEqual(errors,[]);
 } catch(error){failures.push(error.stack);process.exitCode=1;}
 finally {
  await browser.close();
  writeFileSync(join(output,'browser-run.json'),JSON.stringify({browser:'Chromium with SwiftShader',rendering:captureOnly?'Rendered stills. The renderer was paused during desktop keyboard input to isolate simulation on software graphics.':'Continuous rendering between captures.',snapshots,tests,errors,failures},null,2)+'\n');
 }
})();
