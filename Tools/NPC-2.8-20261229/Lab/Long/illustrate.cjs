/* Project a measured trajectory against the same GLB camera. Only the
   dashed line comes from the control run without contact constraints. */
const {shot,pub}=require('./show.cjs'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const guides=require('./guides.json'),{Solver,inputs}=require('./solver.cjs'),{makeBody}=require('./contact.cjs');
const {parseGlb,IrisModel,NO_EDIT}=require('../Depth/viewer-core.js');
const rig=parseGlb(fs.readFileSync(path.join(__dirname,'rig.glb')));
const pose=new IrisModel(rig,require('../Depth/proofs/viewer-grips.json'),require('../Depth/proofs/viewer-calibration.json'));
pose.pose(1,NO_EDIT());
const runs=[new Solver(guides,makeBody(rig,pose.palette)),new Solver(guides,{limit:()=>-1e3})];
const frame=486,id=10;
for(const sim of runs){
 for(let i=0;i<240;i++)sim.step(inputs(0),1/120);
 for(let f=0;f<=frame;f++)for(let i=0;i<4;i++)sim.step(inputs(Math.max(0,(4*f+i-3)/120)),1/120);
}
const [on,off]=runs.map(s=>s.groups[id].points),ref=require('./trace.json')[frame].tips[id];
assert(Math.hypot(...on[9].map((x,k)=>x-ref[k]))<1e-6);
const mm=1.25*Math.hypot(...on[9].map((x,k)=>x-off[9][k]));
assert(Math.abs(mm-125.2423)<.01);
shot(async p=>{
 const data=await p.evaluate(({on,off,frame})=>{
   const c=brush;out.width=1600;out.height=1020;
   const label=(s,x,y,size,col,weight=500)=>{
     c.fillStyle=col;c.font=weight+' '+size+'px "Segoe UI"';c.fillText(s,x,y);
   };
   const cream='#f6f3ea',ink='#132a2e',dark='#153134',mint='#91f3d1',orange='#ffb278';
   c.fillStyle=cream;c.fillRect(0,0,800,888);
   c.fillStyle='#e0e9e4';c.fillRect(800,0,800,888);
   draw(frame,90,0,355,708,800,888,0,0,1.85);
   draw(frame,90,0,398,538,800,888,800,0,1.85);
   const cam=cameraBasis({yaw:90,tilt:0,center:[.002,(1465-398)/800,-.012],zoom:(888/538*800)/Math.min(888/2.08,800/1.17)},800,888);
   const project=([x,y,d])=>{const [u,v]=cam.project([(x-506)/800,(1465-y)/800,-d/800]);return [u+800,v]};
   const stroke=(points,style,dashed)=>{
     c.lineCap='round';c.lineJoin='round';c.setLineDash(dashed?[11,10]:[]);
     c.beginPath();points.map(project).forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));
     c.strokeStyle=ink;c.lineWidth=9;c.stroke();c.strokeStyle=style;c.lineWidth=4.5;c.stroke();c.setLineDash([]);
     for(const [j,p] of points.entries()){
       if(dashed&&j<3)continue;
       const [x,y]=project(p);c.beginPath();c.arc(x,y,j===9?10:5.5,0,Math.PI*2);c.fillStyle=style;c.fill();c.strokeStyle=ink;c.lineWidth=2.5;c.stroke();
     }
   };
   stroke(off,orange,true);stroke(on,mint,false);
   label('IRIS    /    A09',36,55,22,ink,650);
   label('16,20 s',36,95,29,ink,600);
   label('Guia 11',840,55,24,ink,650);
   c.fillStyle=ink;c.fillRect(0,888,1600,132);
   label('Contato com as costas',36,945,32,'#fff',650);
   label('Diferença na posição da ponta em 3D de 12,5 cm',36,986,23,'#cbdad8');
   for(const [i,x] of [840,1210].entries()){
     c.setLineDash(i?[10,9]:[]);c.strokeStyle=i?orange:mint;c.lineWidth=5;c.beginPath();c.moveTo(x,952);c.lineTo(x+60,952);c.stroke();c.setLineDash([]);
     label(i?'Sem colisão':'Com colisão',x+80,961,26,'#fff',600);
   }
   return out.toDataURL().split(',')[1];
 },{on,off,frame});
 fs.writeFileSync(path.join(pub,'Contato.png'),Buffer.from(data,'base64'));
}).catch(e=>{console.error(e);process.exitCode=1});
