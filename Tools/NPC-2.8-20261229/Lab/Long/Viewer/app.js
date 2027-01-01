/* One immutable baked take. The two independent cameras share one pose. */
const q=s=>document.querySelector(s);
const showError=e=>{console.error(e);q('#load').textContent='Não foi possível abrir o modelo. '+e.message;q('#load').hidden=false};
const pad=(n,d=2)=>String(n).padStart(d,'0');
const clock=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t%60));
const sectors=[[0,'Calmaria'],[5,'Giros rápidos'],[10,'Vento lateral'],[15,'Vento por trás'],[20,'Rajadas e giros'],[26,'Repouso']];
const {fps,frames}=takeInfo;
function binary(){
 const encoded=q('#file').textContent.trim();
 const bytes=typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(encoded):
   Uint8Array.from(atob(encoded),x=>x.charCodeAt(0));
 q('#file').remove();return bytes;
}
function start(){
 const take=new LongTake(parseGlb(binary()),takeInfo);
 let idx=0,playing=false,repeat=true,shown=window.innerWidth>650,traces=false,needsRender=true,renderRequest=0;
 let anchor=0,startAt=0;
 const range=q('#frame'),speed=q('#rate'),stage=q('#stage');
 const toggle=(id,state)=>q(id).setAttribute('aria-pressed',String(state));
 range.max=frames;q('#current span').textContent=' / '+clock(Math.round(frames/fps));
 if(!take.pins.length)q('#trace').hidden=true;
 else q('#trace').title='Rastro de '+take.pins.length+' pontas nos últimos 0,6 segundos';
 const chapters=sectors.map(([time,label])=>{
   const b=document.createElement('button');
   b.innerHTML='<small>'+clock(time)+'</small>'+label;
   b.onclick=()=>seek(Math.round(time*frames/30));
   q('#chapters').appendChild(b);
   return b;
 });
 function readout(){
   range.value=idx+1;
   range.style.setProperty('--pos',100*idx/(frames-1)+'%');
   q('#current b').textContent=clock(idx/fps);
   const wind=takeInfo.wind[idx]+'%';
   q('#wind strong').textContent=wind;
   q('#wind').style.setProperty('--force',wind);
   q('#frameText').textContent=pad(idx+1,3)+' / '+frames;
   const k=sectors.findLastIndex(([time])=>time<=30*idx/frames+.00001);
   for(const [n,b]of chapters.entries())b.setAttribute('aria-current',String(k===n));
   range.setAttribute('aria-valuetext',sectors[k][1]+', quadro '+(idx+1));
 }
 const angles={
   quarter:[-145,3,[0,1.394,-.02],.974,.944,'Vista principal'],
   front:[0,2,[0,1.394,-.02],.974,.944,'Frente'],
   rear:[180,2,[0,1.394,-.02],.974,.944,'Costas'],
   side:[90,2,[0,1.394,-.02],.974,.944,'Perfil'],
   shoulder:[116,16,[.091,1.355,-.034],.438,.364,'Ombro'],
   back:[-165,7,[0,1.347,-.066],.634,.48,'Costas'],
   tips:[166,2,[0,1.187,-.082],.591,.857,'Pontas']
 };
 function request(){
   if(!document.hidden&&!renderRequest)renderRequest=requestAnimationFrame(tick);
 }
 function refresh(){needsRender=true;request()}
 function seek(frame){
   idx=clamp(Math.round(frame),0,frames-1);startAt=idx;anchor=performance.now();
   readout();refresh();
 }
 function play(value){
   if(value&&idx===frames-1)seek(0);
   playing=value;anchor=performance.now();startAt=idx;
   q('#play strong').textContent=playing?'Pausar':'Iniciar';
   q('#play').setAttribute('aria-label',playing?'Pausar':'Iniciar');
   q('#glyph').setAttribute('d',playing?'M6 5h4v14H6ZM14 5h4v14h-4Z':'M6 4v16l13-8Z');
   refresh();
 }
 function step(by){play(false);seek(idx+by)}
 range.oninput=()=>{play(false);seek(+range.value-1)};
 range.onpointerdown=()=>play(false);
 speed.onchange=()=>{startAt=idx;anchor=performance.now()};
 q('#play').onclick=()=>play(!playing);q('#prev').onclick=()=>step(-1);q('#next').onclick=()=>step(1);
 q('#loop').onclick=()=>toggle('#loop',repeat=!repeat);
 q('#trace').onclick=()=>{toggle('#trace',traces=!traces);refresh()};
 document.addEventListener('visibilitychange',()=>{if(document.hidden){play(false);cancelAnimationFrame(renderRequest);renderRequest=0;}else refresh()});
 document.addEventListener('keydown',e=>{
   if(e.ctrlKey||e.metaKey||e.altKey||e.target.tagName==='SELECT')return;
   if(e.code==='Space'&&!e.target.matches('button:not(#play),a')){e.preventDefault();if(!e.repeat)play(!playing)}
   if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();step((e.shiftKey?fps:1)*(e.key==='ArrowRight'?1:-1))}
 });
 function trail(canvas,basis,history,w,h){
   canvas.hidden=!traces;
   if(!traces)return;
   const ratio=Math.min(2,window.devicePixelRatio||1),width=Math.round(w*ratio),height=Math.round(h*ratio);
   if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
   const ctx=canvas.getContext('2d');
   ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
   ctx.lineCap=ctx.lineJoin='round';
   for(let n=0;n<take.pins.length;n++){
      const path=history.map(row=>basis.project(row[n])),[x,y]=path.at(-1);
      const tone=take.pins[n].id>16?'#ffc395':'#83f2d6';
      ctx.beginPath();ctx.moveTo(...path[0]);
      for(const p of path)ctx.lineTo(...p);
      ctx.strokeStyle='#173634ad';ctx.lineWidth=2.8;ctx.stroke();
      ctx.strokeStyle=tone;ctx.lineWidth=1.15;ctx.stroke();
      ctx.beginPath();ctx.arc(x,y,2.4,0,2*Math.PI);ctx.lineWidth=1.5;ctx.strokeStyle='#243e3a';ctx.stroke();ctx.fillStyle=tone;ctx.fill();
   }
 }
 function createView(selector,controls,preset){
    const panel=q(selector),canvas=panel.querySelector('.model'),overlay=panel.querySelector('.overlay');
    const buttons=Array.from(q(controls).querySelectorAll('button'));
    const wide=selector==='#wide',pointers=new Map();
    let display,camera,cam,choice;
    const update=()=>{
      if(wide)q('[data-zoom=reset]').textContent=Math.round(camera.factor*100)+'%';
      refresh();
    };
    const choose=name=>{
       choice=name;
       const [yaw,tilt,center,span,width,label]=angles[name];
       for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.angle===name));
       if(wide)q('#viewLabel').textContent=label;
       camera={yaw,tilt,center:center.slice(),factor:1,span,width};
       update();
    };
    const zoom=k=>{camera.factor=clamp(camera.factor*k,.45,3.8);update()};
    const reset=()=>choose(choice);
    for(const b of buttons)b.onclick=()=>choose(b.dataset.angle);
    if(wide){
      q('[data-zoom=in]').onclick=()=>zoom(1.18);
      q('[data-zoom=out]').onclick=()=>zoom(1/1.18);
      q('[data-zoom=reset]').onclick=reset;
    }else q('.reset').onclick=reset;
    panel.onwheel=e=>{
      if(e.target.closest('button'))return;
      e.preventDefault();zoom(Math.exp(-clamp(e.deltaY*(e.deltaMode?16:1),-170,170)*.0018));
    };
    panel.oncontextmenu=e=>e.preventDefault();
    panel.ondblclick=e=>{if(!e.target.closest('button'))reset()};
    panel.onpointerdown=e=>{
      if(e.target.closest('button'))return;
      pointers.set(e.pointerId,[e.clientX,e.clientY]);panel.setPointerCapture(e.pointerId);
    };
    panel.onpointermove=e=>{
       if(!pointers.has(e.pointerId)||!cam)return;
       const [x,y]=pointers.get(e.pointerId),dx=e.clientX-x,dy=e.clientY-y;
       pointers.set(e.pointerId,[e.clientX,e.clientY]);
       if(pointers.size>1){
         const [a,b]=Array.from(pointers.entries()).find(([id])=>id!==e.pointerId)[1];
         zoom(Math.hypot(e.clientX-a,e.clientY-b)/Math.max(1,Math.hypot(x-a,y-b)));
       }else if(e.shiftKey||e.buttons===2||e.buttons===4){
         camera.center=vadd(camera.center,vadd(vmul(cam.right,-dx/cam.ppm),vmul(cam.up,dy/cam.ppm)));
       }else{
         camera.yaw-=dx*.35;camera.tilt=clamp(camera.tilt+dy*.30,-72,72);
         if(wide)q('#viewLabel').textContent='Ângulo livre';
         for(const b of buttons)b.setAttribute('aria-pressed','false');
       }
       update();
    };
    panel.onlostpointercapture=panel.onpointercancel=panel.onpointerup=e=>{pointers.delete(e.pointerId);refresh()};
    panel.onkeydown=e=>{
      if(e.target!==panel)return;
      if(e.key==='Home')reset();
      if(e.key==='+'||e.key==='=')zoom(1.18);
      if(e.key==='-')zoom(1/1.18);
    };
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();play(false);display=null;q('#load').hidden=false;q('#load').textContent='Restaurando a visualização…'});
    canvas.addEventListener('webglcontextrestored',()=>{display=null;refresh()});
    choose(preset);
    return {
      canvas,panel,
      draw(history,exporting=false){
       if(panel.hidden)return;
       if(!display)display=new Display(canvas,take);
       const w=panel.clientWidth,h=panel.clientHeight;
       if(!w||!h)return;
       const motion=(playing||pointers.size>0)&&!exporting;
       const px=motion?1.55:exporting?2.8:2.0;
       const ratio=Math.min(px,Math.sqrt((motion?1610000:exporting?5200000:2870000)/(w*h)));
       camera.zoom=camera.factor*Math.min(h/camera.span,w/camera.width)/Math.min(h/2.08,w/1.17);
       cam=cameraBasis(camera,w,h);
       display.resize(Math.round(w*ratio),Math.round(h*ratio));
       display.render(cam,ratio);trail(overlay,cam,history,w,h);
      }
    };
 }
 const main=createView('#wide','#views','quarter'),secondary=createView('#close','#presets','shoulder');
 const detail=state=>{shown=state;secondary.panel.hidden=!state;toggle('#detail',state);refresh()};
 q('#detail').onclick=()=>detail(!shown);detail(shown);
 q('#save').onclick=()=>{
   play(false);
   const saved=idx;
   main.draw(take.sample(saved,traces),true);
   main.canvas.toBlob(blob=>{
     if(!blob)return;
     const d=document.createElement('a'),url=URL.createObjectURL(blob);
     d.href=url;d.download='Iris-long-'+pad(saved+1,3)+'.png';d.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
   },'image/png');
   refresh();
 };
 function tick(t){
   renderRequest=0;
   try{
     if(playing){
       let next=startAt+Math.max(0,Math.floor((t-anchor)*fps*Number(speed.value)/1000));
       if(next>=frames){
         if(repeat)next%=frames;else{next=frames-1;play(false)}
       }
       if(idx!==next){idx=next;readout();needsRender=true}
     }
     if(needsRender){
       needsRender=false;
       const history=take.sample(idx,traces);
       main.draw(history);secondary.draw(history);
       q('#load').hidden=true;
     }
     if(playing)request();
   }catch(error){playing=false;showError(error)}
 }
 new ResizeObserver(refresh).observe(stage);
 play(false);readout();refresh();
}
try{start()}catch(error){showError(error)}
