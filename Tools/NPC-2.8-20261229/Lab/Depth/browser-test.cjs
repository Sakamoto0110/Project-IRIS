/** Exercise the local viewer in a disposable offline Chromium context. */
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const resolve=mod=>require(require.resolve(mod,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const {chromium}=resolve('playwright');
const pub=path.resolve(__dirname,'../../artifacts/Depth'),draft=path.join(__dirname,'proofs');
const source=process.argv.includes('--publish')?pub:draft;
const executablePath=process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe');
const assert=require('node:assert/strict');
const artifacts=path.join(__dirname,'tmp');
process.env.TEMP=process.env.TMP=artifacts;
let browser;
const info={};
(async()=>{
 browser=await chromium.launch({headless:true,executablePath,downloadsPath:artifacts,
   args:['--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run',
         '--disable-default-apps','--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader',
         '--disable-gpu-shader-disk-cache','--disable-breakpad','--disable-crash-reporter','--disk-cache-dir='+artifacts]});
 const context=await browser.newContext({offline:true,acceptDownloads:true,viewport:{width:1240,height:810}});
 const bad=[],external=[];
 await context.route('**/*',route=>{
   const p=route.request().url();
   if(p.startsWith('file:')||p.startsWith('data:')||p.startsWith('blob:'))return route.continue();
   external.push(p);return route.abort();
 });
 const page=await context.newPage();
 page.setDefaultTimeout(12000);
 page.on('pageerror',e=>{bad.push(e.message);console.log('ERROR',e.message);});
 page.on('console',msg=>{if(msg.type()==='error'||msg.type()==='warning')console.log('Console',msg.text().slice(0,380));});
 await page.goto(pathToFileURL(path.join(source,'index.html')).href);
 const shot=async id=>{
    await page.evaluate(()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(res))));
    await page.screenshot({path:path.join(draft,'viewer-'+id+'.png')});
 };
 await shot('main');
 console.log('Status',await page.locator('#load').isHidden(),await page.locator('#load').innerText({timeout:1000}));
 assert(await page.locator('#load').isHidden(),'viewer initialization');
 const stats=await page.locator('#mesh').evaluate(el=>{
   const gl=el.getContext('webgl2'),err=gl.getError();
   const p=new Uint8Array(el.width*el.height*4);gl.readPixels(0,0,el.width,el.height,gl.RGBA,gl.UNSIGNED_BYTE,p);
   let count=0;for(let i=3;i<p.length;i+=4)if(p[i])count++;
   return {err,w:el.width,h:el.height,count,coverage:count/(el.width*el.height)};
 });
 console.log(stats);info.webgl=stats;
 assert(stats.err===0&&stats.coverage>.02&&stats.coverage<.7);
 if(process.argv.includes('--quick'))return;
 const click=async q=>page.locator(q).click();
 const change=async(q,v)=>page.locator(q).evaluate((el,x)=>{el.value=String(x);el.dispatchEvent(new Event('input',{bubbles:true}));},v);
 await click('[data-view="front"]');await click('[data-frame="1"]');await click('#bones');await click('#ik');
 await shot('controls');
 const box=await page.locator('#view').boundingBox();
 const ppm=Math.min(box.height/2.08,box.width/1.17);
 const x=box.x+box.width/2+(340-506)/800*ppm;
 const y=box.y+box.height/2-((1465-747)/800-.88)*ppm;
 await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x-74,y-103,{steps:3});await page.mouse.up();
 await change('#depth',14);
 await page.selectOption('#gripR',{value:'Point'});await page.selectOption('#gripL',{value:'Fist'});
 await change('#trim-BlinkR',100);await change('#trim-Smile',72);
 await shot('edited');
 info.edited=await page.locator('#ikNote').innerText();console.log('After drag',info.edited);
 assert(info.edited.startsWith('Arraste um círculo. X -4'),'Wrist drag in X direction');
 for(const [id,name] of [['save','snapshot.glb'],['png','snapshot.png']]){
   const result=page.waitForEvent('download');await click('#'+id);const file=await result;
   await file.saveAs(path.join(draft,name));
   await file.delete();
   info[name]=fs.statSync(path.join(draft,name)).size;console.log(name,info[name]);
 }
 // Keep a matched JSON/GLB pair to demonstrate native pose recovery.
 await click('details:has(#readState) summary');
 const pairPending=page.waitForEvent('download');await click('#writeState');
 const pairJson=await pairPending;
 await pairJson.saveAs(path.join(draft,'snapshot.json'));await pairJson.delete();
 await click('details:has(#readState) summary');
 // Exercise precise coordinates, per-digit curls and body offsets.
 await click('#precision summary');
 await change('#turnEdits-pole',23);await change('#turnEdits-z',16);
 await page.locator('#zPos').fill('17.5');await page.locator('#zPos').press('Tab');
 await click('details:has(#digitEdits) summary');
 await change('#digitEdits-index',-42);
 await click('details:has(#bodyEdits) summary');
 await change('#bodyEdits-nod',-12);await change('#bodyEdits-lower',9);
 await change('#lookEdits-GazeY',55);
 await click('details:has(#readState) summary');
 const pending=page.waitForEvent('download');await click('#writeState');
 const json=await pending,savePath=path.join(draft,'saved-view.json');
 await json.saveAs(savePath);await json.delete();
 const record=JSON.parse(fs.readFileSync(savePath));
 assert.equal(record.current,1);assert.equal(record.edit.angles['hand.R'].z,16);
 assert.equal(record.edit.goals['hand.R'][2],.175);assert.equal(record.edit.body.lower,9);
 assert.equal(record.edit.digits.R.index,-.42);
 await click('#clear');
 await page.locator('#readState').setInputFiles(savePath);
 await page.waitForFunction(()=>document.querySelector('#ioNote').textContent.includes('carregados'));
 assert.equal(await page.locator('#digitEdits-index').inputValue(),'-42');
 assert.equal(await page.locator('#bodyEdits-nod').inputValue(),'-12');
 assert.equal(await page.locator('#lookEdits-GazeY').inputValue(),'55');
 assert.equal(await page.locator('#turnEdits-pole').inputValue(),'23');
 info.jsonRoundTrip=true;
 await page.locator('#readState').setInputFiles({name:'invalid.json',mimeType:'application/json',buffer:Buffer.from('{"schema":"invalid"}')});
 await page.waitForFunction(()=>document.querySelector('#ioNote').textContent.includes('incompatível'));
 assert.equal(await page.locator('#bodyEdits-nod').inputValue(),'-12');
 info.badJsonPreservedState=true;
 await shot('body');
 await click('#clear');
 await click('#precision summary');await click('details:has(#digitEdits) summary');
 await click('details:has(#bodyEdits) summary');await click('details:has(#readState) summary');
 await click('#ik');await click('#bones');await click('[data-frame="43"]');await click('[data-focus="face"]');
 await shot('face');await click('#fit');await click('[data-frame="231"]');await click('[data-view="side"]');
 await shot('bend');
 await click('#play');
 await page.waitForFunction(()=>+document.querySelector('#frame').value>=234);
 await click('#play');
 info.pauseAt=+await page.locator('#frame').inputValue();
 await page.setViewportSize({width:390,height:844});
 await click('[data-view="front"]');await click('[data-frame="35"]');
 await page.evaluate(()=>window.scrollTo(0,0));await shot('mobile');
 info.widths=[];
 for(const [width,height] of [[360,720],[390,844],[680,850],[900,720],[1024,768],[1440,900]]){
   await page.setViewportSize({width,height});
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
   const metrics=await page.evaluate(()=>({
      documentOverflow:document.documentElement.scrollWidth-window.innerWidth,
      sidebarOverflow:document.querySelector('aside').scrollWidth-document.querySelector('aside').clientWidth,
      keyboardHint:document.querySelector('#hint').textContent
   }));
   info.widths.push({width,height,...metrics});
   assert(metrics.documentOverflow<=1&&metrics.sidebarOverflow<=1,JSON.stringify(metrics));
 }
 info.networkRequests=external.length;info.pageErrors=bad;info.browser=browser.version();
 console.log('Offline result',info);
 assert(!bad.length&&!external.length);
 info.passed=true;
 fs.writeFileSync(path.join(source,'viewer-checks.json'),JSON.stringify(info,null,2));
})().catch(err=>{console.error(err);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();});
