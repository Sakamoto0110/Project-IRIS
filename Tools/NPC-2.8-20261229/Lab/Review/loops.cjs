/* Create lossless animated PNG proofs directly from the procedural player.
   Each delta replaces its rectangle (SOURCE) and leaves the rest untouched. */
'use strict';
const {cv,Rig:R,K,fs,x,load,canvas,sharp}=require('../Body/runtime.cjs');
const os=require('node:os'),z=require('node:zlib'),crypto=require('node:crypto');
require('../../artifacts/Actor/behavior.js');
const P=globalThis.IrisPerformance;
const dir='artifacts/exports/Loops';fs.mkdirSync(dir,{recursive:true});
try{os.setPriority(0,os.constants.priority.PRIORITY_BELOW_NORMAL)}catch{}
const crc=z.crc32,sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const W=512,H=768,FPS=24,n=120;
const u32=n=>{const b=Buffer.alloc(4);b.writeUInt32BE(n);return b};
function block(name,...list){
 const body=Buffer.concat([Buffer.from(name),...list]);return Buffer.concat([u32(body.length-4),body,u32(crc(body))]);
}
function pngLine(diff,prev,row,start,end){
 let best=1e10,win=null;
 for(const t of [0,1,2,4]){
   const result=Buffer.allocUnsafe(end-start+1);result[0]=t;
   let score=0;
   for(let j=start;j<end;j++){
    const left=j>=start+4?diff[j-4]:0,up=prev?prev[j]:0,lu=prev&&j>=start+4?prev[j-4]:0;
    let value=diff[j];
    if(t===1)value-=left;
    if(t===2)value-=up;
    if(t===4){
     const p=left+up-lu,d1=Math.abs(p-left),d2=Math.abs(p-up),d3=Math.abs(p-lu);
     value-=d1<=d2&&d1<=d3?left:d2<=d3?up:lu;
    }
    value&=255;result[j-start+1]=value;score+=Math.min(value,256-value);
   }
   if(score<best){best=score;win=result}
 }
 return win;
}
function delta(frame,prev){
 let x=W,y=H,r=-1,b=-1;
 if(prev){
  const a32=new Uint32Array(frame.buffer,frame.byteOffset,W*H),b32=new Uint32Array(prev.buffer,prev.byteOffset,W*H);
  for(let i=0;i<a32.length;i++)if(a32[i]!==b32[i]){
   const xx=i%W,yy=(i/W)|0;x=Math.min(x,xx);y=Math.min(y,yy);r=Math.max(r,xx);b=Math.max(b,yy);
  }
  if(r<0)x=y=r=b=0;
 }else{x=y=0;r=W-1;b=H-1}
 const rows=[];
 let before;
 for(let j=y;j<=b;j++){
  const line=frame.subarray(j*W*4,(j+1)*W*4);
  rows.push(pngLine(line,before,j,x*4,(r+1)*4));before=line;
 }
 return {x,y,w:r-x+1,h:b-y+1,png:z.deflateSync(Buffer.concat(rows),{level:5})};
}
const outfits={listen:'base',hi:'sage',finger:'base',rest:'pajamas',laugh:'pajamas',think:'sage',explain:'base',surprise:'base'};
(async()=>{
 let set=await load();const report={started:new Date(),width:W,height:H,frames:n,fps:FPS,seconds:n/FPS,mode:'lossless APNG with alpha',loops:[]};
 const target=canvas(1),c=target.c,g=target.g;
 for(const [id,title] of P.labels){
  const look=outfits[id],name=dir+'/'+id+'.png',track=id==='explain'?P.describe('Olá! O que você acha? Vamos testar uma pose nova.'):null;
  const f=fs.openSync(name+'.part','w');
  let seq=0,previous,edgeTouch=0,nonempty=0;const hashes=[],keys=[];
  const write=data=>fs.writeSync(f,data);
  try{
   write(Buffer.from([137,80,78,71,13,10,26,10]));
   write(block('IHDR',u32(W),u32(H),Buffer.from([8,6,0,0,0])));
   write(block('acTL',u32(n),u32(0)));
   for(let i=0;i<n;i++){
    const pose=P.clip(id,i/FPS,n/FPS,look,track);
    if(i%8===0)keys.push(pose);
    g.clearRect(0,0,1024,1536);R.draw(g,pose,set);
    const buf=await sharp(Buffer.from(g.getImageData(0,0,1024,1536).data.buffer),{raw:{width:1024,height:1536,channels:4}}).resize(W,H).raw().toBuffer();
    let occupied=0,edge=0;
    for(let i=0;i<W*H;i++){
      const a=buf[i*4+3];if(!a){buf[i*4]=buf[i*4+1]=buf[i*4+2]=0;continue}
      occupied++;if(i<W||i>=W*(H-1)||i%W===0||i%W===W-1)edge++;
    }
    if(occupied>2400)nonempty++;if(edge)edgeTouch++;
    const patch=delta(buf,previous);previous=buf;hashes.push(sha(buf));
    write(block('fcTL',u32(seq++),u32(patch.w),u32(patch.h),u32(patch.x),u32(patch.y),Buffer.from([0,1,0,FPS,0,0])));
    write(i===0?block('IDAT',patch.png):block('fdAT',u32(seq++),patch.png));
    if(i%40===39){c.width=c.width;g.setTransform(1,0,0,1,0,0);set.base={...set.base};global.gc?.()}
   }
   write(block('IEND'));
  }finally{fs.closeSync(f)}
  fs.renameSync(name+'.part',name);
  const record={id,title,look,nonempty,edgeTouch,unique:new Set(hashes).size,bytes:fs.statSync(name).size,sha256:sha(fs.readFileSync(name))};
  report.loops.push(record);
  fs.writeFileSync(dir+'/'+id+'.json',JSON.stringify({format:'Iris-NPC/1',pose:keys[0],keys,seconds:n/FPS,loop:true,background:'clear',color:'#263f42'},null,2));
  fs.writeFileSync('artifacts/benchmarks/Actor/'+id+'-frames.json',JSON.stringify(hashes));
  console.log(id,nonempty,edgeTouch,record.unique,record.bytes);
  fs.writeFileSync(dir+'/index.json',JSON.stringify(report,null,2));
 }
 report.finished=new Date();fs.writeFileSync(dir+'/index.json',JSON.stringify(report,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
