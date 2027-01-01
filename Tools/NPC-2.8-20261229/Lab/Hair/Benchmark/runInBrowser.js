/* Execute after the actual core, hair dynamics and Display classes have loaded.
   Each model gets a disposable page, no throttled animation callbacks or UI. */
globalThis.measureIris=async function({grips,native,spec,preview}){
 const decode=new Uint8Array(await document.querySelector('#source').files[0].arrayBuffer());
 const modelData=parseGlb(decode),doc=modelData.doc;
 const avatar=()=>{const rig=new IrisModel(modelData,grips,native);return{rig,hair:new IrisHair(rig),edit:NO_EDIT()}};
 const density={meshes:doc.meshes.length,joints:doc.skins[0].joints.length,chains:doc.skins[0].joints.filter(i=>/^Hair\.\d+\.B$/.test(doc.nodes[i].name)).length,
  triangles:0,hairTriangles:0,hairDraws:0,hairVertexEntries:0};
 for(const mesh of doc.meshes)for(const part of mesh.primitives){
  const triangles=doc.accessors[part.indices].count/3;
  density.triangles+=triangles;
  if(/^(04 |05 )/.test(mesh.name)){
   density.hairTriangles+=triangles; density.hairDraws++;
   density.hairVertexEntries+=doc.accessors[part.attributes.POSITION].count;
  }
 }
 if(density.chains===0)throw Error('No hair links detected');
 const {width:W,height:H,warmup,frames}=spec;
 const subject=avatar();
 const surface=document.createElement('canvas'),display=new Display(surface,subject.rig);
 display.resize(W,H);
 const gl=display.gl,ext=gl.getExtension('EXT_disjoint_timer_query_webgl2'),renderer=gl.getExtension('WEBGL_debug_renderer_info');
 const videoCard=renderer?gl.getParameter(renderer.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
 const pixel=new Uint8Array(4),rows=[],probes=[],palette=[];
 const queries=[];
 const hairIndices=subject.rig.joints.map((i,j)=>/^Hair\.\d+/.test(subject.rig.nodes[i].name)?j:-1).filter(i=>i>=0);
 const settings={active:true,strength:1,wind:0};
 const animate=(avatar,time)=>{
  const s=(time-1)/spec.hz,e=avatar.edit.body;
  e.yaw=29*Math.sin(s*2.6);e.nod=9*Math.sin(s*3.4);e.tilt=11*Math.cos(s*2.2);
 };
 const pose=(avatar,t)=>{animate(avatar,t);avatar.rig.pose(1+(t-1)%292,avatar.edit)};
 const step=(avatar,t)=>avatar.hair.step(1/spec.hz,settings);
 const cam={yaw:32,tilt:3,zoom:4.58,phone:false};
 const stats={settling:0,alphaHits:0,validGpuTimers:0,disjoint:false,peakJointDelta:0};
 const pending=async()=>new Promise(r=>setTimeout(r,0));
 const readClock=()=>performance.now();
 function errorCheck(){
  const e=gl.getError();
  if(gl.isContextLost()||e!==gl.NO_ERROR)throw Error('WebGL error '+e);
 }
 function verify(){
  const rgba=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
  let pixels=0;
  for(let i=3;i<rgba.length;i+=4)if(rgba[i]>0)pixels++;
  if(pixels<.02*W*H)throw Error('Frame has no visible foreground');
  return pixels;
 }
 function draw(i,measure){
  const t0=readClock();
  pose(subject,i);
  const t1=readClock();
  if(step(subject,i)&&measure)stats.settling++;
  const t2=readClock();
  cam.center=vadd(subject.rig.point('head'),[0,.087,0]);
  const view=cameraBasis(cam,W,H);
  const query=measure&&ext?gl.createQuery():null;
  if(query)gl.beginQuery(ext.TIME_ELAPSED_EXT,query);
  const t3=readClock();
  display.render(view,1);
  const t4=readClock();
  if(query){gl.endQuery(ext.TIME_ELAPSED_EXT);queries.push({q:query,n:rows.length})}
  gl.readPixels(W>>1,H>>1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
  const t5=readClock();
  if(measure){
   if(pixel[3])stats.alphaHits++;
   rows.push({frame:i,poseMs:t1-t0,solveMs:t2-t1,submitMs:t4-t3,drawSyncMs:t5-t3,totalSyncMs:t5-t0,gpuMs:null});
   if(!subject.rig.palette.every(Number.isFinite))throw Error('Nonfinite palette');
  }
 }
 if(ext)gl.getParameter(ext.GPU_DISJOINT_EXT);
 for(let i=1;i<=warmup;i++)draw(i,false);
 errorCheck();
 const foreground=verify();
 await pending();
 if(ext)gl.getParameter(ext.GPU_DISJOINT_EXT);
 // Warmup is discarded; restart simulation for a deterministic common clip.
 subject.hair=new IrisHair(subject.rig);
 const headIndex=subject.rig.joints.indexOf(subject.rig.byName.head);
 for(let i=1;i<=frames;i++){
  draw(i,true);
  const values=subject.rig.palette;
  for(const joint of hairIndices)for(let j=0;j<16;j++)
    stats.peakJointDelta=Math.max(stats.peakJointDelta,Math.abs(values[joint*16+j]-values[headIndex*16+j]));
  if(i===1||i===frames||i%24===0){
   probes.push([i,...pixel]);
   for(const k of [headIndex,...hairIndices])palette.push(...values.slice(k*16,k*16+16));
  }
 }
 errorCheck();
 if(queries.length){
  for(let i=0;i<60&&!gl.getQueryParameter(queries.at(-1).q,gl.QUERY_RESULT_AVAILABLE);i++)await pending();
  stats.disjoint=Boolean(gl.getParameter(ext.GPU_DISJOINT_EXT));
  for(const {q,n}of queries){
   if(!stats.disjoint&&gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)){
    const ms=gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6;
    if(ms>0&&Number.isFinite(ms)){rows[n].gpuMs=ms;stats.validGpuTimers++}
   }
   gl.deleteQuery(q);
  }
 }
 errorCheck();
 const still=preview?surface.toDataURL('image/png').split(',')[1]:null;
 gl.getExtension('WEBGL_lose_context')?.loseContext();
 return {videoCard,density,rows,stats,probes,palette,foreground,still};
};
