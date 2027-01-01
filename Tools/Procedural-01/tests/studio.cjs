/** Real local integration. On Windows use Node with Playwright and Chrome. */
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process'),{pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const root=path.resolve(__dirname,'..'),ev=path.join(root,'evidence');
const folder=fs.mkdtempSync(path.join(ev,'browser-'));
const api=process.argv.includes('--sunburst');
const input=path.join(root,'artifacts',api?'violeta-api':'violeta');
for(const dir of (api?['iris','violeta','violeta-api']:['iris','violeta'])){
 const dest=path.join(folder,dir);fs.mkdirSync(dest);
 for(const f of ['recipe.json','actor.glb','preview.png','pose.blend','pose.html',dir+'.zip'])
  fs.linkSync(path.join(root,'artifacts',dir,f),path.join(dest,f));
}
const srv=spawn('python',['-B','-u','app.py','--headless','--root',folder],{cwd:root,windowsHide:true,stdio:['ignore','pipe','inherit']});
const reported=[];
let browser;
async function main(){
 const base=await new Promise((ok,fail)=>{
    srv.stdout.once('data',v=>ok(v.toString().split(/\s+/)[0]));
    srv.on('error',fail);srv.once('exit',()=>fail(Error('Server stopped')));
 });
 browser=await chromium.launch({executablePath:process.env.IRIS_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',
   headless:true,args:['--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:1400,height:865}});
 page.on('pageerror',e=>reported.push(e.message));
 page.on('console',m=>{if(m.type()==='error')console.error(m.text())});
 await page.goto(base);await page.waitForFunction(()=>document.getElementById('model').naturalWidth>0);
 assert.equal(await page.locator('#selected').textContent(),api?'Violeta API':'Violeta');
 if(api){
   assert.ok(await page.locator('#sunburst').isChecked());
   const image=await page.request.get(base+'sunburst.png');
   assert.ok(image.ok()&&(await image.body()).equals(fs.readFileSync(path.join(root,'reference/Sunburst/violeta-amethyst-up-2x-tta.png'))));
 }
 await page.waitForTimeout(430);
 await page.screenshot({path:path.join(ev,api?'studio-api.png':'studio.png')});
 await page.locator('#id').fill('luz');
 if(!process.argv.includes('--skip-build')){
   await page.locator('#generate').click();
   await page.waitForFunction(()=>document.getElementById('selected').textContent==='Luz',null,{timeout:175000});
   assert.ok(fs.statSync(path.join(folder,'luz/luz.zip')).size>10000);
 }
 const url=pathToFileURL(path.join(input,'pose.html')).href;
 await page.goto(url,{waitUntil:'load'});
 await page.waitForTimeout(1200);
 console.log(await page.locator('#load').textContent());
 assert.ok(await page.locator('#load').isHidden(),JSON.stringify(reported));
 await page.screenshot({path:path.join(ev,api?'pose-api.png':'pose-screen.png')});
 const first=Number(await page.locator('#frame').inputValue());
 await page.locator('#play').click();
 await page.waitForFunction(n=>Number(document.querySelector('#frame').value)!==n,first);
 await page.locator('#play').click();
 const dl=page.waitForEvent('download');
 await page.locator('#save').click();
 const pose=await dl;await pose.saveAs(path.join(folder,'snapshot.glb'));
 const snap=fs.readFileSync(path.join(folder,'snapshot.glb'));
 const gltf=JSON.parse(snap.subarray(20,20+snap.readUInt32LE(12)));
 assert.equal(gltf.skins[0].joints.length,62);assert.ok(!gltf.animations);
 if(api)assert.ok(snap.includes(fs.readFileSync(path.join(root,'reference/Sunburst/violeta-amethyst-up-2x-tta.png'))));
 assert.deepEqual(reported,[]);
 console.log('Studio, viewer and snapshot passed in',folder);
}
main().catch(e=>{console.error(e);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();srv.kill()})
