#!/usr/bin/env node
/* Offline regression of Iris and Violeta geometry in the workshop's own WebGL 2 renderer. */
'use strict';
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');
const load = name => require(require.resolve(name, {paths: [__dirname, path.dirname(path.dirname(process.execPath))]}));
const { chromium } = load('playwright');
const { PNG } = load('pngjs');
const root = path.resolve(__dirname, '../..');
const source = path.join(process.env.USERPROFILE, 'dev/Lumen/assets/npcs');
const candidates = path.resolve(process.argv[3] || path.join(__dirname, '../output/assets/npcs'));
const profile = process.argv[5] || ((name)=>name==='output'?'candidate':name)(path.basename(path.resolve(candidates,'../..')));
assert(/^[A-Za-z0-9_-]+$/.test(profile) && !['reference','self'].includes(profile),'Use a different output profile name');
const actors = {'violeta':'violeta-api/gameplay.glb', 'iris':'iris-gameplay/Iris-gameplay.glb'};
const mode = process.argv[2] || 'compare';
assert(['reference','compare','self'].includes(mode), 'Use reference, compare, or self');
const selected = process.argv[4] || 'both';
assert(selected === 'both' || Object.hasOwn(actors, selected));
const core = fs.readFileSync(path.join(root, 'generator/viewer/viewer-core.js'),'utf8');
const shader = fs.readFileSync(path.join(root, 'generator/viewer/viewer-render.js'),'utf8')
  .replace('uniform mat4 bone[62];','uniform mat4 bone[64];');
assert(shader.includes('uniform mat4 bone[64];'));
const views = [
  {id:'front', frame:1, yaw:0},
  {id:'face', frame:1, yaw:0, face:true},
  {id:'blink', frame:11, yaw:-25, face:true},
  {id:'wink', frame:43, yaw:30, face:true},
  {id:'profile', frame:1, yaw:90, face:true},
  {id:'wave', clip:'Wave', frame:30, yaw:-25, tilt:4},
  {id:'squat', frame:231, yaw:36, tilt:8},
  {id:'seated', clip:'SitIdle', frame:31, yaw:-65, tilt:5},
  {id:'walk', clip:'Walk', frame:7, yaw:65, tilt:-4},
  {id:'turn', clip:'TurnRight90', frame:21, yaw:-143, tilt:7},
  {id:'back', frame:1, yaw:180}
].map(v=>({tilt:0,zoom:v.face?4.3:.985, width:v.face?560:640, height:v.face?560:960, ...v}));
const hash = bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const recipe = hash(JSON.stringify(views)+core+shader+fs.readFileSync(__filename,'utf8'));
function save(file, data){ fs.writeFileSync(file, JSON.stringify(data,null,2)+'\n'); }
function loadImage(file){ return PNG.sync.read(fs.readFileSync(file)); }
function measure(a,b){
  assert.equal(a.width,b.width);assert.equal(a.height,b.height);
  const A=a.data, B=b.data, histogram=new Uint32Array(256);
  let union=0, onlyA=0, onlyB=0, sum=0, squares=0, visible=0, changed=0;
  const edge = {xMin:a.width,yMin:a.height,xMax:0,yMax:0};
  for(let i=0; i<A.length; i+=4){
    const p=A[i+3] > 127, q=B[i+3] > 127;
    if(!p&&!q)continue;
    ++union;
    if(!p)++onlyB;
    if(!q)++onlyA;
    const x=(i/4)%a.width, y=Math.floor(i/4/a.width);
    edge.xMin=Math.min(edge.xMin,x);edge.xMax=Math.max(edge.xMax,x);
    edge.yMin=Math.min(edge.yMin,y);edge.yMax=Math.max(edge.yMax,y);
    let maximum=0;
    for(let j=0;j<3;j++){
      const d=Math.abs((p?A[i+j]:128)-(q?B[i+j]:128));
      sum+=d;squares+=d*d;maximum=Math.max(maximum,d);
    }
    histogram[maximum]++;
    if(maximum>0 || p!==q)++changed;
    if(maximum>8)++visible;
  }
  assert(union>1000,'Empty character render');
  function quantile(p){
    let n=0;
    for(let d=0;d<histogram.length;d++){n+=histogram[d];if(n>=p*union)return d;}
  }
  return {union, changed, lost:onlyA, gained:onlyB, above8:visible, meanAbsoluteError:sum/(union*3),
    rmsError:Math.sqrt(squares/(union*3)), silhouetteIoU:(union-onlyA-onlyB)/union,
    peakChannelP95:quantile(.95),peakChannelP99:quantile(.99),peakChannelMax:quantile(1),bounds:edge};
}
async function render(browser,file,dest,reference){
  const bytes=fs.readFileSync(file);
  const page=await browser.newPage({offline:true,viewport:{width:700,height:1000}});
  try{
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.setContent('<!doctype html><body><canvas id="mesh"></canvas></body>');
    await page.addScriptTag({content:core+'\n'+shader});
    const metadata=await page.evaluate(async base64=>{
      const glb=parseGlb(Uint8Array.from(atob(base64),c=>c.charCodeAt(0)));
      const doc=glb.doc;
      if(doc.skins[0].joints.length!==64)throw Error('Expected the 64-joint gameplay skeleton');
      // No finger or eye edits are applied. All poses come from the file.
      const model=new IrisModel(glb,{Fist:{}},{});
      const display=new Display(document.querySelector('#mesh'), model);
      await display.ready;
      const study=model.clips;
      const gl=display.gl;
      const debug=gl.getExtension('WEBGL_debug_renderer_info');
      const device=debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
      function sample(name,frame){
        const clip=doc.animations.find(a=>a.name===name);
        if(!clip)throw Error('Missing '+name);
        return clip.channels.map(ch=>{
          const src=clip.samplers[ch.sampler], times=glb.accessor(src.input), v=glb.accessor(src.output);
          const count=v.length/times.length;
          // Match exact source keys. Constant two-key tracks have identical endpoints.
          const index=times.length===2?0:frame-1;
          if(index>=times.length || !Number.isInteger(count))throw Error('Missing key in '+name);
          return {node:model.nodes[ch.target.node],key:ch.target.path,channels:count,steps:2,
            values:v.subarray(index*count,(index+1)*count)};
        });
      }
      window.capturePose=(view,baseline)=>{
        for(let i=0;i<model.nodes.length;i++){
          for(const key of ['translation','rotation','scale'])model.nodes[i][key]=doc.nodes[i][key];
          const mesh=doc.meshes[doc.nodes[i].mesh];
          const weights=doc.nodes[i].weights || mesh?.weights;
          model.nodes[i].weights=weights?.slice() || (mesh?.extras?.targetNames?Array(mesh.extras.targetNames.length).fill(0):undefined);
        }
        if(view.clip){
          model.clips=[...(view.clip==='Wave'?sample('Idle',view.frame):[]), ...sample(view.clip,view.frame)];
          model.pose(1,NO_EDIT());
        }else{
          model.clips=study;
          model.pose(view.frame,NO_EDIT());
        }
        const center=baseline || (view.face?vadd(model.point('head'),[0,.087,0]):[0,.88,0]);
        display.resize(view.width,view.height);
        display.render(cameraBasis({...view, center, phone:false},view.width,view.height),1);
        const err=gl.getError();if(err!==gl.NO_ERROR)throw Error('WebGL error '+err);
        const morph=model.nodes.filter(n=>n.weights).map(n=>n.weights);
        const palette=Array.from(model.palette);
        if(!palette.every(Number.isFinite))throw Error('Invalid bone transforms');
        return {center,posed:JSON.stringify({palette,morph}),png:display.canvas.toDataURL('image/png').split(',')[1]};
      };
      return {device,triangles:display.sets.reduce((n,c)=>n+c.count/3,0),clips:doc.animations.length,joints:model.joints.length};
    },bytes.toString('base64'));
    fs.mkdirSync(dest,{recursive:true});
    const report={file, sha256:hash(bytes),recipe,browser:browser.version(),...metadata,views:{}};
    for(const view of views){
      const baseline=reference?.views[view.id];
      const result=await page.evaluate(([v,base])=>window.capturePose(v,base),[view,baseline?.center]);
      const png=Buffer.from(result.png,'base64');
      const frame={...view,center:result.center,poseHash:hash(result.posed),pngHash:hash(png)};
      if(baseline)assert.equal(frame.poseHash,baseline.poseHash,'Joint palette or morph weights changed in '+view.id);
      const bitmap=PNG.sync.read(png);
      const {union,bounds}=measure(bitmap,bitmap);
      if(!view.face && (bounds.xMin===0||bounds.xMax===bitmap.width-1||bounds.yMin===0||bounds.yMax===bitmap.height-1))
        throw Error('Cropped full body in '+view.id+' '+JSON.stringify(bounds));
      report.views[view.id]={...frame,foreground:union,bounds};
      fs.writeFileSync(path.join(dest,view.id+'.png'),png);
    }
    assert.deepEqual(errors,[]);
    save(path.join(dest,'render.json'),report);
    return report;
  }finally{await page.close();}
}
async function main(){
  const browser=await chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
  try{
    for(const [actor,relative] of Object.entries(actors)){
      if(selected!=='both' && actor!==selected)continue;
      const original=path.join(source,relative);
      const before=path.join(__dirname,actor,'reference');
      const after=path.join(__dirname,actor,mode==='self'?'self':profile);
      const manifest=path.join(before,'render.json');
      let ref=fs.existsSync(manifest)?JSON.parse(fs.readFileSync(manifest)):null;
      if(mode==='reference' || !ref || ref.recipe!==recipe || ref.browser!==browser.version() || ref.sha256!==hash(fs.readFileSync(original))){
        ref=await render(browser,original,before);
      }
      console.log(actor,ref.triangles,'reference triangles;',ref.device);
      if(mode==='reference') continue;
      const candidate=mode==='self'?original:path.join(candidates,relative);
      const test=await render(browser,candidate,after,ref);
      assert.equal(ref.device,test.device);
      const comparisons=views.map(({id})=>{
        const file=path.join(before,id+'.png');
        assert.equal(hash(fs.readFileSync(file)),ref.views[id].pngHash,'Reference changed');
        return {id,...measure(loadImage(file),loadImage(path.join(after,id+'.png')))};
      });
      const data={actor,ref:ref.sha256,candidate:test.sha256,before:ref.triangles,after:test.triangles,
        reduction:1-test.triangles/ref.triangles,comparisons};
      save(path.join(after,'metrics.json'),data);
      console.table(comparisons.map(c=>({id:c.id,union:c.union,changed:c.changed,above8:c.above8,
        MAE:c.meanAbsoluteError.toFixed(4),IoU:c.silhouetteIoU.toFixed(6),P99:c.peakChannelP99})));
      if(mode==='self')assert(comparisons.every(c=>c.changed===0),'Unstable self comparison');
    }
  }finally{await browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
