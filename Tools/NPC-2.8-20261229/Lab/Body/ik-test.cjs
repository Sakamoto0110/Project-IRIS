'use strict';
const fs=require('fs'),path=require('path'),{performance}=require('node:perf_hooks');
process.chdir(path.resolve(__dirname,'../..'));require('./../../artifacts/Iris/lib/kinematics.js');
const K=global.IrisBones, {origin,forward,solve,metric,controls,sub}=K;
const n=Number(process.argv[2]||5000),start=performance.now(),timestamp=new Date();
let state=0x1a15cafe;const random=()=>((state=Math.imul(state,1664525)+1013904223>>>0)/4294967296);
const result={seed:state,started:timestamp,poses:n,totalEffectors:0,targetsProjected:0,unreachable:0,invalid:0,nonfiniteInputs:0,
  maxima:{lengthDeviation:0,reachableError:0,projectionDifference:0,tailLengthChange:0},failures:[]};
const tails=forward().p.tailPoints,r=result.maxima;
const record=(value,key)=>{if(!Number.isFinite(value))result.invalid++;else r[key]=Math.max(r[key],value)};
for(let i=0;i<n;i++){
 const q={};
 for(let j=0;j<controls.length;j++){
   const c=controls[j],x=i<16?[0,.5,1,0][(i+j)%4]:random();q[c.id]=c.min+x*(c.max-c.min);
   if(i%20===0&&j%5===0){q[c.id]=[Infinity,-Infinity,null,undefined,NaN][Math.floor(random()*5)];result.nonfiniteInputs++}
 }
 const {p}=forward(q);
 for(let z=1;z<tails.length;z++)record(Math.abs(metric(p.tailPoints[z],p.tailPoints[z-1])-metric(tails[z],tails[z-1])),'tailLengthChange');
 for(const s of K.S){
  for(const [start,middle,end] of [['shoulder','elbow','wrist'],['hip','knee','ankle']]){
   result.totalEffectors++;
   const a=start+s,b=middle+s,c=end+s;
   for(const [u,v] of [[a,b],[b,c]])record(Math.abs(metric(p[u],p[v])-metric(origin[u],origin[v])),'lengthDeviation');
   const recovered=solve(q,c,p[c]);
   const err=metric(forward({...q,...recovered.values}).p[c],p[c]);record(err,'reachableError');
   if(err>.001&&result.failures.length<5)result.failures.push({q,c,err,recovered});
   const target=i%7?[p[a][0]+random()*1750-875,p[a][1]+random()*1750-875]:p[a];
   const ik=solve(q,c,target,i%3-1);
   result.targetsProjected++;
   if(ik.clipped)result.unreachable++;
   const actual=forward({...q,...ik.values}).p[c];record(metric(ik.actual,actual),'projectionDifference');
  }
 }
}
result.runtimeMs=performance.now()-start;result.finished=new Date();
result.pass=Object.values(r).every(x=>x<.001)&&result.invalid===0;
fs.mkdirSync('artifacts/benchmarks',{recursive:true});
fs.writeFileSync('artifacts/benchmarks/kinematics.json',JSON.stringify(result,null,2));
console.log({...result,failures:result.failures.length});
if(!result.pass)process.exitCode=1;
