const path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const target=path.resolve(__dirname,'../../artifacts/Depth-Hair/Densidade.html');
process.env.TEMP=process.env.TMP=path.join(__dirname,'tmp');
(async()=>{
const browser=await chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),args:['--disable-background-networking']});
try{
 const p=await browser.newPage({offline:true});
 const errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(target).href);
 for(const width of [1360,1024,760,390,340]){
   await p.setViewportSize({width,height:886});
   const dim=await p.evaluate(()=>[document.body.scrollWidth,document.querySelector('table').getBoundingClientRect().right,document.querySelectorAll('tbody tr').length]);
   console.log(width,dim);
   await p.screenshot({path:path.join(__dirname,'proofs','compare-'+width+'.png'),fullPage:true});
   assert(dim[0]<=width&&dim[1]<=width&&dim[2]===6);
 }
 for(const id of ['crowd','baseline','light','medium','dense','extreme']){
   await p.selectOption('#a',id);
   await p.click('#swap');
   assert.equal(await p.inputValue('#b'),id);
   await p.evaluate(async()=>Promise.all(Array.from(document.images,i=>i.decode())));
   assert((await p.getAttribute('#right','src')).endsWith(id+'.png'));
 }
 await p.locator('input').focus();await p.keyboard.press('Home');assert.equal(await p.inputValue('input'),'0');
 await p.keyboard.press('End');assert.equal(await p.inputValue('input'),'100');assert.equal(errors.length,0);
 console.log('Density comparison passed');
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
