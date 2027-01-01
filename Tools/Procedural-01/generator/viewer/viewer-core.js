/* Rig-specific GLB reader, sampling and edit layer. No runtime dependencies.
 * Coordinates are glTF meters, +Y up, +Z toward the front-view camera.
 */
'use strict';
const D2R=Math.PI/180;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
const vsub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const vadd=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const vmul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>vmul(a,1/(Math.hypot(...a)||1));
const tr=m=>[m[12],m[13],m[14]];
const relocate=(m,t)=>{m[12]=t[0];m[13]=t[1];m[14]=t[2];return m;};
function times(a,b,out=new Float64Array(16)){
 for(let j=0;j<16;j+=4){
  const x=b[j],y=b[j+1],z=b[j+2],w=b[j+3];
  for(let k=0;k<4;k++)out[j+k]=a[k]*x+a[k+4]*y+a[k+8]*z+a[k+12]*w;
 }
 return out;
}
function trs(t=[0,0,0],q=[0,0,0,1],s=[1,1,1]){
 const [x,y,z,w]=q,[a,b,c]=s,d=2/(x*x+y*y+z*z+w*w||1);
 return [a*(1-d*(y*y+z*z)),a*d*(x*y+w*z),a*d*(x*z-w*y),0,
   b*d*(x*y-w*z),b*(1-d*(x*x+z*z)),b*d*(y*z+w*x),0,
   c*d*(x*z+w*y),c*d*(y*z-w*x),c*(1-d*(x*x+y*y)),0,...t,1];
}
function inverse(a){
 const x=[a[0],a[1],a[2]],y=[a[4],a[5],a[6]],z=[a[8],a[9],a[10]],t=tr(a);
 const d=1/dot(x,cross(y,z)),i=vmul(cross(y,z),d),j=vmul(cross(z,x),d),k=vmul(cross(x,y),d);
 return [i[0],j[0],k[0],0,i[1],j[1],k[1],0,i[2],j[2],k[2],0,-dot(i,t),-dot(j,t),-dot(k,t),1];
}
function swing(from,to){
 const a=unit(from),b=unit(to),w=1+dot(a,b);
 const vector=w<1e-8?unit(cross(a,Math.abs(a[0])>.5?[0,1,0]:[1,0,0])):cross(a,b);
 return trs([0,0,0],[...vector,w]);
}
function parseGlb(arr){
 const header=new DataView(arr.buffer,arr.byteOffset,arr.byteLength);
 if(header.getUint32(0,true)!==0x46546c67||header.getUint32(4,true)!==2||header.getUint32(8,true)!==arr.byteLength)throw Error('Invalid GLB header');
 const n=header.getUint32(12,true),doc=JSON.parse(new TextDecoder().decode(arr.subarray(20,20+n)));
 const bin=arr.subarray(28+n),types={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array};
 const dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16},cache=[];
 function slice(ref,component,count){
   const v=doc.bufferViews[ref.bufferView];
   if(v.buffer!==0||v.byteStride)throw Error('Unexpected interleaved geometry');
   return new types[component](bin.buffer,bin.byteOffset+(v.byteOffset||0)+(ref.byteOffset||0),count);
 }
 function accessor(index){
   if(cache[index])return cache[index];
   const a=doc.accessors[index],d=dims[a.type],n=d*a.count;
   const out=a.bufferView===undefined?new types[a.componentType](n):slice(a,a.componentType,n);
   if(a.sparse){
     const s=a.sparse,ids=slice(s.indices,s.indices.componentType,s.count),values=slice(s.values,a.componentType,s.count*d);
     for(let i=0;i<s.count;i++)for(let k=0;k<d;k++)out[ids[i]*d+k]=values[i*d+k];
   }
   return cache[index]=out;
 }
 return {doc,bin,accessor};
}
function encodeGlb(doc,bin){
 const json=new TextEncoder().encode(JSON.stringify(doc));
 const n=(json.length+3)&~3,bytes=new Uint8Array(28+n+bin.length);
 const dv=new DataView(bytes.buffer);
 [0x46546c67,2,bytes.length,n,0x4e4f534a].forEach((x,i)=>dv.setUint32(i*4,x,true));
 bytes.fill(32,20,20+n);bytes.set(json,20);
 dv.setUint32(20+n,bin.length,true);dv.setUint32(24+n,0x004e4942,true);bytes.set(bin,28+n);
 return bytes;
}
const LIMBS={'hand.R':['upper.R','fore.R'],'hand.L':['upper.L','fore.L'],'foot.R':['thigh.R','calf.R'],'foot.L':['thigh.L','calf.L']};
function spin(axis,degree){
 const a=degree*D2R/2;
 return trs([0,0,0],[...vmul(axis,Math.sin(a)),Math.cos(a)]);
}
function bendRotation(x=0,y=0,z=0){
 return times(spin([0,1,0],y),times(spin([1,0,0],x),spin([0,0,1],z)));
}
function qmix(a,b,k){
 const w=a.reduce((v,x,i)=>v+x*b[i],0)<0?-k:k;
 const q=b.map((x,i)=>a[i]*(1-k)+x*w);
 return q.map(x=>x/Math.hypot(...q));
}
function qmul(a,b){
 const [x,y,z,w]=a,[i,j,k,r]=b;
 return [w*i+x*r+y*k-z*j,w*j-x*k+y*r+z*i,w*k+x*j-y*i+z*r,w*r-x*i-y*j-z*k];
}
const NO_EDIT=()=>({goals:{},angles:{},digits:{R:{},L:{}},hands:{R:'',L:''},face:{},body:{},follow:true});
const trimDefaults=['Blink.R','Blink.L','Smile','Open','Round','GazeX','GazeY','Brow.R','Brow.L','Tense','Sad'];
class IrisModel{
 constructor(glb,library,calibration){
   this.glb=glb;this.library=library;this.calibration=calibration;
   const {doc,accessor}=glb;
   this.doc=doc;
   this.skeleton=doc.skins[0];
   this.joints=this.skeleton.joints;
   this.palette=new Float32Array(16*this.joints.length);
   this.bind=accessor(this.skeleton.inverseBindMatrices);
   this.parents=[];this.byName={};
   this.nodes=doc.nodes.map((v,i)=>{
     for(const child of v.children||[])this.parents[child]=i;
     this.byName[v.name]=i;
     return {...v,world:new Float64Array(16)};
   });
   this.clips=doc.animations[0].channels.map(c=>{
     const s=doc.animations[0].samplers[c.sampler],values=accessor(s.output),times=accessor(s.input);
     if(!((times.length===292&&s.interpolation==='LINEAR')||(times.length===2&&s.interpolation==='STEP')))throw Error('Unexpected motion sampler: '+s.interpolation+' / '+times.length);
     return {node:this.nodes[c.target.node],key:c.target.path,values,steps:times.length,channels:values.length/times.length};
   });
   this.pose(35,NO_EDIT());
 }
 point(name){return tr(this.nodes[this.byName[name]].world);}
 pose(frame,state){
   const {nodes,doc}=this;
   this.frame=clamp(Math.round(frame),1,292);
   for(const c of this.clips){
     const i=(c.steps===292?this.frame-1:(this.frame===292?1:0))*c.channels;
     const v=c.values.subarray(i,i+c.channels);
     c.node[c.key]=c.key==='weights'?Array.from(v):v;
   }
   for(const side of ['R','L']){
      const preset=this.library[state.hands[side]];
      for(const [name,closed] of Object.entries(this.library.Fist)){
        if(!name.endsWith('.'+side))continue;
        const bone=nodes[this.byName[name]],input=preset?preset[name]:bone.rotation;
        const [digit,part]=name.split('.');
        const trim=state.digits[side][digit]||0;
        if(!trim){bone.rotation=input;continue;}
        // Match Blender's joint angles and shared fan, including the thumb's
        // normalized opposition arc. This keeps the edit recoverable as controls.
        const native=(this.calibration.hands[state.hands[side]]||this.calibration.frames[this.frame-1])[side];
        const u=native[digit],curl=clamp(u+(trim>0?1-u:u)*trim);
        const rest=this.calibration.rest[name];
        if(digit==='thumb'){bone.rotation=qmix(rest,closed,curl);continue;}
        const bend=[76,91,66][Number(part)-1]*D2R*curl*.5;
        const spread={index:15,middle:1,ring:-9,little:-20}[digit]*(side==='R'?-1:1);
        const fan=part==='1'?spread*D2R*native.fan*(1-.8*curl)*.5:0;
        const cx=Math.cos(bend),sx=Math.sin(bend),cz=Math.cos(fan),sz=Math.sin(fan);
        bone.rotation=qmul(rest,[cz*sx,sz*sx,sz*cx,cz*cx]);
      }
   }
   for(const n of nodes){
     if(!n.weights)continue;
     const names=doc.meshes[n.mesh].extras.targetNames;
     for(let j=0;j<names.length;j++){
       const key=names[j]==='Jaw'?'Open':names[j];
       const trim=state.face[key]||0;
       n.weights[j]=clamp(n.weights[j]+trim);
     }
     if(names.length>1){
       const pair=(p,q,amount)=>{
         const i=names.indexOf(p),j=names.indexOf(q),t=clamp(n.weights[i]-n.weights[j]+(amount||0),-1,1);
         n.weights[i]=Math.max(0,t);n.weights[j]=Math.max(0,-t);
       };
       for(const side of ['.R','.L']){
         pair('BrowUp'+side,'BrowDown'+side,state.face['Brow'+side]);
         const tense=names.indexOf('BrowTense'+side);
         n.weights[tense]=clamp(n.weights[tense]+(state.face.Tense||0));
         const blink=n.weights[names.indexOf('Blink'+side)];
         if(state.face.GazeX||state.face.GazeY||state.face['Blink'+side]){
           const gaze=this.calibration.frames[this.frame-1].gaze;
           const x=clamp(gaze[0]+(state.face.GazeX||0),-1,1),y=clamp(gaze[1]+(state.face.GazeY||0),-1,1);
           for(const [key,value] of Object.entries({LookLeft:x,LookRight:-x,LookUp:y,LookDown:-y}))
              n.weights[names.indexOf(key+side)]=Math.max(0,value)*(1-blink);
         }
       }
     }
   }
   const visit=(i,base)=>{
      const n=nodes[i];times(base,trs(n.translation,n.rotation,n.scale),n.world);
      for(const child of n.children||[])visit(child,n.world);
   };
   for(const root of doc.scenes[0].nodes)visit(root,trs());
   const body=state.body;
   const feet={'foot.R':this.point('foot.R'),'foot.L':this.point('foot.L')};
   if(body.lower)this.move('pelvis',trs(),vadd(this.point('pelvis'),[0,-body.lower/100,-body.lower*.006]));
   if(body.lean||body.turn)this.move('spine',bendRotation(body.lean,body.turn));
   if(body.nod||body.yaw||body.tilt)this.move('head',bendRotation(body.nod,body.yaw,body.tilt));
   if(body.ears){
     this.move('ear.R',bendRotation(0,0,body.ears));this.move('ear.L',bendRotation(0,0,-body.ears));
   }
   if(body.swing||body.lift)this.move('tail.01',bendRotation(body.lift,body.swing));
   this.raw={};this.residuals={};
   for(const name in LIMBS){
     this.raw[name]=body.lower&&feet[name]?feet[name]:this.point(name);
     const m=state.angles[name]||{};
     if(state.goals[name]||m.pole||(body.lower&&feet[name])){
       this.solve(name,state.goals[name]||this.raw[name],m.pole||0,name.startsWith('hand')&&state.follow);
     }
     if(m.x||m.y||m.z)this.move(name,bendRotation(m.x,m.y,m.z));
   }
   for(let i=0;i<this.joints.length;i++)times(nodes[this.joints[i]].world,this.bind.subarray(i*16,i*16+16),this.palette.subarray(i*16,i*16+16));
 }
 move(name,r,end=this.point(name)){
   const anchor=this.point(name);
   const update=i=>{
     const node=this.nodes[i];
     const base=relocate(node.world,vsub(tr(node.world),anchor));
     node.world=times(r,base);
     relocate(node.world,vadd(tr(node.world),end));
     for(const child of node.children||[])update(child);
   };
   update(this.byName[name]);
 }
 solve(name,target,swivel=0,follow=false){
   // Geometric two-link solve. Project unreachable goals onto the reach interval.
   // Rotate the existing bend plane with the chain and optionally follow the forearm.
   const [upper,lower]=LIMBS[name],a=this.point(upper),b=this.point(lower),c=this.point(name);
   const ab=vsub(b,a),bc=vsub(c,b),ac=vsub(c,a),goal=vsub(target,a);
   const A=Math.hypot(...ab),B=Math.hypot(...bc),D=Math.hypot(...goal);
   const reach=clamp(D,Math.abs(A-B)+1e-5,A+B-1e-5),axis=unit(D>1e-8?goal:ac);
   const old=unit(ac),pole=vsub(ab,vmul(old,dot(ab,old)));
   const rotation=times(spin(axis,swivel),swing(old,axis));
   const rotated=v=>[0,1,2].map(j=>rotation[j]*v[0]+rotation[j+4]*v[1]+rotation[j+8]*v[2]);
   const bend=unit(rotated(pole));
   const t=(A*A-B*B+reach*reach)/(2*reach),s=Math.sqrt(Math.max(0,A*A-t*t));
   const elbow=vadd(a,vadd(vmul(axis,t),vmul(bend,s))),end=vadd(a,vmul(axis,reach));
   const u=this.nodes[this.byName[upper]],l=this.nodes[this.byName[lower]];
   // Carry the hinge normal with the plane before solving the two flexion
   // angles. Independent shortest turns would introduce unwanted axial roll.
   const arm=times(swing(rotated(ab),vsub(elbow,a)),rotation);
   u.world=relocate(times(arm,u.world),a);
   const orient=times(swing(rotated(bc),vsub(end,elbow)),rotation);
   l.world=relocate(times(orient,l.world),elbow);
   this.move(name,follow?orient:trs(),end);
   this.residuals[name]=Math.abs(D-reach);
 }
 snapshot(){
    const copy=JSON.parse(JSON.stringify(this.doc));
    delete copy.animations;
    for(let i=0;i<this.nodes.length;i++){
      const n=this.nodes[i],dst=copy.nodes[i];
      if(n.weights)dst.weights=n.weights.slice();
      if(!this.joints.includes(i))continue;
      const p=this.nodes[this.parents[i]];
      dst.matrix=Array.from(p?times(inverse(p.world),n.world):n.world);
      delete dst.translation;delete dst.rotation;delete dst.scale;
    }
    copy.asset.generator='Project Iris · local pose studio';
    copy.asset.extras={frame:this.frame,source:'actor.glb',scope:'Procedural biped, static pose'};
    return encodeGlb(copy,this.glb.bin);
 }
}
if(typeof module==='object'&&module.exports)module.exports={parseGlb,IrisModel,NO_EDIT,vsub,vadd,vmul,times,tr,clamp,LIMBS,trs};
