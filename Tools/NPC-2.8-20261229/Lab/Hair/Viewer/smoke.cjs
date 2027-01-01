/* No network, no active user profiles. Inspect the rendered pixels and exported pose. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const resolve=key=>require(require.resolve(key,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const tmp=path.join(__dirname,'tmp'),draft=path.join(__dirname,'proofs');
for(const folder of [tmp,draft])fs.mkdirSync(folder,{recursive:true});
process.env.TEMP=process.env.TMP=tmp;
const {chromium}=resolve('playwright'),sharp=resolve('sharp');
const root=path.resolve(__dirname,'../../..'),pub=path.join(root,'artifacts','Depth-Hair');
const publish=process.argv.includes('--publish'),quick=process.argv.includes('--quick');
const target=path.join(publish?pub:__dirname,'index.html');
const pageSource=fs.readFileSync(target,'utf8');
const digest=data=>crypto.createHash('sha256').update(data).digest('hex');
const model=name=>Buffer.from(pageSource.match(new RegExp('<script id="'+name+'" type="application/octet-stream">([^<]+)</script>'))[1],'base64');
const revised=model('file'),original=model('original');
const report={date:new Date(),publish,html:digest(pageSource),original:digest(original),revised:digest(revised),checks:0,network:[],errors:[],widths:[]};
const check=(value,name)=>{assert(value,name);report.checks++};
const current=()=>fs.readFileSync(path.join(pub,'Iris-depth.glb'));
if(publish){
 check(!original.equals(revised),'independent versions');
 check(revised.equals(current()),'embedded revised GLB matches supplied model');
 check(original.equals(fs.readFileSync(path.join(root,'artifacts/Depth/Iris-depth.glb'))),'embedded original matches');
}
const snap=async(page,name)=>page.screenshot({path:path.join(draft,name+'.png'),scale:'css',animations:'disabled'});
const executablePath=process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath,downloadsPath:tmp,
 args:['--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-sync','--no-first-run','--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-shader-disk-cache','--disable-breakpad','--disable-crash-reporter','--disk-cache-dir='+tmp]});
 try{
 const context=await browser.newContext({offline:true,acceptDownloads:true,viewport:{width:1280,height:800},deviceScaleFactor:1.25,locale:'pt-BR'});
 await context.route('**/*',route=>{
   const url=route.request().url();
   if(/^(file|data|blob):/.test(url))return route.continue();
   report.network.push(url);return route.abort();
 });
 const p=await context.newPage();p.setDefaultTimeout(14000);
 // Count completed renderer passes without changing production source.
 await p.addInitScript(()=>{
  const gl=WebGL2RenderingContext.prototype,pass=gl.drawArrays;
  window.__paint=[];
  gl.drawArrays=function(...args){const out=pass.apply(this,args);window.__paint.push(performance.now());return out};
 });
 p.on('pageerror',e=>{report.errors.push(e.message);console.log('Page error',e.message)});
 p.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});
 await p.goto(pathToFileURL(target).href);
 const draw=()=>p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))));
 const click=async selector=>{await p.click(selector);await draw()};
 const change=async(selector,v)=>{await p.locator(selector).evaluate((el,v)=>{el.value=String(v);el.dispatchEvent(new Event('input',{bubbles:true}))},v);await draw()};
 const shot=async(label)=>{await draw();await snap(p,label)};
 const stats=async()=>p.locator('#mesh').evaluate(el=>{
   const gl=el.getContext('webgl2'),w=el.width,h=el.height,s=new Uint8Array(w*h*4);
   gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,s);
   let top=h,coverage=0,h1=0;
   for(let i=3;i<s.length;i+=4)if(s[i]){
     top=Math.min(top,h-1-Math.floor((i>>2)/w));coverage++;
     h1=Math.imul((h1^s[i-3]^s[i-2]<<8^s[i-1]<<16^i),16777619);
   }
   return {hash:h1,w,h,top:top/h,coverage:coverage/(w*h),err:gl.getError(),frame:document.querySelector('#frame').value,readout:document.querySelector('#readout').textContent};
 });
 const save=async(selector,file)=>{
   const wait=p.waitForEvent('download');await p.click(selector);const item=await wait;
   const dest=path.join(tmp,file);await item.saveAs(dest);await item.delete();return dest;
 };
 await shot('after');
 check(await p.locator('#load').isHidden(),'viewer initialization '+report.errors);
 const after=report.after=await stats();
 report.dynamic=pageSource.includes('class DraftTiming')?false:true;
 const motion=()=>p.evaluate(()=>window.__paint.length);
 async function still(){
   const start=Date.now();let n=await motion();
   do{
     await p.waitForTimeout(320);
     const current=await motion();if(current===n)return n;n=current;
   }while(Date.now()-start<6500);
   throw Error('Model never settled');
 }
 check(after.err===0&&after.coverage>.12&&after.coverage<.8,'WebGL draws body and hair');
 check(after.top>.07,'space above ears');
 check(after.frame==='1'&&after.readout.startsWith('32°'),'neutral 3/4 face camera');
 check(await p.isEnabled('#save')&&await p.getAttribute('#after','aria-pressed')==='true','edited model active');
 await click('#before');await shot('before');
 const before=report.before=await stats();
 check(before.frame===after.frame&&before.readout===after.readout,'identical camera and frame');
 if(!revised.equals(original))check(before.hash!==after.hash,'toggle changes rendered mesh');
 check(await p.isDisabled('#hairWind')&&await p.isDisabled('#hairActive'),'old version hides dynamic behavior');
 check(await p.isDisabled('#save')&&await p.getAttribute('#before','aria-pressed')==='true','before GLB locked');
 if(!quick){
   const image=await save('#png','before.png');const png=await sharp(image).metadata();
   check(png.format==='png'&&png.hasAlpha&&png.width===before.w&&png.height===before.h,'PNG of old view');
 }
 await p.keyboard.press('b');await draw();
 const restored=report.restored=await stats();
 check(restored.hash===after.hash&&await p.isEnabled('#save'),'B restores exact new model rendering');
 if(!quick){
   await still();
   const idleCount=await motion();await p.waitForTimeout(410);
   check(await motion()===idleCount,'No renders requested for idle pose');
   if(report.dynamic){
     await change('#bodyEdits-yaw',24);
     const restarted=await still();
     report.awakeDraws=restarted-idleCount;
     check(report.awakeDraws>2,'A single yaw edit wakes the paused solver');
     await change('#bodyEdits-nod',13);await still();
     const atRest=await stats();
     await click('[data-view=front]');await click('[data-view=turn]');
     check((await stats()).hash===atRest.hash,'Rotating the camera preserves settled hair on a tilted head');
     await click('#before');await click('#after');
     check((await stats()).hash===atRest.hash,'A/B preserves settled hair on a tilted head');
     await change('#bodyEdits-nod',0);await change('#bodyEdits-yaw',0);await still();
   }
   const queue0=await motion();
   check(await p.inputValue('#hairAmount')==='1'&&await p.inputValue('#hairWind')==='0'&&await p.isEnabled('#hairWind'),'Motion defaults');
   await click('#sway');await p.waitForTimeout(240);await shot('swing');
   const swing=await stats();
   check(swing.hash!==after.hash&&swing.frame==='1','Head demo on static pose');
   await p.waitForFunction(()=>!document.querySelector('#sway').disabled);
   const queue1=await still();report.demoDraws=queue1-queue0;
   check(queue1>queue0+4,'Continuous motion after head demo trigger');
   check(await p.inputValue('#bodyEdits-yaw')==='0'&&await p.inputValue('#bodyEdits-nod')==='0'&&await p.inputValue('#frame')==='1','Head demo preserves edit state');
   await change('#hairAmount',1.4);await change('#hairWind',.78);
   const flow0=await motion();await p.waitForTimeout(260);const windA=await stats();
   await p.waitForTimeout(320);const windB=await stats();
   report.windDraws=(await motion())-flow0;
   check(report.windDraws>1&&await p.locator('#hairAmountValue').textContent()==='140%','Live response to wind');
   if(report.dynamic)check(windA.hash!==windB.hash,'Wind moves visible strands');
   const hairMatrices=async filename=>{
     const bin=fs.readFileSync(await save('#save',filename));
     const doc=JSON.parse(bin.subarray(20,20+bin.readUInt32LE(12)).toString());
     check(!(doc.animations?.length),'Static pose export');
     return doc.skins[0].joints.map(i=>doc.nodes[i]).filter(node=>/^Hair\./.test(node.name)).map(node=>node.matrix);
   };
   const blowing=report.dynamic?await hairMatrices('wind.glb'):[];
   await click('#hairActive');await still();
   if(report.dynamic){
     const rest=await hairMatrices('rest.glb');
     check(blowing.length>0&&blowing.length===rest.length,'Hair joints retained by exported GLB');
     const changes=blowing.map((matrix,i)=>Math.max(...matrix.map((v,j)=>Math.abs(v-rest[i][j]))));
     report.movingExport={changed:changes.filter(v=>v>.00001).length,matrices:rest.length,maxDelta:Math.max(...changes)};
     check(report.movingExport.changed>rest.length/2,'Static GLB holds simulated hair transforms');
   }
   check(await p.isDisabled('#hairWind')&&await p.isEnabled('#hairActive'),'Turning off stops simulation');
   await click('#hairActive');await click('#hairReset');await still();
   check(await p.inputValue('#hairWind')==='0'&&await p.inputValue('#hairAmount')==='1','Hair defaults restored');
   await click('#hairActive');
   await click('[data-view=side]');await shot('side');
   check((await stats()).coverage>.12,'profile view remains focused');
   await click('[data-view=back]');await shot('back');
   await click('[data-view=front]');await shot('front');
   await click('[data-view=turn]');await click('[data-frame="43"]');
   await change('#trim-Smile',27);await p.selectOption('#gripR','Fist');await draw();
   const smile=await stats();await click('#before');await p.keyboard.press('b');await draw();
   check(smile.hash===(await stats()).hash&&smile.frame==='43'&&await p.inputValue('#trim-Smile')==='27'&&await p.inputValue('#gripR')==='Fist','original and new preserve the edits');
   const pose=fs.readFileSync(await save('#save','pose.glb'));
   const bin=bytes=>bytes.subarray(28+bytes.readUInt32LE(12));
   check(bin(pose).equals(bin(revised)),'saved mesh data belongs to revised version');
   await click('details:has(#readState) summary');
   const state=await save('#writeState','pose.json');
   await click('#clear');await click('[data-frame="86"]');
   await p.locator('#readState').setInputFiles(state);
   await p.waitForFunction(()=>document.querySelector('#frame').value==='43');await draw();
   check((await stats()).hash===smile.hash,'restored pose and lens');
   check(await p.getAttribute('#hairActive','aria-pressed')==='false','JSON remembers hair state');
   await click('#fit');await click('#ik');await click('#bones');await change('#depth',8);await shot('joints');
   check((await p.inputValue('#depth'))==='8','IK available after lens change');
   await click('#clear');await click('#bones');await click('#ik');await click('[data-frame="1"]');await click('[data-view=turn]');await click('[data-focus=face]');
   await click('#play');await p.waitForFunction(()=>Number(document.querySelector('#frame').value)>1);await click('#play');
   check((await p.locator('#play').innerText()).includes('Iniciar'),'play and pause');
   await click('[data-frame="1"]');
 }
 for(const [width,height]of [[1420,840],[961,660],[790,656],[650,780],[390,844],[360,750]]){
   await p.setViewportSize({width,height});await draw();
   const layout=await p.evaluate(()=>{const nodes=[...document.querySelectorAll('.head button,.topline button')];
    const positions=nodes.map(e=>e.getBoundingClientRect());
    return {width:innerWidth,body:document.body.scrollWidth,
    overlap:positions.some((a,i)=>positions.some((b,j)=>i<j&&Math.min(a.right,b.right)>Math.max(a.left,b.left)+1&&Math.min(a.bottom,b.bottom)>Math.max(a.top,b.top)+1)),
    visible:positions.every(a=>a.left>=0&&a.right<=innerWidth+1),
    topPixels:Math.max(...positions.map(e=>e.bottom))-document.querySelector('#mesh').getBoundingClientRect().top};
   });
   report.widths.push(layout);
   if([360,790,961].includes(width))await shot('width-'+width);
   check(!layout.overlap&&layout.visible&&layout.body<=width,'layout at width '+width);
 }
 check(!report.errors.length&&!report.network.length,'offline context clean');
 report.pass=true;
 }finally{
   await browser.close();
   fs.writeFileSync(path.join(draft,publish?'review.json':'draft.json'),JSON.stringify(report,null,2));
   console.log({pass:report.pass,checks:report.checks,after:report.after,before:report.before,errors:report.errors,network:report.network});
 }
})().catch(e=>{console.error(e);process.exitCode=1});
