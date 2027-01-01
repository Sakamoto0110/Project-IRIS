/* A real-time offline scrub test. The number of rendered frames is measured,
   not inferred from the requested duration. Writes are bounded and local. */
'use strict';
const {fs,path,cv,Rig,F,K,H,load,canvas}=require('./runtime.cjs');
const crypto=require('node:crypto'),os=require('node:os'),perf=require('node:perf_hooks').performance;
const [tag,minutes='60',freq='8']=process.argv.slice(2);
if(!/^[a-zA-Z0-9_-]+$/.test(tag)||!(Number(minutes)>0&&Number(minutes)<=300)||!(+freq>=1&&+freq<=30))throw Error('Usage: soak.cjs tag 60 8');
const output='artifacts/benchmarks/'+tag,record='evidence/'+tag;
if(fs.existsSync(output))throw Error('Use a new run identifier');
fs.mkdirSync(output,{recursive:true});fs.mkdirSync(record,{recursive:true});
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const now=()=>new Date().toISOString();
try{os.setPriority(0,os.constants.priority.PRIORITY_BELOW_NORMAL)}catch{}
const meta={tag,started:now(),pid:process.pid,minutes:+minutes,requestedRate:+freq,seed:26001029,files:{}};
for(const file of ['face.js','hands.js','kinematics.js','anchors.js','turn.js','rig.js']){
 const data=fs.readFileSync('artifacts/Iris/lib/'+file);meta.files[file]=sha(data);fs.writeFileSync(record+'/'+file,data);
}
for(const file of ['soak.cjs','runtime.cjs']){
 const data=fs.readFileSync('Lab/Body/'+file);meta.files[file]=sha(data);fs.writeFileSync(record+'/'+file,data);
}
let state=meta.seed;const random=()=>((state=Math.imul(state,1664525)+1013904223>>>0)/4294967296);
const choose=arr=>arr[Math.floor(random()*arr.length)];
const save=(name,r)=>{const fn=output+'/'+name+'.json';fs.writeFileSync(fn+'.tmp',JSON.stringify(r,null,2));fs.renameSync(fn+'.tmp',fn)};
const count={frames:0,ik:0,limits:0,unreachable:0,armSamples:0,armAlphaMiss:0,legSamples:0,legAlphaMiss:0,facialSamples:0,faceAlphaMiss:0,fullFrames:0,exactReplayChecks:0,replayMismatch:0,boundsContacts:0,longFrames:0,invalid:0,postureClamps:0};
const hist=new Array(201).fill(0),rss=[],rates={},looks={},anomalies=[],kinds=['narrative','hands','face','ik','limits','mixed'];
const t0=perf.now(),delta=1000/+freq,wall=+minutes*60000;
const hashCanvas=ctx=>sha(ctx.getImageData(0,0,ctx.canvas.width,ctx.canvas.height).data);
const {c,g}=canvas(.5),hi=canvas(2);
const pert=(x,range)=>x+(random()*2-1)*range;
const lerp=(a,b,t)=>a.map((z,i)=>z*(1-t)+b[i]*t);
let maxMs=0,msSum=0,meanDt=0,maxDt=0,prev=0,next=0,nextLog=0,checkpoint=0,maxRSS=0;
let set,available,from,to,key,lastblock=-1,refHash='';
function note(k,info){
 const n=anomalies.filter(a=>a.kind===k).length;
 if(n>=3)return;
 anomalies.push({kind:k,frame:count.frames,...info});
 fs.writeFileSync(record+'/'+k+'-'+n+'.png',c.toBuffer('image/png'));
}
function varied(kind){
 const p=Rig.example(choose(Rig.examples).id);
 p.look=choose(available);
 if(kind!=='narrative'){
  p.face={preset:choose(F.presets).id,viseme:choose(F.visemes).id};
  for(const side of K.S){
   p[side]=H.resolve({side,preset:choose(H.presets).id,palm:random()>.55});
   if(kind==='hands'||kind==='limits'){
    p[side].fingers=p[side].fingers.map(()=>kind==='limits'?Math.round(random()):random());
    p[side].turn=random();p[side].spread=random();
    p.body['hand'+side]=pert(0,90);
   }
  }
  if(kind==='face'||kind==='limits')for(const v of F.controls)p.face[v.id]=v.min+(v.max-v.min)*(kind==='limits'?Math.round(random()):random());
  if(kind==='mixed'||kind==='limits'){
   for(const v of K.controls){
    p.body[v.id]=kind==='limits'?(random()<.5?v.min:v.max):pert(p.body[v.id],(v.max-v.min)*.09);
   }
  }
 }
 return Rig.clean(p);
}
function point(g,z,pt){
 const x=Math.floor(pt[0]*z),y=Math.floor(pt[1]*z);
 if(x<1||y<1||x>=g.canvas.width-1||y>=g.canvas.height-1)return -1;
 return g.getImageData(x,y,1,1).data[3];
}
function inspect(pose,geom,kind){
 const p=geom.p;
 for(const side of K.S){
  for(const [stem,names] of [['arm',['shoulder','elbow','wrist']],['leg',['hip','knee','ankle']]]){
   const [a,b,c]=names.map(n=>p[n+side]);
   for(const pt of [a,lerp(a,b,.35),lerp(a,b,.75),b,lerp(b,c,.22),lerp(b,c,.8),c]){
    if(!pt.every(Number.isFinite)){count.invalid++;continue}
    const alpha=point(g,.5,pt);if(alpha<0){count.boundsContacts++;continue}
    count[stem+'Samples']++;
    if(alpha<128){count[stem+'AlphaMiss']++;note(stem,{pt,side,pose,kindOfPose:kind})}
   }
  }
 }
 const alpha=point(g,.5,p.face);if(alpha>=0){count.facialSamples++;if(alpha<128){count.faceAlphaMiss++;note('face',{pose})}}
}
function pct(p){
 const n=Math.ceil(count.frames*p);let seen=0;for(let i=0;i<hist.length;i++){seen+=hist[i];if(seen>=n)return i}return 201;
}
function log(end){
 const elapsed=(perf.now()-t0)/1000,mem=process.memoryUsage(),used=Math.round(mem.rss/1048576);
 maxRSS=Math.max(maxRSS,used);
 rss.push({s:Math.round(elapsed),rssMiB:used,heapMiB:Math.round(mem.heapUsed/1048576),frames:count.frames});
 const stats={...meta,state:end||'running',lastCheck:now(),seconds:elapsed,count,framesPerSecond:count.frames/elapsed,
   level:kinds,byMode:rates,outfits:looks,performanceMs:{mean:msSum/count.frames,max:maxMs,p50Upper:pct(.50),p95Upper:pct(.95),p99Upper:pct(.99),maxFrameInterval:maxDt},
   peakSampledRssMiB:maxRSS,neutralHash:refHash,anomalies};
 save('results',stats);save('memory',rss);
 console.log(now(),tag,stats.state,'frames',count.frames,'IK',count.ik,'miss',count.armAlphaMiss+count.legAlphaMiss+count.faceAlphaMiss,'replayMismatch',count.replayMismatch,'RSS MiB',used);
 if(!end&&used>850)throw Error('Resident memory guard exceeded');
}
function paint(ctx,pose){ctx.clearRect(0,0,1024,1536);return Rig.draw(ctx,pose,set)}
function frame(){
 const t=perf.now(),dt=t-t0,i=count.frames;
 if(prev)maxDt=Math.max(maxDt,t-prev);prev=t;
 if(dt>=wall||fs.existsSync('sessions/'+tag+'.stop')){log(dt>=wall?'finished':'stopped');return}
 // Reset the native Skia drawing surface between scrub segments to release
 // accumulated native commands. This is deliberately not a process restart.
 if(i>0&&i%96===0){
   c.width=c.width;g.setTransform(.5,0,0,.5,0,0);
   if(i%960===0){hi.c.width=hi.c.width;hi.g.setTransform(2,0,0,2,0,0)}
   if(globalThis.gc)globalThis.gc();
 }
 const block=Math.floor(i/64),kind=kinds[block%kinds.length],phase=(i%64)/63;
 if(block!==lastblock){from=varied(kind);to=varied(kind);lastblock=block;key=choose(['wristR','wristL','ankleR','ankleL'])}
 const pose=Rig.animate(Rig.mix(from,to,phase*phase*(3-phase*2)),i/+freq);
 if(kind==='ik'){
  const e=K.forward(pose.body),s=key.slice(-1),root=e.p[(key.startsWith('wrist')?'shoulder':'hip')+s];
  const v=K.rot([0,410+260*Math.sin(phase*Math.PI*2)],phase*360);
  const sol=K.solve(pose.body,key,K.add(root,v),block%4===1?1:-1);
  Object.assign(pose.body,sol.values);
  count.ik++;if(sol.clipped)count.unreachable++;
 }
 if(kind==='limits')count.limits++;
 const geom=paint(g,pose);inspect(pose,geom,kind);
 if(i%240===0){
  const h=hashCanvas(g);paint(g,Rig.base());
  const neutral=hashCanvas(g);if(!refHash)refHash=neutral;
  paint(g,JSON.parse(JSON.stringify(pose)));const replay=hashCanvas(g);
  count.exactReplayChecks+=2;
  if(h!==replay||neutral!==refHash){count.replayMismatch++;note('replay',{h,replay,neutral,pose})}
 }
 if(i%960===0){
  paint(hi.g,pose);const check=hashCanvas(hi.g);
  fs.appendFileSync(output+'/full-resolution.ndjson',JSON.stringify({i,check,look:pose.look,utc:now()})+'\n');
  count.fullFrames++;
 }
 const ms=perf.now()-t;maxMs=Math.max(maxMs,ms);msSum+=ms;hist[Math.min(200,Math.ceil(ms))]++;
 if(ms>delta)count.longFrames++;
 count.frames++;rates[kind]=(rates[kind]||0)+1;looks[pose.look]=(looks[pose.look]||0)+1;
 if(dt>=nextLog){
  log();nextLog+=60000;
  if((checkpoint++%10)===0){fs.writeFileSync(record+'/sample-'+i+'.png',c.toBuffer('image/png'));save('pose-'+i,pose)}
 }
 next=Math.max(t0+i*delta+delta,perf.now()+2);
 setTimeout(protectedFrame,Math.max(1,next-perf.now()));
}
function protectedFrame(){try{frame()}catch(e){console.error(e);meta.error=e.stack;log('failed');process.exitCode=1}}
(async()=>{
 set=await load();available=['base','sage','pajamas'].filter(n=>set[n]);meta.available=available;
 protectedFrame();
})().catch(e=>{console.error(e);process.exitCode=1});
