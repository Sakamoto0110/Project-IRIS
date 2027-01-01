'use strict';
// The same test body runs in @napi-rs/canvas and an offline Chrome page.
function measure(T,F,set,layer){
  const {base,reference}=set;
  const w=640,h=624,sx=696,sy=32;
  const actual=layer(w,h), direct=layer(w,h);
  const start=c=>{
    c.setTransform(1,0,0,1,0,0);
    c.clearRect(0,0,w,h);
    c.setTransform(2,0,0,2,-sx,-sy);
  };
  const render=(q={})=>{
    start(actual);
    T.draw(actual,q,reference,base);
  };
  const original=q=>{
    start(direct);
    for(const id of ['earR','earL']){
      const {origin,rect,image}=base[id];
      direct.save();direct.translate(...origin);
      direct.rotate((q[id]||0)*(Math.PI/180));
      direct.translate(-origin[0],-origin[1]);
      direct.drawImage(image,...rect);
      direct.restore();
    }
    direct.drawImage(base.hairFace.image,...base.hairFace.rect);
    F.draw(direct,q.face,reference);
  };
  const bytes=(c=actual)=>c.getImageData(0,0,w,h).data;
  const delta=(a,b)=>{
    let n=0;
    for(let i=0;i<a.length;i+=4){
      if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2]||a[i+3]!==b[i+3])n++;
    }
    return n;
  };
  const verify=(guard,what)=>{if(!guard)throw Error(what)};
  const ice=(cfg={})=>{
    const t=performance.now();
    render(cfg);
    actual.getImageData(318,381,1,1);
    return performance.now()-t;
  };
  const round=n=>+n.toFixed(4);
  const firstCallMs=round(ice({yaw:8,pitch:4,face:{preset:'smile'}}));
  const neutralTests=[];
  const compare=(q,tag)=>{
    render(q);
    original(q);
    const difference=delta(bytes(),bytes(direct));
    verify(difference===0,'Unprojected mismatch '+tag+' '+difference);
    neutralTests.push({tag,changedPixels:difference});
  };
  F.presets.forEach(({id})=>compare({face:{preset:id}},'preset '+id));
  F.visemes.forEach(({id})=>compare({face:{viseme:id},earR:-25,earL:14},'voice '+id+' and ear rotations'));
  compare({supportEars:true,face:{preset:'smile'}},'support idle');
  const cfg={yaw:11.5,pitch:-6.5,earR:-12,earL:9,supportEars:true};
  render(cfg);
  const defaultPixels=bytes();
  const expressionPixels={};
  const voicePixels={};
  for(const [id,value] of [['preset',expressionPixels],['viseme',voicePixels]]){
    for(const choice of (id==='preset'?F.presets:F.visemes)){
      render({...cfg,face:{[id]:choice.id}});
      const changed=delta(defaultPixels,bytes());
      verify((choice.id==='neutral'||choice.id==='rest')?changed===0:changed>25,'Missing '+id+' '+choice.id);
      value[choice.id]=changed;
    }
  }
  const {yaw:{max:y},pitch:{max:p}}=T.limits;
  const extremes=[];
  const alphaAt=(pixels,point)=>{
    const x=Math.floor(2*point[0]-sx),j=Math.floor(2*point[1]-sy);
    return pixels[4*(j*w+x)+3]||0;
  };
  function iris(pixels,point){
    const px=Math.round(2*point[0]-sx),py=Math.round(2*point[1]-sy);
    let count=0,xx=0,yy=0;
    for(let j=py-31;j<py+31;j++)for(let i=px-36;i<px+36;i++){
      const k=4*(j*w+i);
      if(pixels[k+3]>252&&pixels[k+1]>pixels[k]+19&&pixels[k+1]>pixels[k+2]+7){
        count++;xx+=i+.5;yy+=j+.5;
      }
    }
    return {count,offset:count?[round((xx/count+sx)/2-point[0]),round((yy/count+sy)/2-point[1])]:null};
  }
  for(const yaw of [-y,0,y])for(const pitch of [-p,0,p])for(const earR of [-28,18]){
    const q={yaw,pitch,earR,earL:-earR,supportEars:true};
    render(q);
    const img=bytes();
    let margin=Infinity,minAlpha=255;
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){
      if(img[4*(j*w+i)+3]>8)margin=Math.min(margin,i,w-1-i,j,h-1-j);
    }
    for(const [x0,y0,x1,y1] of [[441,119,569,239],[469,101,545,121],[426,142,590,169],[489,248,525,275]]){
      for(let a=x0;a<x1;a+=2)for(let b=y0;b<y1;b+=2){
        minAlpha=Math.min(minAlpha,alphaAt(img,T.project([a,b],q)));
      }
    }
    const m=T.landmarks(q);
    const eyes=[m.eyeR,m.eyeL].map(pt=>iris(img,pt));
    render({...q,face:{preset:'blink'}});
    const closed=bytes();
    const closedEyes=[m.eyeR,m.eyeL].map(pt=>iris(closed,pt).count);
    verify(margin>0,'Head exceeded texture at '+JSON.stringify(q));
    verify(minAlpha>=250,'Hole in projected head '+minAlpha+' '+JSON.stringify(q));
    verify(eyes.every(s=>s.count>200&&Math.hypot(...s.offset)<5),'Iris prediction '+JSON.stringify(eyes));
    verify(closedEyes.every(s=>s===0),'Blink leak '+closedEyes.join(','));
    extremes.push({yaw,pitch,earR,earL:-earR,margin,minAlpha,eyes,closedEyes});
  }
  render(cfg);
  const cacheReturn=delta(defaultPixels,bytes());
  verify(cacheReturn===0,'Different after state changes');
  compare({},'reset after projection');
  const controlsClamped=T.normalize({yaw:78,pitch:-65,earR:99,earL:-99});
  verify(controlsClamped.yaw===y&&controlsClamped.pitch===-p&&controlsClamped.earR===18&&controlsClamped.earL===-18,'Limits');
  const perf=(n,provider)=>{
    const series=[];
    for(let i=0;i<n+4;i++){
      const elapsed=ice(provider(i));
      if(i>=4)series.push(elapsed);
    }
    series.sort((a,b)=>a-b);
    return {n,medianMs:round((series[n/2-1]+series[n/2])/2),p95Ms:round(series[Math.ceil(n*.95)-1]),maxMs:round(series.at(-1))};
  };
  const moving=i=>({yaw:11.5*Math.sin(i*.17),pitch:7*Math.cos(i*.21),face:{preset:'smile'}});
  const timings={
    firstCallMs,
    front:perf(24,()=>({face:{preset:'smile'}})),
    cached:perf(24,()=>moving(1)),
    moving:perf(32,moving),
    movingAndSpeaking:perf(32,i=>({...moving(i),earR:-11+i*.18,earL:i*.22,
      face:{preset:'happy',viseme:F.visemes[i%F.visemes.length].id,gazeX:.61*Math.sin(i*.42),blinkLeft:Math.max(0,Math.sin(i*.3))}}))
  };
  return {neutralTests,expressionPixels,voicePixels,extremes,cacheReturn,controlsClamped,timings};
}
function geometry(T){
  const {yaw:{max:y},pitch:{max:p}}=T.limits;
  const rows=[];
  for(const yaw of [-y,0,y])for(const pitch of [-p,0,p]){
    const q={yaw,pitch};
    let min=Infinity,max=-Infinity,n=0;
    for(let x=360;x<=657;x+=2)for(let j=38;j<=309;j+=2){
      const [a,b]=T.project([x,j],q);
      const [c,d]=T.project([x+.25,j],q),[e,f]=T.project([x,j+.25],q);
      const jacobian=16*((c-a)*(f-b)-(d-b)*(e-a));
      n++;
      min=Math.min(min,jacobian);max=Math.max(max,jacobian);
    }
    if(!(min>.3))throw Error('Local fold near '+JSON.stringify(q));
    const m=T.landmarks(q);
    const r2=n=>+n.toFixed(3);
    rows.push({yaw,pitch,n,min:r2(min),max:r2(max),nose:m.nose.map(r2),chin:m.chin.map(r2)});
  }
  const spans=[];
  for(const [id,axis,range] of [['yaw',0,y],['pitch',1,p]]){
    for(const mark of ['nose','eyeR','eyeL','mouth','chin']){
      let prev=-Infinity,start;
      for(let k=-range;k<=range;k+=.5){
        const world=T.landmarks({[id]:k})[mark][axis];
        if(prev>=world)throw Error(id+' did not move '+mark+' monotonically');
        prev=world;
        if(k===-range)start=world;
      }
      spans.push({id,mark,span:+(prev-start).toFixed(3)});
    }
  }
  return {rows,spans};
}
module.exports={measure,geometry};
if(require.main===module){
  (async()=>{
    const {fs,path,out,turn,layer,F,load}=require('./proof.cjs');
    const set=await load();
    const result={node:process.version,geometry:geometry(turn),...measure(turn,F,set,layer)};
    fs.writeFileSync(path.join(out,'checks.json'),JSON.stringify(result,null,2)+'\n');
    console.log(result.timings,result.geometry.spans,'Matched '+result.neutralTests.length+' direct draws');
  })().catch(e=>{console.error(e);process.exitCode=1});
}
