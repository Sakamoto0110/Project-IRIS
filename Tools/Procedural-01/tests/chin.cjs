/** Capture the embedded actor at the same neutral pose from four angles. */
'use strict';
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const {chromium} = require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));

(async()=>{
 const [source,folder] = process.argv.slice(2);
 fs.mkdirSync(folder,{recursive:true});
 const browser = await chromium.launch({executablePath:process.env.IRIS_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-unsafe-swiftshader']});
 try {
   const page = await browser.newPage({viewport:{width:1220,height:810}});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.resolve(source,'pose.html')).href);
   await page.locator('[data-frame="1"]').first().click();
   for(const [name,view,dy] of [['front','front',0],['tilt','front',36],['turn','turn',0],['profile','side',0]]) {
     await page.locator('[data-view="'+view+'"]').click();
     await page.locator('[data-focus="face"]').click();
     const box=await page.locator('#mesh').boundingBox();
     const x=box.x+box.width*.5,y=box.y+box.height*.5;
     if(dy) {
       await page.mouse.move(x-145,y);
       await page.mouse.down();
       await page.mouse.move(x-145,y+dy);
       await page.mouse.up();
     }
     await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
     await page.screenshot({path:path.join(folder,name+'.png'),clip:{x:Math.round(x-216),y:Math.round(y-186),width:432,height:420}});
   }
   if(errors.length)throw new Error(errors.join('\n'));
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1;});
