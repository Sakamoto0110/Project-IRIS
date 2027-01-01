const {Solver,inputs}=require('./solver.cjs'),guides=require('./guides.json');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const base=path.resolve(__dirname,'../../artifacts/Depth-Long');
const {trs,times,parseGlb}=require('../Depth/viewer-core.js');
Object.assign(globalThis,{trs,times});
const file=fs.readFileSync(path.join(base,'Iris-long.glb')),glb=parseGlb(file),Clip=require('./clip.js'),clip=new Clip(glb);
const trace=require('./trace.json'),model=require('./motion.json'),skin=glb.doc.skins[0],used=new Set();
for(const m of glb.doc.meshes.filter(m=>/^(06 |07 |08 |10 )/.test(m.name)))for(const p of m.primitives){
 const w=glb.accessor(p.attributes.WEIGHTS_0),j=glb.accessor(p.attributes.JOINTS_0),v=glb.accessor(p.attributes.POSITION);
 for(let i=0;i<w.length;i++)if(w[i]>0 && 1465-800*v[3*(i>>2)+1]>=300)used.add(j[i]);
}
const reference=clip.palette.slice();
const out={maxBodyMatrixDeviation:0,maxGuideShiftMm:0,peakDegreesPerSecond:0,peakAgainstRestXmm:0,maxSidewaysFromFirstFrameMm:0};
const off=new Solver(guides,{limit:()=>-1e3});
for(let i=0;i<240;i++)off.step(inputs(0),1/120);
for(let f=0;f<900;f++){
 clip.pose(f);
 for(const j of used)for(let k=0;k<16;k++)out.maxBodyMatrixDeviation=Math.max(out.maxBodyMatrixDeviation,Math.abs(clip.palette[16*j+k]-reference[16*j+k]));
 if(f>0)out.peakDegreesPerSecond=Math.max(out.peakDegreesPerSecond,Math.abs(trace[f].yaw-trace[f-1].yaw)*30);
 for(let i=0;i<4;i++)off.step(inputs(Math.max(0,(4*f+i-3)/120)),1/120);
 for(let i=0;i<20;i++){
   const a=off.groups[i].points[9],b=trace[f].tips[i],peak=1.25*Math.hypot(...a.map((x,k)=>x-b[k]));
   if(peak>out.maxGuideShiftMm){out.maxGuideShiftMm=peak;out.frame=f+1;out.guide=i+1}
   out.peakAgainstRestXmm=Math.max(out.peakAgainstRestXmm,1.25*Math.abs(b[0]-guides.points[i][9][0]));
   out.maxSidewaysFromFirstFrameMm=Math.max(out.maxSidewaysFromFirstFrameMm,1.25*Math.abs(b[0]-trace[0].tips[i][0]));
 }
}
console.log(out);
fs.writeFileSync(path.join(__dirname,'proofs/effect.json'),JSON.stringify(out,null,2));
assert(out.maxBodyMatrixDeviation<.0001&&out.maxGuideShiftMm>30);
