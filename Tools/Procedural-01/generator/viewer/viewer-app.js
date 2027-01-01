/* Offline interaction layer. All edits are local offsets applied after sampling. */
const $=q=>document.querySelector(q);
const $$=q=>Array.from(document.querySelectorAll(q));
function launch(){
 const source=$('#file');
 const glb=parseGlb(Uint8Array.from(atob(source.textContent.trim()),c=>c.charCodeAt(0)));source.remove();
 const model=new IrisModel(glb,fingerLibrary,nativeControls),display=new Display($('#mesh'),model);
 let edit=NO_EDIT(),playing=false,current=35,then=0,elapsed=0;
 const c={yaw:-20,tilt:3,center:[0,.88,0],zoom:1,phone:false};
 const scene=$('#view'),overlay=$('#guides'),g=overlay.getContext('2d');
 let digitSide='R';
 const markerNames={1:'Neutra',11:'Piscar',35:'Aceno',43:'Piscadela',63:'Punho',73:'Indicador',86:'Apontar',111:'Sinal de V',148:'Passo',231:'Agachar',267:'Ouvir',280:'Sono'};
 const camLimits={front:[0,0],turn:[-24,3],side:[90,0],back:[180,0]};
 let cam,w,h,drag=null,renderId=0,pick=false,bones=false,active='hand.R',focus=null;
 const frameInput=$('#frame'),playBtn=$('#play'),depth=$('#depth');
 function saveBytes(data,filename){
    const url=URL.createObjectURL(data),a=document.createElement('a');a.href=url;a.download=filename;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
 }
 function focusPoint(){
    const p=model.point(focus==='face'?'head':active);
    return focus==='face'?vadd(p,[0,.087,0]):p;
 }
 function guide(){
   const ratio=Math.min(2,window.devicePixelRatio||1);
   const W=Math.round(w*ratio),H=Math.round(h*ratio);
   if(overlay.width!==W||overlay.height!==H){overlay.width=W;overlay.height=H;}
   g.setTransform(ratio,0,0,ratio,0,0);g.clearRect(0,0,w,h);
   function line(a,b,color,width){
     g.lineWidth=width;g.strokeStyle=color;g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke();
   }
   function circle(pt,r,fill,edge,lineWidth=1.6){
     g.beginPath();g.arc(...pt,r,0,2*Math.PI);g.fillStyle=fill;g.fill();g.lineWidth=lineWidth;g.strokeStyle=edge;g.stroke();
   }
   if(bones){
     for(const i of model.joints){
       const p=model.parents[i],n=model.nodes[i];
       if(p===undefined||!model.joints.includes(p))continue;
       const a=cam.project(tr(model.nodes[p].world)),b=cam.project(tr(n.world));
       const digit=/^(index|thumb|middle|little|ring)/.test(n.name);
       const color=n.name.endsWith('.R')?'#ffc088':n.name.endsWith('.L')?'#7af2c8':'#d7edff';
       line(a,b,'#0b3331d9',digit?2.5:5);
       line(a,b,color,digit?1:2.4);
       circle(b,digit?1.6:3.0,color,'#1b3936',1.15);
     }
   }
   if(pick){
     for(const name of Object.keys(LIMBS)){
       const target=cam.project(model.point(name)),selected=name===active;
       const ink=name.endsWith('.R')?'#d5743d':'#157d69',size=selected?12:9;
       circle(target,size+1,'#ffffffa0','#ffffffea',2);
       circle(target,size,selected?ink:'#fff9',ink,2);
       g.textAlign='center';g.textBaseline='middle';g.font='bold 11px Segoe UI, sans-serif';g.fillStyle=selected?'#fff':ink;
       g.fillText(name.endsWith('.R')?'D':'E',target[0],target[1]+.3);
       if(model.residuals[name]>.0004){
         const end=cam.project(edit.goals[name]);g.setLineDash([4,4]);line(target,end,'#c55a36',1.7);g.setLineDash([]);
         circle(end,4,'#faf5ec','#c55a36');
       }
     }
   }
 }
 function updateControls(){
   const f=String(current).padStart(3,'0');
   $('#clock').textContent=f+' / 292';frameInput.value=current;
   for(const b of $$('[data-frame]'))b.classList.toggle('on',Number(b.dataset.frame)===current);
   const raw=model.raw[active],goal=edit.goals[active]||raw;
   const delta=dot(vsub(goal,raw),cam.look)*100;
   depth.value=clamp(delta,-40,40);
   $('#dz').value=(delta>0?'+':'')+delta.toFixed(1).replace('.',',')+' cm';
   const over=model.residuals[active]||0;
   for(const [i,el] of $$('#position input').entries()){
     if(document.activeElement!==el)el.value=(100*goal[i]).toFixed(2);
   }
   const note=$('#ikNote');note.classList.toggle('warn',over>.0004);
   const xyz=model.point(active).map(v=>(v*100).toFixed(1).replace('.',','));
   note.textContent=over>.0004?'Limite de alcance. Faltam '+(100*over).toFixed(1).replace('.',',')+' cm para o alvo.':
      pick?'Arraste um círculo. X '+xyz[0]+' · Y '+xyz[1]+' · Z '+xyz[2]+' cm':'Ative Arrastar juntas e mova um pulso ou tornozelo. A profundidade segue a câmera.';
   $('#readout').textContent=Math.round(c.yaw)+'° de giro   ·   '+Math.round(c.zoom*100)+'%';
 }
 function draw(){
   if(renderId){cancelAnimationFrame(renderId);renderId=0;}
   w=Math.max(1,scene.clientWidth);h=Math.max(1,scene.clientHeight);c.phone=w<550;
   if(!pick)$('#hint').textContent=c.phone?'Arraste para girar · Toque nos controles':'Arraste para girar · Roda para zoom · Shift + arraste para mover';
   model.pose(current,edit);
   if(focus)c.center=focusPoint();
   cam=cameraBasis(c,w,h);
   const moving=playing||!!drag;
   const pixels=moving?1080000:3250000;
   const ratio=Math.min(moving?1.16:Math.max(1.85,Math.min(2.5,devicePixelRatio||1)),Math.sqrt(pixels/(w*h)));
   display.resize(Math.round(w*ratio),Math.round(h*ratio));display.render(cam,ratio);
   guide();updateControls();
 }
 function refresh(){if(!renderId)renderId=requestAnimationFrame(draw);}
 function setPlay(v){
    playing=Boolean(v);
    playBtn.textContent=playing?'Ⅱ Pausar':'▶ Iniciar';
    playBtn.setAttribute('aria-label',playing?'Pausar animação':'Reproduzir animação');
    if(playing){then=performance.now();elapsed=0;requestAnimationFrame(tick);}
    refresh();
 }
 function tick(now){
   if(!playing)return;
   elapsed+=Math.min(250,Math.max(0,now-then))*24*(+$('#speed').value)/1000;then=now;
   if(elapsed>=1){
     const step=Math.floor(elapsed);elapsed-=step;current=(current-1+step)%292+1;draw();
   }
   requestAnimationFrame(tick);
 }
 function jump(f){
    if(playing)setPlay(false);current=clamp(Math.round(f),1,292);refresh();
 }
 function resetView(context){
    if(camLimits[context]){
      [c.yaw,c.tilt]=camLimits[context];
      if(focus){c.zoom=1;c.center=[0,.88,0];focus=null;}
    }else if(context==='fit'){c.center=[0,.88,0];focus=null;c.zoom=1;}
    for(const el of $$('[data-view]'))el.classList.toggle('on',el.dataset.view===context&&context!=='fit');
    for(const el of $$('[data-focus]'))el.classList.toggle('on',el.dataset.focus===focus);
    refresh();
 }
 function unpin(){
    focus=null;for(const el of $$('[data-focus]'))el.classList.remove('on');
 }
 function setJoint(name){
    active=name;$('#joint').value=name;
    if(name.startsWith('hand'))chooseHand(name.slice(-1));
    syncTrims();refresh();
 }
 function pickMode(v){
    pick=v;$('#ik').setAttribute('aria-pressed',String(pick));
    $('#hint').textContent=pick?'D e E indicam os lados da Iris':(w<550?'Arraste para girar · Toque nos controles':'Arraste para girar · Roda para zoom · Shift + arraste para mover');
    refresh();
 }
 const limbControls={pole:['Plano',-150,150],x:['Giro X',-135,135],y:['Giro Y',-165,165],z:['Giro Z',-165,165]};
 const bodyControls={lower:['Abaixar',0,22],lean:['Inclinação',-20,55],turn:['Tronco',-55,55],yaw:['Cabeça',-70,70],nod:['Queixo',-30,35],tilt:['Lateral',-35,35],ears:['Orelhas',-18,38],swing:['Cauda',-60,60],lift:['Altura',-33,50]};
 const digitLabels={thumb:'Polegar',index:'Indicador',middle:'Médio',ring:'Anelar',little:'Mínimo'};
 const digitControls=Object.fromEntries(Object.entries(digitLabels).map(([k,v])=>[k,[v,-100,100]]));
 const trimRows=[];
 function chooseHand(side){
    digitSide=side;
    $('#rightFingers').classList.toggle('on',side==='R');
    $('#leftFingers').classList.toggle('on',side==='L');syncTrims();
 }
 function syncTrims(){
   for(const {slider,out,key,source,scale,suffix} of trimRows){
     const value=Math.round((source()[key]||0)*scale);
     slider.value=value;out.value=value+suffix;
   }
   $('#follow').checked=edit.follow;
 }
 function addTrims(section,controls,source,scale=1,write=source){
   for(const [key,[label,lo,hi]] of Object.entries(controls)){
     const row=document.createElement('div');row.className='editRow';
     const lbl=document.createElement('label');lbl.textContent=label;
     const slider=document.createElement('input');slider.type='range';slider.min=lo;slider.max=hi;
     slider.value=0;slider.id=section.slice(1)+'-'+key;lbl.htmlFor=slider.id;
     const suffix=scale===100?'%':key==='lower'?' cm':'°';
     const out=document.createElement('output');out.value='0'+suffix;
     slider.oninput=()=>{
        write()[key]=Number(slider.value)/scale;
        out.value=slider.value+suffix;refresh();
     };
     slider.ondblclick=()=>{slider.value=0;slider.oninput();};
     trimRows.push({slider,out,key,source,scale,suffix});
     row.append(lbl,slider,out);$(section).append(row);
   }
 }
 addTrims('#turnEdits',limbControls,()=>edit.angles[active]||{},1,()=>edit.angles[active]??={});
 addTrims('#digitEdits',digitControls,()=>edit.digits[digitSide],100);
 addTrims('#bodyEdits',bodyControls,()=>edit.body);
 addTrims('#lookEdits',{GazeX:['Olhar X',-100,100],GazeY:['Olhar Y',-100,100],
    'Brow.R':['Sobranc. D',-100,100],'Brow.L':['Sobranc. E',-100,100],Tense:['Franzir',-100,100],Sad:['Tristeza',-100,100]},()=>edit.face,100);
 $('#in').onclick=()=>{c.zoom=clamp(c.zoom*1.24,.5,8.5);refresh();};
 $('#out').onclick=()=>{c.zoom=clamp(c.zoom/1.24,.5,8.5);refresh();};
 $('#leftFingers').onclick=()=>chooseHand('L');
 $('#rightFingers').onclick=()=>chooseHand('R');
 $('#follow').onchange=e=>{edit.follow=e.target.checked;refresh();};
 $('#clearJoint').onclick=()=>{delete edit.goals[active];delete edit.angles[active];syncTrims();refresh();};
 for(const [i,input] of $$('#position input').entries()){
   input.onchange=()=>{
     if(input.value===''||!Number.isFinite(+input.value))return;
     if(playing)setPlay(false);
     const goal=(edit.goals[active]||model.raw[active]).slice();
     goal[i]=clamp(+input.value,-300,300)/100;edit.goals[active]=goal;
     input.value=(100*goal[i]).toFixed(2);pickMode(true);refresh();
   };
 }
 for(const [f,name] of Object.entries(markerNames)){
   const b=document.createElement('button');b.textContent=name;b.dataset.frame=f;b.title='Quadro '+f;
   b.onclick=()=>jump(+f);$('#moments').append(b);
 }
 for(const side of ['R','L']){
   const control=$('#grip'+side);
   control.add(new Option('Padrão',''));
   for(const name of Object.keys(fingerLibrary))control.add(new Option(({Open:'Aberta',Fist:'Punho',Point:'Apontar','V sign':'Sinal de V',Soft:'Relaxada'})[name],name));
   control.onchange=()=>{edit.hands[side]=control.value;refresh();};
 }
 for(const [key,label] of [['Blink.R','Piscar D'],['Blink.L','Piscar E'],['Smile','Sorriso'],['Open','Boca'],['Round','Bico']]){
   const row=document.createElement('div');row.className='line';
   const lbl=document.createElement('label');lbl.textContent=label;
   const slider=document.createElement('input');slider.type='range';slider.min=-100;slider.max=100;slider.step=1;
   slider.value=0;slider.id='trim-'+key.replace('.','');slider.dataset.trim=key;lbl.htmlFor=slider.id;
   const out=document.createElement('output');out.value='0';
   slider.oninput=()=>{out.value=slider.value;edit.face[key]=(+slider.value)/100;refresh();};
   row.append(lbl,slider,out);$('#faceEdits').append(row);
 }
 for(const el of $$('[data-view]'))el.onclick=()=>resetView(el.dataset.view);
 for(const el of $$('[data-focus]'))el.onclick=()=>{
    const mode=el.dataset.focus;
    if(focus===mode){resetView('fit');return;}
    focus=mode;c.zoom=focus==='face'?4.3:5.1;
    for(const b of $$('[data-focus]'))b.classList.toggle('on',b.dataset.focus===focus);
    refresh();
 };
 $('#joint').onchange=e=>{setJoint(e.target.value);pickMode(true);};
 $('#ik').onclick=()=>{if(!pick)setPlay(false);pickMode(!pick);};
 $('#bones').onclick=()=>{bones=!bones;$('#bones').setAttribute('aria-pressed',String(bones));refresh();};
 depth.oninput=()=>{
   if(playing)setPlay(false);pickMode(true);
   const raw=model.raw[active],old=edit.goals[active]||raw;
   edit.goals[active]=vadd(old,vmul(cam.look,(+depth.value)/100-dot(vsub(old,raw),cam.look)));refresh();
 };
 $('#clear').onclick=()=>{
    edit=NO_EDIT();syncAll();refresh();
 };
 function syncAll(){
   for(const side of ['L','R'])$('#grip'+side).value=edit.hands[side];
   for(const el of $$('[data-trim]')){
     el.value=Math.round((edit.face[el.dataset.trim]||0)*100);el.nextElementSibling.value=el.value;
   }
   syncTrims();
 }
 $('#writeState').onclick=()=>{
   const record={schema:'Iris-A09/1',current,edit,camera:{yaw:c.yaw,tilt:c.tilt,zoom:c.zoom,center:c.center}};
   saveBytes(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}),'Iris-'+String(current).padStart(3,'0')+'.json');
 };
 $('#pickState').onclick=()=>$('#readState').click();
 $('#readState').onchange=async e=>{
   const file=e.target.files[0];if(!file)return;e.target.value='';
   try{
     if(file.size>64000)throw Error();
     const record=JSON.parse(await file.text());
     if(record.schema!=='Iris-A09/1')throw Error();
     const read=(v,a,b)=>{if(!Number.isFinite(v))throw Error();return clamp(v,a,b);};
     const vec=v=>{if(!Array.isArray(v)||v.length!==3)throw Error();return v.map(k=>read(k,-5,5));};
     const settings=NO_EDIT(),src=record.edit,lens=record.camera;
     const copy=(dst,src,controls,d=1)=>{
       for(const [key,[label,a,b]] of Object.entries(controls))
         if(src&&Object.hasOwn(src,key))dst[key]=read(src[key],a/d,b/d);
     };
     copy(settings.body,src.body,bodyControls);
     for(const name of Object.keys(LIMBS)){
       if(src.goals[name])settings.goals[name]=vec(src.goals[name]);
       if(src.angles[name])copy(settings.angles[name]={},src.angles[name],limbControls);
     }
     for(const side of ['R','L']){
       copy(settings.digits[side],src.digits[side],digitControls,100);
       if(Object.hasOwn(fingerLibrary,src.hands[side]))settings.hands[side]=src.hands[side];
     }
     for(const key of trimDefaults)if(Object.hasOwn(src.face,key))settings.face[key]=read(src.face[key],-1,1);
     settings.follow=src.follow===true;
     const camera={yaw:read(lens.yaw,-180,180),tilt:read(lens.tilt,-79,79),zoom:read(lens.zoom,.5,8.5),center:vec(lens.center)};
     const stamp=Math.round(read(record.current,1,292));
     unpin();edit=settings;Object.assign(c,camera);syncAll();jump(stamp);
     for(const b of $$('[data-view]'))b.classList.remove('on');
     $('#ioNote').textContent='Ajustes carregados do quadro '+stamp+'.';
   }catch(_){$('#ioNote').textContent='Arquivo incompatível. Escolha um JSON salvo nesta página.';}
 };
 $('#previous').onclick=()=>jump(current===1?292:current-1);
 $('#next').onclick=()=>jump(current===292?1:current+1);
 playBtn.onclick=()=>setPlay(!playing);
 frameInput.oninput=e=>jump(+e.target.value);
 window.addEventListener('keydown',e=>{
   if(/INPUT|BUTTON|SELECT/.test(e.target.tagName))return;
   if(e.code==='Space'){e.preventDefault();setPlay(!playing);}
   if(e.code==='ArrowLeft'){e.preventDefault();$('#previous').click();}
   if(e.code==='ArrowRight'){e.preventDefault();$('#next').click();}
   if(e.key==='Escape')resetView('fit');
 });
 const withinScene=e=>{
   const r=scene.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top];
 };
 scene.onpointerdown=e=>{
   if(e.target.closest('button,select,.group')||drag)return;
   const [x,y]=withinScene(e);
   const mode=e.shiftKey||e.button===1||e.button===2?'pan':'orbit';
   drag={id:e.pointerId,x,y,yaw:c.yaw,tilt:c.tilt,start:c.center.slice(),mode,cam};
   if(pick&&mode==='orbit'){
     const hits=Object.keys(LIMBS).map(name=>{
       const pt=cam.project(model.point(name));
       return [name,Math.hypot(pt[0]-x,pt[1]-y)];
     }).sort((a,b)=>a[1]-b[1]);
     if(hits[0][1]<(e.pointerType==='touch'?32:19)){
       setPlay(false);setJoint(hits[0][0]);unpin();
       drag.mode='target';drag.start=model.point(active);
     }
   }
   if(drag.mode==='pan')unpin();
   scene.setPointerCapture(e.pointerId);e.preventDefault();
 };
 scene.onpointermove=e=>{
   if(!drag||drag.id!==e.pointerId)return;
   const [x,y]=withinScene(e),dx=x-drag.x,dy=y-drag.y;
   if(drag.mode==='orbit'){
      c.yaw=((drag.yaw-dx*.43+540)%360)-180;
      c.tilt=clamp(drag.tilt+dy*.36,-79,79);
      for(const b of $$('[data-view]'))b.classList.remove('on');
   }else{
      const shift=vmul(vsub(vmul(drag.cam.right,dx),vmul(drag.cam.up,dy)),1/drag.cam.ppm);
      if(drag.mode==='target')edit.goals[active]=vadd(drag.start,shift);
      else c.center=vsub(drag.start,shift);
   }
   refresh();
 };
 function finish(e){
    if(drag&&drag.id===e.pointerId){drag=null;refresh();}
 }
 scene.onpointerup=scene.onpointercancel=scene.onlostpointercapture=finish;
 scene.oncontextmenu=e=>e.preventDefault();
 scene.addEventListener('wheel',e=>{
   e.preventDefault();
   const old=c.zoom;
   c.zoom=clamp(c.zoom*Math.exp(-.0015*e.deltaY),.5,8.5);
   if(!focus){
      const [x,y]=withinScene(e);
      const shift=vsub(vmul(cam.right,x-w/2),vmul(cam.up,y-h/2));
      c.center=vadd(c.center,vmul(shift,(1-old/c.zoom)/cam.ppm));
   }
   refresh();
 },{passive:false});
 $('#save').onclick=()=>{
   setPlay(false);draw();
   saveBytes(new Blob([model.snapshot()],{type:'model/gltf-binary'}),'Iris-pose-'+String(current).padStart(3,'0')+'.glb');
 };
 $('#png').onclick=()=>{
   setPlay(false);draw();
   const name='Iris-view-'+String(current).padStart(3,'0')+'.png';
   display.canvas.toBlob(blob=>{if(blob)saveBytes(blob,name);},'image/png');
 };
 document.addEventListener('visibilitychange',()=>{if(document.hidden)setPlay(false);});
 display.canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();setPlay(false);$('#load').hidden=false;$('#load').textContent='WebGL interrompido. Recarregue a página para voltar à vista 3D.';});
 draw();new ResizeObserver(refresh).observe(scene);
 $('#load').hidden=true;
}
try{launch();}catch(e){console.error(e);$('#load').hidden=false;$('#load').textContent='Não foi possível abrir o modelo. Ative o WebGL 2 ou abra Iris-pose.blend no Blender.';}
