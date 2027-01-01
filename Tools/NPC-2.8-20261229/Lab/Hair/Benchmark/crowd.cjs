/* Independent matched-pair check for the distant hair simplification.
   The original density suite is left untouched. */
'use strict';
const {launch}=require('./chrome.cjs');
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const base=path.resolve(__dirname,'../../..'), root=path.join(base,'Lab/Hair');
const out=path.join(base,'artifacts/Depth-Hair/Performance');
const suite=require(path.join(out,'suite.json')),reference=suite.models.baseline;
const read=id=>path.join(root,'density',id+'.glb'),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const scripts=Object.keys(suite.code).filter(f=>!f.endsWith('cpu.js'));
for(const f of scripts)assert.equal(sha(fs.readFileSync(path.join(base,f))),suite.code[f],f+' has changed');
assert.equal(sha(fs.readFileSync(read('baseline'))),reference.sha256);
const settings={grips:require(path.join(base,'Lab/Depth/proofs/viewer-grips.json')),native:require(path.join(base,'Lab/Depth/proofs/viewer-calibration.json'))};
function stats(rows){
 const result={};
 for(const key of ['gpuMs','totalSyncMs','drawSyncMs']){
  const ordered=rows.map(v=>v[key]).filter(Number.isFinite).sort((x,y)=>x-y);
  const n=ordered.length,at=q=>Number(ordered[Math.ceil(n*q)-1].toFixed(6));
  result[key]={n,p50:at(.50),p95:at(.95),p99:at(.99)};
 }
 return result;
}
async function compare(options){
 const {grips,native,views}=options;
 const models=[],files=Array.from(document.querySelector('#source').files);
 for(const file of files){
  const model=new IrisModel(parseGlb(new Uint8Array(await file.arrayBuffer())),grips,native);
  const hair=new IrisHair(model),edit=NO_EDIT(),canvas=document.createElement('canvas');
  const display=new Display(canvas,model);
  for(let i=0;i<24;i++){
   edit.body.yaw=13*Math.sin(Math.PI*i/23);
   model.pose(1,edit);hair.step(1/24,{active:true,strength:1,wind:0});
  }
  models.push({model,display,canvas});
 }
 const width=244,height=498,gutter=12;
 const board=document.createElement('canvas');board.width=width*6+gutter*2;board.height=height+96;
 const ctx=board.getContext('2d',{alpha:false});
 ctx.fillStyle='#102126';ctx.fillRect(0,0,board.width,board.height);
 const label=(str,x,y,size,color)=>{
  ctx.fillStyle=color;ctx.font='600 '+size+'px "Segoe UI", sans-serif';ctx.textAlign='center';ctx.fillText(str,x,y);
 };
 const comparison=[];
 for(let index=0;index<views.length;index++){
  const yaw=views[index],origin=index*(2*width+gutter);
  label(['Front','Profile','Rear'][index]+'   /   '+yaw+'°',origin+width,31,18,'#dce9eb');
  const pixels=[];
  for(let j=0;j<models.length;j++){
   const {display,canvas}=models[j],x=origin+j*width;
   display.resize(width,height);
   display.render(cameraBasis({yaw,tilt:3,zoom:1.22,phone:false,center:[0,.875,0]},width,height),1);
   const gl=display.gl,rgba=new Uint8Array(width*height*4);
   gl.readPixels(0,0,width,height,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
   if(gl.getError()!==gl.NO_ERROR)throw Error('Failed body preview');
   pixels.push(rgba);
   const gradient=ctx.createLinearGradient(0,48,0,height+48);
   gradient.addColorStop(0,'#f1f3ec');gradient.addColorStop(1,'#ceded8');
   ctx.fillStyle=gradient;ctx.fillRect(x,48,width,height);ctx.drawImage(canvas,x,48);
   label(['Baseline','Crowd'][j],x+width/2,height+78,16,j?'#7fe6c0':'#c1d5d3');
  }
  // Pixel comparisons only cover the top 25% of the body panel.
  let union=0,both=0,changed=0;
  for(let i=4*width*Math.floor(height*.75);i<pixels[0].length;i+=4){
   const a=pixels[0][i+3],b=pixels[1][i+3];
   if(a||b)union++;
   if(a&&b)both++;
   if([0,1,2,3].some(k=>pixels[0][i+k]!==pixels[1][i+k]))changed++;
  }
  if(!both||!changed)throw Error('Missing head foreground or identical frames');
  comparison.push({yaw,union,both,changed,maskIoU:both/union});
 }
 return {comparison,png:board.toDataURL('image/png').split(',')[1]};
}
(async()=>{
 const {browser,context,metadata,requested}=await launch();
 try{
  assert.equal(metadata.renderer,suite.metadata.renderer);
  const passes=[['crowd','baseline'],['baseline','crowd']];
  const info={timestamp:new Date().toISOString(),metadata,spec:suite.spec,passes,models:{},samples:[],requested};
  const rows={crowd:[],baseline:[]};
  const errors=[];
  async function load(ids){
   const page=await context.newPage();
   page.on('pageerror',e=>errors.push(e.message));
   await page.setContent('<input multiple type=file id=source>');
   await page.locator('#source').setInputFiles(ids.map(read));
   for(const f of scripts)await page.addScriptTag({content:fs.readFileSync(path.join(base,f),'utf8')});
   return page;
  }
  for(let pass=0;pass<passes.length;pass++)for(const id of passes[pass]){
   const buf=fs.readFileSync(read(id)),hash=sha(buf),page=await load([id]);
   const result=await page.evaluate(o=>globalThis.measureIris(o),{...settings,spec:suite.spec,preview:id==='crowd'&&pass===0});
   await page.close();
   assert.equal(result.videoCard,metadata.renderer);
   assert.equal(result.stats.alphaHits,suite.spec.frames);
   assert.equal(result.stats.validGpuTimers,suite.spec.frames);
   const paletteHash=sha(Buffer.from(new Float32Array(result.palette).buffer));
   assert.equal(paletteHash,reference.paletteHash);
   if(!info.models[id])info.models[id]={sha256:hash,bytes:buf.length,...result.density,paletteHash};
   assert.equal(hash,info.models[id].sha256);
   const metrics=stats(result.rows);
   info.samples.push({id,pass,stats:result.stats,metrics,foreground:result.foreground,rows:result.rows});
   rows[id].push(...result.rows);
   if(result.still)fs.writeFileSync(path.join(out,'crowd.png'),Buffer.from(result.still,'base64'));
   console.log(id,pass,result.density.hairTriangles,metrics.gpuMs);
  }
  for(const id in rows)info.models[id].metrics=stats(rows[id]);
  const page=await load(['baseline','crowd']);
  const {comparison,png}=await page.evaluate(compare,{...settings,views:[15,90,150]});
  info.comparison=comparison;
  await page.close();
  for(const id in rows)assert.equal(sha(fs.readFileSync(read(id))),info.models[id].sha256);
  assert.equal(errors.length,0);assert.equal(requested.length,0);
  fs.writeFileSync(path.join(out,'crowd-body.png'),Buffer.from(png,'base64'));
  fs.writeFileSync(path.join(out,'crowd.json'),JSON.stringify(info,null,2)+'\n');
  console.log(info.models.crowd,info.models.baseline.metrics,comparison);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
