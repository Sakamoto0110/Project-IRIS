'use strict';
// Run the installed rig after confirming it matches this study.
const {Rig,K,load,root,path,fs}=require('../Body/runtime.cjs');
const assert=require('node:assert/strict');
const out=path.join(root,'artifacts/HeadTurn');
const study=fs.readFileSync(path.join(out,'head-turn.js'));
const app=fs.readFileSync(path.join(root,'artifacts/Iris/lib/turn.js'));
assert.ok(app.equals(study),'Installed turn module differs from this study');
const {cv}=require('../Body/runtime.cjs');
const layer=(w,h)=>cv.createCanvas(w,h).getContext('2d');
const save=(c,name)=>fs.writeFileSync(path.join(out,name+'.png'),c.canvas.toBuffer('image/png'));
assert.ok(globalThis.IrisTurn&&K.limits.yaw&&K.limits.pitch,'Expected the integrated head turn controls');
function render(c,model,set,cfg) {
  return Rig.draw(c,{...model,body:{...model.body,yaw:cfg.yaw,pitch:cfg.pitch}},set);
}
(async()=>{
  const set=await load();
  const mode="installed";
  const poses=[
    ['neutral','base',0,0],['hello','sage',-10,-5],['shy','pajamas',12,8],
    ['walk','sage',12,2],['peace','pajamas',-11,4],['cat','base',10,-4],
    ['shock','pajamas',-12,-8],['stretch','base',8,-8],['effort','sage',-10,7]
  ];
  const w=484,h=514,sheet=layer(w*3,h*3);
  const checks=[];
  for(let i=0;i<poses.length;i++){
    const [id,look,yaw,pitch]=poses[i],model=Rig.example(id);
    model.look=look;
    const o=K.forward(model.body);
    const {p,a}=o;
    const c=layer(w,h);
    c.fillStyle='#324956';c.fillRect(0,0,w,h);
    const z=1.17;
    c.setTransform(z,0,0,z,w*.5-p.face[0]*z,205-p.face[1]*z);
    render(c,model,set,{yaw,pitch});
    c.setTransform(1,0,0,1,0,0);
    c.fillStyle='#192634';c.fillRect(0,h-37,w,37);
    c.fillStyle='#d2e8dc';c.font='bold 16px Segoe UI';c.fillText(Rig.examples.find(q=>q.id===id).label,15,h-13);
    c.fillStyle='#94bcc9';c.font='15px Consolas';c.textAlign='right';
    c.fillText('Giro '+yaw+'°    Inclinação '+pitch+'°',w-15,h-13);
    sheet.drawImage(c.canvas,(i%3)*w,Math.floor(i/3)*h);
    checks.push({id,look,yaw,pitch,roll:a.head,neck:p.neck});
  }
  save(sheet,'poses');
  const extreme=layer(4*406,3*325);
  extreme.fillStyle='#324956';extreme.fillRect(0,0,extreme.canvas.width,extreme.canvas.height);
  const risk=[];
  let i=0;
  for(const yaw of [-12,0,12])for(const head of [-28,28])for(const nod of [-6,11]){
    const model=Rig.example('neutral');
    const pitch=-8;
    Object.assign(model.body,{head,nod});
    const c=layer(406,325);
    c.setTransform(2,0,0,2,-815,-362);
    render(c,model,set,{yaw,pitch});
    const img=c.getImageData(0,0,406,325).data;
    const alpha=(x,y)=>img[4*((2*y-362)*406+2*x-815)+3];
    let minAlpha=255;
    for(let x=487;x<=531;x++)for(let j=271;j<337;j++)minAlpha=Math.min(minAlpha,alpha(x,j));
    risk.push({yaw,pitch,head,nod,minAlpha});
    const left=(i%4)*406,top=Math.floor(i/4)*325;
    extreme.drawImage(c.canvas,left,top);
    extreme.fillStyle='#18252a';extreme.fillRect(left,top+301,406,24);
    extreme.fillStyle='#bbdfcf';extreme.font='14px Consolas';
    extreme.fillText('Giro '+yaw+'°   Cabeça '+head+'°   Altura '+nod,left+14,top+318);
    i++;
  }
  save(extreme,'neck');
  const report={mode,matchingTurnScript:true,checks,risk};
  assert.ok(risk.every(q=>q.minAlpha===255),'Visible hole at a neck limit');
  fs.writeFileSync(path.join(out,'poses.json'),JSON.stringify(report,null,2)+'\n');
  console.log(report.mode,checks.length,'poses',risk);
})().catch(e=>{console.error(e);process.exitCode=1});
