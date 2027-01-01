const path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.IRIS_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1120,height:766}});
 await page.goto(pathToFileURL(path.resolve('reference/Comparar.html')).href);
 for (const [i,name,mode] of [[2,'crest'],[3,'plaid'],[1,'face'],[5,'edges'],[6,'tail'],[4,'socks'],[3,'colors',1],[0,'before-after',5],[0,'model',4]]){
   if(mode)await page.locator('#tone button').nth(mode).click();
   await page.locator('#zoom button').nth(i).click();
   await page.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
   await page.screenshot({path:path.resolve('evidence/compare-'+name+'.png')});
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
