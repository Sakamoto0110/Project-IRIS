const path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.IRIS_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1300,height:680}});
 await page.goto(pathToFileURL(path.resolve('reference/Rosto.html')).href);
 if(process.argv[2])await page.locator('.photo img').last().evaluate((im,url)=>im.src=url,pathToFileURL(path.resolve(process.argv[2])).href);
 await page.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
 await page.screenshot({path:path.resolve('evidence/compare-face-fit.png')});
 await page.locator('button').click();
 await page.screenshot({path:path.resolve('evidence/compare-face-guides.png')});
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
