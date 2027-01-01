'use strict';
const {cv,K,Rig:R,load,canvas,fs,sharp}=require('../Body/runtime.cjs');
const crypto=require('node:crypto');
const out='artifacts/exports/Poses',pair='artifacts/comparisons/Local',stage='upscaled/Stage.png';
const write=(path,data)=>fs.writeFileSync(path,JSON.stringify(data,null,2));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function cases(){
 const pick=(id,body={},face={},args={})=>{
  const p=R.example(id);
  return R.clean({...p,...args,body:{...p.body,...body},face:{...p.face,...face}});
 };
 return [
  ['Neutral',pick('neutral')],
  ['Open hand',pick('hold',{head:0,earL:0},{preset:'neutral'})],
  ['Closed hand',pick('hold',{head:0,earL:0,handR:10},{preset:'neutral'},{R:{preset:'fist',palm:true}})],
  ['Wave',pick('hello',{head:3,earL:0},{preset:'smile'})],
  ['Laugh',pick('neutral',{head:-2,earR:-4,earL:4},{preset:'laughing'})],
  ['Concern',pick('neutral',{head:2,earR:-10,earL:10},{preset:'worried',gazeX:0})],
  ['Wink',pick('neutral',{head:6,earR:-4},{preset:'wink'})],
  ['Surprise',pick('neutral',{pitch:-2,earR:8,earL:-8},{preset:'startled'})],
  ['Thinking',pick('neutral',{head:2,upperL:8,flexL:159.25,handL:10.75,yaw:10,pitch:-2},{preset:'curious',gazeX:.64,gazeY:-.42},{L:{preset:'point'},front:'L'})],
  ['Weight shift',pick('neutral',{hips:2,torso:-5,head:1,thighL:-11,kneeL:2,footL:11,upperL:-57,flexL:125,handL:-20,tail:24},{preset:'smile'},{L:{preset:'open',palm:false,turn:.52,spread:.1}})],
  ['Weekend',pick('neutral',{}, {},{look:'sage'})],
  ['Pajamas',pick('neutral',{}, {},{look:'pajamas'})]
 ];
}
const session=p=>({format:'Iris-NPC/1',pose:p,keys:[],seconds:4.5,loop:true,background:'clear',color:'#2f474b'});
function box(img,w,h){
 let l=w,r=0,t=h,b=0,n=0,edge=0,opaque=0,minBorder=300;
 for(let j=3;j<img.length;j+=4){
  const a=img[j];if(a<16)continue;n++;if(a===255)opaque++;
  const i=(j-3)/4,x=i%w,y=Math.floor(i/w);l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y);
  if(!x||!y||x===w-1||y===h-1)edge++;
 }
 return {box:[l,t,r,b],margin:Math.min(l,w-1-r,t,h-1-b),edge,n,opaque};
}
async function run(){
 const set=await load(),duo=cases(),all=[],links=[];
 for(const dir of [out,pair,'artifacts/reports/Proofs'])fs.mkdirSync(dir,{recursive:true});
 const stageHash=sha(fs.readFileSync(stage));
 const sheet=cv.createCanvas(14*164,3*284),ctx=sheet.getContext('2d');
 const lg=cv.createCanvas(4*280,3*442),pl=lg.getContext('2d');
 const {c,g}=canvas(2),arch=canvas(2);
 async function capture(p,basename){
  g.clearRect(0,0,1024,1536);R.draw(g,p,set);
  const data=c.toBuffer('image/png');const b=box(g.getImageData(0,0,2048,3072).data,2048,3072);
  fs.writeFileSync(basename+'.png',data);write(basename+'.json',session(p));
  return {basename,sha256:sha(data),...b};
 }
 for(const [i,[label,p]] of duo.entries()){
  const id='P'+String(i+1).padStart(2,'0'),base=pair+'/'+id;
  const alpha=await capture(p,base+'-alpha');
  // Controlled background reconstruction. No original stage shadow is present.
  arch.g.drawImage(set.stage,0,0,1024,1536);arch.g.drawImage(c,0,0,1024,1536);
  const data=arch.c.toBuffer('image/png');fs.writeFileSync(base+'-arch.png',data);
  const thumb=await cv.loadImage(await sharp(data).resize(278,417).png().toBuffer());
  const x=i%4*280,y=Math.floor(i/4)*442;pl.fillStyle='#192629';pl.fillRect(x,y,280,442);
  pl.drawImage(thumb,x,y);pl.fillStyle='#f0f5ed';pl.font='13px Segoe UI';pl.fillText(id+'   '+label,x+10,y+434);
  links.push({id,label,alpha,archHash:sha(data)});
  if(i===8||i===11)fs.writeFileSync(pair+'/index.json',JSON.stringify({stage,stageHash,pairs:links},null,2));
  console.log(id,label,'margin',alpha.margin);
 }
 fs.writeFileSync('artifacts/reports/Proofs/Matched.png',lg.toBuffer('image/png'));
 for(const [i,look] of ['base','sage','pajamas'].entries()){
  fs.mkdirSync(out+'/'+look,{recursive:true});
  for(const [j,item] of R.examples.entries()){
   const p=R.example(item.id);p.look=look;
   const z=await capture(p,out+'/'+look+'/'+item.id);
   const img=await cv.loadImage(await sharp(z.basename+'.png').resize({width:164}).png().toBuffer());
   const x=j*164,y=i*284;
   ctx.fillStyle=(j+i)%2?'#41515a':'#36454e';ctx.fillRect(x,y,164,284);ctx.drawImage(img,x,y+8);
   ctx.textAlign='center';ctx.font='13px Segoe UI';ctx.fillStyle='#f1f5ef';ctx.fillText(item.label,x+82,y+272);
   all.push({look,id:item.id,...z});
   if(z.margin<=3)console.warn('Check border',look,item.id,z);
  }
 }
 fs.writeFileSync('artifacts/reports/Proofs/Wardrobe.png',sheet.toBuffer('image/png'));
 const hashes=new Set(all.map(x=>x.sha256));
 const result={count:all.length,unique:hashes.size,touching:all.filter(p=>p.edge>0).length,minMargin:Math.min(...all.map(x=>x.margin)),w:2048,h:3072,poses:all};
 write(out+'/index.json',result);
 console.log('Finished',result.count,result.unique,result.touching,result.minMargin);
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1});
module.exports={cases,box};
