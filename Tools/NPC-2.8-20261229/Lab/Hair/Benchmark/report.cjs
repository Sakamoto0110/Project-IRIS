/* Summarize measurements already captured by bench.cjs, without rerunning Chrome. */
'use strict';
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const base=path.resolve(__dirname,'../../..');
const out=path.join(base,'artifacts/Depth-Hair/Performance');
const read=file=>JSON.parse(fs.readFileSync(path.join(out,file),'utf8'));
const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const suite=read('suite.json'), {metadata:g,spec:s,models:m}=suite;
const ids=Object.keys(m).sort((a,b)=>m[a].extraLocks-m[b].extraLocks);
const nframes=suite.samples.length*s.frames, valid=suite.samples.reduce((n,r)=>n+r.stats.validGpuTimers,0);
const fmt=(v,d)=>Number((v+Number.EPSILON).toFixed(d)).toFixed(d);
const stats=(m,d=3)=>m?fmt(m.p50,d)+' / '+fmt(m.p95,d):'unavailable';
const number=x=>x.toLocaleString('en-US');
const write=[];
const line=(...args)=>write.push(args.join(''));
const cpu=read('suite-cpu.json');
const match=(sample,id,file)=>sha(path.join(base,file))===sample.models[id].sha256;
for(const id of ids){
 assert.ok(match(suite,id,'Lab/Hair/density/'+id+'.glb'),'The source GLB changed for '+id);
 assert.equal(m[id].chains,22);
 assert.equal(m[id].metrics.totalSyncMs.n,2*s.frames);
}
assert.equal(new Set(suite.samples.map(r=>r.paletteHash)).size,1);
assert.ok(suite.samples.every(r=>r.stats.alphaHits===s.frames));
assert.equal(suite.requested.length,0);
line('# Iris hair density test\n');
line('The five meshes use the same 81 sculpted locks and 22 two-link guides. Each additional thread adds 84 triangles and follows the guides. The thread count changes the geometry and GPU cost. The number of independent simulated chains stays fixed.\n');
line('## One character in WebGL 2\n');
line('Median / 95th percentile in milliseconds. GPU covers the entire character and outline pass. Synchronous time includes posing, dynamics, camera update, draw submission, GPU execution and a blocking one-pixel readback. These columns overlap.\n');
line('| Sample | Extra threads | Hair triangles | All triangles | GLB (MiB) | GPU (ms) | Synchronous (ms) |');
line('| --- | ---: | ---: | ---: | ---: | ---: | ---: |');
for(const id of ids){
 const row=m[id];
 line('| [',id,'](',id,'.png) | ',number(row.extraLocks),' | ',number(row.hairTriangles),' | ',number(row.triangles),' | ',(row.bytes/1048576).toFixed(2),' | ',stats(row.metrics.gpuMs),' | ',stats(row.metrics.totalSyncMs,1),' |');
}
if(valid===nframes){
 line('\nAt this camera distance, the medium mesh uses ',(100*(1-m.medium.hairTriangles/m.extreme.hairTriangles)).toFixed(1),'% fewer hair triangles than the stress mesh and saves ',(m.extreme.metrics.gpuMs.p50-m.medium.metrics.gpuMs.p50).toFixed(3),' ms of median GPU time per draw. The light mesh saves another ',(m.medium.metrics.gpuMs.p50-m.light.metrics.gpuMs.p50).toFixed(3),' ms. Check the linked stills for changes in silhouette and texture. Timing alone cannot decide which version looks better.');
}
const crowdFile='artifacts/Depth-Hair/Iris-crowd.glb';
const hasCrowd=fs.existsSync(path.join(out,'crowd.json'))&&fs.existsSync(path.join(base,crowdFile));
if(hasCrowd){
 const pair=read('crowd.json'),low=pair.models.crowd,standard=pair.models.baseline;
 assert.equal(standard.sha256,m.baseline.sha256);
 assert.ok(match(pair,'crowd',crowdFile),'The crowd model changed');
 assert.ok(match(pair,'crowd','Lab/Hair/density/crowd.glb'));
 assert.equal(standard.paletteHash,low.paletteHash);
 assert.deepEqual(pair.spec,s);
 assert.equal(pair.metadata.renderer,g.renderer);
 const overlaps=pair.comparison.map(v=>v.maskIoU*100);
 line('\n## Separate distance check\n');
 line('[Iris-crowd.glb](../Iris-crowd.glb) uses ',number(low.hairTriangles),' hair triangles (', (100*(1-low.hairTriangles/standard.hairTriangles)).toFixed(1),'% fewer than baseline) and ',number(low.triangles),' total. It retains 81 main locks and ',low.chains,' guides. The [full-body comparison](crowd-body.png) shows a similar silhouette at 15°, 90° and 150°. The foreground masks in the top quarter of each panel overlap by ',Math.min(...overlaps).toFixed(1),'–',Math.max(...overlaps).toFixed(1),'% (intersection over union). The [close-up](crowd.png) shows more angular tips and fewer highlights.\n');
 line('A [paired rerun](crowd.json) used the same close camera and ',number(low.metrics.gpuMs.n),' valid GPU queries per mesh. GPU time was ',stats(low.metrics.gpuMs,4),' ms for crowd and ',stats(standard.metrics.gpuMs,4),' ms for baseline. Synchronous times varied more at ',stats(low.metrics.totalSyncMs,1),' and ',stats(standard.metrics.totalSyncMs,1),' ms respectively. The GPU savings alone do not establish a whole-frame performance gain.');
}
line('\n## CPU scaling, no drawing\n');
line('Milliseconds per update for the **whole group**, on one JavaScript thread, using the ',suite.cpuSource,' mesh. Each actor uses separate state and a staggered clip phase. The three modes have separate samples, so their medians need not add up.\n');
line('| Actors | Active guides | Group updates per sample | Pose only | Hair only | Pose and hair |');
line('| ---: | ---: | ---: | ---: | ---: | ---: |');
for(const row of suite.cpu){
 line('| ',row.count,' | ',number(row.count*m.medium.chains),' | ',row.steps,' | ',stats(row.pose),' | ',stats(row.solve),' | ',stats(row.combined),' |');
}
line('\nEach mode discards ',cpu[0].warmup,' warmup batches and retains ',cpu[0].combined.length,' batches per row, rotating test order. Batching reduces noise from the ',g.clockResolutionMs.toFixed(1),' ms browser clock. The isolated hair test replays cached head matrices. The combined test computes the pose and updates hair on every step. The harness checks both solver paths for identical final guide transforms. The 64-actor row covers CPU updates only. A crowd scene would also require rendering, culling, game logic and other systems.');
if(fs.existsSync(path.join(out,'final.json'))){
 const result=read('final.json'),f=result.models.final;
 assert.ok(match(result,'final','artifacts/Depth-Hair/Iris-depth.glb'),'The released mesh changed');
 const matching=ids.find(id=>m[id].sha256===f.sha256);
 line('\n## Packaged viewer spot check\n');
 assert.deepEqual(suite.code,result.code,'The solver, renderer or measurement code changed between runs');
 assert.equal(suite.metadata.renderer,result.metadata.renderer);
 for(const [id,name] of [['baseline','Iris-distance.glb'],['light','Iris-game.glb']]){
   assert.ok(match(suite,id,'artifacts/Depth-Hair/'+name),'Packaged '+name+' differs from '+id);
 }
 line('SHA-256 verification links [Iris-distance.glb](../Iris-distance.glb) to baseline and [Iris-game.glb](../Iris-game.glb) to light. The distance version still includes all 81 main locks and all 22 guides.\n');
 line('The [packaged GLB](../Iris-depth.glb) ',matching?'has the same SHA-256 as the '+matching+' test mesh':'was tested as a separate build',' with ',number(f.extraLocks),' extra threads and ',number(f.hairTriangles),' hair triangles. A fresh ',result.spec.frames,'-frame run at ',result.spec.width,' × ',result.spec.height,' measured ',stats(f.metrics.gpuMs),' ms for the GPU and ',stats(f.metrics.totalSyncMs,1),' ms including readback. This short check uses the beginning of the clip. See [the last frame](final.png) and [raw measurements](final.json).');
 const first=result.cpu[0],largest=result.cpu.at(-1);
 line('\nThe second CPU run measured ',stats(first.solve),' ms for hair alone on one actor and ',stats(largest.combined,1),' ms for pose plus hair on ',largest.count,' actors. The latter 95th percentile uses ',Math.round(largest.combined.p95*6),'% of the 16.67 ms budget for an entire 60 Hz frame **before any rendering**. For large crowds, test fewer updates per distant actor as well as reducing mesh detail. [Second CPU run](final-cpu.json).');
}
line('\n## Method and evidence\n');
line('- ',g.software?'Software':'Hardware',' rendering with Chrome ',g.chrome,' headless and ',g.renderer,'. The host CPU was an ',require('node:os').cpus()[0].model.trim(),'.');
line('- One offline browser, one test page at a time and two passes in reverse order. Each pass discards ',s.warmup,' renders, resets the solver, then advances the same ',s.frames,' frames at a fixed 1/',s.hz,' s simulation step. The simulation clock runs independently of the benchmark wall clock.');
line('- ',s.width,' × ',s.height,' pixels, yaw 32°, tilt 3°, zoom 4.58, fixed offset from the head. A sinusoidal head turn, nod and roll exercise the guides on top of the clip. Strength 1, wind 0. No UI or animation-frame pacing. Shader compilation, file loading and still capture are outside the timing window.');
line('- ',number(valid),' of ',number(nframes),' GPU queries returned usable timings through EXT_disjoint_timer_query_webgl2. Unavailable, zero or disjoint readings are excluded. The test checks for WebGL errors, foreground pixels, finite transforms and identical head and hair palette hashes sampled every 24 frames and at the endpoints across densities.');
line('- The blocking readback adds driver and synchronization cost. Browser scheduling and concurrent work can affect these readings. A single-character draw cannot predict frame rates in the engine or performance on other hardware.');
line('- [Full results](suite.json) include renderer strings, per-pass statistics and hashes. Each density PNG records the final frame of pass one. The two numbered CSV files per mesh contain the individual frame timings. [CPU samples](suite-cpu.json) contain each batch average.');
line('- [SHA-256 checksums](SHA256SUMS.txt) cover the report, raw measurements, stills and the verified GLB variants. Paths are relative to this folder.');
line('\n### Reproduction\n');
line('From the experiment root on this Windows machine, run with Node.js and the installed Playwright package. Set IRIS_CHROME to override the local Chrome executable. The suite expects five GLBs under Lab/Hair/density. Re-running replaces the corresponding evidence in this folder.\n');
line('~~~powershell');
line('node Lab/Hair/Benchmark/bench.cjs --suite');
if(fs.existsSync(path.join(out,'final.json')))line('node Lab/Hair/Benchmark/bench.cjs --final ',read('final.json').models.final.extraLocks);
if(hasCrowd)line('node Lab/Hair/Benchmark/crowd.cjs');
line('node Lab/Hair/Benchmark/report.cjs');
line('~~~\n');
fs.writeFileSync(path.join(out,'README.md'),write.join('\n'));
const files=fs.readdirSync(out).filter(name=>/\.(csv|md|json|png)$/i.test(name));
if(hasCrowd)files.push('../Iris-crowd.glb');
if(fs.existsSync(path.join(out,'final.json')))files.push('../Iris-distance.glb','../Iris-depth.glb','../Iris-game.glb');
fs.writeFileSync(path.join(out,'SHA256SUMS.txt'),files.sort().map(f=>sha(path.join(out,f))+'  '+f).join('\n')+'\n');
