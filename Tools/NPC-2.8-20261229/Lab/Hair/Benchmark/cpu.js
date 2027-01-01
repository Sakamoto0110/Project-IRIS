/* CPU-only batches, same body and head path as the draw test. Each actor has
   its own solver state. Pose, solver and end-to-end batches are independent. */
globalThis.benchCpu=async function({grips,native,brief}){
 const doc=parseGlb(new Uint8Array(await document.querySelector('#source').files[0].arrayBuffer()));
 const settings={active:true,strength:1,wind:0},dt=1/24;
 const create=()=>{
  const rig=new IrisModel(doc,grips,native);
  return {rig,hair:new IrisHair(rig),edit:NO_EDIT()};
 };
 const replay=(actor,f)=>{
  const s=f*dt,e=actor.edit.body;
  e.yaw=29*Math.sin(s*2.6);e.nod=9*Math.sin(s*3.4);e.tilt=11*Math.cos(s*2.2);
  actor.rig.pose(1+f,actor.edit);
 };
 const source=create(),heads=[];
 for(let i=0;i<292;i++){
  replay(source,i);heads.push(source.hair.head.slice());
 }
 const sample=[],warmup=brief?2:12,repeats=brief?5:60;
 for(const count of (brief?[1,8]:[1,8,32,64])){
  const steps=Math.max(1,Math.ceil(32/count));
  const out={count,steps,warmup,solve:[],pose:[],combined:[]};
  // A pose-only batch reuses the body states, never the solver histories.
  const group=Array.from({length:count},create),solo=Array.from({length:count},create);
  const batches={
   solve:(i,f)=>{const h=solo[i].hair;h.head.set(heads[f]);h.step(dt,settings)},
   pose:(i,f)=>replay(group[i],f),
   combined:(i,f)=>{replay(group[i],f);group[i].hair.step(dt,settings)}
  };
  const order=Object.keys(batches);
  for(let k=0;k<warmup+repeats;k++){
   for(let j=0;j<order.length;j++){
    const name=order[(k+j)%order.length],run=batches[name];
    const start=performance.now();
    for(let n=0;n<steps;n++)for(let i=0;i<count;i++)run(i,(k*steps+n+17*i)%292);
    const elapsed=(performance.now()-start)/steps;
    if(k>=warmup)out[name].push(elapsed);
   }
  }
  for(let i=0;i<count;i++){
   const a=group[i].hair,b=solo[i].hair;
   if(!Number.isFinite(a.deflection)||a.deflection!==b.deflection)throw Error('Inconsistent solver playback');
   for(const c of a.chains)for(const joint of [c.a,c.b]){
    for(let j=joint.slot;j<joint.slot+16;j++){
     // Pose-only measurement may have restored the palette. Compare internal world matrices.
     const other=b.chains[a.chains.indexOf(c)][joint===c.a?'a':'b'];
     if(joint.world[j-joint.slot]!==other.world[j-joint.slot])throw Error('Solver outputs differ');
    }
   }
  }
  sample.push(out);
 }
 return sample;
};
