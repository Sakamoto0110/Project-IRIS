'use strict';
// Run from any working directory with @napi-rs/canvas available to Node.
const {createCanvas, Path2D, SvgExportFlag} = require('@napi-rs/canvas');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const base = path.resolve(__dirname,'../../artifacts');
const output = path.join(base,'hands');
const save = (relative,data) => fs.writeFileSync(path.join(output,relative),data);
const json = data => JSON.stringify(data,null,2)+'\n';
const runtime = path.join(base,'Iris/lib/hands.js');
global.window={};
global.Path2D=Path2D;
require(runtime);
const {presets,draw,resolve,defaultCurls} = global.window.IrisHands;
const sides = ['R','L'];
const views = [false,true];
const viewport = {width:144, height:132, wrist:[72,8]};
const {width,height,wrist} = viewport;
const scale = 4;
const pngDir='png', svgDir='svg';
const configurations = presets.flatMap(({id:preset,label}) =>
  views.flatMap(palm=>sides.map(side=>({preset,label,side,palm}))));
const desc = ({preset,side,palm})=>[preset,side,palm?'palm':'back'].join('-');
const short = c => c.side==='R' ? 'D' : 'E';
const canvas = createCanvas(width,height);
const ctx = canvas.getContext('2d');
ctx.translate(...wrist);
function render(cfg) {
  ctx.clearRect(-wrist[0],-wrist[1],width,height);
  draw(ctx,cfg);
  return ctx.getImageData(0,0,width,height).data;
}

function bounds(data) {
  let left=width,top=height,right=0,bottom=0, count=0;
  for (let i=0,j=3; j<data.length; i++,j+=4) {
    if(data[j]<96) continue;
    const x=i%width, y=(i/width)|0;
    count++;
    left=Math.min(left,x); top=Math.min(top,y);
    right=Math.max(right,x); bottom=Math.max(bottom,y);
  }
  return {left,top,right,bottom,count};
}
function difference(a,b,mirror=false) {
  let alpha=0, rgba=0;
  for (let i=0; i<width*height; i++) {
    const k=i*4, l=mirror ? (i+width-1-2*(i%width))*4:k;
    const dx=Math.abs(a[k+3]-b[l+3]);
    alpha+=dx;
    rgba+=dx;
    if (Math.min(a[k+3],b[l+3])>24)
      for(let j=0;j<3;j++) rgba+=Math.abs(a[k+j]-b[l+j]);
  }
  return {alpha:Math.round(alpha/255),rgba:Math.round(rgba/255)};
}
function largestDetached(data) {
  const seen=new Uint8Array(width*height);
  const queue=new Uint32Array(width*height);
  const on=i=>data[i*4+3]>=80;
  function visit(i) {
    seen[i]=1;
    queue[0]=i;
    let put=1;
    for(let get=0;get<put;get++){
      const here=queue[get];
      for(let y=-1;y<=1;y++) for(let x=-1;x<=1;x++) {
        const k=here+y*width+x;
        if(seen[k] || !on(k)) continue;
        seen[k]=1; queue[put++]=k;
      }
    }
    return put;
  }
  const centre=wrist[1]*width+wrist[0];
  assert(on(centre));
  visit(centre);
  let stray=0;
  for (let j=0;j<seen.length;j++) if(!seen[j]&&on(j))
    stray=Math.max(stray,visit(j));
  return stray;
}
function validate() {
  assert.equal(new Set(presets.map(({id})=>id)).size,12);
  const initial = defaultCurls('open');
  initial[1]=1;
  assert.equal(defaultCurls('open')[1],0);
  assert.deepEqual(resolve({preset:'open',curl:.7,fingers:[0,,1,2,-1]}).fingers,[0,.7,1,1,0]);
  assert.deepEqual(resolve('unknown'), resolve('relaxed'));
  assert.equal(resolve({spread:-2}).spread,0);
  assert.equal(resolve({spread:2}).spread,1);
  assert.equal(resolve({curl:Infinity,preset:'open'}).fingers[0],0);
  const counters={defaultViews:0, binaryCombinations:0, sweepFrames:0, individualFingerChecks:0, customStressCases:0};
  const peaks={mirrorPixelError:0, detachedArea:0, nextFrameAlphaDifference:0, wristGap:0};
  // Native style getters can report stale strings after restore(), so verify
  // real paint samples instead. The sample block is outside the hand bounds.
  ctx.fillStyle='#112233'; ctx.strokeStyle='#bcadef';
  const state=()=>{
    const {a,b,c,d,e,f}=ctx.getTransform();
    ctx.clearRect(-72,-8,6,6);
    ctx.fillRect(-71,-7,4,4);
    ctx.strokeRect(-70.5,-6.5,3,3);
    const sample=ctx.getImageData(0,0,6,6).data;
    return [ctx.globalAlpha,ctx.lineWidth,ctx.lineCap,ctx.lineJoin,...sample,a,b,c,d,e,f];
  };
  const before=state();
  function check(cfg) {
    const data=render(cfg);
    const b=bounds(data);
    assert(b.left>1&&b.top>1&&b.right<width-2&&b.bottom<height-2, 'Clipped '+JSON.stringify(cfg));
    assert(b.count>2000 && b.count<6500, 'Hand area '+b.count+' for '+JSON.stringify(cfg));
    const area=largestDetached(data);
    peaks.detachedArea=Math.max(area,peaks.detachedArea);
    if(area>3) console.log('Detached',area,cfg);
    let gaps=0;
    for(let y=-2;y<=4;y++) for(let x=-13;x<13;x++)
      if(data[((wrist[1]+y)*width+wrist[0]+x)*4+3]<245) gaps++;
    peaks.wristGap=Math.max(peaks.wristGap,gaps);
    return data;
  }
  for(const cfg of configurations) {
    const frozen=Object.freeze({...cfg});
    const first=check(frozen);
    assert.deepEqual(state(),before);
    assert.deepEqual(render(frozen),first);
    if(cfg.side==='R'){
      const reflected=render({...cfg,side:'L'});
      peaks.mirrorPixelError=Math.max(peaks.mirrorPixelError,difference(first,reflected,true).alpha);
    }
    counters.defaultViews++;
  }
  for (const side of sides) for (const palm of views) for(let mask=0;mask<32;mask++){
    const fingers=Array.from({length:5},(_,i)=>(mask>>i)&1);
    check({side,palm,preset:'open', fingers,spread:mask%2});
    counters.binaryCombinations++;
  }
  const fingerChanges=[];
  for(const side of sides) for(const palm of views) {
    const start=render({preset:'open',side,palm,curl:0});
    for(let k=0; k<5; k++) {
      const fingers=Array(5).fill(0);
      fingers[k]=1;
      const cfg={preset:'open',side,palm,curl:0,fingers};
      assert.deepEqual(resolve(cfg).fingers,fingers);
      const change=difference(start,render(cfg));
      assert(change.rgba>100);
      fingerChanges.push({side,palm,digit:k,...change});
      counters.individualFingerChecks++;
    }
  }
  const sweeps=[];
  for(const preset of ['open','relaxed','pinch']) for(const palm of views) {
    let last,peak=0,step=0;
    for(let i=0;i<=60;i++) {
      const cfg={palm,preset,curl:i/60};
      const current=check(cfg);
      if(last) {
        const dx=difference(last,current).alpha;
        if(dx>peak) {peak=dx;step=i;}
      }
      last=current;
      counters.sweepFrames++;
    }
    sweeps.push({preset,palm,largestChange:peak,step});
    peaks.nextFrameAlphaDifference=Math.max(peaks.nextFrameAlphaDifference,peak);
  }
  let seed=123;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  for (const cfg of configurations) for(let k=0;k<4;k++) {
    check({...cfg,spread:random(), fingers:Array.from({length:5},random), turn:random()});
    counters.customStressCases++;
  }
  const reach={};
  for (const preset of ['open','fist','relaxed','point']) {
    reach[preset]=bounds(render({preset})).bottom-wrist[1]+1;
  }
  assert(reach.open>=112&&reach.open<=117);
  assert(reach.open-reach.fist>=35);
  console.log({counters,peaks,reach,sweeps});
  assert.equal(peaks.wristGap,0);
  assert(peaks.mirrorPixelError<30);
  assert(peaks.detachedArea<4);
  assert(peaks.nextFrameAlphaDifference<520);
  return {renderer:'@napi-rs/canvas',offline:true,result:'passed',counters,peaks,
    reachFromWristInSourcePixels:reach,sweeps,fingerChanges};
}
function exportPoses() {
  const assets=[];
  for (const dir of [pngDir,svgDir]) fs.mkdirSync(path.join(output,dir),{recursive:true});
  for (const cfg of configurations) {
    const file=desc(cfg);
    const png=pngDir+'/'+file+'.png',svg=svgDir+'/'+file+'.svg';
    const raster=createCanvas(width*scale,height*scale);
    const rc=raster.getContext('2d');
    rc.scale(scale,scale); rc.translate(...wrist); draw(rc,cfg);
    save(png,raster.toBuffer('image/png'));
    const vector=createCanvas(width,height,SvgExportFlag.NoPrettyXML);
    const vc=vector.getContext('2d');
    vc.translate(...wrist);draw(vc,cfg);
    const xml=vector.getContent().toString('utf8')
      .replace('<svg ','<svg viewBox="0 0 '+width+' '+height+'" ');
    assert.equal(/<image|<script|href=/.test(xml),false);
    save(svg,xml);
    assets.push({label:cfg.label,...resolve(cfg),png,svg});
  }
  save('manifest.json',json({viewport,pngScale:scale,order:['thumb','index','middle','ring','little'],assets}));
}

const colors={
  scene:'#14282e', field:'#1e3940', section:'#193239', muted:'#acd1cb',
  accent:'#75deca', title:'#f6f4ed', line:'#3d6164'
};
const px=(g,x,y,w,h,hex)=>{
  g.fillStyle=hex;
  g.fillRect(x,y,w,h);
};
function label(g,text,x,y,size,color,bold=false,align='left') {
  g.fillStyle=color; g.font=(bold?'bold ':'')+size+'px "Segoe UI", Arial';
  g.textAlign=align;g.fillText(text,x,y);
}
function head(g,w,h,title,subtitle,number) {
  px(g,0,0,w,h,colors.scene);
  label(g,'IRIS    /    2.8',45,52,22,colors.accent,true);
  label(g,title,42,112,48,colors.title,true);
  label(g,subtitle,w-45,109,22,colors.muted,false,'right');
  label(g,number,w-45,52,22,colors.accent,true,'right');
  px(g,44,137,w-88,2,colors.line);
}
function display(g,cfg,x,y,s,angle=Math.PI) {
  g.save();
  g.translate(x,y);
  g.rotate(angle);
  g.scale(s,s);
  draw(g,cfg);
  g.restore();
}

function sheet(palm){
  const cardW=542, cardH=404, cols=4, rows=3, gap=18;
  const w=88+cols*cardW+(cols-1)*gap;
  const h=208+rows*cardH+(rows-1)*gap;
  const c=createCanvas(w,h); const g=c.getContext('2d');
  head(g,w,h,'Mãos  /  '+(palm?'Palma':'Dorso'),
    'D e E indicam os lados da personagem',palm?'02   /   03':'01   /   03');
  for (const [i,pose] of presets.entries()) {
    const x=44+(i%cols)*(cardW+gap), y=164+Math.floor(i/cols)*(cardH+gap);
    g.save();g.translate(x,y);
    px(g,0,0,cardW,cardH,colors.field);
    px(g,0,0,cardW,60,colors.section);
    label(g,String(i+1).padStart(2,'0'),19,40,22,colors.accent,true);
    label(g,pose.label,71,41,28,colors.title,true);
    px(g,cardW/2,84,1,cardH-108,colors.line);
    for (const [j,side] of sides.entries()) {
      const cfg={preset:pose.id,side,palm};
      const b=bounds(render(cfg));
      const xBias=wrist[0]-(b.left+b.right)/2;
      const scale=Math.min(2.65,235/(b.right-b.left));
      const cellW=cardW/2;
      const mid=(j+.5)*cellW;
      const posX=mid-xBias*scale;
      const posY=(cardH+65)/2+(b.bottom-wrist[1]+b.top-wrist[1])*scale/2;
      if (pose.id==='thumb') {
        const sign=(side==='L')!==palm ? 1 : -1;
        const d=(b.bottom+b.top)/2-wrist[1];
        display(g,cfg,mid+sign*d*scale,(cardH+65)/2+sign*xBias*scale,scale,sign*Math.PI/2);
      } else {
        display(g,cfg,posX,posY,scale);
      }
      label(g,short(cfg),j*cellW+17,cardH-18,20,colors.muted,true);
    }
    g.restore();
  }
  save(palm?'02-palma.png':'01-dorso.png',c.toBuffer('image/png'));
}
function controls(){
  const w=2310,h=1428;
  const c=createCanvas(w,h); const g=c.getContext('2d');
  head(g,w,h,'Controles dos dedos','Mesma escala em todos os quadros','03   /   03');
  const xs=308,cell=326, cellH=288;
  const titles=['Polegar','Indicador','Médio','Anelar','Mínimo'];
  const fractions=[0,.2,.4,.6,.8,1];
  const captions=[
    ['Direita','Dorso','Fechamento geral'],
    ['Esquerda','Palma','Fechamento geral'],
    ['Direita','Dorso','Um dedo por vez'],
    ['Esquerda','Palma','Um dedo por vez']
  ];
  for(let row=0;row<4;row++) {
    const y=164+row*(cellH+18);
    const [sideLabel,viewLabel,action]=captions[row];
    const palm=row%2===1;
    const side=palm?'L':'R';
    const isolated=row>=2;
    px(g,44,y,w-88,cellH,colors.field);
    px(g,44,y,xs-44,cellH,colors.section);
    label(g,sideLabel,68,y+115,31,colors.title,true);
    label(g,viewLabel,68,y+153,25,colors.muted);
    label(g,action,68,y+210,21,colors.accent,true);
    for(let i=0;i<6;i++) {
      const x=xs+i*cell;
      if(i) px(g,x,y+17,1,cellH-34,colors.line);
      const fingers=isolated ? Array.from({length:5},(_,j)=>i===j+1?1:0) : undefined;
      const cfg={preset:'open',side,palm,curl:fractions[i],fingers};
      const name=isolated ? (i===0?'Referência':titles[i-1]) : Math.round(fractions[i]*100)+'%';
      display(g,cfg,x+cell/2+8,y+227,1.8);
      label(g,name,x+cell/2,y+269,23,colors.title,true,'center');
    }
  }
  save('03-controles.png',c.toBuffer('image/png'));
}
const validation=validate();
if(!process.argv.includes('--check-only')){
  exportPoses(); sheet(false); sheet(true); controls();
  const manifest=JSON.parse(fs.readFileSync(path.join(output,'manifest.json'),'utf8'));
  assert.equal(manifest.assets.length,48);
  for(const item of manifest.assets) {
    for(const file of [item.png,item.svg]) assert(fs.statSync(path.join(output,file)).size>1024);
  }
  validation.exports={png:48,svg:48,contactSheets:3};
  save('validation.json',json(validation));
}
