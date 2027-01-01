/* Decode actual presentation samples, compare them with the known render
   source and reject black, duplicate or misplaced frames. */
const {pub,tmp,mod}=require('./show.cjs'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const clip=path.join(pub,'Iris-long.mp4'),sharp=mod('sharp');
(async()=>{
 const browser=await mod('playwright').chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),args:['--disable-background-networking']});
 const report=[];
 try{
   const page=await browser.newPage({offline:true,viewport:{width:1920,height:1080}});
   await page.goto(pathToFileURL(clip).href);
   await page.waitForFunction(()=>document.querySelector('video')?.readyState>=2);
   for(const n of [0,82,179,233,356,482,550,636,748,854,899]){
     const meta=await page.evaluate(async n=>{
       const v=document.querySelector('video');v.pause();v.controls=false;
       const ready=new Promise(resolve=>v.onseeked=()=>resolve());v.currentTime=(n+.25)/30;
       await ready;return [v.videoWidth,v.videoHeight,v.duration];
     },n);
     assert(meta[0]===1920&&meta[1]===1080&&Math.abs(meta[2]-30)<.01);
     await page.waitForTimeout(135);
     const frame=await page.screenshot({path:path.join(__dirname,'proofs','decoded'+n+'.png')});
     const down=b=>sharp(b).resize(480,270).removeAlpha().raw().toBuffer();
     const a=await down(frame),b=await down(path.join(tmp,'reel',String(n).padStart(4,'0')+'.png'));
     const error=a.reduce((s,v,i)=>s+Math.abs(v-b[i]),0)/a.length;
     report.push({frameIndex:n,meanAbsoluteError:error});
     console.log('Decoded',n,meta,error.toFixed(3));
     assert(error<4);
   }
   fs.writeFileSync(path.join(__dirname,'proofs','decoded.json'),JSON.stringify(report,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
