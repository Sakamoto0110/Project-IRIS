const path=require("node:path"), assert=require('node:assert/strict');
const {chromium}=require(require.resolve('playwright',{paths:[process.cwd(),path.dirname(path.dirname(process.execPath))]}));
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 try{
 const page=await browser.newPage({offline:true,viewport:{width:1330,height:840}});
 let errors=[];
 page.on("pageerror",e=>errors.push(String(e)));
 await page.goto(require('node:url').pathToFileURL(path.resolve('optimization/release/index.html')).href);
 const count=await page.evaluate(async()=>{
 const choose=(item,v)=>{item.value=v;item.dispatchEvent(new Event('change'))};
 let n=0;
 for(const a of Array.from(actor.options,o=>o.value)){
   choose(actor,a);
   for(const p of Array.from(profile.options,o=>o.value)){
    choose(profile,p);
    for(const v of Array.from(view.options,o=>o.value)){
     choose(view,v);
     await Promise.all([el('ref').decode(),el('test').decode()]);
     if(!el('ref').naturalWidth||el('ref').naturalHeight!==el('test').naturalHeight)throw Error('pair');
     n++;
    }
   }
 }
 choose(actor,'iris');choose(profile,'play');choose(view,'face');return n;
 });
 assert.equal(count,177);assert.deepEqual(errors,[]);
 for(const width of [1330,390]){
 await page.setViewportSize({width,height:840});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.click('[data-cut="0"]');assert.equal(await page.inputValue('#slide'),'0');
 await page.click('[data-cut="50"]'); await page.focus('#slide');await page.keyboard.press('ArrowLeft');assert.equal(await page.inputValue('#slide'),'49');
 await page.screenshot({path:'optimization/quality/review-'+width+'.png',fullPage:true});
 }
 console.log('Compared',count,'pairs. Responsive checks passed.');
 }finally{await browser.close()}
})().catch(e=>{console.log(e);process.exitCode=1});
