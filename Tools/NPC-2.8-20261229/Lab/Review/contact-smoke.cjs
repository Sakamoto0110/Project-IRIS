'use strict';
const {start,sharp,fs,path}=require('./browser.cjs'),{pathToFileURL}=require('node:url');
const dir='artifacts/benchmarks/Contact';fs.mkdirSync(dir,{recursive:true});
const data={started:new Date(),checks:[]};
function check(v,name){data.checks.push({name,pass:!!v});if(!v)throw Error(name)}
(async()=>{
 const {page:p,ready,browser,capture,network,errors}=await start(1290,805,1.25);
 p.setDefaultTimeout(9000);
 const state=()=>p.evaluate(()=>IrisContactState());
 async function get(sel,name){
  const wait=p.waitForEvent('download');await p.locator(sel).click();const download=await wait;
  await download.saveAs(dir+'/'+name);return dir+'/'+name;
 }
 async function status(){await ready();await p.waitForFunction(()=>IrisContactState().paused)}
 try{
  await p.goto(pathToFileURL(path.resolve('artifacts/Contact/index.html')).href);
  await p.waitForFunction(()=>window.IrisContactState&&IrisContactState().now>.18);
  await capture('Live',dir);
  check((await state()).mode==='rock','Initial motion');
  for(const [i,id]of ['rock','show','cuddle','play','free'].entries()){
   await p.keyboard.press(String(i+1));const t=(await state()).now;
   await p.waitForFunction(t=>IrisContactState().now>t+.36,t);const s=await state();
   check(s.mode===id&&Math.max(...Object.values(s.drift.hand))<1e-6,'Keyboard pose '+id);
   if(id==='show')await capture('Greeting',dir);
  }
  await p.click('#pause');await status();
  await p.click('#markers');await p.click('#center');await ready();
  const b=await p.locator('#avatar').boundingBox();
  await p.mouse.move(b.x+b.width/2,b.y+b.height*.63);
  await p.mouse.down();await p.mouse.move(b.x+b.width*.90,b.y+b.height*.9,{steps:5});await p.mouse.up();await ready();
  let s=await state();check(s.pos[0]===606&&s.pos[1]===648,'Pointer drag saturates on both axes');
  await p.locator('#a').focus();await p.keyboard.press('Home');await ready();
  check((await state()).pos[2]===-11,'Minimum tilt');
  for(const look of ['base','sage','pajamas']){
   await p.selectOption('#wardrobe',look);await ready();s=await state();
   check(s.look===look&&s.drift.foot.R===0&&s.drift.foot.L===0&&Math.max(...Object.values(s.drift.hand))<1e-6,'Ankles and wrists '+look);
  }
  await capture('Anchors',dir);await p.click('#fit');await p.click('#back');await p.click('#follow');
  await p.setViewportSize({width:956,height:675});await capture('Compact',dir);
  check((await p.locator('#drift').textContent()).includes('0,000'),'Sub-pixel drift display');
  const file=await get('#save','hold.json'),image=await get('#savePng','hold.png'),pose=JSON.parse(fs.readFileSync(file,'utf8'));
  check(pose.format==='Iris-NPC/1'&&pose.pose.look==='pajamas'&&!pose.contact.focus,'Saved clean pose');
  const info=await sharp(image).metadata();check(info.width===2048&&info.height===3072&&info.hasAlpha,'Full transparent export');
  await p.click('#center');await ready();await p.selectOption('#wardrobe','sage');
  await p.locator('#file').setInputFiles(file);await p.waitForFunction(()=>IrisContactState().look==='pajamas');await status();
  check(JSON.stringify((await state()).pos)===JSON.stringify(pose.contact.position),'Restore prop position and tilt');
  const restored=await get('#savePng','restored.png');
  check((await sharp(restored).raw().toBuffer()).equals(await sharp(image).raw().toBuffer()),'Reopened PNG is pixel-identical');
  await p.locator('#file').setInputFiles({name:'broken.json',mimeType:'application/json',buffer:Buffer.from('{"format":"Iris-NPC/1","contact":{"mode":"wrong"}}')});
  await p.waitForFunction(()=>document.querySelector('#details').textContent.startsWith('Selecione'));
  check((await state()).look==='pajamas','Malformed import rejected without loss');
  for(const id of ['cuddle','play','rock','show']){
   await p.locator('#file').setInputFiles('artifacts/exports/Contact/'+id+'-sage.json');
   await p.waitForFunction(id=>IrisContactState().mode===id,id);
   check((await state()).look==='sage','Bundled companion state '+id);
  }
  await p.click('#pause');const t=(await state()).now;await p.waitForFunction(t=>IrisContactState().now>t+.25,t);
  check(!(await state()).paused,'Resumed');
  check(!errors.length&&!network.length,'Offline, no console errors');
 }finally{
  data.errors=errors;data.network=network;data.ended=new Date();
  fs.writeFileSync(dir+'/smoke.json',JSON.stringify(data,null,2));
  console.log({total:data.checks.length,last:data.checks.at(-1),errors,network});
  await browser.close();
 }
})().catch(e=>{console.error(e);process.exitCode=1});
