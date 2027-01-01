// Head-only comparison renders, using the original A09 layers and face script.
'use strict';
const {fs,path,root,cv,atlases,Rig,K,F}=require('../Body/runtime.cjs');
const out=path.join(root,'artifacts/HeadTurn');
require(path.join(out,'head-turn.js'));
const turn=globalThis.IrisTurn;
const layer=(w,h)=>cv.createCanvas(w,h).getContext('2d');
const save=(c,name)=>fs.writeFileSync(path.join(out,name+'.png'),c.canvas.toBuffer('image/png'));
async function load(){
  const base=atlases().base;
  for(const [id,info] of Object.entries(base)){
    if(id!=='ink')info.image=await cv.loadImage(info.file);
  }
  const reference=await cv.loadImage(path.join(root,'upscaled','A09.png'));
  return {base,reference};
}
function paint(c,set,cfg) {
  for(const key of ['upperR','upperL','sleeveR','sleeveL','top']){
    const p=set.base[key];c.drawImage(p.image,...p.rect);
  }
  turn.draw(c,cfg,set.reference,set.base);
}
function grid(set,list,nx,fn,box=[375,39,267,315],zoom=2){
  const [x,y,w,h]=box;
  const width=w*zoom,height=h*zoom;
  const c=layer((width+2)*nx+2,(height+35)*Math.ceil(list.length/nx)+2);
  c.fillStyle='#18212c';c.fillRect(0,0,c.canvas.width,c.canvas.height);
  list.forEach((q,index)=>{
    const l=index%nx*(width+2)+2,t=Math.floor(index/nx)*(height+35)+2;
    c.save();c.translate(l,t);
    c.beginPath();c.rect(0,0,width,height);c.clip();
    c.fillStyle='#344855';c.fillRect(0,0,width,height);
    c.scale(zoom,zoom);c.translate(-x,-y);
    paint(c,set,q);
    c.restore();
    c.font='bold 15px Segoe UI';c.fillStyle='#e2f1eb';
    c.fillText(q.label||F.presets.find(p=>p.id===q.face?.preset)?.label||'Neutra',l+13,t+height+22);
    c.textAlign='right';c.fillStyle='#99bfb8';c.font='14px Consolas';
    c.fillText('Giro '+q.yaw+'°   Inclinação '+q.pitch+'°',l+width-13,t+height+22);
    c.textAlign='left';
  });
  save(c,fn);
}
async function main(){
  const set=await load();
  const angle=turn.limits.yaw.max,v=turn.limits.pitch.max;
  const frontal={preset:'smile'};
  grid(set,[-28,-14,18].flatMap(earR=>[false,true].map(supportEars=>({
    yaw:0,pitch:0,earR,earL:-earR,supportEars,
    label:'Orelhas '+earR+'° / '+(-earR)+'°   •   '+(supportEars?'Com cabelo de fundo':'Recortes originais')
  }))),2,'detail-ears',[365,34,284,135],2);
  grid(set,[-v,0,v].flatMap(pitch=>[-angle,0,angle].map(yaw=>({yaw,pitch,face:frontal}))),3,'turns',[372,45,275,308],2);
  grid(set,['happy','laughing','worried','angry','determined','startled','sleepy','wink','shy','curious','skeptical','smug'].map((preset,i)=>({
    face:{preset},yaw:i%2?-angle:angle,pitch:(i%3-1)*v,earR:i%2?-9:8,earL:i%2?11:-10
  })),4,'expressions',[393,107,229,210],2);
  grid(set,[{yaw:-angle,pitch:-v},{yaw:angle,pitch:-v},{yaw:-angle,pitch:v},{yaw:angle,pitch:v}].map((q,i)=>({
    ...q,face:{preset:'smile',viseme:i<2?'A':'U'},label:i<2?'Fala A':'Fala U'
  })),2,'inspection',[427,163,165,170],4);
  grid(set,[-angle,angle].flatMap(yaw=>[-v,v].map(pitch=>({
    yaw,pitch,earR:-27,earL:27,face:{preset:'blink'}
  }))),2,'ears',[358,38,300,290],2);
}
module.exports={out,turn,layer,save,paint,grid,load,Rig,K,F,root,path,fs};
if(require.main===module)main().catch(error=>{console.error(error);process.exitCode=1});
