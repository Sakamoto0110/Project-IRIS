/* Runtime strand guides, metres, Y-up. No DOM, WebGL or external libraries.
 * Call immediately after evaluating the body's current world transforms.
 * Each angular stage uses the underdamped analytical solution. Advancing a
 * time slice from the previous head pose drives inertia, independently of
 * input frequency. The root and second joint are rotated in bind space.
 */
(function(root){
'use strict';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function multiply(a,b,r,i=0,j=0){
 for(let c=0;c<16;c+=4){
  const x=b[c+j],y=b[c+j+1],z=b[c+j+2],w=b[c+j+3];
  for(let k=0;k<4;k++)r[c+k+i]=a[k]*x+a[k+4]*y+a[k+8]*z+a[k+12]*w;
 }
}
function rest(m,offset){
 const t=new Float64Array(16);
 // The Iris bind matrices are rigid transforms with unit scale.
 for(let i=0;i<3;i++)for(let j=0;j<3;j++)t[4*j+i]=m[offset+4*i+j];
 for(let i=0;i<3;i++)t[12+i]=-t[i]*m[offset+12]-t[i+4]*m[offset+13]-t[i+8]*m[offset+14];
 t[15]=1;return t;
}
function pivot(p,angleX,angleZ,r){
 const m=Math.hypot(angleX,angleZ);
 const x=m<1e-9?0:-angleZ/m,z=m<1e-9?0:angleX/m;
 const c=Math.cos(m),s=Math.sin(m),i=1-c;
 r[0]=c+x*x*i;r[1]=z*s;r[2]=x*z*i;
 r[4]=-z*s;r[5]=c;r[6]=x*s;
 r[8]=x*z*i;r[9]=-x*s;r[10]=c+z*z*i;
 for(let k=0;k<3;k++)r[12+k]=p[12+k]-r[k]*p[12]-r[k+4]*p[13]-r[k+8]*p[14];
 r[15]=1;
}
function updateStage(q,goal,drag,dt,limit){
 const u=q.pos-goal,r=q.rate*q.damp,w=q.rate*Math.sqrt(1-q.damp*q.damp);
 const e=Math.exp(-r*dt),s=e*Math.sin(w*dt)/w,c=e*Math.cos(w*dt);
 q.pos=goal+u*(c+r*s)+q.vel*s-drag;
 q.vel=q.vel*(c-r*s)-q.rate*q.rate*u*s;
 if(q.pos<=limit[0]||q.pos>=limit[1]){
   const p=clamp(q.pos,...limit);
   if((q.pos-p)*q.vel>0)q.vel*=.10;
   q.pos=p;
 }
 return Math.max(Math.abs(q.pos-goal),Math.abs(q.vel)/q.rate);
}
const stage=(rate,damp)=>({pos:0,vel:0,rate,damp});
const limits=(a,b)=>[a,b];
class IrisHair{
 constructor(model){
  this.model=model;
  this.chains=[];this.time=0;
  this.headOffset=model.joints.indexOf(model.byName.head)*16;
  if(this.headOffset<0)throw Error('Missing head bind matrix.');
  this.head=model.palette.subarray(this.headOffset,this.headOffset+16);
  this.prev=new Float64Array(16);this.ready=false;
  const member=(bone)=>{
    const idx=model.byName[bone],slot=model.joints.indexOf(idx)*16;
    if(slot<0)throw Error('Unknown hair joint '+bone);
    return {idx,slot,rest:rest(model.bind,slot),rot:new Float64Array(16),world:new Float64Array(16)};
  };
  for(const id of model.joints){
   const key=model.nodes[id].name.match(/^Hair\.(\d+)\.A$/);
   if(!key)continue;
   const i=Number(key[1]),prefix='Hair.'+key[1];
   const a=member(prefix+'.A'),b=member(prefix+'.B');
   const bang=i>=18&&i<=20,cheek=i===16||i===17,loose=i>20;
   const phase=i*2.39996323;
   const radius=Math.hypot(b.rest[12],b.rest[14]);
   const nx=b.rest[12]/radius,nz=b.rest[14]/radius;
   const length=Math.max(.048,2*Math.hypot(a.rest[12]-b.rest[12],a.rest[13]-b.rest[13],a.rest[14]-b.rest[14]));
   const freq=(loose?12.3:bang?22.6:cheek?19:16.7)+1.9*Math.sin(phase);
   const decay=(loose?.47:bang?.68:.57)+.055*Math.cos(phase);
   const scale=(bang?.46:cheek?.63:loose?1.15:.86)*(1+.11*Math.sin(i*1.17));
   const margin=bang?.04:cheek?.046:loose?.12:.072;
   const range=(bang?.088:cheek?.114:loose?.245:.167)*(1+.13*Math.cos(phase));
   this.chains.push({i,a,b,nx,nz,phase,length,scale,
    x:b.rest[12],y:b.rest[13]-length*.33,z:b.rest[14],
    rs:stage(freq*1.15,decay+.04),rt:stage(freq*1.3,decay+.05),
    ts:stage(freq*.83,decay),tt:stage(freq*.92,decay),
    sideA:limits(-range,range),sideB:limits(-1.36*range,1.36*range),
    radialA:limits(-.53*margin,range*.74),radialB:limits(-margin,range*1.18)});
  }
 }
 reset(){
  this.ready=false;this.time=0;
  for(const item of this.chains){
   for(const a of [item.rs,item.rt,item.ts,item.tt])a.pos=a.vel=0;
  }
 }
 step(seconds,{active=true,wind=0,strength=1}={}){
  const h=this.head,previous=this.prev;
  const dt=clamp(Number.isFinite(seconds)?seconds:0,0,.08);
  if(!active||strength<=0||seconds>.35)this.reset();
  if(!this.ready)previous.set(h);
  this.time+=dt;this.ready=true;
  const t=this.time,drive=active?clamp(strength,0,1.5):0;
  const breeze=drive*clamp(wind,-1,1);
  let peak=0,deflection=0;
  for(const c of this.chains){
   const {a,b,x,y,z,nx,nz,length,scale,phase}=c;
   // Relative velocity of a point near this particular tip includes
   // head translation, roll, nodding and rotation around the neck.
   const vx=(h[0]-previous[0])*x+(h[4]-previous[4])*y+(h[8]-previous[8])*z+h[12]-previous[12];
   const vy=(h[1]-previous[1])*x+(h[5]-previous[5])*y+(h[9]-previous[9])*z+h[13]-previous[13];
   const vz=(h[2]-previous[2])*x+(h[6]-previous[6])*y+(h[10]-previous[10])*z+h[14]-previous[14];
   const dx=vx*h[0]+vy*h[1]+vz*h[2],dz=vx*h[8]+vy*h[9]+vz*h[10];
   const dy=vx*h[4]+vy*h[5]+vz*h[6];
   const carrier=drive*scale/length;
   const sideDrag=clamp((nz*dx-nx*dz)*carrier,-.32,.32);
   const radialDrag=clamp((nx*dx+nz*dz-dy*.18)*carrier,-.23,.23);
   const gust=breeze*(.19+.07*Math.sin(3.2*t+c.x*4)+.044*Math.sin(6*t+phase)+.036*Math.sin(9*t+c.i));
   const gx=scale*(gust-.236*h[1]*drive),gz=scale*(breeze*.05*Math.cos(3*t+phase)-.25*h[9]*drive);
   const lateral=nz*gx-nx*gz,radial=nx*gx+nz*gz;
   // Bound the targets as well as the state so resting against the inward
   // clearance stop can sleep instead of continuously requesting redraws.
   const d0=updateStage(c.rs,clamp(lateral*.57,...c.sideA),sideDrag*.52,dt,c.sideA);
   const d1=updateStage(c.rt,clamp(radial*.56,...c.radialA),radialDrag*.43,dt,c.radialA);
   const d2=updateStage(c.ts,clamp(lateral*.36+c.rs.pos*.39,...c.sideB),sideDrag*.37,dt,c.sideB);
   const d3=updateStage(c.tt,clamp(radial*.33+c.rt.pos*.42,...c.radialB),radialDrag*.31,dt,c.radialB);
   peak=Math.max(peak,d0,d1,d2,d3);
   deflection=Math.max(deflection,Math.abs(c.rs.pos),Math.abs(c.ts.pos),Math.abs(c.rt.pos),Math.abs(c.tt.pos));
   pivot(a.rest,nz*c.rs.pos+nx*c.rt.pos,-nx*c.rs.pos+nz*c.rt.pos,a.rot);
   pivot(b.rest,nz*c.ts.pos+nx*c.tt.pos,-nx*c.ts.pos+nz*c.tt.pos,b.rot);
   multiply(h,a.rot,a.world);
   multiply(a.world,b.rot,b.world);
   for(const j of [a,b]){
     this.model.palette.set(j.world,j.slot);
     multiply(j.world,j.rest,this.model.nodes[j.idx].world);
   }
  }
  this.deflection=deflection;
  previous.set(h);
  return Math.abs(breeze)>.00001||peak>.00014;
 }
}
root.IrisHair=IrisHair;
if(typeof module==='object'&&module.exports)module.exports=IrisHair;
})(globalThis);
