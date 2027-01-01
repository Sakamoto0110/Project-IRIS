// Offline test of the exact classic script in a headless Chromium renderer.
const {root,target,path,fs}=require('./canvas.cjs');
const os=require('node:os');
const assert=require('node:assert/strict');
const scratch=fs.mkdtempSync(path.join(__dirname,'face-test-'));
process.env.TMP=scratch;process.env.TEMP=scratch;process.env.TMPDIR=scratch;
const paths=[__dirname,path.resolve(path.dirname(process.execPath),'..')];
const {chromium}=require(require.resolve('playwright',{paths}));
const exe=process.argv[2]||process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe');
(async()=>{
  assert.equal(path.resolve(os.tmpdir()),scratch);
  let browser;
  try{
    browser=await chromium.launch({headless:true,executablePath:exe,args:[
      '--disable-background-networking','--disable-component-update','--disable-sync',
      '--disable-domain-reliability','--host-resolver-rules=MAP * ~NOTFOUND','--disable-extensions',
      '--no-default-browser-check','--no-first-run'
    ]});
    const context=await browser.newContext({offline:true,serviceWorkers:'block'});
    const page=await context.newPage();
    const faults=[];
    page.on('pageerror',error=>faults.push(String(error)));
    const external=[];
    page.on('request',r=>{if(/^https?:/i.test(r.url()))external.push(r.url())});
    await page.setContent('<!doctype html><meta charset="utf-8"><title>Iris • validação facial</title>');
    await page.addScriptTag({content:fs.readFileSync(path.join(root,'artifacts/Iris/lib/face.js'),'utf8')});
    const imageData='data:image/png;base64,'+fs.readFileSync(path.join(root,'upscaled/A09.png')).toString('base64');
    const result=await page.evaluate(async src=>{
      const reference=new Image();reference.src=src;await reference.decode();
      const rig=window.IrisFace;
      const layer=(w,h)=>{
        const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
        return canvas.getContext('2d',{willReadFrequently:true});
      };
      const sheet=layer(1536,1536);
      const c=layer(384,384);
      const bounds=[816,226,384,384];
      const draw=cfg=>{
        c.setTransform(1,0,0,1,0,0);
        c.drawImage(reference,...bounds,0,0,384,384);
        const before=c.getImageData(0,0,384,384).data;
        c.setTransform(2,0,0,2,-816,-226);
        rig.draw(c,cfg,reference);
        const after=c.getImageData(0,0,384,384).data;
        let changed=0,outside=0,irisLeft=0,irisRight=0;
        for(let i=0;i<after.length;i+=4){
          const x=(i/4%384)+816,y=Math.floor(i/(4*384))+226;
          if(y>400 && y<467 && after[i+1]>after[i]+19 && after[i+1]>after[i+2]+7){
            if(x<1018)irisLeft++;else irisRight++;
          }
          if(after[i]===before[i]&&after[i+1]===before[i+1]&&after[i+2]===before[i+2]&&after[i+3]===before[i+3])continue;
          changed++;
          if(x<864||x>=1184||y<320||y>=576)outside++;
        }
        return {changed,outside,irisLeft,irisRight};
      };
      const states={};
      rig.presets.forEach(({id},i)=>{
        states[id]=draw({preset:id});
        sheet.drawImage(c.canvas,(i%4)*384,Math.floor(i/4)*384);
      });
      const visemes={};
      for(const {id} of rig.visemes)visemes[id]=draw({viseme:id});
      const gaze=[draw({gazeX:-1,gazeY:-1}),draw({gazeX:1,gazeY:1})];
      const asymmetry=[draw({blinkLeft:1}),draw({blinkRight:1})];
      const reset=draw({});
      return {states,visemes,gaze,asymmetry,reset,canvas:sheet.canvas.toDataURL()};
    },imageData);
    assert.deepEqual(external,[]);assert.deepEqual(faults,[]);
    assert.equal(result.states.neutral.changed,0);assert.equal(result.reset.changed,0);
    for(const [id,s] of Object.entries({...result.states,...result.visemes})){
      if(id!=='neutral'&&id!=='rest')assert.ok(s.changed>0,id);
      assert.equal(s.outside,0,id);
    }
    for(const v of result.gaze)assert.ok(v.irisLeft>100&&v.irisRight>100);
    assert.equal(result.asymmetry[0].irisLeft,0);assert.ok(result.asymmetry[0].irisRight>100);
    assert.equal(result.asymmetry[1].irisRight,0);assert.ok(result.asymmetry[1].irisLeft>100);
    const {canvas,...audit}=result;
    fs.writeFileSync(path.join(target,'chromium.png'),Buffer.from(canvas.split(',')[1],'base64'));
    fs.writeFileSync(path.join(target,'chromium.json'),JSON.stringify({browser:browser.version(),offline:true,
      external,faults,...audit},null,2)+'\n');
    console.log(browser.version(),Object.keys(audit.states).length,'expressions,',Object.keys(audit.visemes).length,'voice states, zero external page requests.');
  }finally{
    await browser?.close();
    if(path.dirname(scratch)===__dirname&&path.basename(scratch).startsWith('face-test-'))fs.rmSync(scratch,{recursive:true,force:true,maxRetries:3});
  }
})();
