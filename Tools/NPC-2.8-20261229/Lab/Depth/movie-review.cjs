/** Verify local decoding, seek time and frame diversity on the final H.264 file. */
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const resolve=mod=>require(require.resolve(mod,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const {chromium}=resolve('playwright');
const pub=path.resolve(__dirname,'../../artifacts/Depth'),draft=path.join(__dirname,'proofs');
const executablePath=process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe');
const assert=require('node:assert/strict'),crypto=require('node:crypto');
const images=path.join(__dirname,'tmp');
process.env.TEMP=process.env.TMP=images;
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath,downloadsPath:images,
   args:['--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run',
         '--disable-default-apps','--disable-gpu-shader-disk-cache','--disable-breakpad','--disable-crash-reporter','--disk-cache-dir='+images]});
 try{
   const context=await browser.newContext({offline:true,viewport:{width:960,height:720}});
   await context.route('**/*',route=>route.request().url().startsWith('file:')?route.continue():route.abort());
   const page=await context.newPage();page.setDefaultTimeout(10000);
   await page.goto(pathToFileURL(path.join(pub,'Iris-motion.mp4')).href);
   await page.waitForFunction(()=>{const v=document.querySelector('video');return v&&v.readyState>=2;});
   const clip=await page.locator('video').evaluate(el=>{
      el.pause();el.controls=false;
      return {width:el.videoWidth,height:el.videoHeight,duration:el.duration,decodeError:el.error?.message||null};
   });
   clip.browser=browser.version();
   assert.equal(clip.width,1280);assert.equal(clip.height,960);assert(Math.abs(clip.duration-292/24)<.05);
   clip.seekTests=[];
   for(const f of [1,35,63,86,111,148,184,231,267,292]){
      const time=(f-.5)/24;
      await page.locator('video').evaluate((el,t)=>{el.currentTime=t;},time);
      await page.waitForFunction(t=>{const v=document.querySelector('video');return !v.seeking&&Math.abs(v.currentTime-t)<.025&&v.readyState>=2;},time);
      await page.evaluate(()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(res))));
      const frame=await page.screenshot({path:path.join(draft,'decoded-'+f+'.png')});
      clip.seekTests.push({frame:f,time,sha256:crypto.createHash('sha256').update(frame).digest('hex')});
   }
   clip.uniqueSamples=new Set(clip.seekTests.map(t=>t.sha256)).size;
   assert(clip.uniqueSamples>=9);clip.passed=!clip.decodeError;
   console.log(clip.width,clip.height,clip.duration,clip.uniqueSamples,clip.passed);
   fs.writeFileSync(path.join(pub,'movie-review.json'),JSON.stringify(clip,null,2));
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
