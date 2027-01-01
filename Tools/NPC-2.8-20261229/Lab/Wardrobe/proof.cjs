// Render against the parent runtime and its unmodified A09 fallback layers.
'use strict';
const {destination,garments,path,fs,root,loadImage,canvas}=require('./lib.cjs');
const {Rig,K,atlases}=require('../Body/runtime.cjs');
async function loadSets(){
  const set=atlases();
  for(const look of Object.values(set))for(const [id,v] of Object.entries(look)){
    if(id!=='ink')v.image=await loadImage(v.file);
  }
  set.reference=await loadImage(path.join(root,'upscaled/A09.png'));
  return set;
}
const probes={
  down:{...Rig.example('neutral'),body:{upperR:13,upperL:-12,flexR:-5,flexL:8}},
  flex:{...Rig.example('neutral'),body:{upperR:48,upperL:-52,flexR:113,flexL:-128,handR:25,handL:-32,thighR:12,thighL:-12,kneeR:41,kneeL:-38,footR:-47,footL:45}},
  raise:{...Rig.example('neutral'),body:{upperR:154,upperL:-158,flexR:22,flexL:-15,torso:12,head:-16,thighR:20,thighL:-16,kneeR:61,kneeL:-54}}
};
const pose=(id,key)=>({...probes[id]||Rig.example(id),look:key});
function render(set,key,id,scale=1){
  const c=canvas(1024*scale,1536*scale);c.scale(scale,scale);
  Rig.draw(c,pose(id,key),set);
  return c;
}
const write=(c,key,name)=>fs.writeFileSync(path.join(destination(key),name+'.png'),c.canvas.toBuffer('image/png'));
function details(set,key,id,tile=256){
  const result=canvas(tile*3,tile*4),c=render(set,key,id,2);
  const {p}=K.forward(pose(id,key).body);
  const region=['shoulderR','neck','shoulderL','elbowR','spine','elbowL','wristR','hip','wristL','kneeR','ankleL','kneeL'];
  for(const [i,joint] of region.entries()){
    const x=(i%3)*tile,y=Math.floor(i/3)*tile;
    result.fillStyle=(i%2?'#42304a':'#314558');result.fillRect(x,y,tile,tile);
    const [u,v]=p[joint];
    result.drawImage(c.canvas,u*2-tile/2,v*2-tile/2,tile,tile,x,y,tile,tile);
  }
  write(result,key,id+'-joints');
}
async function main(){
 const set=await loadSets();
 for(const [key,ref] of Object.entries(garments)){
   const image=await loadImage(path.join(root,'upscaled',ref+'-alpha.png'));
   const original=canvas(840,1090);original.fillStyle='#233344';original.fillRect(0,0,840,1090);
   original.drawImage(image,-590,-539);write(original,key,'source');
   const ids=['neutral','hello','stretch','walk','peace','proud','bravo','flex'];
   const sheet=canvas(2048,1536);
   sheet.fillStyle='#2d3641';sheet.fillRect(0,0,2048,1536);
   for(const [i,id] of ids.entries()){
     const c=render(set,key,id,1);
     const x=i%4*512,y=Math.floor(i/4)*768;
     sheet.fillStyle=i%2?'#304653':'#3e4151';sheet.fillRect(x,y,512,768);
     sheet.drawImage(c.canvas,x,y,512,768);
     sheet.fillStyle='#dfe7e6';sheet.font='15px Segoe UI';sheet.fillText(Rig.examples.find(e=>e.id===id)?.label||'Flexão',x+14,y+752);
   }
   write(sheet,key,'poses');
   const preview=canvas(1280,960);preview.imageSmoothingQuality='high';
   preview.drawImage(sheet.canvas,0,0,1280,960);
   write(preview,key,'preview');
   const neutral=render(set,key,'neutral',2);
   const crop=canvas(930,1120);crop.fillStyle='#233344';crop.fillRect(0,0,930,1120);crop.drawImage(neutral.canvas,-547,-508);
   write(crop,key,'center');
   for(const id of ['neutral','hello','flex','stretch'])details(set,key,id,340);
   const hipSheet=canvas(1800,700);
   for(const [index,id] of ['neutral','stretch','flex','bravo','walk','raise'].entries()){
     const s=render(set,key,id,2);
     const x=index%3*600,y=Math.floor(index/3)*350;
     hipSheet.fillStyle=index%2?'#243040':'#2c3948';
     hipSheet.fillRect(x,y,600,350);
     hipSheet.drawImage(s.canvas,703,1279,600,350,x,y,600,350);
   }
   write(hipSheet,key,'hips-check');
 }
}
if(require.main===module)main();
module.exports={loadSets,render,pose,probes};
