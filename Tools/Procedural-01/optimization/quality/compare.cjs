#!/usr/bin/env node
/* The rendering and paired mask metrics follow ../visual/compare.cjs. */
'use strict';
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');
const load = name => require(require.resolve(name, {paths: [__dirname, path.dirname(path.dirname(process.execPath))]}));
const { chromium } = load('playwright');
const { PNG } = load('pngjs');
const root = path.resolve(__dirname, '../..');
const {positionals, values} = require('node:util').parseArgs({
  allowPositionals:true, options:{actor:{type:'string',multiple:true}}
});
const [candidateArg, outputArg, sourceArg] = positionals;
if (!candidateArg || !outputArg || positionals.length>3)
  throw Error('Usage: node compare.cjs <candidate-npc-root> <new-report-directory> [source-npc-root] [--actor id]');
const source = path.resolve(sourceArg || path.join(process.env.USERPROFILE, 'dev/Lumen/assets/npcs'));
const candidates = path.resolve(candidateArg);
const reportDir = path.resolve(outputArg);
const depth='NPC-2.8-20261229/Depth/Iris-depth.glb';
const actors = Object.create(null);
if(values.actor){
  for(const id of values.actor){
    assert(/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(id),'Invalid workshop actor ID');
    actors[id]=id+'/gameplay.glb';
  }
}else{
  actors.iris='iris-gameplay/Iris-gameplay.glb';
  actors.violeta='violeta-api/gameplay.glb';
  if(fs.existsSync(path.join(candidates,depth))) actors.depth=depth;
}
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
  {id:'back', frame:1, yaw:180},
  {id:'hair-back', frame:1, yaw:145, face:true, tilt:12, zoom:3.8},
  {id:'cuff', frame:1, yaw:-47, tilt:5, joint:'hand.R', offset:[0,.015,0], zoom:4.4},
  {id:'shoes', frame:1, yaw:-22, tilt:19, center:[0,.125,.025], zoom:4.6},
  {id:'shoe-flex', clip:'Walk', frame:7, yaw:75, tilt:15, joint:'foot.L', offset:[0,.035,.07], zoom:5.8},
  {id:'wide', frame:1, yaw:24, tilt:2, zoom:.40, width:320, height:360}
].map(v=>{
  const detail=Boolean(v.face || v.joint || v.center);
  return {tilt:0, zoom:detail?4.3:.985, width:detail?560:640, height:detail?560:960, detail, ...v};
});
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
async function render(browser,file,dest,shots,reference){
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
      if(![62,64].includes(doc.skins[0].joints.length))throw Error('Expected an Iris study or gameplay skeleton');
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
        const center=baseline || view.center || (view.joint ? vadd(model.point(view.joint),view.offset)
          : view.face ? vadd(model.point('head'),[0,.087,0]) : [0,.88,0]);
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
    for(const view of shots){
      const baseline=reference?.views[view.id];
      const result=await page.evaluate(([v,base])=>window.capturePose(v,base),[view,baseline?.center]);
      const png=Buffer.from(result.png,'base64');
      const frame={...view,center:result.center,poseHash:hash(result.posed),pngHash:hash(png)};
      if(baseline)assert.equal(frame.poseHash,baseline.poseHash,'Joint palette or morph weights changed in '+view.id);
      const bitmap=PNG.sync.read(png);
      const {union,bounds}=measure(bitmap,bitmap);
      if(!view.detail && (bounds.xMin===0||bounds.xMax===bitmap.width-1||bounds.yMin===0||bounds.yMax===bitmap.height-1))
        throw Error('Cropped full body in '+view.id+' '+JSON.stringify(bounds));
      report.views[view.id]={...frame,foreground:union,bounds};
      fs.writeFileSync(path.join(dest,view.id+'.png'),png);
    }
    assert.deepEqual(errors,[]);
    save(path.join(dest,'render.json'),report);
    return report;
  }finally{await page.close();}
}
function pooled(list) {
  const sum=fn=>list.reduce((n,row)=>n+fn(row),0), union=sum(r=>r.union);
  return {count:list.length, union, above8Ratio:sum(r=>r.above8)/union,
    meanAbsoluteError:sum(r=>r.meanAbsoluteError*r.union)/union,
    rmsError:Math.sqrt(sum(r=>r.rmsError**2*r.union)/union),
    minSilhouetteIoU:Math.min(...list.map(r=>r.silhouetteIoU)),
    worstSilhouette:list.reduce((a,b)=>a.silhouetteIoU<b.silhouetteIoU?a:b).id,
    worstColor:list.reduce((a,b)=>a.meanAbsoluteError>b.meanAbsoluteError?a:b).id};
}
const pct=n=>(n*100).toFixed(3)+'%';

async function sheet(browser,data) {
  const {actor,before,after,groups}=data;
  const page=await browser.newPage({offline:true});
  try {
    const ids=[...new Set(['front','face','hair-back','cuff','shoes',groups.all.worstSilhouette,groups.all.worstColor,
                          'back','squat','profile'])].slice(0,8);
    const tiles=ids.map(id=>{
      const c=data.comparisons.find(c=>c.id===id);
      const images=['reference','candidate'].map(dir=>
        fs.readFileSync(path.join(reportDir,actor,dir,id+'.png')).toString('base64'));
      return {id,images,metrics:'IoU '+pct(c.silhouetteIoU)+'   /   RGB MAE '+c.meanAbsoluteError.toFixed(2)};
    });
    const png=await page.evaluate(async ({actor,before,after,tiles})=>{
      const canvas=document.createElement('canvas');
      canvas.width=1472; canvas.height=788;
      const ctx=canvas.getContext('2d');
      ctx.fillStyle='#131921';ctx.fillRect(0,0,canvas.width,canvas.height);
      ctx.fillStyle='#fff';ctx.font='bold 25px Arial';
      ctx.fillText(actor.toUpperCase()+'    /    '+before.toLocaleString('en-US')+'  →  '+after.toLocaleString('en-US')+' triangles',20,36,1000);
      ctx.font='17px Arial';ctx.fillStyle='#a7eadb';
      ctx.fillText('Left   Original         Right   Candidate',1086,35);
      ctx.imageSmoothingQuality='high';
      for(const [i,tile] of tiles.entries()){
        const x=20+(i%4)*362, y=63+Math.floor(i/4)*362;
        ctx.fillStyle='#fff';ctx.font='bold 17px Arial';ctx.fillText(tile.id.toUpperCase(),x,y+20);
        for(const [j,source] of tile.images.entries()){
          const img=new Image();img.src='data:image/png;base64,'+source;await img.decode();
          const ox=x+175*j, oy=y+32;
          const scale=Math.min(172/img.width,264/img.height);
          const w=img.width*scale,h=img.height*scale;
          ctx.fillStyle='#303c4a';ctx.fillRect(ox,oy,172,264);
          ctx.drawImage(img,ox+(172-w)/2,oy+(264-h)/2,w,h);
        }
        ctx.fillStyle='#bfcfdc';ctx.font='15px Arial';ctx.fillText(tile.metrics,x,y+322);
      }
      return canvas.toDataURL('image/png').split(',')[1];
    },{actor,before,after,tiles});
    fs.writeFileSync(path.join(reportDir,actor+'-comparison.png'),Buffer.from(png,'base64'));
  }finally{await page.close();}
}

function gallery(results){
  const html=[
    '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Iris · Geometry comparisons</title>',
    '<style>body{background:#131921;color:#ecf3fa;font:16px/1.5 system-ui;max-width:1350px;margin:auto;padding:20px}a{color:#98e8d5}h2{margin-top:48px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(410px,100%),1fr));gap:18px}article{background:#202937;padding:13px;border-radius:10px}b{display:block;text-transform:uppercase}small{display:block;color:#c4d5e5}figure{margin:12px 0;display:flex;gap:3px}figure a{background:#344251;width:50%;text-align:center}img{width:100%;display:block}</style>',
    '<h1>Character geometry review</h1><p>Each pair shares the same pose, lighting and camera. Select an image to inspect the full render. IoU measures silhouette overlap. RGB MAE measures mean absolute channel error on a 0–255 scale.</p>',
    '<a href="summary.json">Full measurements</a>'];
  for(const {actor,before,after,reduction,comparisons} of Object.values(results)){
    html.push('<h2>'+actor.toUpperCase()+' · '+before+' → '+after+' triangles · '+pct(reduction)+' reduction</h2>',
      '<p><a href="'+actor+'-comparison.png">Open contact sheet</a></p><section>');
    for(const c of comparisons){
      html.push('<article><b>'+c.id+'</b><small>IoU '+pct(c.silhouetteIoU)+' · RGB MAE '+c.meanAbsoluteError.toFixed(3)+' · '+pct(c.above8/c.union)+' over 8</small><figure>');
      for(const side of ['reference','candidate']){
        const file=actor+'/'+side+'/'+c.id+'.png';
        html.push('<a href="'+file+'">'+side+'<img loading="lazy" alt="'+actor+' '+c.id+' '+side+'" src="'+file+'"></a>');
      }
      html.push('</figure></article>');
    }
    html.push('</section>');
  }
  fs.writeFileSync(path.join(reportDir,'index.html'),html.join('\n')+'\n</html>');
}

async function main(){
  for(const rel of Object.values(actors)){
    for(const root of [source,candidates]) fs.accessSync(path.join(root,rel),fs.constants.R_OK);
  }
  assert(!fs.existsSync(reportDir),'Use a new report directory to keep earlier results intact');
  fs.mkdirSync(reportDir,{recursive:true});
  const browser=await chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
  const results=Object.create(null);
  try{
    for(const [actor,relative] of Object.entries(actors)){
      const shots=views.filter(v=>relative!==depth||!v.clip);
      const before=path.join(reportDir,actor,'reference'), after=path.join(reportDir,actor,'candidate');
      const ref=await render(browser,path.join(source,relative),before,shots);
      const test=await render(browser,path.join(candidates,relative),after,shots,ref);
      for(const key of ['device','clips','joints'])assert.equal(ref[key],test[key],actor+' '+key);
      const comparisons=shots.map(({id,detail})=>{
        assert.deepEqual(ref.views[id].center,test.views[id].center);
        for(const [folder,report] of [[before,ref],[after,test]])
          assert.equal(hash(fs.readFileSync(path.join(folder,id+'.png'))),report.views[id].pngHash);
        return {id,detail,...measure(loadImage(path.join(before,id+'.png')),loadImage(path.join(after,id+'.png')))};
      });
      if(ref.sha256===test.sha256)assert(comparisons.every(v=>!v.changed),'Self comparison drift');
      const groups={all:pooled(comparisons),body:pooled(comparisons.filter(c=>!c.detail)),detail:pooled(comparisons.filter(c=>c.detail))};
      const data={actor,ref:ref.sha256,candidate:test.sha256,before:ref.triangles,after:test.triangles,
        reduction:1-test.triangles/ref.triangles,groups,comparisons};
      results[actor]=data;
      save(path.join(reportDir,actor,'metrics.json'),data);
      console.log(actor,ref.triangles,'->',test.triangles,'triangles across',shots.length,'matched views');
      for(const [tag,g] of Object.entries(groups))
        console.log(tag,'min IoU',pct(g.minSilhouetteIoU),g.worstSilhouette,'RGB MAE',g.meanAbsoluteError.toFixed(3),'over 8',pct(g.above8Ratio));
      await sheet(browser,data);
    }
    save(path.join(reportDir,'summary.json'),results);
    gallery(results);
  }finally{await browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
