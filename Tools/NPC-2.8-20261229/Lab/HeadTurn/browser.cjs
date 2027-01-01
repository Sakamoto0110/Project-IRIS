'use strict';
// Standalone browser check. Only data URLs and local script text enter the page.
const {root,fs,path,atlases,x}=require('../Body/runtime.cjs');
const {measure}=require('./checks.cjs');
const assert=require('node:assert/strict');
const os=require('node:os');
const tmp=fs.mkdtempSync(path.join(__dirname,'turn-test-'));
process.env.TMP=tmp;process.env.TEMP=tmp;process.env.TMPDIR=tmp;
const out=path.join(root,'artifacts/HeadTurn');
const {chromium}=x('playwright');
const exe=process.argv[2]||process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe');
(async()=>{
  let browser;
  try{
    assert.equal(path.resolve(os.tmpdir()),tmp);
    browser=await chromium.launch({headless:true,executablePath:exe,args:[
      '--disable-background-networking','--disable-component-update','--disable-sync',
      '--disable-domain-reliability','--host-resolver-rules=MAP * ~NOTFOUND','--disable-extensions',
      '--no-default-browser-check','--no-first-run'
    ]});
    const context=await browser.newContext({offline:true,serviceWorkers:'block'});
    const page=await context.newPage();
    const errors=[],external=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',r=>{if(/^https?:/i.test(r.url()))external.push(r.url())});
    await page.setContent('<!doctype html><meta charset="utf-8"><title>Iris • rotação da cabeça</title>');
    await page.addScriptTag({content:fs.readFileSync(path.join(root,'artifacts/Iris/lib/face.js'),'utf8')});
    await page.addScriptTag({content:fs.readFileSync(path.join(out,'head-turn.js'),'utf8')});
    await page.addScriptTag({content:measure.toString()});
    const files=atlases().base;
    const atlas={};
    for(const id of ['hairFace','earR','earL','top']){
      const {file,rect,origin}=files[id];
      atlas[id]={rect,origin,data:'data:image/png;base64,'+fs.readFileSync(file).toString('base64')};
    }
    const response=await page.evaluate(async base=>{
      const layer=(w,h)=>{
        const canvas=document.createElement('canvas');
        canvas.width=w;canvas.height=h;
        return canvas.getContext('2d',{willReadFrequently:true});
      };
      for(const p of Object.values(base)){
        const img=new Image();img.src=p.data;
        await img.decode();
        p.image=img;
      }
      // Model the app's embedded atlas. The full image is unnecessary at runtime.
      const reference=layer(2048,3072);
      reference.scale(2,2);
      reference.drawImage(base.hairFace.image,...base.hairFace.rect);
      const set={base,reference:reference.canvas};
      const T=window.IrisTurn;
      const audit=window.measure(T,window.IrisFace,set,layer);
      const sheet=layer(1440,1040);
      const looks=[
        {yaw:-12,pitch:-8,earL:11,earR:-20,face:{preset:'shy'}},
        {yaw:0,pitch:-8,earR:-28,earL:28,face:{preset:'laughing'}},
        {yaw:12,pitch:-8,earR:18,earL:-18,face:{preset:'wink'}},
        {yaw:-12,pitch:8,earL:10,earR:7,face:{preset:'worried'}},
        {yaw:0,pitch:8,earL:10,earR:7,face:{preset:'smile',viseme:'A'}},
        {yaw:12,pitch:8,earL:18,earR:-22,face:{preset:'curious',gazeX:.45}}
      ];
      sheet.fillStyle='#27394b';sheet.fillRect(0,0,1440,1040);
      looks.forEach((cfg,i)=>{
        sheet.save();
        sheet.translate(i%3*480,Math.floor(i/3)*520);
        sheet.beginPath();sheet.rect(1,1,478,518);sheet.clip();
        sheet.fillStyle='#3f5660';sheet.fillRect(0,0,480,520);
        sheet.translate(240,257);sheet.scale(1.7,1.7);sheet.translate(-508,-190);
        sheet.drawImage(base.top.image,...base.top.rect);
        T.draw(sheet,{...cfg,supportEars:true},set.reference,base);
        sheet.restore();
      });
      return {audit,sheet:sheet.canvas.toDataURL(),offscreen:typeof OffscreenCanvas!=='undefined'};
    },atlas);
    assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(out,'chromium.png'),Buffer.from(response.sheet.split(',')[1],'base64'));
    fs.writeFileSync(path.join(out,'chromium.json'),JSON.stringify({browser:browser.version(),offline:true,external,errors,
      offscreen:response.offscreen,...response.audit},null,2)+'\n');
    console.log(browser.version(),response.audit.timings,'Tests',response.audit.neutralTests.length,'Network',external.length,'Errors',errors.length);
  }finally{
    await browser?.close();
    if(path.dirname(tmp)===__dirname&&path.basename(tmp).startsWith('turn-test-'))fs.rmSync(tmp,{recursive:true,force:true,maxRetries:3});
  }
})().catch(e=>{console.error(e);process.exitCode=1});
