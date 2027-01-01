(function(){
'use strict';
const $=s=>document.querySelector(s),C=window.IrisContact,K=window.IrisBones,model=new C.Player();
const axes=[$('#x'),$('#y'),$('#a')],stage=$('#avatar'),g=stage.getContext('2d',{willReadFrequently:true});
let kit,arch=true,paused=false,full=false,next=0,last=0,dirty=true,offset=null;
const view=()=>full?[2/3,171,48]:[1.26,-127,32];
const format=v=>v.toFixed(3).replace('.',',');
function setPause(b){
 paused=b;last=0;dirty=true;$('#pause').textContent=b?'Continuar':'Pausar';
}
function sync(){
 document.querySelectorAll('#reactions button').forEach(b=>{const on=b.dataset.id===model.mode;b.classList.toggle('selected',on);b.setAttribute('aria-pressed',String(on))});
}
function choose(id){
 if(id==='free'){model.drag(model.position);model.velocity=[0,0,0]}
 else{model.mode=id;model.expression=id}
 sync();setPause(false);
}
function move(x,y,a){
 if(model.mode!=='free')model.expression=model.mode;
 model.drag([x,y,a]);sync();
 if(paused){model.position=model.goal.slice();model.velocity=[0,0,0]}
 dirty=true;
}
function guide(frame){
 const p=frame.body.p;
 g.save();g.lineCap='round';g.lineJoin='round';
 for(const s of K.S){
  g.beginPath();g.moveTo(...p['shoulder'+s]);g.lineTo(...p['elbow'+s]);g.lineTo(...p['wrist'+s]);
  g.strokeStyle='#142232a8';g.lineWidth=5;g.stroke();g.strokeStyle='#a6ffdb';g.lineWidth=2.2;g.stroke();
  for(const j of ['shoulder','elbow','wrist']){
   const xy=p[j+s];g.beginPath();g.arc(...xy,7,0,Math.PI*2);
   g.fillStyle=j==='wrist'?'#ffc571':'#b0ffdf';g.fill();g.lineWidth=2;g.strokeStyle='#183738';g.stroke();
  }
 }
 g.setLineDash([6,5]);g.strokeStyle='#fff9dccc';g.beginPath();g.moveTo(...p.wristR);g.lineTo(...p.wristL);g.stroke();g.restore();
}
function render(time){
 requestAnimationFrame(render);
 if(document.hidden||!kit||!dirty&&(paused||time<next-.5))return;
 const dt=last&&!paused?Math.min(.1,(time-last)/1000):0;
 if(!paused)last=time;
 next=time+1000/24;dirty=false;
 const f=model.tick(dt);
 const [z,x,y]=view();g.setTransform(1,0,0,1,0,0);
 g.fillStyle=arch?'#e8d4c7':'#243a42';g.fillRect(0,0,stage.width,stage.height);
 g.setTransform(z,0,0,z,x,y);g.imageSmoothingQuality='high';
 C.draw(g,f,kit,arch?{background:'arch'}:{});
 if($('#markers').checked)guide(f);
 axes.forEach((axis,i)=>{if(document.activeElement!==axis||model.mode!=='free')axis.value=model.goal[i]});
 const err=Math.max(...Object.values(C.measure(f).hand))*2;
 $('#drift').textContent='Desvio '+format(err)+' px';
}
function cursor(e){
 const r=stage.getBoundingClientRect(),scale=Math.min(r.width/stage.width,r.height/stage.height);
 const [z,x,y]=view();
 return [((e.clientX-r.left-r.width/2)/scale+stage.width/2-x)/z,((e.clientY-r.top-r.height/2)/scale+stage.height/2-y)/z];
}
function save(b,name){
 if(!b)return;const link=document.createElement('a'),u=URL.createObjectURL(b);
 link.href=u;link.download='Iris-'+name;document.body.append(link);link.click();link.remove();
 setTimeout(()=>URL.revokeObjectURL(u),10000);
}
function snapshot(){
 const state={};
 for(const prop of ['now','mode','position','goal','velocity','weights','focus','grip','expression','look'])state[prop]=model[prop];
 return {format:'Iris-NPC/1',pose:model.last.pose,keys:[],seconds:4,loop:true,background:arch?'arch':'clear',color:'#243a42',contact:state};
}
async function restore(file){
 const note=$('#details');
 try{
  if(!file||file.size>100000)throw Error();
  const {format,contact:v}=JSON.parse(await file.text());
  const valid=(a,n,lo,hi)=>Array.isArray(a)&&a.length===n&&a.every(x=>Number.isFinite(x)&&x>=lo&&x<=hi);
  if(format!=='Iris-NPC/1'||!v||!C.modes.some(a=>a[0]===v.mode)||!['base','sage','pajamas'].includes(v.look)||
     !valid(v.weights,5,0,1)||!valid(v.velocity,3,-5000,5000)||!valid(v.goal,3,-50,1024)||!valid(v.position,3,-50,1024)||
     !valid([v.grip],1,0,1)||!valid([v.now],1,0,1e8)||typeof v.focus!=='boolean'||!['rock','cuddle','show','play','awake'].includes(v.expression))throw Error();
  for(const k of ['mode','now','velocity','weights','focus','grip','expression','look'])model[k]=v[k];
  model.goal=C.constrain(v.goal);model.position=C.constrain(v.position);
  $('#wardrobe').value=model.look;$('#follow').checked=model.focus;$('#grip').value=model.grip;
  sync();setPause(true);note.textContent='Pose restaurada. Clique em Continuar para retomar.';
 }catch{note.textContent='Selecione uma pose JSON salva neste teste com o gatinho.'}
}
async function launch(){
 const art=window.IrisArtwork;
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
 const f=data.base.hairFace,rc=ref.getContext('2d',{willReadFrequently:true});rc.scale(2,2);rc.drawImage(f.image,...f.rect);
 data.reference=ref;kit=data;
 for(const [i,[id,label]] of C.modes.entries()){
  const b=document.createElement('button'),no=document.createElement('small');
  b.dataset.id=id;no.textContent=String(i+1);b.append(no,document.createTextNode(label));b.onclick=()=>choose(id);$('#reactions').append(b);
 }
 stage.onpointerdown=e=>{
  if(offset||e.button!==0)return;stage.setPointerCapture(e.pointerId);
  const [x,y]=cursor(e),p=model.position;
  offset=Math.abs(x-p[0])<155&&Math.abs(y-p[1])<163?[x-p[0],y-p[1],e.pointerId]:[0,0,e.pointerId];
  move(x-offset[0],y-offset[1],p[2]);
 };
 stage.onpointermove=e=>{if(offset&&offset[2]===e.pointerId){const [x,y]=cursor(e);move(x-offset[0],y-offset[1],model.goal[2])}};
 stage.onlostpointercapture=()=>offset=null;
 for(const el of axes)el.oninput=()=>move(...axes.map(v=>Number(v.value)));
 $('#center').onclick=()=>move(507,559,0);
 $('#wardrobe').onchange=e=>{model.look=e.target.value;dirty=true};
 $('#markers').onchange=()=>dirty=true;
 $('#grip').oninput=e=>{model.grip=Number(e.target.value);dirty=true};
 $('#follow').onchange=e=>{model.focus=e.target.checked;if(paused)model.weights[4]=+model.focus;dirty=true};
 $('#pause').onclick=()=>setPause(!paused);
 $('#fit').onclick=()=>{full=!full;$('#fit').textContent=full?'Aproximar':'Corpo inteiro';dirty=true};
 $('#back').onclick=()=>{arch=!arch;$('#back').textContent=arch?'Fundo liso':'Estúdio';dirty=true};
 $('#save').onclick=()=>save(new Blob([JSON.stringify(snapshot(),null,2)],{type:'application/json'}),'contato.json');
 $('#savePng').onclick=()=>{
  const c=document.createElement('canvas');c.width=2048;c.height=3072;
  const context=c.getContext('2d',{willReadFrequently:true});context.scale(2,2);C.draw(context,model.last,kit);
  c.toBlob(b=>save(b,'gatinho.png'),'image/png');
 };
 $('#restore').onclick=()=>$('#file').click();
 $('#file').onchange=e=>{restore(e.target.files[0]);e.target.value=''};
 document.onkeydown=e=>{
  if(/^(INPUT|SELECT)$/.test(e.target.tagName)||e.ctrlKey||e.metaKey||e.altKey)return;
  if(/^[1-5]$/.test(e.key))choose(C.modes[Number(e.key)-1][0]);
 };
 document.addEventListener('visibilitychange',()=>{last=0;dirty=true});
 window.IrisContactState=()=>({mode:model.mode,pos:model.last.pos,drift:C.measure(model.last),paused,now:model.now,goal:model.goal,look:model.look});
 sync();$('#preload').hidden=true;render(performance.now());
}
launch().catch(e=>{console.error(e);$('#preload').textContent='Falha ao carregar a Iris.'});
})();
