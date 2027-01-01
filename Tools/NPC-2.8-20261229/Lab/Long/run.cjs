'use strict';
const fs=require('node:fs'),path=require('node:path');
const {makeBody}=require('./contact.cjs'),{Solver,inputs}=require('./solver.cjs'),{parseGlb}=require('../Depth/viewer-core.js');
const glb=parseGlb(fs.readFileSync(path.join(__dirname,'rig.glb')));
// Use the actual shoulder pose with the original elbow IK active.
const {IrisModel,NO_EDIT}=require('../Depth/viewer-core.js');
const rest=new IrisModel(glb,require('../Depth/proofs/viewer-grips.json'),require('../Depth/proofs/viewer-calibration.json'));
rest.pose(1,NO_EDIT());
const body=makeBody(glb,rest.palette),guides=require('./guides.json');
const solver=new Solver(guides,body),data=[],scores=[];
for(let i=0;i<240;i++)solver.step(inputs(0),1/120);
solver.stats={back:0,front:0,shoulder:0,maxLengthError:0};
const start=performance.now();
let minY=Infinity,maxY=-Infinity,peak=0,maxSep=0;
for(let f=0;f<900;f++){
 const old={...solver.stats};
 for(let i=0;i<4;i++)solver.step(inputs(Math.max(0,(4*f+i-3)/120)),1/120);
 const q=solver.sample();data.push(q);
 const {back,front,shoulder}=solver.stats;
 const {yaw,windX,windZ,nod,tilt}=solver.current;
 const tips=solver.groups.map(c=>c.points[9].slice());
 for(const [i,p] of tips.entries()){
   peak=Math.max(peak,Math.abs(p[0]-solver.groups[i].path[9][0]));
   if(i<16){
     minY=Math.min(minY,p[1]);maxY=Math.max(maxY,p[1]);
     if(i>0)maxSep=Math.max(maxSep,Math.abs(p[0]-tips[i-1][0]));
   }
 }
 scores.push({f,yaw,nod,tilt,windX,windZ,back:back-old.back,front:front-old.front,shoulder:shoulder-old.shoulder,tips});
}
console.log(solver.stats,{ms:performance.now()-start,minY,maxY,peak,maxSep});
fs.writeFileSync(path.join(__dirname,'motion.json'),JSON.stringify({fps:30,frames:900,bones:solver.bones,data}));
fs.writeFileSync(path.join(__dirname,'trace.json'),JSON.stringify(scores));
