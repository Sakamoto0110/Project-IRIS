/* Long-running steering and transition test using the exact local NPC player.
 * Advances the controller at a fixed timestep, samples motion at 12 fps and
 * aggregates timings and memory by minute, with occasional full-resolution checks.
 */
'use strict';
const {fs,cv,load,Rig:R,canvas,K,F,H}=require('../Body/runtime.cjs'),{performance}=require('node:perf_hooks');
const os=require('node:os'),crypto=require('node:crypto');
require('../../artifacts/Actor/behavior.js');
const P=globalThis.IrisPerformance,[id,len='214']=process.argv.slice(2),minutes=Number(len);
if(!/^[\w-]+$/.test(id)||!id||!(minutes>0&&minutes<=300))throw Error('Specify a new run name and duration in minutes');
const out='artifacts/benchmarks/'+id,ev='evidence/'+id;
if(fs.existsSync(out))throw Error('Run exists');
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(ev,{recursive:true});
try{os.setPriority(0,os.constants.priority.PRIORITY_BELOW_NORMAL)}catch{}
const now=()=>new Date().toISOString(),sha=q=>crypto.createHash('sha256').update(q).digest('hex');
const files={};
for(const f of ['artifacts/Actor/behavior.js','artifacts/Actor/actor.js','Lab/Review/live-cycle.cjs','Lab/Body/runtime.cjs','artifacts/Iris/assets/bundle.js',...fs.readdirSync('artifacts/Iris/lib').map(f=>'artifacts/Iris/lib/'+f)]){
 const buffer=fs.readFileSync(f);files[f]=sha(buffer);if(!f.endsWith('bundle.js'))fs.writeFileSync(ev+'/'+f.split('/').pop(),buffer);
}
const seed=20261229;let state=seed;
const ran=()=>((state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296);
const pick=a=>a[Math.floor(ran()*a.length)],dt=1000/12;
const text=['Oi! Bom dia. Como você está?','Fale comigo, Iris.','Vento forte, lua azul.','Até logo, mãe!','Um, dois... Três!','Pão, café, queijo e uva.','A E I O U, B F L.','', 'Olha para lá.'];
const player=new P.Player(),modes=P.labels.map(k=>k[0]);
const c=canvas(.375),hi=canvas(2);
const counts={ticks:0,samples:0,fullFrames:0,changes:0,interrupts:0,outfitSwaps:0,utterances:0,gazeTargets:0,coordinates:0,offstage:0,invalid:0,bodyMiss:0,edgeFrames:0,anchorDrift:0,replay:0,replayMismatches:0,longFrames:0};
const log={id,minutes,seed,files,started:now(),pid:process.pid,counts,states:{},mouth:{},transitions:{},outfits:{},memory:[],examples:[],peakSampledRssMiB:0,minViewScale:1,peakMs:0};
const inc=(dict,k)=>dict[k]=(dict[k]||0)+1;
const hist=new Uint32Array(400);let spent=0;
const safeWrite=()=>{const file=out+'/result.json';fs.writeFileSync(file+'.tmp',JSON.stringify(log,null,2));fs.renameSync(file+'.tmp',file)};
function quantile(x){
 const goal=Math.ceil(x*counts.samples);let seen=0;
 for(let i=0;i<hist.length;i++){seen+=hist[i];if(seen>=goal)return i}
 return hist.length;
}
function issue(kind,info){
 if(log.examples.filter(k=>k.kind===kind).length>=3)return;
 log.examples.push({kind,frame:counts.samples,info});
 fs.writeFileSync(ev+'/'+kind+'-'+counts.samples+'.png',c.c.toBuffer('image/png'));
}
let set,start,end,next,nextLog,changes=0,gaze=0,wardrobe=0,words=0,saved=0;
function checkpoint(status){
 const used=process.memoryUsage(),mem=Math.round(used.rss/1048576),elapsed=(performance.now()-start)/1000;
 log.checked=now();log.status=status;log.seconds=elapsed;log.memory.push({seconds:Math.round(elapsed),rssMiB:mem,jsMiB:Math.round(used.heapUsed/1048576),samples:counts.samples});
 log.peakSampledRssMiB=Math.max(log.peakSampledRssMiB,mem);log.transitionCount=Object.keys(log.transitions).length;
 log.timingMs={avg:spent/counts.samples,p50:quantile(.5),p95:quantile(.95),p99:quantile(.99)};
 log.sampleRate=counts.samples/elapsed;
 if(status!=='running')log.finished=now();
 safeWrite();
 console.log(log.checked,id,status,counts.samples,'frames',counts.changes,'changes',log.transitionCount,'transitions',counts.edgeFrames,'edges',counts.bodyMiss,'miss',counts.replayMismatches,'replay issues',mem,'MiB');
 if(status==='running'&&mem>900)throw Error('Native memory guard exceeded 900 MiB');
}
function render(unit,pose,view){
 const {z,x,y}=view,ctx=unit.g,scale=unit.c.width/1024;
 ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,unit.c.width,unit.c.height);
 ctx.setTransform(z*scale,0,0,z*scale,x*scale,y*scale);
 const geom=R.draw(ctx,pose,set);
 return geom;
}
function hashCanvas(unit){return sha(unit.g.getImageData(0,0,unit.c.width,unit.c.height).data)}
function edgeAlpha(ctx,w,h){
 const check=(x,y,W,H)=>{
  const a=ctx.getImageData(x,y,W,H).data;
  for(let j=3;j<a.length;j+=4)if(a[j]>=128)return true;
  return false;
 };
 return check(0,0,w,1)||check(0,h-1,w,1)||check(0,0,1,h)||check(w-1,0,1,h);
}
function step(){
 const t=performance.now(),i=counts.samples;
 if(t>=end||fs.existsSync('sessions/'+id+'.stop')){checkpoint(t>=end?'finished':'stopped');return}
 if(i>0&&i%96===0){
  // Clear the native recorder, keeping the same loaded images in memory.
  c.c.width=c.c.width;set.base={...set.base};
  if(i%960===0)hi.c.width=hi.c.width;
  global.gc?.();
 }
 if(i>=changes){
  const was=player.id,next=pick(modes);
  if(player.now-player.changeTime<.58&&i)counts.interrupts++;
  player.change(next);counts.changes++;inc(log.transitions,was+'>'+next);
  changes=i+(i%11===1?2:Math.floor(4+ran()*42));
 }
 if(i>=gaze){player.focus=[ran()*2-1,ran()*2-1];counts.gazeTargets++;gaze=i+Math.ceil(4+ran()*29)}
 if(i>=wardrobe){
  player.look=pick(['base','sage','pajamas'].filter(x=>x!==player.look));wardrobe=i+Math.ceil(12+ran()*90);counts.outfitSwaps++;
 }
 if(i>=words){player.say(pick(text),.55+ran()*1.25);counts.utterances++;words=i+Math.ceil(6+ran()*53)}
 player.tick(1/24);const pose=player.tick(1/24);counts.ticks+=2;
 const cam=P.camera(pose);log.minViewScale=Math.min(log.minViewScale,cam.z);
 const {p}=render(c,pose,cam);
 inc(log.states,player.id);inc(log.mouth,player.shape);inc(log.outfits,pose.look);
 for(const k of ['face','neck','spine','shoulderR','shoulderL','wristR','wristL','elbowR','elbowL','kneeR','kneeL','ankleR','ankleL']){
  const [x,y]=p[k],u=Math.floor((cam.x+cam.z*x)*.375),v=Math.floor((cam.y+cam.z*y)*.375);counts.coordinates++;
  if(!Number.isFinite(x)||!Number.isFinite(y)){counts.invalid++;issue('invalid',{k,pose});continue}
  if(u<0||u>=384||v<0||v>=576){counts.offstage++;issue('offstage',{k,pose});continue}
  const alpha=c.g.getImageData(u,v,1,1).data[3];
  if(alpha<128){counts.bodyMiss++;issue('gap',{k,alpha,pose})}
 }
 for(const side of K.S){
  if(K.metric(p['ankle'+side],K.forward(pose.body).p['ankle'+side])>.001)counts.anchorDrift++;
 }
 if(edgeAlpha(c.g,384,576)){counts.edgeFrames++;issue('edge',{pose,cam})}
 if(i%240===0){
  const first=hashCanvas(c);render(c,JSON.parse(JSON.stringify(pose)),cam);
  const second=hashCanvas(c);counts.replay++;if(first!==second){counts.replayMismatches++;issue('replay',{pose})}
 }
 if(i%960===0){
  render(hi,pose,cam);const checksum=hashCanvas(hi);counts.fullFrames++;
  fs.appendFileSync(out+'/frames.ndjson',JSON.stringify({at:now(),index:i,look:pose.look,state:player.id,checksum})+'\n');
 }
 const cost=performance.now()-t;
 hist[Math.min(hist.length-1,Math.ceil(cost))]++;spent+=cost;log.peakMs=Math.max(log.peakMs,cost);
 if(cost>dt)counts.longFrames++;counts.samples++;
 if(t>=nextLog){
  checkpoint('running');nextLog+=60000;
  if((saved++%10)===0)fs.writeFileSync(ev+'/sample-'+i+'.png',c.c.toBuffer('image/png'));
 }
 next=Math.max(next+dt,performance.now()+1);
 setTimeout(safe,Math.max(1,next-performance.now()));
}
function safe(){try{step()}catch(e){console.error(e);log.error=e.stack;checkpoint('failed');process.exitCode=1}}
(async()=>{
 set=await load();start=next=nextLog=performance.now();end=start+minutes*60000;safe();
})().catch(e=>{console.error(e);process.exitCode=1});
