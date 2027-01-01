/** Validate every GLB sample independently of the native GLB reimport.
 * Exercise the viewer's custom two-bone edits on all four chains.
 */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {parseGlb,IrisModel,NO_EDIT,vsub,vadd,vmul,times,tr,clamp,LIMBS,trs}=require('./viewer-core.js');
const pub=path.resolve(__dirname,'../../artifacts/Depth'),tmp=path.join(__dirname,'proofs');
const source=process.argv.includes('--publish')?pub:tmp;
const truth=JSON.parse(fs.readFileSync(path.join(tmp,'truth.json')));
const poses=JSON.parse(fs.readFileSync(path.join(tmp,'viewer-grips.json')));
const data=parseGlb(fs.readFileSync(path.join(pub,'Iris-depth.glb')));
const model=new IrisModel(data,poses,JSON.parse(fs.readFileSync(path.join(tmp,'viewer-calibration.json'))));
const unit=800,dist=(a,b)=>Math.hypot(...vsub(a,b));
const info={native:'Iris-depth.blend',binary:'Iris-depth.glb',script:'viewer-core.js',
 frames:0,joints:0,shapes:0,jointMaxErrorPx:0,morphMaxError:0,
 activeGoals:0,reachable:0,beyondReach:0,maxReachableErrorPx:0,maxClampErrorPx:0,maxSegmentDriftPx:0,
 reopenedSnapshotPoses:0,maxReopenedSnapshotErrorPx:0};
for(const [i,[anchors,weights]] of truth.frames.entries()){
  model.pose(i+1,NO_EDIT());
  const sample={};
  for(const n of model.nodes)if(n.weights){
    const names=data.doc.meshes[n.mesh].extras.targetNames;
    n.weights.forEach((v,j)=>sample[names[j]]=v);
  }
  truth.joints.forEach((name,j)=>{
    const e=dist(model.point(name),anchors[j])*unit;
    info.jointMaxErrorPx=Math.max(info.jointMaxErrorPx,e);info.joints++;
  });
  truth.morphs.forEach((k,j)=>{
    const e=Math.abs(sample[k]-weights[j]);info.morphMaxError=Math.max(info.morphMaxError,e);info.shapes++;
  });
  info.frames++;
}
let seed=20261229;
const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/(2**32);};
const rand=(lo,hi)=>lo+rnd()*(hi-lo);
const sampled=[];
for(let i=0;i<2500;i++){
  const frame=i%292+1;
  const e=NO_EDIT();
  e.body={lower:rand(0,20),lean:rand(-12,31),turn:rand(-34,34),ears:rand(-14,20),lift:rand(-22,26)};
  e.follow=i%2===0;
  e.hands.R=Object.keys(poses)[i%5];e.hands.L=Object.keys(poses)[(i+1)%5];
  e.digits.L={index:rand(-1,1),thumb:rand(-1,1)};
  e.digits.R={ring:rand(-1,1),middle:rand(-1,1)};
  e.face={Smile:rnd(),Open:rnd(),Round:rnd(),'Blink.L':rnd()};
  const original={};
  model.pose(frame,e);
  for(const [name,[a,b]] of Object.entries(LIMBS)){
    const x=model.point(a),y=model.point(b),z=model.point(name);
    const A=dist(x,y),B=dist(y,z);
    original[name]=[x,A,B];
    const ray=[rand(-1,1),rand(-1,1),rand(-1,1)];
    const factor=i%50===0?0:rand(.12,1.47);
    e.goals[name]=vadd(x,vmul(ray,(A+B)*factor/Math.hypot(...ray)));
    e.angles[name]={x:rand(-35,35),y:rand(-55,55),z:rand(-80,80),pole:rand(-135,135)};
  }
  model.pose(frame,e);
  for(const [name,[a,b]] of Object.entries(LIMBS)){
    const [root,A,B]=original[name],goal=e.goals[name],x=model.point(a),y=model.point(b),z=model.point(name);
    const d=dist(goal,root),reach=clamp(d,Math.abs(A-B)+1e-5,A+B-1e-5),res=dist(goal,z);
    info.maxSegmentDriftPx=Math.max(info.maxSegmentDriftPx,unit*dist(x,root),unit*Math.abs(A-dist(x,y)),unit*Math.abs(B-dist(y,z)));
    if(d===reach){info.reachable++;info.maxReachableErrorPx=Math.max(info.maxReachableErrorPx,res*unit);}
    else{info.beyondReach++;info.maxClampErrorPx=Math.max(info.maxClampErrorPx,Math.abs(res-Math.abs(d-reach))*unit);}
    info.activeGoals++;
  }
  assert(model.palette.every(v=>Number.isFinite(v)));
  if(i%250===0){
    const obj=parseGlb(model.snapshot());
    assert(!obj.doc.animations);
    const visit=(id,parent)=>{
      const node=obj.doc.nodes[id],m=times(parent,node.matrix||trs(node.translation,node.rotation,node.scale));
      info.maxReopenedSnapshotErrorPx=Math.max(info.maxReopenedSnapshotErrorPx,unit*dist(tr(m),model.point(node.name)));
      for(const k of node.children||[])visit(k,m);
    };
    visit(obj.doc.scenes[0].nodes[0],trs());info.reopenedSnapshotPoses++;
  }
}
info.passed=info.frames===292&&info.joints===18104&&info.shapes===6132&&info.jointMaxErrorPx<.05&&info.morphMaxError<.001&&
 info.maxReachableErrorPx<.01&&info.maxClampErrorPx<.01&&info.maxSegmentDriftPx<.01&&info.maxReopenedSnapshotErrorPx<.01;
console.log(info);
fs.writeFileSync(path.join(source,'viewer-audit.json'),JSON.stringify(info,null,2));
assert(info.passed);
