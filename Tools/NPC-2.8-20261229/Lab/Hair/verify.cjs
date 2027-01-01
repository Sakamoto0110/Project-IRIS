/* Re-evaluate the four delivered files with the public runtime adapter.
 * Compare bone transforms by name. Measure actual vertices independently
 * of the rigid head transform during a turn, hold and wind test.
 */
'use strict';
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const out=path.resolve(__dirname,'../../artifacts/Depth-Hair');
const {create}=require(path.join(out,'runtime/game.cjs'));
const {parseGlb,IrisModel,NO_EDIT}=require(path.join(out,'runtime/viewer-core.js'));
const old=new IrisModel(parseGlb(fs.readFileSync(path.resolve(out,'../Depth/Iris-depth.glb'))),
 require(path.join(out,'runtime/viewer-grips.json')),require(path.join(out,'runtime/viewer-calibration.json')));
const actors=Array.from({length:4},(_,idx)=>create(idx));
const keys=m=>m.joints.map(n=>m.nodes[n].name);
const base=actors[0].model;
const shared=keys(old).map(n=>keys(base).indexOf(n));
assert.equal(shared.length,62);assert(!shared.includes(-1));
const report={bodyJoints:shared.length,clipFrames:292,variants:[],maxBodyError:0,maxLodError:0};
for(const {model:m,hair} of actors){
 assert.deepEqual(keys(m),keys(base));assert.deepEqual(m.bind,base.bind);assert.equal(hair.chains.length,22);
 const groups=new Set(),data=m.glb;let tris=0,other=0;
 for(const part of data.doc.meshes){
   const isHair=/^0[45] /.test(part.name);
   for(const p of part.primitives){
     const count=data.accessor(p.indices).length/3;
     if(!isHair){other+=count;continue;}
     tris+=count;
     const {WEIGHTS_0:w,JOINTS_0:j}=p.attributes,weights=data.accessor(w),joints=data.accessor(j);
     for(let n=0;n<weights.length;n+=4){
       let sum=0;
       for(let i=n;i<n+4;i++){
         const v=weights[i];sum+=v;if(!v)continue;
         const key=m.nodes[m.joints[joints[i]]].name;
         if(key!=='head')groups.add(key);
       }
       assert(Math.abs(sum-1)<1e-5);
     }
   }
 }
 assert.equal(groups.size,44);assert([...groups].every(k=>/^Hair\.\d\d\.[AB]$/.test(k)));
 report.variants.push({hairTriangles:tris,fullTriangles:tris+other,weightedLinks:groups.size});
}
for(let f=1;f<=292;f++){
 old.pose(f,NO_EDIT());
 for(const actor of actors){
   const palette=actor.sample(f,1/24,{baked:true});
   for(const [i,j] of shared.entries())for(let k=0;k<16;k++)report.maxBodyError=Math.max(report.maxBodyError,Math.abs(palette[16*j+k]-old.palette[16*i+k]));
   for(let i=0;i<palette.length;i++)report.maxLodError=Math.max(report.maxLodError,Math.abs(palette[i]-base.palette[i]));
 }
}
assert(report.maxBodyError<1e-4,JSON.stringify(report));assert(report.maxLodError===0);
const {hair,model:m,pose,sample}=actors[0],slots=keys(m),head=slots.indexOf('head');
const vertices=[];
for(const mesh of m.doc.meshes.slice(4,6)){
 for(const p of mesh.primitives){
   const data=m.glb,position=data.accessor(p.attributes.POSITION),w=data.accessor(p.attributes.WEIGHTS_0),j=data.accessor(p.attributes.JOINTS_0);
   for(let i=0;i<position.length/3;i++){
     let dominant=0;
     for(let a=1;a<4;a++)if(w[4*i+a]>w[4*i+dominant])dominant=a;
     const key=slots[j[4*i+dominant]];
     if(key==='head'&&w[4*i+dominant]===1||key.endsWith('.B')&&w[4*i+dominant]>=.75){
       vertices.push({key,x:position[3*i],y:position[3*i+1],z:position[3*i+2],w,j,v:4*i});
     }
   }
 }
}
function distance(vertex){
 const {v,x,y,z,w,j}=vertex,P=m.palette;
 let diff=0;
 for(let k=0;k<3;k++){
   const transform=l=>P[l]*x+P[l+4]*y+P[l+8]*z+P[l+12];
   let coord=0;
   for(let i=v;i<v+4;i++)if(w[i])coord+=w[i]*transform(16*j[i]+k);
   diff+=(coord-transform(16*head+k))**2;
 }
 return Math.sqrt(diff)*1000;
}
function measure(){
 const mm={};
 for(const pt of vertices)mm[pt.key]=Math.max(mm[pt.key]||0,distance(pt));
 return mm;
}
const peak={};
let stopped=false;
for(let i=0;i<180;i++){
 const t=Math.min(1,i/24);
 pose.body.yaw=40*t*t*(3-2*t);
 sample(1,1/60);
 assert(m.palette.every(Number.isFinite));
 if(i<=42&&i%3===0){
   const d=measure();for(const [k,v] of Object.entries(d))peak[k]=Math.max(peak[k]||0,v);
 }
 if(i>24&&!stopped&&hair.deflection<.0002)stopped=i-24;
}
const loose=Object.keys(peak).filter(k=>k.endsWith('.B'));
report.turn={test:'40 degrees over 400 ms at 60 Hz, neutral frame, no wind. Per-zone maximum of vertices with >=75% tip influence, sampled every third update. Distances to corresponding rigid head positions in mm.',sampledVertices:vertices.length,peak,settledBelow0_0002RadAfterMs:1000*stopped/60,rest:measure()};
assert.equal(loose.length,22);assert.equal(peak.head,0);assert(stopped&&stopped<120);
assert(loose.every(k=>peak[k]>.10));assert(new Set(loose.map(k=>peak[k].toFixed(1))).size>6);
assert(Math.max(...Object.values(report.turn.rest))<.01);
for(let i=0;i<90;i++)sample(1,1/60,{wind:1});
report.windAt1_5Seconds=measure();
assert.equal(report.windAt1_5Seconds.head,0);
assert(Math.max(...Object.values(report.windAt1_5Seconds))>1);
sample(1,1/60,{strength:0});
assert.equal(hair.deflection,0);
fs.writeFileSync(path.join(out,'runtime-checks.json'),JSON.stringify(report,null,2));
console.log(report.variants,'Body difference',report.maxBodyError,'LOD difference',report.maxLodError,'Turn',peak,'settled in',stopped,'ticks');
