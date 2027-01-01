/* Evaluate every sample using the viewer's actual track reader. Compare tip
 * positions against independent world-space data from the solver, in mm. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {times,trs,clamp,parseGlb}=require('../../Depth/viewer-core.js');
const LongTake=Function('times','trs','clamp',fs.readFileSync(path.join(__dirname,'take.js'),'utf8')+'\nreturn LongTake;')(times,trs,clamp);
const trace=require('../trace.json');
const glb=parseGlb(fs.readFileSync(path.resolve(__dirname,'../../../artifacts/Depth-Long/Iris-long.glb')));
const take=new LongTake(glb,{frames:900,fps:30,start:1/30});
assert.equal(take.pins.length,20);
const report={samples:900,joints:take.joints.length,tracked:take.pins.length,finite:true,tipMin:[Infinity,Infinity,Infinity],tipMax:[-Infinity,-Infinity,-Infinity],minBottomClearanceM:Infinity,maxDistanceToGuideMM:0,maxFrameStepMM:0};
let previous;
for(let f=0;f<900;f++){
 const pts=take.record(f);
 assert(take.palette.every(Number.isFinite));
 for(let i=0;i<pts.length;i++){
   const p=pts[i],c=trace[f].tips[take.pins[i].id-1];
   for(let k=0;k<3;k++){
     assert(Number.isFinite(p[k]));
     report.tipMin[k]=Math.min(report.tipMin[k],p[k]);
     report.tipMax[k]=Math.max(report.tipMax[k],p[k]);
   }
   const clear=Math.cos(Math.PI/60)*(p[1]-1.394)-Math.sin(Math.PI/60)*Math.hypot(p[0],p[2]+.02)+.974/2;
   report.minBottomClearanceM=Math.min(report.minBottomClearanceM,clear);
   const d=Math.hypot(p[0]-(c[0]-506)/800,p[1]-(1465-c[1])/800,p[2]+c[2]/800)*1000;
   report.maxDistanceToGuideMM=Math.max(report.maxDistanceToGuideMM,d);
   if(previous)report.maxFrameStepMM=Math.max(report.maxFrameStepMM,Math.hypot(...p.map((x,k)=>x-previous[i][k]))*1000);
 }
 previous=pts;
}
assert(report.minBottomClearanceM>0);
assert(report.maxDistanceToGuideMM<70);
fs.mkdirSync(path.join(__dirname,'proofs'),{recursive:true});
fs.writeFileSync(path.join(__dirname,'proofs/paths.json'),JSON.stringify(report,null,2));
console.log(report);
