/* Local editor. Sessions are versioned JSON, never evaluated as code. */
(function(){
'use strict';
const R=window.IrisRig,K=window.IrisBones,F=window.IrisFace,H=window.IrisHands,A=window.IrisAnchors;
const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s));
const main=$('#scene'),overlay=$('#overlay'),stage=$('#stageBox'),view=$('#viewport');
const g=main.getContext('2d',{willReadFrequently:true}),gu=overlay.getContext('2d'),inspector=$('#inspector');
const clone=q=>JSON.parse(JSON.stringify(q)),string=JSON.stringify;
const meta=window.IrisArtwork,previews=meta.prev;
let kit,pose=R.example('hello'),initial='hello',panel='body',side='R',bg='arch',zoom='full';
let guides=false,idle=false,playing=false,time=0,seconds=4.5,loop=true,livePose,geo,transform,drag;
let focusMotion=-1,keys=[],past=[],future=[],ticket=0,lastTime=0,warning,sliding=false,phase=0;
const sideName=s=>s==='R'?'direita':'esquerda';
const colors={R:'#ffd6a0',L:'#99f3dd',center:'#eef1ff'};
const filesafe=(kind,ext)=>'Iris-'+kind+'-'+new Date().toISOString().replace(/[-:.]/g,'').slice(0,15)+'.'+ext;
function make(tag,attrs={},txt=''){
 const e=document.createElement(tag);Object.assign(e,attrs);if(txt!=='')e.textContent=txt;return e;
}
function btn(label,click,cls='',active=false){
 const b=make('button',{type:'button',className:cls},label);
 if(active)b.classList.add('active');b.addEventListener('click',click);return b;
}
function notify(text,error=false){
 const el=$('#notice');el.textContent=text;el.hidden=false;el.classList.toggle('error',error);
 clearTimeout(warning);warning=setTimeout(()=>el.hidden=true,3800);
}
const tips={body:'Arraste os punhos, tornozelos, quadril, rosto ou cauda.',face:'Arraste sobre o rosto para direcionar os olhos.',hand:'D e E correspondem aos lados da Iris.',motion:'Adicione poses e ajuste a transição entre elas.'};
const tip=msg=>$('#tip').textContent=msg||tips[panel];
function state(){
 return {format:'Iris-NPC/1',pose:R.clean(pose),keys:keys.map(R.clean),seconds,loop,background:bg,color:$('#color').value};
}
function snap(){
 const value=string(state());
 if(past.at(-1)!==value)past.push(value);
 if(past.length>70)past.shift();future=[];updateUndo();
}
function updateUndo(){$('#undo').disabled=!past.length;$('#redo').disabled=!future.length}
function validate(data){
 if(data?.format!=='Iris-NPC/1'||!data.pose||typeof data.pose!=='object'||!data.pose.body||!Array.isArray(data.keys)||data.keys.length>16||data.keys.some(k=>!k||typeof k!=='object'||!k.body))throw Error('Sessão incompatível. Use um JSON salvo neste laboratório.');
 return {pose:R.clean(data.pose),keys:data.keys.map(R.clean),seconds:Number.isFinite(data.seconds)?K.clamp(data.seconds,.5,24):4.5,loop:data.loop!==false,
   background:['clear','solid','arch'].includes(data.background)?data.background:'arch',color:/^#[\da-f]{6}$/i.test(data.color)?data.color:'#2f474b'};
}
function stop(keep=false){
 if(playing&&keep&&livePose)pose=R.clean(livePose);
 playing=false;idle=false;$('#idle').classList.remove('active');lastTime=0;
}
function accept(input){
 const data=validate(input);stop();initial='';pose=data.pose;keys=data.keys;seconds=data.seconds;loop=data.loop;time=0;focusMotion=-1;
 $('#color').value=data.color;bg=data.background;refresh();
}
function historyStep(a,b){
 if(!a.length)return;
 b.push(string(state()));accept(JSON.parse(a.pop()));updateUndo();
}
function download(blob,name){
 const url=URL.createObjectURL(blob),a=make('a',{href:url,download:name});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
async function png(canvas,name){
 const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
 if(!blob)throw Error('O navegador recusou a imagem.');download(blob,name);
}
const bgOpt=()=>({background:bg,color:$('#color').value});
async function exportFrame(){
 const current=(playing||idle)&&livePose?livePose:pose,c=make('canvas',{width:2048,height:3072}),x=c.getContext('2d',{willReadFrequently:true});x.scale(2,2);
 R.draw(x,current,kit,bgOpt());await png(c,filesafe(bg==='clear'?'alfa':'estudio','png'));
 notify('PNG 2× exportado sem as guias.');
}
function selectPose(id){
 snap();stop();initial=id;
 const next=R.example(id);next.look=pose.look;
 if($('#keep').checked){next.face=pose.face;next.R=pose.R;next.L=pose.L}
 next.pins=A.sanitize(pose.pins);pose=R.clean(next);focusMotion=-1;refresh();
}
function updatePins(){
 if(!Object.keys(pose.pins).length)return;
 const solved=A.apply(pose.body,pose.pins);Object.assign(pose.body,solved.body);sync();
 const limited=Object.entries(solved.errors).filter(([,item])=>item.clipped||item.rotation>.1);
 const info=$('#pinInfo');if(info)info.textContent=limited.length?'Limite de alcance ou giro em '+limited.map(([id])=>A.labels[id]).join(', '):'Alvos fixados no quadro.';
}
function releaseFor(id){
 let pin=null;
 if(/^(upper|flex|hand)[LR]$/.test(id))pin='wrist'+id.slice(-1);
 else if(/^(knee|thigh|foot)[LR]$/.test(id))pin='ankle'+id.slice(-1);
 if(pin&&pose.pins[pin]){
  delete pose.pins[pin];const el=$('#pin-'+pin);if(el)el.classList.remove('active');
  const info=$('#pinInfo');if(info)info.textContent=A.labels[pin]+' liberado para ajuste manual.';
 }
}
function markChanged(){updatePins();initial='';for(const b of $$('#poses button.active'))b.classList.remove('active');invalidate()}
function poseGallery(){
 $('#nposes').textContent=R.examples.length;
 for(const p of R.examples){
  const b=btn(p.label,()=>selectPose(p.id));b.dataset.pose=p.id;
  const img=make('img',{src:previews[p.id],alt:'',draggable:false});b.prepend(img);$('#poses').append(b);
 }
}
function values(c,labels,change,current,cls='chips'){
 const wrap=make('div',{className:cls});
 for(const {id,label} of labels){
   const b=btn(label,()=>change(id),'',current===id);b.dataset.value=id;b.setAttribute('aria-pressed',String(id===current));wrap.append(b);
 }
 c.append(wrap);return wrap;
}
function heading(label,reset){
 const bar=make('div',{className:'flex'});bar.append(make('h2',{},label));
 if(reset)bar.append(btn('Redefinir',()=>edit(reset),'flat small'));inspector.append(bar);
}
const paragraph=s=>inspector.append(make('p',{},s));
function fold(title,open=true){
 const key=panel+':'+title,el=make('details',{open:opened.get(key)??open});el.append(make('summary',{},title));
 el.ontoggle=()=>opened.set(key,el.open);inspector.append(el);return el;
}
const opened=new Map();
function option(parent,label,value,fn){
 const l=make('label',{className:'line'}),input=make('input',{type:'checkbox',checked:value});input.onchange=()=>fn(input.checked);
 l.append(input,document.createTextNode(label));parent.append(l);return input;
}
function edit(change,redraw=true){
 snap();if(playing)stop(true);change();markChanged();if(redraw)refresh(true);
}
let bindings=[];
function slider(parent,id,label,get,set,min,max,step,zero=0,unit=''){
 const row=make('div',{className:'row'}),title=make('label',{htmlFor:'field-'+id},label);
 const input=make('input',{type:'range',id:'field-'+id,min,max,step});
 const reset=btn('',()=>{snap();releaseFor(id);set(zero);sync();markChanged()},'val');reset.title='Redefinir '+label.toLowerCase();
 const update=()=>{const v=get();input.value=v;reset.textContent=(step<.1?Number(v).toFixed(2):Number(v.toFixed(1))).toString().replace('.',',')+unit;reset.classList.toggle('changed',Math.abs(v-zero)>1e-4)};
 input.oninput=()=>{
  if(!sliding){snap();sliding=true}
  releaseFor(id);set(Number(input.value));markChanged();update();if(panel==='hand')handView();
 };
 input.onchange=input.onblur=()=>{sliding=false};
 bindings.push(update);update();row.append(title,input,reset);parent.append(row);return row;
}
function sync(){for(const f of bindings)f();if(panel==='hand')handView()}
function bodyPanel(){
 heading('Postura',()=>{pose.pins={};pose.body=K.normalize({})});
 paragraph('Clique no número para zerar um controle.');
 const box=fold('Fixar no quadro',false);
 const row=make('div',{className:'chips mini'});
 for(const id of A.ids){
   const b=btn(A.labels[id],()=>edit(()=>{
    if(pose.pins[id])delete pose.pins[id];else pose.pins[id]=A.make(pose.body,id);
   }),'',!!pose.pins[id]);
   b.id='pin-'+id;b.setAttribute('aria-pressed',String(!!pose.pins[id]));row.append(b);
 }
 box.append(row);
 const info=make('p',{id:'pinInfo'},'Fixe um alvo e mova o quadril. Arraste o alvo para reposicioná-lo. Girar o membro manualmente libera o alvo.');
 box.append(info);
 const groups=[...new Set(K.controls.map(c=>c.group))];
 for(const group of groups){
  const arm=group.startsWith('Braço'),section=fold(group,['Postura','Braço direito','Braço esquerdo'].includes(group));
  for(const d of K.controls.filter(c=>c.group===group)){
   const unit=/^(x|y|nod|breath|lift[RL])$/.test(d.id)?'':'°';
   slider(section,d.id,d.label,()=>pose.body[d.id],v=>pose.body[d.id]=v,d.min,d.max,d.step,d.default,unit);
  }
  if(arm){
    const s=group.endsWith('direito')?'R':'L';
    option(section,'Passar por trás do tronco',pose['back'+s],v=>edit(()=>pose['back'+s]=v,false));
    const bar=make('div',{className:'chips mini'});
    bar.append(btn('Inverter dobra',()=>reverse(s,'wrist')),btn('Editar mão',()=>{side=s;tab('hand')}));
    section.append(bar);
  }else if(group.startsWith('Perna')){
    section.append(btn('Inverter joelho',()=>reverse(group.endsWith('direita')?'R':'L','ankle'),'small flat'));
  }
 }
 const d=fold('Sobreposição',false);
 values(d,[{id:'R',label:'Direita à frente'},{id:'L',label:'Esquerda à frente'}],id=>edit(()=>pose.front=id),pose.front);
}
function reverse(s,key){
 const eff=key+s,orig=K.forward(pose.body).p;
 const v=K.solve(pose.body,eff,orig[eff]),rev=K.solve(pose.body,eff,orig[eff],-v.pole);
 edit(()=>{if(pose.pins[eff])pose.pins[eff].pole=rev.pole;Object.assign(pose.body,rev.values)});if(rev.clipped)notify('A articulação chegou ao limite.');
}
function facePanel(){
 heading('Expressão',()=>pose.face={preset:'neutral'});
 values(inspector,F.presets,id=>edit(()=>pose.face={preset:id}),pose.face.preset);
 const direction=fold('Direção da cabeça',false);
 for(const id of ['yaw','pitch','head']){
   const d=K.limits[id];
   slider(direction,id,d.label,()=>pose.body[id],v=>pose.body[id]=v,d.min,d.max,d.step,0,'°');
 }
 const phonemes=fold('Fala · formatos da boca');
 values(phonemes,F.visemes,id=>edit(()=>{
   pose.face.viseme=id;
   for(const d of F.controls)if(d.group==='Boca')delete pose.face[d.id];
 }),pose.face.viseme||'rest','chips mini');
 for(const group of new Set(F.controls.map(c=>c.group))){
  const sec=fold(group,group==='Olhos'||group==='Boca');
  for(const d of F.controls.filter(c=>c.group===group)){
   const def=F.resolve({preset:pose.face.preset,viseme:pose.face.viseme})[d.id];
   slider(sec,d.id,d.label,()=>F.resolve(pose.face)[d.id],v=>pose.face[d.id]=v,d.min,d.max,d.step,def);
  }
 }
}
function handView(){
 const tile=$('#handView');if(!tile)return;
 const ctx=tile.getContext('2d');ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,tile.width,tile.height);
 ctx.translate(205,14);ctx.scale(1.78,1.78);
 if(pose[side].preset==='source'){
  const im=kit.base['hand'+side];ctx.translate(-im.origin[0],-im.origin[1]);ctx.drawImage(im.image,...im.rect);
 }else H.draw(ctx,{...pose[side],side});
}
function handPanel(){
 values(inspector,[{id:'R',label:'Direita · D'},{id:'L',label:'Esquerda · E'}],s=>{side=s;if(['R','L'].includes(zoom))camera(s);refresh()},side,'segments');
 heading('Mão '+sideName(side),()=>{pose[side]={preset:'source'};pose.body['hand'+side]=0});
 paragraph('O lado direito da Iris aparece à sua esquerda.');
 inspector.append(make('canvas',{id:'handView',width:410,height:244}));handView();
 values(inspector,[{id:'source',label:'Original'},...H.presets],id=>edit(()=>{
  pose[side]=id==='source'?{preset:id}:H.resolve({preset:id,palm:pose[side].palm,side});
 }),pose[side].preset);
 const hand=pose[side];
 const ctl='hand'+side;
 slider(inspector,ctl,'Girar punho',()=>pose.body[ctl],v=>pose.body[ctl]=v,-98,98,.5,0,'°');
 if(hand.preset==='source'){
  paragraph('Original usa o recorte da A09. Escolha outro gesto para ajustar os cinco dedos.');
 }else{
  values(inspector,[{id:'palm',label:'Palma'},{id:'back',label:'Dorso'}],v=>edit(()=>hand.palm=v==='palm'),hand.palm?'palm':'back','segments');
  const def=H.resolve({preset:hand.preset});
  for(const [id,label] of [['spread','Separar dedos'],['turn','Virar de lado']])slider(inspector,id,label,()=>hand[id],v=>hand[id]=v,0,1,.01,def[id]);
  const sec=fold('Dobrar os dedos');
  ['Polegar','Indicador','Médio','Anelar','Mínimo'].forEach((label,i)=>slider(sec,'digit'+i,label,()=>hand.fingers[i],v=>hand.fingers[i]=v,0,1,.01,def.fingers[i]));
 }
 const other=side==='L'?'R':'L';
 inspector.append(btn('Espelhar na outra mão',()=>edit(()=>{pose[other]={...clone(pose[side]),side:other};pose.body['hand'+other]=-pose.body['hand'+side]}),'small'));
}

function sample(t){
 if(keys.length<2)return keys[0]||pose;
 const whole=(loop?keys.length:keys.length-1)*K.clamp(t,0,1),i=Math.floor(whole);
 const f=whole-i;
 return R.mix(keys[i%keys.length],keys[(i+1)%keys.length],f*f*(3-2*f));
}
function renderSessionPreview(model){
 const c=make('canvas',{width:144,height:216}),ctx=c.getContext('2d');ctx.scale(144/1024,144/1024);
 R.draw(ctx,model,kit);return c.toDataURL();
}
function motionPanel(){
 heading('Sequência · '+keys.length+'/16',()=>{keys=[];focusMotion=-1;time=0;stop()});
 paragraph('Adicione um quadro, edite a Iris e adicione o seguinte. Use os cartões para recuperar uma pose.');
 const toolbar=make('div',{className:'chips'});
 const addKey=btn('+ Quadro',()=>{const chosen=R.clean((playing||idle)&&livePose?livePose:pose);edit(()=>{stop();pose=chosen;keys.push(R.clean(pose));focusMotion=keys.length-1})},'accent');
 addKey.disabled=keys.length>=16;
 const replace=btn('Substituir',()=>edit(()=>keys[focusMotion]=R.clean(pose)));replace.disabled=focusMotion<0;
 const remove=btn('Excluir',()=>edit(()=>{keys.splice(focusMotion,1);focusMotion=-1;time=0}));remove.disabled=focusMotion<0;
 toolbar.append(addKey,replace,remove);inspector.append(toolbar);
 const rack=make('div',{id:'keys'});
 keys.forEach((v,i)=>{
  const tile=btn(String(i+1).padStart(2,'0'),()=>{stop();pose=R.clean(v);focusMotion=i;time=i/Math.max(1,loop?keys.length:keys.length-1);initial='';refresh(true)},'',i===focusMotion);
  tile.prepend(make('img',{src:renderSessionPreview(v),alt:''}));rack.append(tile);
 });
 inspector.append(rack);
 const demo=btn('Exemplo · acenar e sorrir',()=>edit(()=>{
  stop();keys=['neutral','hello','hello','neutral'].map(id=>({...R.example(id),look:pose.look}));
  keys[2].body.handL=26;keys[2].face={preset:'wink'};keys[3].face={preset:'smile'};pose=R.clean(keys[0]);focusMotion=0;time=0;
 }),'flat small');inspector.append(demo);
 const player=fold('Reprodução');
 const scrub=make('input',{type:'range',id:'scrub',className:'time',min:0,max:1,step:.001,value:time,disabled:keys.length<2});
 scrub.setAttribute('aria-label','Posição no tempo');scrub.oninput=()=>{
  playing=false;time=Number(scrub.value);pose=R.clean(sample(time));$('#play').textContent='Reproduzir';initial='';invalidate()
 };
 player.append(scrub);
 const play=btn(playing?'Pausar':'Reproduzir',()=>{
  if(playing){pose=R.clean(livePose);playing=false}else{if(time===1)time=0;playing=true;lastTime=0}
  play.textContent=playing?'Pausar':'Reproduzir';invalidate();
 },'accent');play.id='play';play.disabled=keys.length<2;
 const bar=make('div',{className:'chips'});
 const rewind=btn('Início',()=>{playing=false;time=0;pose=R.clean(sample(time));refresh(true)});rewind.disabled=keys.length<2;
 bar.append(play,rewind);player.append(bar);
 option(player,'Repetir em ciclo',loop,v=>{snap();loop=v;invalidate()});
 slider(player,'duration','Duração',()=>seconds,v=>seconds=v,.5,24,.1,4.5,' s');
 const exportBar=fold('Exportar 16 quadros');
 const strip=btn('Baixar folha 4 × 4',()=>sheet().catch(e=>notify(e.message,true)),'small');
 strip.disabled=keys.length<2;exportBar.append(strip);
 exportBar.append(make('p',{},'Cada quadro tem 512 × 768 px e usa o fundo escolhido. Para recortes transparentes, selecione Alfa.'));
}
async function sheet(){
 const c=make('canvas',{width:2048,height:3072}),ctx=c.getContext('2d',{willReadFrequently:true});
 for(let i=0;i<16;i++){
  ctx.save();ctx.translate((i%4)*512,Math.floor(i/4)*768);ctx.scale(.5,.5);
  ctx.beginPath();ctx.rect(0,0,1024,1536);ctx.clip();
  const t=i/(loop?16:15),v=sample(t);
  R.draw(ctx,idle?R.animate(v,t*seconds):v,kit,bgOpt());ctx.restore();
 }
 await png(c,filesafe('quadros','png'));notify('Folha com 16 quadros exportada.');
}
function tab(id){
 if(playing&&id!=='motion')stop(true);
 panel=id;tip();refresh();
}
function active(selector,key,value){
 for(const b of $$(selector)){
  const on=b.dataset[key]===value;b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on));
 }
}
function refresh(keepScroll=false){
 const y=keepScroll?inspector.scrollTop:0;
 active('#tabs button','tab',panel);active('#poses button','pose',initial);active('#camera button','camera',zoom);
 active('#backdrop button','bg',bg);
 $('#look').value=pose.look;$('#color').hidden=bg!=='solid';$('#guides').classList.toggle('active',guides);
 bindings=[];inspector.replaceChildren();sliding=false;
 ({body:bodyPanel,face:facePanel,hand:handPanel,motion:motionPanel})[panel]();
 inspector.scrollTop=y;updateUndo();updatePins();invalidate();
}
function camera(id){zoom=id;active('#camera button','camera',zoom);invalidate()}
function resize(){
 const h=view.clientHeight,w=view.clientWidth,scale=Math.min(w/1024,h/1536);
 const width=Math.floor(1024*scale),height=Math.floor(1536*scale);
 Object.assign(stage.style,{left:Math.round((w-width)/2)+'px',top:Math.round((h-height)/2)+'px',width:width+'px',height:height+'px'});
 invalidate();
}
function screenFor(kinematics){
 if(zoom==='full')return {z:1,x:0,y:0};
 const face=zoom==='face',pt=face?kinematics.p.face:kinematics.p['wrist'+zoom];
 const z=face?2.9:3.65,dx=face?0:Math.sin(kinematics.a['hand'+zoom]*K.D)*-35,dy=face?54:Math.cos(kinematics.a['hand'+zoom]*K.D)*35;
 return {z,x:K.clamp(512-z*(pt[0]+dx),-1024*(z-1),0),y:K.clamp(768-z*(pt[1]+dy),-1536*(z-1),0)};
}
const handles=['wristR','wristL','ankleR','ankleL','elbowR','elbowL','kneeR','kneeL','face','spine','hip','tip','earR','earL','shoulderR','shoulderL'];
const labels={wrist:'Punho',ankle:'Tornozelo',elbow:'Cotovelo',knee:'Joelho',face:'Cabeça',spine:'Tronco',hip:'Quadril',tip:'Cauda',ear:'Orelha',shoulder:'Ombro'};
function nameOf(k){return labels[k.replace(/[RL]$/,'')]+(k.endsWith('R')?' · D':k.endsWith('L')?' · E':'')}
function showGuides(){
 if(!guides&&!drag)return;
 const {p}=geo,v=transform.z;
 gu.save();gu.lineWidth=3.8/v;gu.setLineDash([8/v,6/v]);gu.lineCap='round';
 const pipe=(pts,col)=>{gu.beginPath();pts.forEach(pt=>gu.lineTo(...pt));gu.strokeStyle=col;gu.stroke()};
 if(guides){
  pipe([p.face,p.neck,p.spine,p.hip],colors.center+'bb');pipe(p.tailPoints,colors.center+'bb');
  for(const s of K.S){
   pipe([p.neck,p['shoulder'+s],p['elbow'+s],p['wrist'+s]],colors[s]);
   pipe([p.hip,p['hip'+s],p['knee'+s],p['ankle'+s]],colors[s]);
  }
 }
 for(const [id,pin] of Object.entries(livePose.pins||{})){
   const clipped=K.metric(pin.point,p[id])>.05;
   const color=clipped?'#ff7f66':'#b7ffbd';
   if(clipped)pipe([p[id],pin.point],color);
   gu.strokeStyle=color;
   gu.strokeRect(pin.point[0]-22/v,pin.point[1]-22/v,44/v,44/v);
 }
 gu.setLineDash([]);gu.lineWidth=3/v;
 for(const name of handles){
  if(!guides&&name!==drag?.key)continue;
  const [x,y]=p[name],large=/wrist|ankle/.test(name);
  gu.fillStyle='#162529dc';gu.strokeStyle=drag?.key===name?'#ffffff':colors[name.slice(-1)]||colors.center;
  gu.beginPath();gu.arc(x,y,(large?16:10)/v,0,Math.PI*2);gu.fill();gu.stroke();
  if(large){gu.beginPath();gu.arc(x,y,4/v,0,Math.PI*2);gu.fillStyle=gu.strokeStyle;gu.fill()}
 }
 gu.restore();
}
function invalidate(){if(!ticket&&kit)ticket=requestAnimationFrame(render)}
function render(stamp){
 ticket=0;
 const step=lastTime?Math.max(0,(stamp-lastTime)*.001):0;lastTime=stamp;
 if(!kit)return;
 if(playing){
  time+=step/seconds;if(time>=1){
   if(loop)time%=1;else{time=1;pose=R.clean(sample(1));playing=false;if($('#play'))$('#play').textContent='Reproduzir'}
  }
  if($('#scrub'))$('#scrub').value=time;
 }
 if(idle)phase+=step;
 const basis=playing?sample(time):pose;livePose=idle?R.animate(basis,phase):basis;
 const geom=K.forward(livePose.body);transform=drag?.camera||screenFor(geom);
 const {x,y,z}=transform;
 for(const ctx of [g,gu]){
  ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,1024,1536);ctx.setTransform(z,0,0,z,x,y);
 }
 g.imageSmoothingQuality='high';geo=R.draw(g,livePose,kit,bgOpt());showGuides();
 if(idle||playing)invalidate();
}
function pointer(e){
 const border=overlay.getBoundingClientRect();
 return [((e.clientX-border.left)*1024/border.width-transform.x)/transform.z,((e.clientY-border.top)*1536/border.height-transform.y)/transform.z];
}
function nearest(pt){
 if(panel==='face'&&!guides&&K.metric(pt,geo.p.face)<128)return 'gaze';
 let d=Infinity,key=null;
 for(const k of handles){
  const radius=(/wrist|ankle/.test(k)?74:k==='face'?88:42)/Math.sqrt(transform.z);
  const distance=K.metric(pt,geo.p[k])/radius;
  if(distance<1&&distance<d){key=k;d=distance}
 }
 return key;
}
function moveHandle(e){
 if(!geo)return;
 const pt=pointer(e);
 if(!drag){
  const key=nearest(pt);overlay.style.cursor=key?'grab':'default';
  if(key)tip(key==='gaze'?'Direcionar o olhar':nameOf(key)+' · arraste');else tip();
  return;
 }
 if(drag.id!==e.pointerId)return;
 const {key,init,raw,geom}=drag,b=pose.body,p=geom.p;
 const delta=K.sub(pt,init),s=key.slice(-1),angle=(target,root)=>K.wrap(K.theta(K.sub(pt,root))-K.theta(K.sub(init,root)));
 let clipped=false;
 if(key==='gaze'){
  pose.face.gazeX=K.clamp(raw.gazeX+delta[0]/40,-1,1);pose.face.gazeY=K.clamp(raw.gazeY+delta[1]/26,-1,1);
 }else if(/^(wrist|ankle)/.test(key)){
  const target=K.add(p[key],delta),pole=e.shiftKey?-drag.pole:drag.pole;
  const result=K.solve(raw,key,target,pole);
  if(pose.pins[key]){pose.pins[key].point=target;pose.pins[key].pole=pole}
  Object.assign(b,result.values);clipped=result.clipped;
 }else if(key==='hip'){b.x=raw.x+delta[0];b.y=raw.y+delta[1]}
 else if(key==='spine'){b.torso=raw.torso+delta[0]*.20}
 else if(key==='face'){b.head=raw.head+angle(pt,p.neck);b.nod=raw.nod+delta[1]*.2}
 else if(key==='tip'){b.tail=raw.tail+angle(pt,p.tail);b.sway=raw.sway+delta[0]*.18}
 else if(key.startsWith('shoulder'))b['lift'+s]=raw['lift'+s]-delta[1];
 else if(key.startsWith('ear'))b[key]=raw[key]+delta[0]*.75;
 else if(key.startsWith('elbow')){releaseFor('upper'+s);b['upper'+s]=raw['upper'+s]+angle(pt,p['shoulder'+s])}
 else if(key.startsWith('knee')){releaseFor('thigh'+s);b['thigh'+s]=raw['thigh'+s]+angle(pt,p['hip'+s])}
 pose.body=K.normalize(b);tip(clipped?'Limite de alcance · Shift inverte a dobra':key==='gaze'?'Olhar':nameOf(key));
 sync();markChanged();
}
function release(e){
 if(!drag||drag.id!==e.pointerId)return;
 drag=null;overlay.classList.remove('dragging');tip();invalidate();
}
function events(){
 for(const el of $$('#tabs button'))el.onclick=()=>tab(el.dataset.tab);
 for(const el of $$('#backdrop button'))el.onclick=()=>{snap();bg=el.dataset.bg;refresh(true)};
 for(const el of $$('#camera button'))el.onclick=()=>{const id=el.dataset.camera;if(id==='R'||id==='L'){side=id;tab('hand')}else if(id==='face')tab('face');camera(id)};
 $('#color').oninput=invalidate;$('#look').onchange=e=>{snap();stop(true);pose.look=e.target.value;refresh(true)};
 $('#guides').onclick=()=>{guides=!guides;$('#guides').classList.toggle('active',guides);invalidate()};
 $('#idle').onclick=()=>{idle=!idle;lastTime=0;$('#idle').classList.toggle('active',idle);invalidate()};
 $('#reset').onclick=()=>{snap();stop();zoom='full';initial='neutral';pose=R.example(initial);refresh()};
 $('#save').onclick=()=>download(new Blob([JSON.stringify(state(),null,2)],{type:'application/json'}),filesafe('sessao','json'));
 $('#export').onclick=()=>exportFrame().catch(e=>notify(e.message,true));
 $('#load').onclick=()=>$('#file').click();
 $('#file').onchange=async e=>{
  const f=e.target.files?.[0];if(!f)return;
  try{
   if(f.size>1048576)throw Error('A sessão ultrapassa 1 MiB.');
   const raw=JSON.parse(await f.text());validate(raw);snap();accept(raw);notify('Sessão carregada.');
  }catch(error){notify(error instanceof SyntaxError?'Arquivo JSON inválido.':error.message,true)}
  e.target.value='';
 };
 $('#undo').onclick=()=>historyStep(past,future);$('#redo').onclick=()=>historyStep(future,past);
 overlay.onpointerdown=e=>{
  if(!geo||drag||e.button!==0)return;
  const init=pointer(e),key=nearest(init);if(!key)return;
  snap();stop(true);pose=R.clean(livePose||pose);
  const raw=key==='gaze'?F.resolve(pose.face):{...pose.body};
  const pole=/^(wrist|ankle)/.test(key)?(pose.pins[key]?.pole||A.make(raw,key).pole):1;
  drag={init,key,pole,raw,geom:geo,camera:transform,id:e.pointerId};
  overlay.setPointerCapture(e.pointerId);overlay.classList.add('dragging');overlay.style.cursor='grabbing';
  if(panel==='hand'&&key.startsWith('wrist'))side=key.slice(-1);
  refresh(true);
 };
 overlay.onpointermove=moveHandle;overlay.onpointerup=overlay.onpointercancel=overlay.onlostpointercapture=release;
 overlay.onpointerleave=()=>{if(!drag)tip()};
 window.addEventListener('keydown',e=>{
  const k=e.key.toLowerCase();if(e.ctrlKey||e.metaKey){
   if(k==='z'||k==='y'){e.preventDefault();(k==='y'||e.shiftKey?$('#redo'):$('#undo')).click()}
   if(k==='s'){e.preventDefault();$('#save').click()}
  }else if(k==='g'&&!e.altKey)$('#guides').click();
  else if(k==='escape'){if(playing||idle){stop(true);refresh(true)}else camera('full')}
 });
 new ResizeObserver(resize).observe(view);
}
async function init(){
 const decode=src=>new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=reject;img.src=src});
 const data={};
 data.stage=await decode(meta.stage);
 for(const name of ['base','sage','pajamas']){
  if(!meta[name]){const opt=$('#look option[value="'+name+'"]');if(opt)opt.disabled=true;continue}
  const layers=data[name]={};
  await Promise.all(Object.entries(meta[name]).map(async([id,entry])=>{
   if(id==='ink')layers.ink=entry;
   else layers[id]={origin:entry.origin,rect:entry.rect,image:await decode(entry.src)};
  }));
 }
 // Populate the reference sampler with exactly the original master face pixels.
 const m=make('canvas',{width:2048,height:3072}),ctx=m.getContext('2d',{willReadFrequently:true}),face=data.base.hairFace;ctx.scale(2,2);ctx.drawImage(face.image,...face.rect);data.reference=m;
 kit=data;poseGallery();events();resize();refresh();tip();$('#countDown').hidden=true;
 window.IrisLab=Object.freeze({state,live:()=>R.clean(livePose||pose),points:()=>clone(geo?.p||{}),evaluate:sample,validate,version:1});
}
init().catch(e=>{$('#countDown').textContent='Erro ao carregar os arquivos locais da Iris.';console.error(e)});
})();
