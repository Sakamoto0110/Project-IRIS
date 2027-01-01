'use strict';
const {start,sharp,fs,path}=require('./browser.cjs'),{pathToFileURL}=require('node:url');
const dir='artifacts/benchmarks/Actor';fs.mkdirSync(dir,{recursive:true});
const data={started:new Date(),checks:[]};
function check(v,name){data.checks.push({name,pass:!!v});if(!v)throw Error(name)}
(async()=>{
 const {page:p,ready,browser,capture,network,errors}=await start(1200,800,1.25);
 p.setDefaultTimeout(7000);
 const state=()=>p.evaluate(()=>IrisActorState());
 async function get(sel,name){
  const waiting=p.waitForEvent('download');await p.locator(sel).click();const d=await waiting;await d.saveAs(dir+'/'+name);return dir+'/'+name;
 }
 try{
   await p.goto(pathToFileURL(path.resolve('artifacts/Actor/index.html')).href);
   await p.waitForFunction(()=>window.IrisActorState&&IrisActorState().now>.15);
   await capture('Live',dir);
   check((await state()).id==='listen','Initial state');
   await p.mouse.move(680,340);await p.waitForFunction(()=>IrisActorState().pose.face.gazeX>.40);
   check((await state()).pose.body.yaw>1,'Head follows eyes');
   await p.mouse.move(32,340);await p.waitForFunction(()=>IrisActorState().pose.face.gazeX<-.4);
   check((await state()).pose.body.yaw<4,'Gaze changes direction');
   for(const [i,id] of ['listen','hi','finger','think','explain','laugh','surprise','rest'].entries()){
     await p.keyboard.press(String(i+1));
     const t=(await state()).now;await p.waitForFunction(t=>IrisActorState().now>=t+.66,t);
     check((await state()).id===id,'Reaction '+id);
     if(id==='finger'){
      await p.waitForFunction(()=>IrisActorState().pose.R.fingers.every(f=>f>.95));await capture('Fist',dir);
      await p.waitForFunction(()=>IrisActorState().pose.R.fingers.every(f=>f<.1));await capture('Open',dir);
      check(true,'Real-time fingertip curl cycle');
     }
     if(id==='think')await capture('Thought',dir);
   }
   await p.click('#fit');await p.click('#back');await p.click('[data-id=hi]');await p.selectOption('#wardrobe','pajamas');
   await p.waitForFunction(()=>IrisActorState().pose.look==='pajamas'&&IrisActorState().pose.L.preset==='wave');
   check((await state()).full&&!(await state()).arch,'Full body, flat backdrop, pajamas');
   await p.fill('#text','Oi! Tudo bem? Fala, Iris.');await p.click('#speak');
   const shapes=await p.evaluate(async()=>{
    const v=new Set();const t=IrisActorState().now;
    while(IrisActorState().now-t<2.4){v.add(IrisActorState().shape);await new Promise(r=>requestAnimationFrame(r))}
    return [...v];
   });
   data.phonemes=shapes;check(shapes.length>4,'Simulated mouth shapes change');
   await p.click('#pause');await ready();const frozen=await state();await ready();
   check(frozen.paused&&frozen.now===(await state()).now,'Pause is stable');await capture('Paused',dir);
   const pose=await get('#save','from-actor.json'),png=await get('#savePng','from-actor.png');
   const m=await sharp(png).metadata();check(m.width===2048&&m.height===3072&&m.hasAlpha,'2x transparent frame');
   await p.click('a');await p.waitForFunction(()=>window.IrisLab&&IrisLab.points().hip);
   await p.setInputFiles('#file',path.resolve(pose));await p.waitForFunction(()=>IrisLab.state().pose.look==='pajamas');
   const loaded=await p.evaluate(()=>IrisLab.state().pose);
   check(JSON.stringify(frozen.pose)===JSON.stringify(loaded),'Transfer complete pose to editor');
   check(network.length===0&&errors.length===0,'No network requests or page errors');
 }catch(e){data.failure=e.message;await capture('Failure',dir);throw e}
 finally{
  data.errors=errors;data.network=network;data.finished=new Date();data.pass=!data.failure;
  console.log(data.pass,data.checks.length,errors);
  fs.writeFileSync(dir+'/summary.json',JSON.stringify(data,null,2));await browser.close();
 }
})().catch(e=>{console.error(e);process.exitCode=1});
