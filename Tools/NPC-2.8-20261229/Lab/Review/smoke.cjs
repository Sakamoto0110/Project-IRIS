/* File-protocol acceptance test in a clean, offline Chromium context.
   Playwright drives the actual buttons, pointer events and downloads. */
'use strict';
const {start,fs,sharp,path}=require('./browser.cjs');
const out='artifacts/benchmarks/Editor';
const docs='artifacts/exports/Editor';
for(const f of [out,docs])fs.mkdirSync(f,{recursive:true});
const log={started:new Date(),checks:[],downloads:[],metrics:{}};
const save=()=>fs.writeFileSync(out+'/smoke.json',JSON.stringify(log,null,2));
const check=(ok,msg)=>{log.checks.push({pass:Boolean(ok),label:msg});if(!ok)throw new Error(msg)};
function pngInfo(raw,info){
 let n=0,edges=0,partial=0,minX=info.width,maxX=0,minY=info.height,maxY=0;
 for(let j=3;j<raw.length;j+=4){
  const a=raw[j];if(!a)continue;n++;if(a<255)partial++;
  const x=((j-3)/4)%info.width,y=Math.floor((j-3)/4/info.width);
  if(x===0||y===0||x+1===info.width||y+1===info.height)edges++;
  minX=Math.min(x,minX);maxX=Math.max(x,maxX);minY=Math.min(y,minY);maxY=Math.max(y,maxY);
 }
 return {coverage:n/(info.width*info.height),edges,partial,box:[minX,minY,maxX,maxY]};
}
(async()=>{
 const {page:p,browser,capture,ready,errors,network}=await start(1304,822,1.25);
 p.setDefaultTimeout(8000);
 async function click(s){await p.locator(s).first().click();await ready()}
 async function download(s,filename){
  const wait=p.waitForEvent('download');await p.locator(s).first().click();
  const item=await wait;const target=docs+'/'+filename;await item.saveAs(target);
  log.downloads.push({file:filename,bytes:fs.statSync(target).size});
  return target;
 }
 const read=()=>p.evaluate(()=>IrisLab.state());
 const point=key=>p.evaluate(k=>IrisLab.points()[k],key);
 async function drag(k,dx,dy){
  const box=await p.locator('#overlay').boundingBox(),pt=await point(k);
  const x=box.x+pt[0]*box.width/1024,y=box.y+pt[1]*box.height/1536;
  await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+dx*box.width/1024,y+dy*box.height/1536,{steps:9});await p.mouse.up();await ready();
  return pt;
 }
 async function setRange(sel,val){
  await p.locator(sel).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))},val);await ready();
 }
 async function inspect(name,target,alpha){
  const {data,info}=await sharp(target).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  const stats=pngInfo(data,info);log.metrics[name]=stats;
  check(info.width===2048&&info.height===3072,name+' 2x output');
  check(alpha?stats.coverage>.06&&stats.coverage<.55&&stats.edges===0:stats.coverage===1,name+' alpha and boundaries');
 }
 try{
  await capture('Initial',out);
  const current=await read();
  check(current.pose.L.preset==='wave','Initial wave');
  check(await p.locator('#poses button').count()===14,'Fourteen editable examples');
  await click('#reset');await click('#guides');
  await capture('Skeleton',out);
  const o=await drag('wristR',-125,-130),d=await point('wristR');
  log.metrics.pointerError=Math.hypot(d[0]-o[0]+125,d[1]-o[1]+130);
  check(log.metrics.pointerError<2.5,'Reachable drag, physical pixels to source coordinates');
  await p.keyboard.press('Control+z');await ready();
  check(Math.abs((await point('wristR'))[0]-o[0])<.01,'Undo drag');
  await p.keyboard.press('Control+y');await ready();check(Math.abs((await point('wristR'))[0]-d[0])<.01,'Redo drag');
  const ankle=await drag('ankleL',55,-94),moved=await point('ankleL');
  check(Math.abs(moved[1]-ankle[1]+94)<2.5,'Ankle IK drag');
  const original=await point('hip');await drag('hip',-30,-32);const hip=await point('hip');
  check(Math.abs(hip[0]-original[0]+30)<2.5,'Translate pelvis');
  await click('#reset');
  await click('summary:has-text("Fixar no quadro")');await click('#pin-ankleR');await click('#pin-ankleL');
  const beforeR=await point('ankleR'),beforeL=await point('ankleL');await drag('hip',10,40);
  const afterR=await point('ankleR'),afterL=await point('ankleL');
  check(Math.hypot(afterR[0]-beforeR[0],afterR[1]-beforeR[1])<.02&&Math.hypot(afterL[0]-beforeL[0],afterL[1]-beforeL[1])<.02,'Both ankle targets maintained as hips drop');
  await capture('Pins',out);await click('#pin-ankleR');await click('#pin-ankleL');
  await click('#guides');await click('[data-pose=hello]');await click('[data-camera=L]');
  await click('#inspector button[data-value=fist]');check((await read()).pose.L.preset==='fist','Left fist');
  await click('#inspector button[data-value=open]');await click('#inspector button[data-value=palm]');
  await setRange('#field-digit0',.62);await setRange('#field-digit3',.37);
  const left=(await read()).pose.L;
  check(left.fingers[0]===.62&&left.fingers[3]===.37&&left.palm,'Two selected finger curls and palm');
  await click('button:has-text("Espelhar na outra mão")');
  check((await read()).pose.R.fingers[3]===.37,'Mirror hand independently');
  await click('[data-camera=face]');await click('#inspector [data-value=happy]');
  await click('#inspector [data-value=O]');await setRange('#field-blinkLeft',.98);await setRange('#field-gazeX',.56);
  const f=(await read()).pose.face;
  check(f.preset==='happy'&&f.viseme==='O'&&f.blinkLeft===.98&&f.gazeX===.56,'Face gesture with independent phoneme, blink and gaze');
  await capture('FacialControls',out);
  await p.selectOption('#look','pajamas');await click('[data-camera=full]');await click('[data-bg=clear]');
  await click('#guides');const before=await read();check(before.pose.look==='pajamas','Pajama outfit');
  const j=await download('#save','edited-session.json');
  const cutout=await download('#export','edited-alpha.png');await inspect('cutout',cutout,true);
  await click('#guides');await click('[data-bg=arch]');const arch=await download('#export','edited-arch.png');await inspect('arch',arch,false);
  await click('#reset');await p.setInputFiles('#file',path.resolve(j));await ready();
  await p.waitForFunction(()=>IrisLab.state().pose.look==='pajamas');
  check(JSON.stringify(before)===JSON.stringify(await read()),'JSON roundtrip preserves controls and background');
  const same=await download('#export','after-reload.png');
  const a=await sharp(cutout).raw().toBuffer(),b=await sharp(same).raw().toBuffer();
  check(a.equals(b),'Pixel-identical re-export, no guide overlay');
  for(const bad of ['{',JSON.stringify({format:'Other',keys:[]}),JSON.stringify({...before,keys:Array(17).fill({})})]){
   await p.setInputFiles('#file',{name:'invalid.json',mimeType:'application/json',buffer:Buffer.from(bad)});await ready();
   check(JSON.stringify(before)===JSON.stringify(await read()),'Reject invalid import without replacing pose');
  }
  await p.selectOption('#look','sage');await click('[data-tab=motion]');await click('button:has-text("Exemplo ·")');
  check((await read()).keys.length===4,'Demo timeline contains four editable keys');
  await click('#play');await p.waitForFunction(()=>Number(document.querySelector('#scrub').value)>.03);
  await click('#play');await setRange('#scrub',.44);
  check((await read()).pose.look==='sage','Scrub with sage outfit');
  await click('button:has-text("+ Quadro")');check((await read()).keys.length===5,'Insert keyframe');
  await click('button:has-text("Excluir")');check((await read()).keys.length===4,'Remove keyframe');
  await capture('Timeline',out);
  await download('#save','wave-motion.json');
  const sheet=await download('button:has-text("Baixar folha")','wave-sheet.png');await inspect('sheet',sheet,true);
  for(let i=0;i<16;i++){
   const item=await sharp(sheet).extract({left:(i%4)*512,top:Math.floor(i/4)*768,width:512,height:768}).ensureAlpha().raw().toBuffer({resolveWithObject:true});
   const z=pngInfo(item.data,item.info);check(z.coverage>.12&&z.edges===0,'Sheet cell '+(i+1)+' populated with clear margins');
  }
  await p.setViewportSize({width:988,height:628});await click('[data-camera=R]');await capture('Compact',out);
  check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight),'Compact layout fits viewport');
  check(!network.length,'No network requests');check(!errors.length,'No uncaught page errors');
 }catch(e){log.failure=e.stack;await capture('Failure',out);throw e}
 finally{
  log.finished=new Date();log.errors=errors;log.network=network;log.pass=!log.failure;save();
  console.log(log.checks.length+' assertions. Last:',log.checks.at(-1),log.metrics.pointerError);
  await browser.close();
 }
})().catch(e=>{console.error(e);process.exitCode=1});
