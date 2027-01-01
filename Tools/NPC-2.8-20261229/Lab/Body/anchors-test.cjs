'use strict';
const {fs,K,Rig:R}=require('./runtime.cjs'),A=global.IrisAnchors;
let seed=0x926a8b;
const uniform=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const results={started:new Date().toISOString(),seed,pinnedFrames:0,checks:0,maxRoundTrip:0,maxPoseError:0,maxRotation:0,positionProjected:0,rotationLimited:0,unexpected:0,nonfinite:0,examples:[]};
for(let i=0;i<1024;i++){
 const item=R.example(R.examples[i%R.examples.length].id);
 for(const id of A.ids)item.pins[id]=A.make(item.body,id);
 const b={...item.body};
 const dx=(uniform()-.5)*115,dy=uniform()*100-10,angle=(uniform()-.5)*28;
 for(let f=0;f<=28;f++){
  const blend=Math.sin(Math.PI*f/28);
  const moved={...b,x:b.x+dx*blend,y:b.y+dy*blend,torso:b.torso+angle*blend,breath:Math.sin(Math.PI*2*f/28)};
  const clamped=A.apply(moved,item.pins);const v=K.forward(clamped.body);
  const saved=R.clean({...item,body:moved});
  const replay=R.clean(JSON.parse(JSON.stringify(saved))),again=K.forward(replay.body);
  results.pinnedFrames++;
  for(const id of A.ids){
   const pin=item.pins[id],err=clamped.errors[id],actual=K.metric(pin.point,v.p[id]);
   const rotErr=Math.abs(K.wrap(v.a[(id.startsWith('wrist')?'hand':'foot')+id.at(-1)]-pin.angle));
   if(!Number.isFinite(actual)||!Number.isFinite(rotErr))results.nonfinite++;
   if(err.clipped)results.positionProjected++;else results.maxPoseError=Math.max(results.maxPoseError,actual);
   if(err.rotation>.001)results.rotationLimited++;else results.maxRotation=Math.max(results.maxRotation,rotErr);
   results.maxRoundTrip=Math.max(results.maxRoundTrip,K.metric(again.p[id],v.p[id]));
   if((f===0||f===28)&&actual>.001||Math.abs(err.position-actual)>.001||Math.abs(err.rotation-rotErr)>.001){
     results.unexpected++;
     if(results.examples.length<4)results.examples.push({i,f,id,actual,rotErr,err});
   }
   results.checks++;
  }
 }
}
results.finished=new Date().toISOString();
results.pass=!results.unexpected&&!results.nonfinite&&results.maxRoundTrip<.001&&results.maxPoseError<=.025&&results.maxRotation<.001;
console.log(results);
fs.mkdirSync('artifacts/benchmarks',{recursive:true});
fs.writeFileSync('artifacts/benchmarks/anchors.json',JSON.stringify(results,null,2));
if(!results.pass)process.exitCode=1;
