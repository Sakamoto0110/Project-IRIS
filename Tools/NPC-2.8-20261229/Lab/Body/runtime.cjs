'use strict';
const path=require('node:path'),fs=require('node:fs'),root=path.resolve(__dirname,'../..');process.chdir(root);
const x=n=>require(require.resolve(n,{paths:[path.resolve(path.dirname(process.execPath),'..'),__dirname]}));
const cv=x('@napi-rs/canvas'),sharp=x('sharp');
globalThis.Path2D=cv.Path2D;globalThis.window=globalThis;
for(const name of ['hands','face','kinematics','anchors','turn','rig']) require(path.resolve('artifacts/Iris/lib',name+'.js'));
const {IrisRig:Rig,IrisBones:K,IrisHands:H,IrisFace:F}=global;
const folders={base:'artifacts/fragments',sage:'artifacts/wardrobe/sage',pajamas:'artifacts/wardrobe/pajamas'};
function atlases(){
 const data={};for(const [key,folder] of Object.entries(folders)){
  if(!fs.existsSync(folder+'/atlas.json'))continue;
  const j=JSON.parse(fs.readFileSync(folder+'/atlas.json'));
  data[key]={};for(const [id,info] of Object.entries(j.parts)){
    data[key][id]={...info,file:path.join(folder,info.file)};
  }
  if(j.ink)data[key].ink=j.ink;
 }
 return data;
}
async function load(){
 const data=atlases();
 for(const look of Object.values(data))for(const [id,v] of Object.entries(look))if(id!=='ink')v.image=await cv.loadImage(v.file);
 data.reference=await cv.loadImage('upscaled/A09.png');data.stage=await cv.loadImage('upscaled/Stage.png');
 return data;
}
function canvas(scale=1){
 let c=cv.createCanvas(Math.round(1024*scale),Math.round(1536*scale)),g=c.getContext('2d');g.scale(scale,scale);
 return {c,g};
}
module.exports={fs,path,cv,root,sharp,x,Rig,K,F,H,load,canvas,atlases};
