'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {trs,times,parseGlb}=require('../Depth/viewer-core.js');
Object.assign(globalThis,{trs,times});
const Clip=require('./clip.js'),{makeBody}=require('./contact.cjs');
const file=fs.readFileSync(path.resolve(__dirname,'../../artifacts/Depth-Long/Iris-long.glb'));
const g=parseGlb(file),clip=new Clip(g),body=makeBody(g,clip.palette),P=clip.palette;
const {far,near,X,Y,H,W}=body;
const num=process.argv.includes('--quick')?10:1;
const hair=g.doc.meshes.filter(m=>/^(04 |05 )/.test(m.name)).flatMap(m=>m.primitives.map(p=>{
 const {POSITION:i,WEIGHTS_0:w,JOINTS_0:j}=p.attributes;
 return {name:m.name,pts:g.accessor(i),wt:g.accessor(w),ids:g.accessor(j),front:m.name.startsWith('05')};
}));
const rows=[];let sampleCount=0;
const summary={sha256:crypto.createHash('sha256').update(file).digest('hex'),frames:0,step:num,hairVertexEntries:hair.reduce((s,p)=>s+p.pts.length/3,0)};
for(const region of ['shoulder','back','front'])summary[region]={deepestMm:0,worst:null,violations:0,framesWithViolations:0,framesWithin10mm:0,smallestMm:1e8};
for(let f=0;f<900;f+=num){
 clip.pose(f);summary.frames++;
 const row={frame:f+1};
 for(const {front,pts,wt,ids} of hair){
  for(let n=0,k=0;n<pts.length;n+=3,k+=4){
   const a=pts[n],b=pts[n+1],c=pts[n+2];
   if(b>1.615)continue;
   let x=0,y=0,z=0;
   for(let k1=k;k1<k+4;k1++){
     const w=wt[k1];if(!w)continue;
     const h=16*ids[k1];
     x+=w*(P[h]*a+P[h+4]*b+P[h+8]*c+P[h+12]);
     y+=w*(P[h+1]*a+P[h+5]*b+P[h+9]*c+P[h+13]);
     z+=w*(P[h+2]*a+P[h+6]*b+P[h+10]*c+P[h+14]);
   }
   x=x*800+506;y=1465-y*800;z*=-800;
   if(y<320||y>672||Math.abs(x-506)>185)continue;
   const s=(Math.round(y)-Y)*W+Math.round(x)-X;
   const bound=front?near[s]:far[s];
   if(bound<-500)continue;
   sampleCount++;
   const gap=((front?-z:z)-bound)*1.25;
   const region=front?'front':y<388?'shoulder':'back';
   const stat=summary[region];
   row[region]=Math.min(row[region]??Infinity,gap);
   if(gap<stat.smallestMm){
     stat.smallestMm=gap;stat.worst={frame:f+1,x,y,z,bound,joint:clip.nodes[clip.joints[ids[k]]].name};
     stat.deepestMm=Math.max(-gap,0);
   }
   if(gap<0)stat.violations++;
  }
 }
 for(const r of ['front','shoulder','back']){
   if(row[r]<0)summary[r].framesWithViolations++;
   if(row[r]>=0&&row[r]<10)summary[r].framesWithin10mm++;
 }
 rows.push(row);
}
summary.samples=sampleCount;console.log(summary);
fs.writeFileSync(path.join(__dirname,'proofs','clearance.json'),JSON.stringify({summary,rows},null,2));
