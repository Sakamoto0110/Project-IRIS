/** Local proof composition and silhouette audit. No network access.
 * Run with Node.js and @napi-rs/canvas. Existing source pixels remain unchanged.
 */
const fs=require('node:fs');
const path=require('node:path');
const resolve=mod=>require(require.resolve(mod,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const {createCanvas,loadImage}=resolve('@napi-rs/canvas');
const root=path.resolve(__dirname,'../..'), pub=path.join(root,'artifacts','Depth');
const read=p=>fs.readFileSync(p);
const draw=(dir,name)=>loadImage(read(path.join(dir,name)));
const get=name=>draw(path.join(pub,'renders'),'ink-'+name+'.png');
const clr={page:'#122022',ink:'#142629',paper:'#FAF6F0',bg:'#F1F3ED',muted:'#B8CAC6',metal:'#445E5D',
 mint:'#9BE4C9',palemint:'#DDEDE6',peach:'#EBAF8E',apricot:'#CD7754',soft:'#F7E8DA',rule:'#33484B'};
const W=1024,H=1536;
function board(w,h){
 const c=createCanvas(w,h),g=c.getContext('2d');
 g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
 const fill=(x,y,w,h,color)=>{g.fillStyle=color;g.fillRect(x,y,w,h)};
 fill(0,0,w,h,clr.page);
 function put(text,x,y,size,color=clr.paper,weight=400,align='left'){
   g.font=weight+' '+size+'px "Segoe UI",sans-serif';
   g.textAlign=align;g.textBaseline='alphabetic';g.fillStyle=color;
   g.fillText(text,x,y);
 }
 function drawFit(img,x,y,w,h,clip=0,dx=0){
   const sw=img.width,sh=img.height,sc=clip?h/sh:Math.min(w/sw,h/sh);
   g.save();g.beginPath();g.rect(x,y,w,h);g.clip();
   g.drawImage(img,x+(w-sw*sc)/2+dx,y+(h-sh*sc)/2,sw*sc,sh*sc);
   g.restore();
 }
 const save=async(name,small)=>{
   fs.writeFileSync(path.join(pub,name+'.png'),await c.encode('png'));
   const proof=createCanvas(small,Math.round(h*small/w));
   proof.getContext('2d').drawImage(c,0,0,proof.width,proof.height);
   fs.writeFileSync(path.join(__dirname,'proofs',name+'-small.png'),await proof.encode('png'));
 };
 function header(title,id,strap){
   put('IRIS',52,62,30,clr.mint,700);put(' /   A09',124,62,26,clr.muted,400);
   put(id,w-52,62,22,clr.peach,600,'right');
   put(title,50,138,57,clr.paper,600);
   put(strap,52,184,27,clr.muted);
 }
 return {g,fill,put,drawFit,save,header};
}
async function comparison(){
 const width=2400,height=1690;
 const {g,put,fill,drawFit,save,header}=board(width,height);
 header('One front view, three projections','01   /   FORM',
   'Only the first image is observed. The side and rear contours, joint volumes and unseen surfaces are inferred.');
 const src=await draw(path.join(root,'upscaled'),'A09.png');
 const pics=[src,await get('front-1'),await get('side-1'),await get('back-1')];
 const names=['A09 drawing','3D front','3D profile','3D rear'];
 const detail=['2× TTA master','Matched orthographic framing','Inferred depth','Inferred rear surface'];
 const bg=[clr.soft,clr.paper,clr.palemint,clr.bg];
 const w=562,y=230,h=1300;
 for(let i=0;i<4;i++){
   const x=52+i*578;
   fill(x,y,w,h,bg[i]);
   drawFit(pics[i],x,y,w,h,true,i===2?15:0);
   put(names[i],x,y+h+62,39,i===0?clr.peach:clr.mint,600);
   put(detail[i],x,y+h+105,25,clr.muted);
 }
 await save('Comparison',1200);
}
function mask(cv){
 const p=cv.getContext('2d').getImageData(0,0,W,H).data,a=new Uint8Array(W*H);
 for(let i=0;i<a.length;i++)a[i]=p[4*i+3]>=128?1:0;
 return a;
}
function stats(left,right,lo=0,hi=H){
 let both=0,ref=0,model=0,total=0;
 for(let i=W*lo;i<W*hi;i++){
   const a=left[i],b=right[i];
   both+=a&b;total+=a|b;ref+=a;model+=b;
 }
 return {yRange:[lo,hi],referencePx:ref,modelPx:model,commonPx:both,unionPx:total,
  iou:both/total,referenceOnlyPx:ref-both,modelOnlyPx:model-both};
}
async function audit(){
 const dir=path.join(root,'artifacts','fragments');
 const atlas=JSON.parse(read(path.join(dir,'atlas.json')));
 const a=createCanvas(W,H),b=createCanvas(W,H),d=createCanvas(W,H);
 const ga=a.getContext('2d'),gb=b.getContext('2d'),gd=d.getContext('2d');
 const layers=Object.values(atlas.parts);
 for(const part of layers){
   const im=await draw(dir,part.file);
   ga.drawImage(im,...part.rect);
 }
 gb.drawImage(await get('front-1'),0,0);
 const ref=mask(a),mesh=mask(b);
 const info={
   reference:'Unposed alpha union of the '+layers.length+' A09 fragment layers at atlas rect coordinates',
   image:'renders/ink-front-1.png',dimensions:[W,H],alphaThreshold:128,
   domain:'Frame 1 only, no rescaling or fit of the render. Front projection only.',
   limitation:'Segment edges and inferred hidden overlap are approximate. This measures registered silhouette agreement, not identity or depth accuracy.',
   all:stats(ref,mesh),
   bands:[stats(ref,mesh,0,314),stats(ref,mesh,314,678),stats(ref,mesh,678,911),
    stats(ref,mesh,911,1322),stats(ref,mesh,1322,H)]
 };
 fs.writeFileSync(path.join(pub,'silhouette.json'),JSON.stringify(info,null,2));
 console.log('Projected intersection over union',info.all.iou,info.bands.map(b=>b.iou));
 const bitmap=gd.createImageData(W,H),px=bitmap.data;
 for(let i=0;i<ref.length;i++){
   const code=ref[i]*2+mesh[i];
   const col=[[0,0,0,0],[12,144,122,255],[215,99,60,255],[76,84,102,255]][code];
   px[4*i]=col[0];px[4*i+1]=col[1];px[4*i+2]=col[2];px[4*i+3]=col[3];
 }
 gd.putImageData(bitmap,0,0);
 const {g,put,fill,drawFit,save,header}=board(2100,1664);
 header('Frontal silhouette audit','02   /   PROJECTION',
   'The gray area appears in both masks. Color shows where the registered frontal outlines diverge.');
 fill(52,230,725,1370,clr.paper);
 drawFit(d,52,230,725,1370,true);
 fill(833,251,19,19,'#D7633C');put('A09 fragments only',870,273,28,clr.paper,500);
 fill(1275,251,19,19,'#0C907A');put('3D render only',1313,273,28,clr.paper,500);
 fill(833,325,1210,2,clr.rule);
 put((100*info.all.iou).toFixed(2)+'%',826,488,122,clr.mint,600);
 put('Intersection over union',835,548,34,clr.paper,600);
 put(info.all.commonPx.toLocaleString('en-US')+' shared pixels across '+info.all.unionPx.toLocaleString('en-US')+' foreground pixels in either mask.',835,598,27,clr.muted);
 put('Source rows',835,722,27,clr.peach,600);
 put('Region',1104,722,27,clr.peach,600);
 put('Overlap',2040,722,27,clr.peach,600,'right');
 const regions=['Head and ears','Torso, arms and tail','Hips, hands and thighs','Knees and lower legs','Ankles and shoes'];
 for(let i=0;i<info.bands.length;i++){
    const item=info.bands[i],y=798+i*89;
    fill(835,y-50,1205,1,clr.rule);
    put(item.yRange[0]+' – '+(item.yRange[1]-1),835,y,28,clr.muted);
    put(regions[i],1104,y,30,clr.paper,500);
    fill(1565,y-16,322,8,clr.rule);fill(1565,y-16,322*item.iou,8,clr.mint);
    put((100*item.iou).toFixed(2)+'%',2040,y,29,clr.mint,600,'right');
 }
 fill(835,1240,1205,2,clr.rule);
 put('How to read this',835,1320,31,clr.peach,600);
 const text=[
   'The reference combines the 20 traced A09 pieces at their atlas positions.',
   'The render uses the same 1024 × 1536 stage. Both use alpha ≥ 128.',
   'Differences include mask boundaries, hand relaxation and the knee line.',
   'A closer outline says nothing about unseen depth, likeness or motion quality.'
 ];
 text.forEach((t,i)=>put(t,835,1380+i*54,28,clr.muted));
 await save('Projection',1050);
}
async function performance(){
 const {g,put,fill,drawFit,save,header}=board(2200,1800);
 header('The same rig in motion','03   /   PERFORMANCE','Frame numbers refer to Iris-depth.blend. The hands and facial features can be posed independently.');
 const pics=[
  ['face-1','001   Neutral'],['face-11','011   Blink'],['beauty-43','043   Wink'],['face-267','267   Listening'],
  ['hello-35','035   Wave'],['hello-63','063   Fist'],['hello-73','073   Index'],['thumb-63','063   Thumb opposition']
 ];
 for(let i=0;i<pics.length;i++){
   const img=await get(pics[i][0]), x=52+(i%4)*528,y=230+Math.floor(i/4)*525;
   fill(x,y,510,444,i%2===0?clr.paper:clr.palemint);
   if(i<4)drawFit(img,x,y,510,444);
   else {
     const zoom=i===4?1.17:i===6?1.21:1.69;
     const center=i===7?.437:i===4?.455:.445;
     const v=i===4?.467:i===6?.472:.578;
     g.save();g.beginPath();g.rect(x,y,510,444);g.clip();
     g.drawImage(img,x+255-444*zoom*center,y+222-444*zoom*v,444*zoom,444*zoom);
     g.restore();
   }
   put(pics[i][1],x,y+489,27,i<4?clr.mint:clr.peach,600);
 }
 const poses=[['turn-86','086   Reach'],['chest-111','111   V sign'],['side-148','148   Step'],['turn-231','231   Crouch']];
 for(let i=0;i<poses.length;i++){
   const x=52+i*528,y=1280;
   fill(x,y,510,422,i%2?clr.paper:clr.palemint);
   drawFit(await get(poses[i][0]),x,y,510,422);
   put(poses[i][1],x,y+468,27,clr.mint,600);
 }
 await save('Gestures',1100);
}
(async()=>{await comparison();await audit();await performance()})().catch(e=>{console.error(e);process.exitCode=1});
