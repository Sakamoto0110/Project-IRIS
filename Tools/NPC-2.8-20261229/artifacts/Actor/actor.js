(function(){
'use strict';
const $=s=>document.querySelector(s),g=$('#avatar').getContext('2d',{willReadFrequently:true}),art=window.IrisArtwork;
const {Player,labels}=window.IrisPerformance,model=new Player();
let kit,full=false,arch=true,paused=false,next=0,last=0,frames=0,then=0,speaking=false,dirty=true;
function button(id){
 model.change(id);paused=false;$('#pause').textContent='Pausar';
 document.querySelectorAll('#reactions button').forEach(el=>{const on=el.dataset.id===id;el.classList.toggle('selected',on);el.setAttribute('aria-pressed',String(on))});
 $('#hint').textContent=labels.find(v=>v[0]===id)[2];dirty=true;
}
function paint(stamp){
 requestAnimationFrame(paint);
 if(document.hidden||!kit)return;
 if(paused&&!dirty||!dirty&&stamp+1<next)return;
 const delta=paused||!last?0:Math.min(.10,(stamp-last)*.001);
 last=stamp;next=stamp+1000/24;dirty=false;
 const q=model.tick(delta);
 g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,1024,1536);
 const {z,x,y}=IrisPerformance.camera(q,!full);
 g.imageSmoothingQuality='high';
 if(z<1){
   if(arch)g.drawImage(kit.stage,0,0,1024,1536);else{g.fillStyle='#263f42';g.fillRect(0,0,1024,1536)}
 }
 g.setTransform(z,0,0,z,x,y);
 IrisRig.draw(g,q,kit,z<1?{}:arch?{background:'arch'}:{background:'solid',color:'#263f42'});
 const remaining=model.track?model.track.duration-(model.now-model.spoken):0;
 $('#phoneme').textContent=model.shape==='rest'?'Repouso':model.shape;
 if(speaking&&remaining<=-.45){$('#line').hidden=true;speaking=false}
 frames++;
 if(stamp-then>=1000){
   $('#details').textContent=(paused?'Pausa':Math.round(frames*1000/(stamp-then))+' fps')+'  ·  '+(full?'Corpo inteiro':'Plano médio')+'  ·  '+(remaining>0?remaining.toFixed(1).replace('.',',')+' s de fala':'Pronta');
   frames=0;then=stamp;
 }
}
function save(data,name){
 const a=document.createElement('a'),u=URL.createObjectURL(data);a.href=u;a.download='Iris-'+model.id+'-'+name;
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),10000);
}
async function begin(){
 const load=src=>new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=reject;img.src=src});
 const data={stage:await load(art.stage)};
 for(const group of ['base','sage','pajamas']){
  const parts=data[group]={};
  await Promise.all(Object.entries(art[group]).map(async([id,item])=>{
   if(id==='ink')parts.ink=item;
   else parts[id]={origin:item.origin,rect:item.rect,image:await load(item.src)};
  }));
 }
 const ref=document.createElement('canvas');ref.width=2048;ref.height=3072;
 const f=data.base.hairFace,rc=ref.getContext('2d',{willReadFrequently:true});rc.scale(2,2);rc.drawImage(f.image,...f.rect);data.reference=ref;
 kit=data;
 for(const [i,[id,label]] of labels.entries()){
  const b=document.createElement('button'),n=document.createElement('small');
  b.dataset.id=id;n.textContent=String(i+1);b.append(n,document.createTextNode(label));b.onclick=()=>button(id);
  $('#reactions').append(b);
 }
 $('#frame').onpointermove=e=>{
   if(!$('#follow').checked)return;
   const box=$('#frame').getBoundingClientRect();
   const base=full?.145:.272;
   model.focus=[2*(e.clientX-box.left)/box.width-1,2*(e.clientY-box.top)/box.height-2*base];
 };
 $('#frame').onpointerleave=()=>model.focus=[0,0];
 $('#follow').onchange=()=>model.focus=[0,0];
 $('#wardrobe').onchange=e=>{model.look=e.target.value;dirty=true};
 $('#pause').onclick=e=>{paused=!paused;last=0;dirty=true;e.target.textContent=paused?'Continuar':'Pausar'};
 $('#back').onclick=()=>{arch=!arch;$('#back').textContent=arch?'Estúdio':'Fundo liso';dirty=true};
 $('#fit').onclick=()=>{full=!full;$('#fit').textContent=full?'Aproximar':'Corpo inteiro';dirty=true};
 $('#speak').onclick=()=>{
  const line=$('#text').value.trim();if(!line)return;
  model.say(line,Number($('#speed').value));paused=false;$('#pause').textContent='Pausar';
  $('#line').textContent=line;$('#line').hidden=false;speaking=true;dirty=true;
 };
 document.onkeydown=e=>{
  if(['TEXTAREA','SELECT','INPUT'].includes(e.target.tagName))return;
  if(e.ctrlKey||e.metaKey||e.altKey)return;
  if(/^[1-8]$/.test(e.key))button(labels[Number(e.key)-1][0]);
  if(e.key==='Escape')button('listen');
 };
 $('#save').onclick=()=>save(new Blob([JSON.stringify({format:'Iris-NPC/1',pose:model.last,keys:[],seconds:4,loop:true,background:arch?'arch':'clear',color:'#263f42'},null,2)],{type:'application/json'}),'pose.json');
 $('#savePng').onclick=()=>{
   const c=document.createElement('canvas');c.width=2048;c.height=3072;
   const ctx=c.getContext('2d',{willReadFrequently:true});const {z,x,y}=IrisPerformance.camera(model.last);ctx.setTransform(2*z,0,0,2*z,2*x,2*y);IrisRig.draw(ctx,model.last,kit);
   c.toBlob(b=>{if(b)save(b,'alfa.png')},'image/png');
 };
 document.addEventListener('visibilitychange',()=>{last=0;then=0;frames=0;dirty=true});
 button('listen');$('#preload').hidden=true;requestAnimationFrame(paint);
 window.IrisActorState=()=>({pose:IrisRig.clean(model.last),id:model.id,now:model.now,paused,full,arch,shape:model.shape,trackTime:model.now-model.spoken});
}
begin().catch(error=>{console.error(error);$('#preload').textContent='Erro ao carregar os arquivos locais da Iris.'});
})();
