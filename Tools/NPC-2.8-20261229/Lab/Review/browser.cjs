'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{pathToFileURL}=require('node:url');
process.chdir(path.resolve(__dirname,'../..'));
const x=n=>require(require.resolve(n,{paths:[path.resolve(path.dirname(process.execPath),'..'),__dirname]}));
const {chromium}=x('playwright'),sharp=x('sharp');
const url=pathToFileURL(path.resolve('artifacts/Iris/index.html')).href;
async function start(width=1366,height=810,dpr=1){
 try{os.setPriority(0,os.constants.priority.PRIORITY_BELOW_NORMAL)}catch{}
 const errors=[],network=[];
 const browser=await chromium.launch({executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),headless:true,downloadsPath:path.resolve('cache/downloads'),args:['--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-sync','--enable-precise-memory-info','--no-first-run','--disable-prompt-on-repost','--disable-extensions','--disable-breakpad']});
 const context=await browser.newContext({viewport:{width,height},deviceScaleFactor:dpr,offline:true,locale:'pt-BR',acceptDownloads:true});
 const page=await context.newPage();
 page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,500))});
 page.on('pageerror',e=>errors.push(e.message.slice(0,500)));
 page.on('request',r=>{if(/^https?:/i.test(r.url()))network.push(r.url().slice(0,300))});
 try{
  await page.goto(url);
  await page.waitForFunction(()=>window.IrisLab&&window.IrisLab.points().hip,{}, {timeout:8000});
 }catch(e){await browser.close();throw Error(e.message+' '+JSON.stringify(errors))}
 const ready=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
 const capture=async(name,target='reviews')=>{await ready();await page.screenshot({path:target+'/'+name+'.png',animations:'disabled',scale:'css'})};
 return {page,errors,network,browser,capture,ready,context};
}
module.exports={start,sharp,fs,path};
if(require.main===module){
 (async()=>{
  const {browser,page,capture,errors,network}=await start(1366,810,1.25);
  try{
   await capture('ui-main');await page.click('[data-camera=face]');await capture('ui-face');
   await page.setViewportSize({width:1050,height:690});await page.click('[data-camera=L]');await capture('ui-hand');
   await page.setViewportSize({width:900,height:650});await page.click('[data-camera=full]');await page.click('[data-tab=motion]');await capture('ui-compact');
   console.log({errors,network});
  }finally{await browser.close()}
 })().catch(e=>{console.error(e);process.exitCode=1});
}
