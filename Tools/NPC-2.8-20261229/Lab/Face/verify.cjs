// Verify identity, control independence, motion, limits and overlay alignment.
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const {layer,read,root,target,path,fs}=require('./canvas.cjs');
const runtime=path.join(root,'artifacts/Iris/lib/face.js');
require(runtime);
const rig=globalThis.IrisFace;
const sha=data=>crypto.createHash('sha256').update(data).digest('hex').toUpperCase();
const digest=file=>sha(fs.readFileSync(file));
const W=420,H=420,ox=404,oy=113;
const collect=c=>c.getImageData(0,0,W,H).data;
function makeFrame(image){
  const c=layer(W,H);
  c.scale(2,2);c.translate(-ox,-oy);
  return (cfg)=>{
    c.drawImage(image,0,0,1024,1536);
    rig.draw(c,cfg,image);
    return collect(c);
  };
}
function compare(actual,expected){
  let changes=0,x0=W,x1=-1,y0=H,y1=-1,peak=0;
  for(let i=0;i<actual.length;i+=4){
    const delta=Math.max(Math.abs(actual[i]-expected[i]),Math.abs(actual[i+1]-expected[i+1]),
      Math.abs(actual[i+2]-expected[i+2]),Math.abs(actual[i+3]-expected[i+3]));
    if(!delta)continue;
    const x=i/4%W,y=Math.floor(i/4/W);
    x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    changes++;
    peak=Math.max(peak,delta);
  }
  return {changes,peak,bounds:changes?[x0+ox*2,y0+oy*2,x1+ox*2,y1+oy*2]:null};
}
function region(data,[x0,y0,x1,y1],fn){
  for(let y=(y0-oy)*2;y<(y1-oy)*2;y++)for(let x=(x0-ox)*2;x<(x1-ox)*2;x++)fn((y*W+x)*4,x*.5+ox,y*.5+oy);
}
function greens(data,right){
  let sumX=0,sumY=0,n=0;
  region(data,right?[524,199,569,233]:[447,199,495,233],(i,x,y)=>{
    if(data[i+1]>data[i]+19 && data[i+1]>data[i+2]+7){
      sumX+=x;sumY+=y;n++;
    }
  });
  return {n,x:n?+(sumX/n).toFixed(3):null,y:n?+(sumY/n).toFixed(3):null};
}
function inside(rect,roi){
  return rect===null || rect[0]>=roi[0]*2 && rect[1]>=roi[1]*2 && rect[2]<roi[2]*2 && rect[3]<roi[3]*2;
}
const limits=[432,160,592,288];
const nose=[506,239.5,512,249];
const rigSpec=JSON.parse(fs.readFileSync(path.join(target,'overlay-index.json'),'utf-8'));
const stamp=JSON.parse(fs.readFileSync(path.join(root,'experiment.json'),'utf-8'));
(async()=>{
  const image=await read('upscaled/A09.png');
  const source=await read('sources/A09.png');
  const sourceHash=digest(path.join(root,'sources/A09.png'));
  assert.equal(sourceHash,stamp.sourceSha256);
  assert.deepEqual([source.width,source.height],[1024,1536]);
  assert.deepEqual([image.width,image.height],[2048,3072]);
  const reference=layer(W,H);
  reference.drawImage(image,-ox*2,-oy*2);
  const neutral=collect(reference);
  const render=makeFrame(image);
  const report={sourceHash,upscaledHash:digest(path.join(root,'upscaled/A09.png')),moduleHash:digest(runtime),
    coords:'2x source pixels, inclusive bounds',sourceDimensions:[source.width,source.height],upscaledDimensions:[image.width,image.height],
    neutral:compare(render({}),neutral),limitedTo:limits.map(v=>v*2),presets:{},visemes:{},controls:{}};
  assert.equal(report.neutral.changes,0);
  assert.equal(sha(render({preset:'constructor',viseme:'__proto__'})),sha(neutral));
  assert.deepEqual(rig.resolve({preset:'bad',blinkLeft:Infinity,eyeWide:NaN}),rig.resolve({}));
  assert.equal(rig.resolve({preset:'laughing',viseme:'o',mouthOpen:1.5}).mouthOpen,1);
  assert.deepEqual(rig.resolve({viseme:'f'}),rig.resolve({viseme:'F'}));
  const c=layer(333,444);
  c.globalAlpha=.6;c.rotate(.23);c.scale(1.7,.9);c.translate(2,4);
  c.strokeStyle='#cc9933';c.imageSmoothingEnabled=false;
  const state=()=>[c.globalAlpha,c.strokeStyle,c.imageSmoothingEnabled,...Array.from(c.getTransform().toFloat64Array())];
  const before=state();rig.draw(c,{preset:'laughing'},image);assert.deepEqual(state(),before);
  const rois=[nose,[406,114,604,160],[406,290,604,312],[407,120,437,290],[576,120,610,288]];
  let protectedPixelMismatches=0;
  function checkIdentity(data){
    for(const roi of rois)region(data,roi,i=>{
      if(data[i]!==neutral[i]||data[i+1]!==neutral[i+1]||data[i+2]!==neutral[i+2])protectedPixelMismatches++;
    });
    assert.equal(protectedPixelMismatches,0);
  }
  const seen=new Set();
  for(const {id} of rig.presets){
    const pixels=render({preset:id});
    const m=compare(pixels,neutral);
    assert.ok(inside(m.bounds,limits));
    assert.equal(seen.has(sha(pixels)),false,id);
    seen.add(sha(pixels));
    checkIdentity(pixels);
    report.presets[id]=m;
  }
  seen.clear();
  for(const {id} of rig.visemes){
    const pixels=render({viseme:id});
    const m=compare(pixels,neutral);
    assert.ok(inside(m.bounds,[485,255,535,285]));
    assert.equal(seen.has(sha(pixels)),false,id);
    seen.add(sha(pixels));
    checkIdentity(pixels);
    report.visemes[id]=m;
  }
  for(const {id,min,max} of rig.controls){
    const cfg=(id==='teeth'||id==='tongue')?{mouthOpen:.8}:{};
    const low=render({...cfg,[id]:min});
    const high=render({...cfg,[id]:max});
    const m=compare(low,high);
    assert.ok(m.changes>0,id);
    assert.ok(inside(m.bounds,limits));
    assert.equal(rig.resolve({[id]:-5})[id],min);
    assert.equal(rig.resolve({[id]:5})[id],max);
    report.controls[id]=m;
  }
  const leftClosed=render({blinkLeft:1}),rightClosed=render({blinkRight:1});
  assert.equal(greens(leftClosed,false).n,0);
  assert.equal(greens(rightClosed,true).n,0);
  assert.ok(inside(compare(leftClosed,neutral).bounds,[444,193,500,233]));
  assert.ok(inside(compare(rightClosed,neutral).bounds,[518,193,574,233]));
  report.eyes={};
  for(const [name,right] of [['left',false],['right',true]]){
    const gaze=cfg=>greens(render(cfg),right);
    const values={left:gaze({gazeX:-1}),right:gaze({gazeX:1}),up:gaze({gazeY:-1}),down:gaze({gazeY:1}),center:gaze({})};
    assert.ok(values.right.x-values.left.x>8,JSON.stringify(values));
    assert.ok(values.down.y-values.up.y>2,JSON.stringify(values));
    assert.ok(Math.min(values.left.n,values.right.n,values.up.n,values.down.n)>100);
    const blinkSeries=Array.from({length:21},(_,i)=>gaze({blinkLeft:i/20,blinkRight:i/20}).n);
    assert.equal(blinkSeries[20],0);
    report.eyes[name]={...values,greenPixelCountByBlink:blinkSeries};
  }
  report.overlayReplay={entries:0,peakChannelError:0};
  for(const entry of rigSpec.entries){
    const full=await read('artifacts/face/'+entry.full);
    const crop=await read('artifacts/face/'+entry.crop);
    assert.deepEqual([full.width,full.height],[2048,3072]);
    assert.deepEqual([crop.width,crop.height],[320,256]);
    const f=layer(W,H),t=layer(W,H);
    f.drawImage(full,-ox*2,-oy*2);
    t.drawImage(crop,864-ox*2,320-oy*2);
    assert.equal(sha(collect(f)),sha(collect(t)),entry.full);
    t.drawImage(reference.canvas,0,0);t.drawImage(f.canvas,0,0);
    const m=compare(collect(t),render(entry.cfg));
    report.overlayReplay.entries++;
    report.overlayReplay.peakChannelError=Math.max(report.overlayReplay.peakChannelError,m.peak);
    assert.ok(m.peak<=3,entry.full+' '+JSON.stringify(m));
  }
  let seed=20261229;
  function rng(){ seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296; }
  const durations=[];
  const repeats=144;
  let maxChanged=0;
  for(let i=0;i<repeats;i++){
    const cfg={};
    for(const {id,min,max} of rig.controls)cfg[id]=i===0?max:i===1?min:min+(max-min)*rng();
    const start=performance.now();
    const data=render(cfg);
    durations.push(performance.now()-start);
    const m=compare(data,neutral);
    maxChanged=Math.max(maxChanged,m.changes);
    assert.ok(inside(m.bounds,limits));
    checkIdentity(data);
    if(i%19===0)assert.equal(sha(data),sha(makeFrame(image)(cfg)));
  }
  durations.sort((a,b)=>a-b);
  assert.equal(sha(render({})),sha(neutral));
  report.stress={repeats,seed:20261229,maxChangedPixels:maxChanged,protectedPixelMismatches,
    neutralAfterSweep:compare(render({}),neutral),scope:'420x420 crop render + RGBA readback, local Node canvas',
    medianMs:+durations[Math.floor(repeats*.5)].toFixed(3),p95Ms:+durations[Math.floor(repeats*.95)].toFixed(3)};
  fs.writeFileSync(path.join(target,'checks.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({neutral:report.neutral,stress:report.stress,eyes:report.eyes,overlayReplay:report.overlayReplay},null,2));
})();
