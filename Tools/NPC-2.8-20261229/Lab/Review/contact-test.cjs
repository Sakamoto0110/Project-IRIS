'use strict';
const {fs,K,cv,load,canvas,Rig:R}=require('../Body/runtime.cjs');
const os=require('node:os'),crypto=require('node:crypto');
require('../../artifacts/Contact/contact.js');require('../../artifacts/Contact/kitten.js');
const C=globalThis.IrisContact,Cat=globalThis.IrisKitten;
const folder='artifacts/benchmarks/Contact',exp='artifacts/exports/Contact';
for(const dir of [folder,exp])fs.mkdirSync(dir,{recursive:true});
try{os.setPriority(0,os.constants.priority.PRIORITY_BELOW_NORMAL)}catch{}
const log={started:new Date().toISOString(),bounds:C.bounds,static:0,dynamic:0,checks:0,projected:0,failures:[],max:{position:0,handAngle:0,elbow:0,wrist:0,length:0,foot:0,footAngle:0},units:"A09 pixels and degrees"};
const sq=(x,y)=>Math.sqrt(x*x+y*y);
const origin={R:{shoulder:[394,377],elbow:[385,564],wrist:[350,753],ankle:[416,1336]},L:{shoulder:[619,377],elbow:[625,564],wrist:[658,753],ankle:[581,1336]}};
const between=(a,b)=>sq(a[0]-b[0],a[1]-b[1]);
function measure(k,x,tolerance,frame,side){
 if(!Number.isFinite(x)||x>tolerance){
  if(log.failures.length<15)log.failures.push({measurement:k,x,tolerance,when:log.checks,side,target:frame.pos});
 }
 log.max[k]=Math.max(log.max[k],x);
}
function inspect(frame){
 const {pos:[x,y,a],body:{p,q},pose}=frame;log.checks++;
 for(const side of ['R','L']){
  const sign=side==='L'?1:-1,rad=a*Math.PI/180;
  const target=[x+sign*114*Math.cos(rad)-59*Math.sin(rad),y+sign*114*Math.sin(rad)+59*Math.cos(rad)];
  measure('position',between(target,p['wrist'+side]),1e-6,frame,side);
  measure('handAngle',Math.abs((frame.body.a['hand'+side]-(a+sign*(92-(4.5+3*((x-507)/99)**2)*(1-Math.cos(Math.PI*Math.min(1,Math.max(0,(y-528)/120))))))+540)%360-180),1e-6,frame,side);
  measure('elbow',Math.abs(q['flex'+side]),160,frame,side);
  measure('wrist',Math.abs(q['hand'+side]),70,frame,side);
  for(const [s,e]of [['shoulder','elbow'],['elbow','wrist']]){
   measure('length',Math.abs(between(origin[side][s],origin[side][e])-between(p[s+side],p[e+side])),1e-6,frame,side);
  }
  measure('foot',between(origin[side].ankle,p['ankle'+side]),1e-6,frame,side);
  measure('footAngle',Math.abs(frame.body.a['foot'+side]),1e-6,frame,side);
  for(const f of pose[side].fingers)if(!(f>=0&&f<=1))throw Error('Nonfinite hand');
 }
}
let cursor=74228915;const next=()=>((cursor=Math.imul(1664525,cursor)+1013904223>>>0)/4294967296);
const wardrobe=['base','sage','pajamas'];
const sha=s=>crypto.createHash('sha256').update(s).digest('hex');
function writeFile(path,value){fs.writeFileSync(path,JSON.stringify(value,null,2))}
function checks(){
 for(let i=0;i<=33;i++)for(let j=0;j<=40;j++)for(let k=0;k<=22;k++){
  const pos=[408+i*6,488+j*4,k-11];
  inspect(C.build({pos,look:wardrobe[j%3],mode:C.modes[i%4][0],time:6*next(),grip:next()}));log.static++;
 }
 const m=new C.Player();
 for(let i=0;i<90000;i++){
  if(i%38===0){m.mode=C.modes[Math.floor(5*next())][0];m.expression=C.modes[Math.floor(4*next())][0]}
  if(i%3===0&&m.mode==='free'){
   const goal=[277+470*next(),346+404*next(),-24+48*next()];
   m.drag(goal);if(goal.some((k,i)=>Math.abs(k-m.goal[i])>1e-6))log.projected++;
  }
  if(i%52===0){m.grip=next();m.look=wardrobe[Math.floor(next()*3)];m.focus=next()>.36}
  inspect(m.tick([0,.003,1/24,1/60,.05,.115,.5][Math.floor(next()*7)]));log.dynamic++;
 }
}
async function renders(){
 const kit=await load();
 const clips=[],layers=[];
 let idx=0;
 for(const [mode] of C.modes.slice(0,4))for(const look of wardrobe){
  const f=C.build({time:1.35,mode,look}),path=exp+'/'+mode+'-'+look;
  const {c,g}=canvas(2);C.draw(g,f,kit);
  const png=c.toBuffer('image/png');fs.writeFileSync(path+'.png',png);
  const player=new C.Player();
  player.now=1.35;player.mode=mode;player.look=look;player.goal=player.position=f.pos;
  player.weights=['rock','show','cuddle','play'].map(x=>+(mode===x)).concat(1);
  const data={format:'Iris-NPC/1',pose:f.pose,contact:{now:1.35,look,mode,position:player.position,goal:player.goal,
    velocity:[0,0,0],weights:player.weights,focus:true,grip:.49,expression:mode},keys:[],seconds:4,loop:true,background:'clear',color:'#243a42'};
  writeFile(path+'.json',data);
  clips.push({path,sha256:sha(png),matches:JSON.stringify(player.tick(0).pose)===JSON.stringify(f.pose)});
  if(idx++===3){
   const dir=exp+'/Layers';fs.mkdirSync(dir,{recursive:true});
   const compose=canvas(2);
   for(const [name,pass] of [['01-Iris',g=>{R.draw(g,f.pose,kit);C.cuff(g,f,kit)}],['02-Companion',g=>Cat.draw(g,f.companion,false)],['03-Hands',g=>C.hands(g,f)],['04-Paws',g=>Cat.draw(g,f.companion,true)]]){
    const layer=canvas(2);pass(layer.g);
    const buf=layer.c.toBuffer('image/png');fs.writeFileSync(dir+'/'+name+'.png',buf);
    compose.g.drawImage(layer.c,0,0,1024,1536);
    layers.push({name,sha256:sha(buf)});
   }
   const orig=c.getContext('2d').getImageData(0,0,2048,3072).data;
   const flat=compose.g.getImageData(0,0,2048,3072).data;
   const result={pixels:2048*3072,changed:0,maxPremultiplied:0,over3:0};
   for(let i=0;i<orig.length;i+=4){
    let d=Math.abs(orig[i+3]-flat[i+3]);
    for(let j=i;j<i+3;j++)d=Math.max(d,Math.abs(Math.round(orig[j]*orig[i+3]/255)-Math.round(flat[j]*flat[i+3]/255)));
    if(d>0)result.changed++;if(d>3)result.over3++;result.maxPremultiplied=Math.max(d,result.maxPremultiplied);
   }
   log.layerCheck=result;
  }
  if(global.gc)global.gc();
 }
 log.clips=clips;log.layers=layers;
 const bounds=log.raster={renders:0,clipped:0,detachedWrists:0,missingSupport:0,lowAlphaSamples:0};
 let s;
 for(const outfit of wardrobe)for(const [mode] of C.modes.slice(0,4)){
  const m=new C.Player();m.look=outfit;m.mode=mode;
  for(let i=0;i<180;i++){
   if(!s||i%54===0){s=canvas(.3125);if(global.gc)global.gc()}
   const f=m.tick(1/30);
   const {c,g}=s;g.clearRect(0,0,1024,1536);C.draw(g,f,kit);bounds.renders++;
   const px=g.getImageData(0,0,320,480).data;
   const alpha=(x,y)=>px[(Math.round(x)+320*Math.round(y))*4+3];
   let edge=false;
   for(let j=0;j<480;j++)if(alpha(0,j)>2||alpha(319,j)>2||j<320&&(alpha(j,0)>2||alpha(j,479)>2))edge=true;
   if(edge)bounds.clipped++;
   for(const side of ['R','L']){
    const {p,a}=f.body,u=p['wrist'+side],v=p['elbow'+side];
    let gap=false;
    for(let n=-12;n<48;n+=1.5){
     const [x,y]=n<0?[u[0]+(v[0]-u[0])*(-n/190),u[1]+(v[1]-u[1])*(-n/190)]:K.add(u,K.rot([0,n],a['hand'+side]));
     if(alpha(x*.3125,y*.3125)<128){gap=true;bounds.lowAlphaSamples++}
    }
    if(gap)bounds.detachedWrists++;
    if(alpha(f.pos[0]*.3125,(f.pos[1]-35)*.3125)<128)bounds.missingSupport++;
   }
  }
 }
}
(async()=>{
 checks();writeFile(folder+'/checks.json',log);await renders();
 log.finished=new Date().toISOString();
 log.success=log.failures.length===0&&log.clips.every(c=>c.matches)&&!log.raster.clipped&&!log.raster.missingSupport&&!log.raster.detachedWrists;
 writeFile(folder+'/checks.json',log);
 console.log({max:log.max,static:log.static,dynamic:log.dynamic,issues:log.failures.slice(0,2),matches:log.clips.filter(x=>x.matches).length,layerCheck:log.layerCheck,raster:log.raster});
 if(!log.success)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1});
