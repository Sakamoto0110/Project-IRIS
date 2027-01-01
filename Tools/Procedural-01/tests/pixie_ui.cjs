/** Exercise the export controls against an isolated local library. Use --mock for UI-only checks. */
'use strict';
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const root=path.resolve(__dirname,'..'), evidence=path.join(root,'evidence','pixie-ui');
const mock=process.argv.includes('--mock');
fs.mkdirSync(evidence,{recursive:true});
const folder=fs.mkdtempSync(path.join(evidence,'library-'));
for(const id of ['iris','violeta-api']){
  const src=path.join(root,'artifacts',id),dest=path.join(folder,id);
  fs.mkdirSync(dest);
  for(const file of ['recipe.json','actor.glb','preview.png','pose.blend','pose.html','build.json','reference.json','catalog.json',id+'.zip']){
    if(fs.existsSync(path.join(src,file)))fs.linkSync(path.join(src,file),path.join(dest,file));
  }
}
const service=spawn('python',['-B','-u','app.py','--headless','--root',folder],{cwd:root,windowsHide:true,stdio:['ignore','pipe','inherit']});
let browser;
async function main(){
  const base=await new Promise((ok,fail)=>{
    service.stdout.once('data',v=>ok(v.toString().split(/\s+/)[0]));
    service.on('error',fail);service.once('exit',()=>fail(Error('Local workshop stopped')));
  });
  browser=await chromium.launch({executablePath:process.env.IRIS_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
  const page=await browser.newPage({viewport:{width:1400,height:865}});
  const errors=[], requests=[];
  page.on('pageerror',e=>errors.push(e.message));
  const action=page.locator('#pixieExport'), link=page.locator('#pixieDownload'), generate=page.locator('#generate'), status=page.locator('#pixieState');
  const output='files/violeta-api/violeta-api-pixie.zip';
  const ready=()=>page.waitForFunction(()=>document.getElementById('model').naturalWidth>0);
  await page.goto(base);await ready();
  const layout=async(name,width,height)=>{
    await page.setViewportSize({width,height});
    await page.evaluate(async()=>{
      await Promise.all(document.getAnimations().filter(a=>a instanceof CSSTransition).map(a=>a.finished.catch(()=>{})));
    });
    const clipping=await page.evaluate(()=>{
      const scene=document.querySelector('.scene').getBoundingClientRect();
      return [...document.querySelectorAll('.tools a,#pixie button,#pixie a')].filter(el=>{
        const b=el.getBoundingClientRect();
        return b.width&&(b.right>scene.right||b.left<scene.left||b.bottom>scene.bottom);
      }).map(el=>el.outerHTML);
    });
    assert.deepEqual(clipping,[]);
    await page.screenshot({path:path.join(evidence,name+'.png')});
  };
  assert.equal(await page.locator('#selected').innerText(),'Violeta API');
  assert.match(await page.locator('[data-pack]').innerText(),/estudo/);
  await layout('workshop',1400,865);
  await layout('compact',1024,720);
  await layout('phone',390,830);
  await page.setViewportSize({width:1400,height:865});
  await page.locator('#id').fill('variation-draft');
  // A pending creation must block an export even before the server replies.
  let resumePost;
  const pendingPost=new Promise(ok=>{resumePost=ok});
  await page.route('**/api/generate',async route=>{
    await pendingPost;
    await route.fulfill({status:409,json:{error:'Teste de geração ocupada.'}});
  });
  await generate.click();
  assert.ok(await action.isDisabled()&&await generate.isDisabled());
  resumePost();
  await page.getByText('Teste de geração ocupada.').waitFor();
  assert.ok(await action.isEnabled()&&await generate.isEnabled());
  let release;
  const hold=new Promise(ok=>{release=ok});
  await page.route('**/api/pixie',async route=>{
    requests.push(route.request().postDataJSON());
    if(requests.length===1)return route.fulfill({status:409,json:{error:'Pacote ocupado. Tente novamente.'}});
    if(requests.length===2)return route.fulfill({json:{id:'iris',url:'files/iris/iris-pixie.zip',bytes:8100000,joints:64,clips:22}});
    await hold;
    if(mock)return route.fulfill({json:{id:'violeta-api',url:output,bytes:8745000,joints:64,clips:22}});
    return route.continue();
  });
  await action.click();
  await page.getByText('Pacote ocupado. Tente novamente.').waitFor();
  assert.ok(await link.isHidden()&&await action.isEnabled()&&await generate.isEnabled());
  await action.click();
  await page.getByText(/Não foi possível confirmar/).waitFor();
  assert.ok(await link.isHidden());
  await action.click();
  assert.ok(await action.isDisabled()&&await generate.isDisabled());
  await page.locator('#list [value="iris"]').click();
  assert.ok(await action.isDisabled()&&await generate.isDisabled()&&await link.isHidden());
  assert.match(await status.innerText(),/Violeta API/);
  release();
  await page.waitForFunction(()=>!document.querySelector('#pixieExport').disabled,null,{timeout:120000});
  assert.ok(await link.isHidden());
  await page.locator('#list [value="violeta-api"]').click();
  assert.equal(await page.locator('#id').inputValue(),'variation-draft');
  assert.deepEqual(requests,Array(3).fill({id:'violeta-api'}));
  assert.ok(await link.isVisible(),await status.textContent());
  assert.equal(await link.getAttribute('href'),output);
  assert.match(await status.innerText(),/64 juntas · 22 animações/);
  await ready();
  await layout('ready',1400,865);
  await layout('ready-compact',980,730);
  if(!mock){
    const download=page.waitForEvent('download');
    await link.click();
    const file=await download;
    assert.equal(file.suggestedFilename(),'violeta-api-pixie.zip');
    const bytes=fs.readFileSync(await file.path());
    assert.equal(bytes.toString('ascii',0,2),'PK');
    assert.ok(bytes.length>1024);
    await page.reload();await ready();
    assert.equal(await link.getAttribute('href'),output);
  }
  assert.deepEqual(errors,[]);
  console.log('Pixie workshop action, draft isolation, retry, selection, responsive layouts and '+(mock?'mock response':'download after export and reload')+' passed');
}
main().catch(e=>{console.error(e);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();service.kill()});
