'use strict';
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const lib=n=>require(require.resolve(n,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const tmp=path.join(__dirname,'tmp');
process.env.TEMP=process.env.TMP=tmp;
const clip=path.resolve(__dirname,'../../artifacts/Depth-Hair/Iris-motion.mp4');
(async()=>{
 const browser=await lib('playwright').chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),args:['--disable-background-networking']});
 try{
   const page=await browser.newPage({offline:true,viewport:{width:1280,height:720}});
   await page.goto(pathToFileURL(clip).href);
   await page.waitForFunction(()=>document.querySelector('video')?.readyState>=2);
   for(const n of [4,54,144,190,248]){
     const meta=await page.evaluate(async n=>{
       const v=document.querySelector('video');
       v.pause();v.controls=false;
       const changed=new Promise(resolve=>v.onseeked=()=>resolve());
       v.currentTime=n/30;await changed;
       return [v.videoWidth,v.videoHeight,v.duration];
     },n);
     if(meta[0]!==1280||meta[1]!==720||Math.abs(meta[2]-8.6)>.04)throw Error('Wrong clip length');
     await page.waitForTimeout(100);
     const raw=await page.screenshot({path:path.join(__dirname,'proofs','decoded-'+n+'.png')});
     const stats=await lib('sharp')(raw).stats();
     if(stats.channels[0].stdev<38)throw Error('Bad frame '+n);
     console.log('Decoded',n,meta);
   }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
