'use strict';
const fs=require('node:fs'), path=require('node:path'), {pathToFileURL}=require('node:url');
const base=path.resolve(__dirname,'../..'), dest=path.join(base,'artifacts/reports/ContactAudit');
const temp=path.join(__dirname,'work');
fs.mkdirSync(temp,{recursive:true});
for(const k of ['TMP','TEMP','TMPDIR'])process.env[k]=temp;
const use=n=>require(require.resolve(n,{paths:[path.resolve(path.dirname(process.execPath),'..'),__dirname]}));
const {chromium}=use('playwright'), sharp=use('sharp');
const manifest={cases:[],errors:[],network:[]};
async function run(){
 const browser=await chromium.launch({
  executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),headless:true,
  downloadsPath:temp,args:['--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-sync','--no-first-run','--disable-extensions','--disable-breakpad','--disable-crash-reporter','--host-resolver-rules=MAP * ~NOTFOUND']});
 try{
 const ctx=await browser.newContext({viewport:{width:1360,height:850},deviceScaleFactor:1,locale:'pt-BR',offline:true,acceptDownloads:true});
 const p=await ctx.newPage();
 p.on('request',r=>{if(/^https?:/.test(r.url()))manifest.network.push(r.url())});
 p.on('pageerror',e=>manifest.errors.push(e.message));
 p.setDefaultTimeout(10000);
 await p.goto(pathToFileURL(path.join(base,'artifacts/Contact/index.html')).href);
 await p.waitForFunction(()=>window.IrisContactState?.().now>.2);
 const ready=()=>p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(1)))));
 const setter=async (look,x,y,a,grip)=>{
  await p.evaluate(([look,x,y,a,grip])=>{
   const set=(k,v,t='input')=>{const i=document.querySelector('#'+k); i.value=v; i.dispatchEvent(new Event(t,{bubbles:true}))};
   set('wardrobe',look,'change'); set('grip',grip); set('x',x); set('y',y); set('a',a);
  },[look,x,y,a,grip]); await ready();
 };
 const state=()=>p.evaluate(()=>window.IrisContactState());
 const snap=async (id,grip)=>{
  const data=await state();
  const download=p.waitForEvent('download');
  await p.click('#savePng');
  const file=await download;
  let buf;
  for(let attempt=0;attempt<6;attempt++){
   try{buf=await fs.promises.readFile(await file.path());break}
   catch(e){if(attempt===5)throw e;await new Promise(r=>setTimeout(r,150*(attempt+1)))}
  }
  const meta=await sharp(buf).metadata();
  if(meta.width!==2048||meta.height!==3072||!meta.hasAlpha)throw Error('Export format mismatch');
  await sharp(buf).extract({left:224,top:520,width:1600,height:1200}).png().toFile(path.join(temp,id+'.png'));
  const geometry=await p.evaluate(({pos,look,now,grip})=>{
   const f=IrisContact.build({pos,look,time:now,grip});
   const out={};
   for(const side of ['L','R']){
    const elbow=f.body.p['elbow'+side],wrist=f.body.p['wrist'+side];
    const fore=Math.atan2(wrist[1]-elbow[1],wrist[0]-elbow[0])*180/Math.PI;
    const hand=90+f.body.a['hand'+side];
    out[side]={elbow,wrist,fore,hand,axisChange:Math.abs((hand-fore+540)%360-180)};
   }
   return out;
  },{...data,grip});
  manifest.cases.push({id,grip,...data,geometry});
  await file.delete();
 };
 await p.click('#pause');await ready();
 await p.screenshot({path:path.join(dest,'Normal.png')});
 await setter('base',507,559,0,.49);await snap('base-center',.49);
 await setter('base',408,648,11,1);await snap('base-lo-left-plus-1',1);
 await setter('pajamas',606,488,-11,0);await snap('pajamas-hi-right-minus-0',0);
 await setter('sage',408,488,11,1);await snap('sage-hi-left-plus-1',1);
 console.log('Quick samples available.');
 for(const look of ['base','sage','pajamas']){
  if(look!=='base'){await setter(look,507,559,0,.49);await snap(look+'-center',.49)}
  for(const x of [408,606])for(const y of [488,648])for(const a of [-11,11])for(const grip of [0,1]){
   const id=[look,y===488?'hi':'lo',x===408?'left':'right',a<0?'minus':'plus',grip].join('-');
   if(manifest.cases.some(c=>c.id===id))continue;
   await setter(look,x,y,a,grip); await snap(id,grip);
  }
 }
 for(const look of ['base','sage','pajamas']){
  await setter(look,507,559,0,.49);
  for(const mode of ['rock','show','cuddle','play']){
   await p.click('[data-id='+ mode +']');
   const t=(await state()).now;
   await p.waitForFunction(t=>IrisContactState().now>t+.75,t);
   await p.click('#pause');await ready();
   await snap(look+'-'+mode,.49);
  }
 }
 await setter('sage',507,559,0,.49);
 const r=await p.locator('#avatar').boundingBox();
 await p.mouse.move(r.x+r.width*.5,r.y+r.height*.64);
 await p.mouse.down();await p.mouse.move(r.x+r.width*.67,r.y+r.height*.54,{steps:8});
 await p.mouse.up();await ready();manifest.drag=await state();
 await p.click('#fit');await p.click('#back');await ready();await p.screenshot({path:path.join(dest,'Wide.png')});
 console.log('Captured',manifest.cases.length);
 }finally{
  fs.writeFileSync(path.join(dest,'states.json'),JSON.stringify(manifest,null,2)+'\n');
  await browser.close()
 }
}
run().catch(err=>{console.error(err);process.exitCode=1});
