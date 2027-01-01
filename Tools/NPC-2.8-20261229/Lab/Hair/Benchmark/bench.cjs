/* Controlled sequential WebGL draw test. Run from any directory.
   node bench.cjs --probe | --suite | --final ADDITIONAL_LOCKS */
'use strict';
const {launch}=require('./chrome.cjs');
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const home=path.resolve(__dirname,'../../..'),hair=path.join(home,'Lab/Hair'),dep=path.join(home,'Lab/Depth');
const data=path.join(home,'artifacts/Depth-Hair/Performance');
const mode=process.argv[2],names=['baseline','light','medium','dense','extreme'],extra=[0,96,384,1536,4608];
assert.ok(['--probe','--suite','--final'].includes(mode));if(mode==='--final')assert.ok(Number.isFinite(Number(process.argv[3])));
const destination=mode==='--probe'?path.join(__dirname,'proofs'):data;fs.mkdirSync(destination,{recursive:true});
const read=file=>fs.readFileSync(file,'utf8'),save=(file,obj)=>fs.writeFileSync(path.join(destination,file),JSON.stringify(obj,null,2)+'\n');
const hash=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const fileFor=id=>id==='probe'?path.join(hair,'proofs/Iris-depth.glb'):id==='final'?path.join(home,'artifacts/Depth-Hair/Iris-depth.glb'):path.join(hair,'density',id+'.glb');
const ids=mode==='--probe'?['probe']:mode==='--final'?['final']:names;
const scripts=[path.join(dep,'viewer-core.js'),path.join(hair,'spring.js'),path.join(hair,'render.js'),path.join(__dirname,'runInBrowser.js'),path.join(__dirname,'cpu.js')].filter(fs.existsSync);
const settings={grips:JSON.parse(read(path.join(dep,'proofs/viewer-grips.json'))),native:JSON.parse(read(path.join(dep,'proofs/viewer-calibration.json')))};
function summary(array){
 const sorted=array.filter(x=>Number.isFinite(x)).sort((x,y)=>x-y);
 const n=sorted.length;if(!n)return null;
 const quantile=q=>sorted[Math.min(n-1,Math.ceil(q*n)-1)],round=v=>Number(v.toFixed(5));
 return {n,mean:round(sorted.reduce((a,v)=>a+v,0)/n),p50:round(quantile(.5)),p95:round(quantile(.95)),p99:round(quantile(.99)),max:round(sorted[n-1])};
}
const summarize=rows=>Object.fromEntries(['poseMs','solveMs','submitMs','drawSyncMs','totalSyncMs','gpuMs'].map(k=>[k,summary(rows.map(r=>r[k]))]));
async function loadPage(ctx,id){
 const page=await ctx.newPage(),logs=[];
 page.on('pageerror',err=>logs.push(err.message));
 page.on('console',e=>{if(e.type()==='error')logs.push(e.text())});
 await page.setContent('<!doctype html><input type=file id=source>');
 await page.locator('#source').setInputFiles(fileFor(id));
 for(const script of scripts)await page.addScriptTag({content:read(script)});
 assert.equal(logs.length,0,JSON.stringify(logs));
 return {page,logs};
}
(async()=>{
 for(const id of ids)assert.ok(fs.existsSync(fileFor(id)),id+' input is missing');
 const machine=await launch();
 const {context,browser,metadata,requested}=machine;
 try{
  const software=metadata.software;
  const spec={width:1280,height:800,hz:24,warmup:mode==='--probe'?15:software?12:36,frames:mode==='--probe'?32:mode==='--final'?96:software?60:292};
  const passes=mode==='--suite'?[['medium','baseline','extreme','light','dense'],['dense','light','extreme','baseline','medium']]:[ids];
  const results={started:new Date().toISOString(),metadata,spec,passes,code:Object.fromEntries(scripts.map(f=>[path.relative(home,f).split(path.sep).join('/'),hash(f)])),models:{},samples:[],requested};
  console.log(JSON.stringify({mode,spec,renderer:metadata.renderer,clockMs:metadata.clockResolutionMs}));
  for(let r=0;r<passes.length;r++)for(const id of passes[r]){
    const file=fileFor(id),sha=hash(file);
    const {page,logs}=await loadPage(context,id);
    const o=await page.evaluate(payload=>globalThis.measureIris(payload),{...settings,spec,preview:r===0});
    await page.close();
    assert.equal(o.videoCard,metadata.renderer);
    assert.equal(logs.length,0,JSON.stringify(logs));assert.equal(o.stats.alphaHits,spec.frames);
    assert.ok(o.stats.peakJointDelta>.0005);assert.equal(o.density.chains,22);
    assert.equal(hash(file),sha,'The input changed during measurement');
    assert.equal(o.rows.length,spec.frames);
    const paletteHash=crypto.createHash('sha256').update(Buffer.from(new Float32Array(o.palette).buffer)).digest('hex');
    if(!results.models[id])results.models[id]={sha256:sha,bytes:fs.statSync(file).size,extraLocks:id==='final'?+process.argv[3]:extra[names.indexOf(id)]??0,...o.density,paletteHash};
    assert.equal(results.models[id].sha256,sha);
    assert.equal(results.models[id].paletteHash,paletteHash);
    if(o.still)fs.writeFileSync(path.join(destination,id+'.png'),Buffer.from(o.still,'base64'));
    const metrics=summarize(o.rows);
    results.samples.push({id,pass:r,stats:o.stats,paletteHash,metrics,foreground:o.foreground,probePixels:o.probes});
    const csv=Object.keys(o.rows[0]).join(',')+'\n'+o.rows.map(row=>Object.values(row).map(x=>x===null?'':+x.toFixed(6)).join(',')).join('\n')+'\n';
    fs.writeFileSync(path.join(destination,id+'-'+(r+1)+'.csv'),csv);
    console.log(id,r,'tris',o.density.hairTriangles,'gpu',metrics.gpuMs?.p50,'p50',metrics.totalSyncMs.p50,'p95',metrics.totalSyncMs.p95,'valid timers',o.stats.validGpuTimers,'delta',o.stats.peakJointDelta.toFixed(4));
  }
  assert.equal(requested.length,0);assert.equal(new Set(results.samples.map(s=>s.paletteHash)).size,1,'Compared poses must be identical');
  for(const id of ids){
   const sample=results.samples.filter(s=>s.id===id);
   const raw=sample.flatMap(s=>read(path.join(destination,id+'-'+(s.pass+1)+'.csv')).trim().split('\n').slice(1).map(v=>{
    const keys=['frame','poseMs','solveMs','submitMs','drawSyncMs','totalSyncMs','gpuMs'];return Object.fromEntries(v.split(',').map((k,i)=>[keys[i],k===''?null:Number(k)]));
   }));
   results.models[id].metrics=summarize(raw);
   results.models[id].over60Budget=raw.filter(v=>v.totalSyncMs>1000/60).length;
  }
  const cpuSource=ids.includes('medium')?'medium':ids[0];
  if(fs.existsSync(path.join(__dirname,'cpu.js'))){
   const {page,logs}=await loadPage(context,cpuSource);
   const cpu=await page.evaluate(x=>globalThis.benchCpu(x),{...settings,brief:mode==='--probe'});
   await page.close();assert.equal(logs.length,0);
   results.cpuSource=cpuSource;
   results.cpu=cpu.map(batch=>({count:batch.count,steps:batch.steps,solve:summary(batch.solve),pose:summary(batch.pose),combined:summary(batch.combined)}));
   save(mode.slice(2)+'-cpu.json',cpu);console.log('CPU batches',results.cpu.map(c=>[c.count,c.solve.p50,c.pose.p50,c.combined.p50]));
  }
  assert.ok(scripts.every(f=>hash(f)===results.code[path.relative(home,f).split(path.sep).join('/')]),'Code changed during measurement');
  results.ended=new Date().toISOString();
  save(mode.slice(2)+'.json',results);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
