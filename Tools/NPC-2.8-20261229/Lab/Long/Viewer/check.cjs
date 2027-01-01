const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url');
const lib=k=>require(require.resolve(k,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const tmp=path.resolve(__dirname,'tmp'),proof=path.resolve(__dirname,'proofs');
for(const folder of [tmp,proof])fs.mkdirSync(folder,{recursive:true});
process.env.TEMP=process.env.TMP=tmp;
const {chromium}=lib('playwright'),sharp=lib('sharp');
const dest=path.resolve(__dirname,'../../../artifacts/Depth-Long');
const digest=f=>crypto.createHash('sha256').update(f).digest('hex');
const target=path.join(dest,'index.html'),source=fs.readFileSync(target,'utf8');
const report={html:digest(source),model:digest(fs.readFileSync(path.join(dest,'Iris-long.glb'))),checks:0,errors:[],network:[]};
function ok(a,msg){assert(a,msg);report.checks++}
ok(digest(Buffer.from(source.match(/id="file">([^<]*)<\/script>/)[1],'base64'))===report.model,'Published GLB matches');
const quick=process.argv.includes('--quick');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),downloadsPath:tmp,
 args:['--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-sync','--no-first-run','--enable-webgl','--disable-gpu-shader-disk-cache','--disable-breakpad','--disable-crash-reporter','--disk-cache-dir='+tmp]});
 try{
 const context=await browser.newContext({offline:true,acceptDownloads:true,viewport:{width:1360,height:820},deviceScaleFactor:1.25,locale:'pt-BR'});
 await context.route('**/*',route=>{const url=route.request().url();if(/^(file|data|blob):/.test(url))return route.continue();report.network.push(url);return route.abort()});
 const p=await context.newPage();p.setDefaultTimeout(10000);
 p.on('pageerror',e=>{report.errors.push(e.message);console.log('Page error',e.message)});
 p.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});
 await p.addInitScript(()=>{
   const gl=WebGL2RenderingContext.prototype,orig=gl.drawArrays;
   window.__paints=0;
   gl.drawArrays=function(...args){window.__paints++;return orig.apply(this,args)};
 });
 const shot=name=>p.screenshot({path:path.join(proof,name+'.png'),scale:'css',animations:'disabled'});
 const wait=async()=>p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
 const stats=()=>p.evaluate(()=>[...document.querySelectorAll('canvas.model')].map(e=>{
   const gl=e.getContext('webgl2'),w=e.width,h=e.height,rgba=new Uint8Array(w*h*4);
   gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
   let opaque=0,hash=1,top=h;
   for(let i=0;i<rgba.length;i+=4){if(rgba[i+3]>128){opaque++;top=h-1-Math.floor(i/(w*4))}hash=Math.imul(hash^rgba[i],16777619)}
   return {w,h,opaque:opaque/(w*h),top:top/h,hash,error:gl.getError()};
 }));
 const click=async id=>{await p.click(id);await wait()};
 const seek=async frame=>{await p.locator('#frame').evaluate((el,n)=>{el.value=n;el.dispatchEvent(new Event('input'))},frame);await wait()};
 await p.goto(pathToFileURL(target).href);await wait();await shot('desktop');
 console.log('Load',await p.locator('#load').innerText(),report.errors);
 ok(await p.locator('#load').isHidden(),'Viewer initialized');
 report.initial=await stats();console.log(report.initial);
 ok(report.initial.every(item=>item.opaque>.08&&item.error===0),'Visible geometry');
 ok(report.initial[0].top>.035,'Camera headroom');
 ok(await p.locator('#frame').inputValue()==='1','Initial frame');
 await click('#chapters button:nth-child(5)');
 ok(await p.locator('#frame').inputValue()==='601','Gust cue');
 ok(await p.locator('#wind strong').innerText()==='0%'||Number.parseInt(await p.locator('#wind strong').innerText())>0,'Wind value shown');
 const expected=require('../trace.json').map(t=>Math.hypot(t.windX,t.windZ)),peak=Math.max(...expected);
 await seek(expected.indexOf(peak)+1);
 ok(await p.locator('#wind strong').innerText()==='100%','Peak wind');
 await seek(1);ok(await p.locator('#wind strong').innerText()==='0%','No wind at rest');
 await seek(688);
 ok(await p.locator('#wind strong').innerText()===Math.round(100*expected[687]/peak)+'%','Wind readout synchronized');
 await click('#trace');await click('#presets button:last-child');await shot('trails');
 const stats2=await stats();
 ok(stats2[0].hash!==report.initial[0].hash,'Clip changes vertices');
 ok(await p.locator('#trace').getAttribute('title')==='Rastro de 20 pontas nos últimos 0,6 segundos','All paths tracked');
 ok(await p.locator('#wide .overlay').evaluate(el=>el.getContext('2d').getImageData(0,0,el.width,el.height).data.some(x=>x>0)),'Trail pixels');
 await click('#trace');
 for(const width of [1230,985,771,660,610,540,436,410,381,350]){
   await p.setViewportSize({width,height:770});await wait();
   const dim=await p.evaluate(()=>[document.body.scrollWidth,document.querySelector('#frame').getBoundingClientRect().bottom,document.querySelector('#presets').getBoundingClientRect().right]);
   console.log(width,dim);
   if([985,660,410,350].includes(width))await shot('width-'+width);
   ok(dim[0]<=width&&dim[1]<771&&dim[2]<=width,'Fits '+width);
 }
 if(quick)return;
 await p.setViewportSize({width:1160,height:714});await wait();
 await seek(1);
 for(const key of ['front','side','rear','shoulder','quarter']){
   await click('#views [data-angle='+key+']');
   const metric=await stats();
   ok(metric[0].opaque>.08&&metric[0].error===0,'Visible '+key);
   await shot(key);
 }
 await click('#detail');ok(await p.locator('#close').isHidden(),'Single camera');
 await click('#detail');ok(await p.locator('#close').isVisible(),'Dual cameras');
 const initial=(await stats())[0].hash;
 const box=await p.locator('#wide').boundingBox();
 await p.mouse.move(box.x+200,box.y+175);await p.mouse.down();await p.mouse.move(box.x+305,box.y+180,{steps:4});await p.mouse.up();await wait();
 ok((await stats())[0].hash!==initial,'Camera rotates');
 await click('[data-zoom=reset]');ok((await stats())[0].hash===initial,'Reset recovers initial camera');
 await click('#next');ok(await p.inputValue('#frame')==='2','Forward step');
 await p.keyboard.press('ArrowLeft');await wait();ok(await p.inputValue('#frame')==='1','Keyboard step back');
 await click('#prev');ok(await p.inputValue('#frame')==='1','Frame floor');
 await p.selectOption('#rate','.25');await click('#play');await p.waitForTimeout(690);await click('#play');
 report.slow=Number(await p.inputValue('#frame'));
 ok(report.slow>=3&&report.slow<17,'Quarter speed');
 await click('#loop');await p.selectOption('#rate','2');await seek(896);await click('#play');await p.waitForTimeout(120);
 ok(await p.inputValue('#frame')==='900'&&await p.locator('#play strong').innerText()==='Iniciar','End stop');
 await click('#loop');await seek(896);await click('#play');await p.waitForTimeout(120);await click('#play');
 ok(+await p.inputValue('#frame')<896,'Loop wraps');
 const download=p.waitForEvent('download');await click('#save');const item=await download;
 const png=path.resolve(tmp,'export.png');await item.saveAs(png);await item.delete();
 const info=await sharp(png).metadata();report.png=[info.width,info.height];
 ok(info.format==='png'&&info.hasAlpha&&info.width>900,'Transparent full-resolution PNG');
 await wait();const count=await p.evaluate(()=>window.__paints);await p.waitForTimeout(410);
 ok(count===await p.evaluate(()=>window.__paints),'No rendering at rest');
 ok(report.errors.length===0&&report.network.length===0,'No browser errors or external requests');
 report.pass=true;
 }finally{await browser.close();fs.writeFileSync(path.join(proof,quick?'quick.json':'checks.json'),JSON.stringify(report,null,2));console.log(report)}
})().catch(e=>{console.error(e);process.exitCode=1});
