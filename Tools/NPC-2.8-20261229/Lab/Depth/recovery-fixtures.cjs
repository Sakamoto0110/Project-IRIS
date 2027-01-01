/** Build deterministic reconstruction fixtures without duplicating the vertex buffer. */
const fs=require('node:fs'),path=require('node:path');
const {parseGlb,IrisModel,NO_EDIT,vadd,LIMBS}=require('./viewer-core.js');
const pub=path.resolve(__dirname,'../../artifacts/Depth'),tmp=path.join(__dirname,'proofs');
const poses=JSON.parse(fs.readFileSync(path.join(tmp,'viewer-grips.json')));
const data=parseGlb(fs.readFileSync(path.join(pub,'Iris-depth.glb')));
const model=new IrisModel(data,poses,JSON.parse(fs.readFileSync(path.join(tmp,'viewer-calibration.json'))));
const frames=JSON.parse(fs.readFileSync(path.join(pub,'checks.json'))).poses.filter(p=>p.name).map(p=>p.frame);
const samples=[];
function emit(tag,f,state){
 model.pose(f,state);
 const {asset,nodes,scenes,skins,meshes}=parseGlb(model.snapshot()).doc;
 samples.push({tag,f,data:{asset,nodes,scenes,skins,meshes:meshes.map(m=>({extras:m.extras}))}});
}
for(const f of frames)emit('marker',f,NO_EDIT());
let seed=20261229;
const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/(2**32);};
const rand=(lo,hi)=>lo+rnd()*(hi-lo);
for(let i=0;i<48;i++){
 const state=NO_EDIT(),f=frames[i%frames.length];
 state.body={lower:rand(0,11),lean:rand(-9,26),turn:rand(-28,27),nod:rand(-16,14),yaw:rand(-32,32),ears:rand(-9,22),lift:rand(-22,32)};
 state.hands.R=Object.keys(poses)[i%5];state.hands.L=Object.keys(poses)[(i+1)%5];
 if(i>=24){state.digits.L={index:rand(-1,1),thumb:rand(-1,1)};state.digits.R={ring:rand(-1,1),middle:rand(-1,1)};}
 state.face={Smile:rnd(),Open:rnd(),Round:rnd(),'Blink.L':rnd(),GazeX:rand(-1,1),GazeY:rand(-1,1)};
 model.pose(f,state);
 for(const name of Object.keys(LIMBS)){
    const hand=name.startsWith('hand');
    state.goals[name]=vadd(model.point(name),[rand(-.05,.05),rand(.04,hand?.2:.07),rand(-.04,.16)]);
    state.angles[name]={x:rand(-20,20),y:rand(-36,36),z:rand(-40,40),pole:rand(-55,55)};
 }
 emit(i>=24?'customDigits':'custom',f,state);
}
fs.writeFileSync(path.join(tmp,'recovery-fixtures.json'),JSON.stringify(samples));
console.log('Reconstruction fixtures',samples.length);
