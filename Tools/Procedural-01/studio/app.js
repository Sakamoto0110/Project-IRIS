'use strict';

const $ = id => document.getElementById(id);
const node = (tag, attrs={}, text='') => {
  const el=document.createElement(tag);
  for(const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
  el.textContent=text;
  return el;
};
const glyph = id => '<svg aria-hidden="true"><use href="#'+id+'"/></svg>';
const choices = {
  hairStyle:{
    bob:['Chanel','M9 32 5 30Q1 4 20 4T35 30L31 32M11 31Q7 22 12 16Q18 14 20 9Q22 15 28 16Q33 22 29 31M12 23Q20 40 28 23'],
    pixie:['Pixie','M8 26 4 20 6 14 3 14 11 8 11 5 18 6 26 3 25 7Q37 10 34 21L36 24 30 22V27M10 24 9 18Q16 16 18 11L17 17 25 12 30 20M11 23Q20 41 29 23'],
    ponytail:['Rabo alto','M6 32Q-1 14 11 8Q11 2 21 3L27 6M9 26Q6 9 22 8Q35 8 34 25L30 18 19 14Q17 19 11 20Q10 30 21 34Q30 29 31 23M7 22Q10 26 6 33'],
    braids:['Tranças','M9 23Q5 4 20 4T31 23M11 22Q20 37 29 22M10 18Q18 14 20 9Q23 16 30 17M8 21Q3 23 8 27Q2 28 6 32L4 36M32 21Q37 23 32 27Q38 28 34 32L36 36']
  },
  outfit:{
    blazer:['Blazer','M15 5 7 9 4 25 9 26 12 15 10 26 7 36H33L30 26 28 15 31 26 36 25 33 9 25 5 20 11 15 5ZM13 6 15 12 12 13 20 22 28 13 25 12 27 6M20 11V27M10 26H30M10 31H30M15 26 14 36M25 26 26 36M20 26V36'],
    casual:['Casual','M13 6 2 12 6 21 10 19 10 34H30V19L34 21 38 12 27 6Q20 14 13 6ZM12 7Q20 19 28 7'],
    flight:['Tripulação','M14 5H26V9L34 12 37 34H3L6 12 14 9ZM14 9l6 5 6-5M20 14V34M10 17V34M30 17V34M7 27H33M23 17H27'],
    varsity:['Esporte','M13 6 2 12 6 21 10 19 10 34H30V19L34 21 38 12 27 6 20 12ZM4 17 10 14M30 14 36 17M10 30H30M16 17H23L19 26'],
    atelier:['Ateliê','M12 6 3 13 7 20 11 18 10 34H30L29 18 33 20 37 13 28 6 25 15H15ZM12 6Q20 14 28 6M11 21 15 15H25L29 21M15 22H25V28H15Z']
  }
};
const colors={hair:'Cabelo',eyes:'Olhos',skin:'Pele',fur:'Orelhas e cauda',top:'Parte de cima',bottom:'Parte de baixo',accent:'Detalhes'};
const blazerPalette={top:'#4a4a52',bottom:'#4a4a52',accent:'#7a4ba3'};
const measures={
  heightCm:['Altura',152,188,.5], build:['Porte físico',.90,1.12,.01],
  faceWidth:['Largura do rosto',.93,1.07,.01], eyeSize:['Tamanho dos olhos',.9,1.1,.01],
  earSize:['Tamanho das orelhas',.8,1.2,.01],tailLength:['Comprimento da cauda',.75,1.2,.01]
};
const blank={id:'iris',seed:0,hairStyle:'bob',outfit:'casual',heightCm:170.625,build:1,faceWidth:1,eyeSize:1,earSize:1,tailLength:1,hair:'#a65940',eyes:'#3f8f65',skin:'#f9c8ab',fur:'#9b8c90',top:'#3b7a80',bottom:'#3b3e5b',accent:'#ffd79f'};
let items=[], selected=null, draft={...blank}, busy=false, online=false, waiting='', pending=false;
let exporting='', sunburstAvailable=false;
const drafts=new Map();
const randomInt=(min,max)=>min+Math.floor(Math.random()*(max-min+1));
const pick=values=>values[randomInt(0,values.length-1)];
const title=s=>s==='violeta-api'?'Violeta API':s.replaceAll('-',' ').replace(/^./,c=>c.toUpperCase());
const validId=v=>typeof v==='string'&&/^[a-z][a-z0-9-]{1,30}$/.test(v)&&!/^(aux|nul|prn|con|com[1-9]|lpt[1-9])$/.test(v);
const hex=v=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v);
function validRecipe(d){
  return d && Object.keys(d).every(k=>k==='reference'||Object.hasOwn(blank,k)) && validId(d.id) &&
    (!('reference' in d)||(d.reference==='violeta-sunburst'&&d.outfit==='blazer'&&Object.entries(blazerPalette).every(([k,v])=>String(d[k]).toLowerCase()===v)))&&
    Number.isInteger(d.seed)&&d.seed>=0&&d.seed<=999999&&
    Object.keys(choices).every(k=>typeof d[k]==='string'&&Object.hasOwn(choices[k],d[k]))&&
    Object.keys(colors).every(k=>hex(d[k]))&&
    Object.entries(measures).every(([k,[,a,b]])=>Number.isFinite(d[k])&&d[k]>=a&&d[k]<=b);
}
function nextId(id){
  const root=id.replace(/-\d+$/,'').slice(0,24);
  let i=0,name;
  do{name=root+'-'+String(++i).padStart(2,'0')}while(items.some(it=>it.id===name)||waiting===name);
  return name;
}
function note(msg,err=false){
  $('notice').textContent=msg;
  $('notice').classList.toggle('error',err);
}
function validate(){
  const badId=!validId(draft.id);
  const taken=items.some(it=>it.id===draft.id);
  const badSeed=!Number.isInteger(draft.seed)||draft.seed<0||draft.seed>999999;
  const badColor=Object.keys(colors).find(k=>!hex(draft[k]));
  const missingTexture=!!draft.reference&&!sunburstAvailable;
  $('referenceRow').hidden=!draft.reference&&!sunburstAvailable;
  const valid=validRecipe(draft)&&!taken&&!missingTexture;
  $('id').setAttribute('aria-invalid',badId||taken);
  $('seed').setAttribute('aria-invalid',badSeed);
  $('generate').disabled=!online||busy||pending||!!exporting||!valid;
  $('pixieExport').disabled=!online||busy||pending||!!exporting||!selected;
  $('pixieProfile').disabled=!!exporting;
  $('saveRecipe').disabled=!validRecipe(draft);
  if(badId)note('Use 2 a 31 letras minúsculas, números e hífens. Comece com uma letra.',true);
  else if(taken)note('Já existe uma personagem com esse identificador.',true);
  else if(badSeed)note('Escolha uma semente inteira de 0 a 999999.',true);
  else if(badColor)note('Revise a cor de '+colors[badColor].toLowerCase()+' na aba Cores.',true);
  else if(missingTexture)note('A textura Sunburst está ausente. Desmarque o uniforme da Violeta ou escolha outra roupa.',true);
  else note(selected?'A base continua visível até a nova geração.':'Gere sua primeira personagem para ver o resultado.');
  return valid;
}
function page(key){
  document.querySelectorAll('[data-page]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.page===key));
  document.querySelectorAll('.page').forEach(el=>el.hidden=el.id!==key);
  document.querySelector('.settings').scrollTop=0;
}
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>page(b.dataset.page));
for(const [key,styles] of Object.entries(choices)){
  for(const [id,[label,path]] of Object.entries(styles)){
    const btn=node('button',{type:'button',class:'choice',value:id});
    btn.innerHTML='<svg viewBox="0 0 40 40" aria-hidden="true"><path d="'+path+'"/></svg>'+label;
    if(id==='blazer')btn.title=$('blazerDetails').querySelector('strong').textContent;
    btn.onclick=()=>{draft[key]=id;refreshChoices();validate()};
    $(key).append(btn);
  }
}
function refreshChoices(){
  if(draft.outfit!=='blazer')delete draft.reference;
  $('sunburst').checked=!!draft.reference;
  for(const key of Object.keys(choices))for(const b of $(key).children)b.setAttribute('aria-pressed',b.value===draft[key]);
  $('blazerDetails').hidden=$('blazerPalette').hidden=draft.outfit!=='blazer';
}
$('sunburst').onchange=()=>{
  if($('sunburst').checked){
    draft.reference='violeta-sunburst';
    Object.assign(draft,blazerPalette);
    Object.keys(blazerPalette).forEach(updateColor);
  }else delete draft.reference;
  validate();
};
$('blazerPalette').onclick=()=>{
  Object.assign(draft,blazerPalette);
  Object.keys(blazerPalette).forEach(updateColor);
  validate();
};
for(const [k,label] of Object.entries(colors)){
  const row=node('label',{for:'color-'+k});
  const color=node('input',{id:'color-'+k,type:'color','aria-label':label});
  const text=node('input',{id:'hex-'+k,type:'text',maxlength:7,'aria-label':'Hexadecimal · '+label,spellcheck:false});
  const chip=node('button',{id:'chip-'+k,type:'button',title:label,'aria-label':label});
  chip.onclick=()=>{page('colors');color.focus()};
  color.oninput=()=>{draft[k]=color.value;updateColor(k);validate()};
  text.oninput=()=>{draft[k]=text.value;updateColor(k);validate()};
  text.onblur=()=>{if(/^[0-9a-f]{6}$/i.test(text.value)){draft[k]='#'+text.value;updateColor(k);validate()}};
  row.append(color,label,text);$('colors').append(row);$('palette').append(chip);
}
function updateColor(k){
  const value=draft[k];
  if(draft.reference&&k in blazerPalette&&value.toLowerCase()!==blazerPalette[k]){
    delete draft.reference;
    $('sunburst').checked=false;
  }
  $('hex-'+k).value=value;
  $('hex-'+k).setAttribute('aria-invalid',!hex(value));
  if(hex(value)){
    $('color-'+k).value=value;
    $('chip-'+k).style.setProperty('--chip', value);
  }
}
for(const [k,[label,min,max,step]] of Object.entries(measures)){
  const row=node('label',{for:k});
  const slider=node('input',{id:k,type:'range',min,max,step,'aria-label':label});
  const value=node('output',{id:'val-'+k,for:k});
  slider.oninput=()=>{draft[k]=slider.valueAsNumber;updateRange(k);validate()};
  row.append(label,value,slider);$('body').append(row);
}
function updateRange(k){
  $(k).value=draft[k];
  $('val-'+k).textContent=k==='heightCm'?draft[k].toLocaleString('pt-BR')+' cm':Math.round(draft[k]*100)+'%';
}
$('id').oninput=()=>{draft.id=$('id').value;validate()};
$('seed').oninput=()=>{draft.seed=$('seed').valueAsNumber;validate()};
function fill(recipe){
  draft={...recipe};$('id').value=draft.id;$('seed').value=draft.seed;
  refreshChoices();
  Object.keys(colors).forEach(updateColor);
  Object.keys(measures).forEach(updateRange);
  validate();
}
function reset(){
  const r=selected?.recipe||blank;
  fill({...r,id:selected?nextId(r.id):blank.id});
}
$('reset').onclick=reset;
$('random').onclick=()=>{
  const hair=pick(['#482333','#e7c99d','#28253c','#542a22','#ab5540','#b57299','#54446b','#afc5de','#37908e']);
  const [top,bottom,accent]=pick([['#2e7273','#233852','#deb371'],['#87434e','#3c223e','#ffcfa0'],['#af8244','#242c38','#f3dca1'],['#4a567d','#202638','#adede6'],['#86517e','#392d4d','#fbc6aa'],['#475b3b','#3a2f2b','#f3b283'],['#cf7861','#55343a','#fffaa8']]);
  const r={id:draft.id,seed:randomInt(0,999999),hairStyle:pick(Object.keys(choices.hairStyle)),outfit:pick(Object.keys(choices.outfit)),
    hair,eyes:pick(['#337f76','#975998','#bf8745','#3c7eba','#648042']),skin:pick(['#f9c8ab','#c28869','#ffdac1','#f5ba95','#915846','#d89572']),fur:pick([hair,'#dcba9c','#7a6266']),top,bottom,accent};
  for(const [k,[,a,b,step]] of Object.entries(measures))r[k]=Number((a+step*randomInt(0,Math.round((b-a)/step))).toFixed(2));
  fill(r);
};
$('loadRecipe').onclick=()=>$('json').click();
$('json').onchange=async()=>{
  const file=$('json').files[0];if(!file)return;
  try {
    if(file.size>32768)throw Error();
    const r=JSON.parse(await file.text());
    if(!validRecipe(r))throw Error();
    if(items.some(it=>it.id===r.id))r.id=nextId(r.id);
    fill(r);note('Receita carregada. Confira os valores antes de gerar.');
  }catch{note('Escolha uma receita JSON válida do estúdio.',true)}
  $('json').value='';
};
$('saveRecipe').onclick=()=>{
  if(!validRecipe(draft))return;
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(draft,null,2)],{type:'application/json'}));
  link.download=draft.id+'.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
function toggle(id,cls){
  $(id).setAttribute('aria-pressed',$('stage').classList.toggle(cls));
}
$('contrast').onclick=()=>toggle('contrast','dark');
$('zoom').onclick=$('model').onclick=()=>toggle('zoom','close');
$('pixieProfile').onchange=showPixie;
function pixiePackage(actor,profile){
  actor.packages??={};
  return actor.packages[profile]??={url:actor.profiles?.[profile]||(profile==='original'?actor.pixie:null)};
}
function showPixie(){
  const actor=selected, action=$('pixieExport'), link=$('pixieDownload');
  $('pixie').hidden=!actor;
  link.removeAttribute('href');
  link.hidden=true;
  if(!actor)return;
  const pkg=pixiePackage(actor,$('pixieProfile').value);
  const working=exporting===actor.id;
  const ready=pkg.url&&!working;
  action.hidden=!!ready;
  action.classList.toggle('working',working);
  action.querySelector('span').textContent=working?'Exportando…':'Exportar para Pixie';
  $('pixieName').textContent=title(actor.id)+' · versão salva';
  $('pixieName').title=actor.id;
  let status='Modelo e animações em ZIP';
  if(ready){
    link.href=pkg.url;
    link.hidden=false;
    link.download=pkg.url.split('/').pop();
    status=pkg.details||'Pacote pronto para baixar';
  }else if(exporting){
    status=working?'Preparando o pacote local…':'Exportação em andamento para '+title(exporting)+'…';
  }else if(pkg.error)status=pkg.error;
  $('pixieState').classList.toggle('error',!!pkg.error&&!exporting);
  $('pixieState').textContent=status;
}
$('pixieExport').onclick=async()=>{
  if(!online||!selected||exporting||busy||pending)return;
  // The editor describes a future variation. Export the saved base and
  // keep the result attached to it even if another actor is selected.
  const actor=selected, id=actor.id, profile=$('pixieProfile').value;
  const pkg=pixiePackage(actor,profile);
  const request=profile==='original'?{id}:{id,profile};
  const filename=id+'-pixie'+(profile==='original'?'':'-'+profile)+'.zip';
  exporting=id;
  pkg.error='';
  showPixie();validate();
  try{
    const response=await fetch('api/pixie',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)});
    const data=await response.json();
    if(!response.ok){
      pkg.error=String(data.error||'Falha na exportação. Tente novamente.').slice(0,240);
    }else{
      if(data.id!==id||data.url!=='files/'+id+'/'+filename||!(data.bytes>0))throw Error();
      const size=(data.bytes/1048576).toLocaleString('pt-BR',{maximumFractionDigits:1});
      pkg.url=data.url;
      pkg.details=data.joints+' juntas · '+data.clips+' animações · '+size+' MiB';
    }
  }catch{
    pkg.error='Não foi possível confirmar a exportação. Confira o serviço local e tente novamente.';
  }finally{
    exporting='';
    showPixie();validate();
  }
};
function select(item){
  // A finished generation consumes its draft. Coming back to that source
  // should start another variation instead of offering an occupied ID.
  if(selected){
    if(waiting&&draft.id===waiting&&item?.id===waiting)drafts.delete(selected.id);
    else drafts.set(selected.id,{...draft});
  }
  selected=item;
  showPixie();
  $('selected').textContent=item?title(item.id):'—';
  $('selected').title=item?.id||'';
  $('model').hidden=!item?.preview;
  $('empty').hidden=!!item?.preview;
  $('empty').textContent=item?'Imagem indisponível':'Seu elenco começa aqui';
  $('zoom').disabled=!item?.preview;
  if(item?.preview){
    $('model').alt='Personagem '+item.id;
    $('model').src=item.preview;
  }
  $('viewer').hidden=!item?.viewer;
  if(item?.viewer)$('viewer').href=item.viewer;
  $('files').replaceChildren();
  for(const [k,label] of [['preview','PNG'],['glb','GLB'],['blend','BLEND'],['pack','ZIP do estudo']]){
    if(!item?.[k])continue;
    const link=node('a',{href:item[k],download:'',title:'Baixar '+label},label);
    if(k==='pack')link.setAttribute('data-pack','');
    $('files').append(link);
  }
  for(const b of $('list').children)b.setAttribute('aria-pressed',b.value===item?.id);
  if(item&&drafts.has(item.id)){
    const previous=drafts.get(item.id);
    if(items.some(other=>other.id===previous.id))previous.id=nextId(item.id);
    fill(previous);
  }else reset();
}
$('model').onerror=()=>{$('model').hidden=true;$('empty').hidden=false};
function displayList(){
  $('total').textContent=items.length;$('list').replaceChildren();
  for(const item of items){
    const b=node('button',{type:'button',value:item.id,title:item.id});
    const thumb=node('span',{class:'thumb'});
    if(item.preview)thumb.append(node('img',{src:item.preview,alt:''}));
    const meta=node('span',{class:'meta'});
    meta.append(node('b',{},title(item.id)),node('span',{},choices.hairStyle[item.recipe.hairStyle][0]+' · '+choices.outfit[item.recipe.outfit][0]));
    b.append(thumb,meta);b.insertAdjacentHTML('beforeend',glyph('check'));
    b.onclick=()=>{if(selected?.id!==item.id)select(item)};$('list').append(b);
  }
}
function connect(state,label){
  $('connection').dataset.state=state;
  $('connection').querySelector('span').textContent=label;
}
let timer;
function progress(stage){
  $('stageState').hidden=!busy;
  $('stageState').textContent=stage||'Gerando no Blender…';
  $('generate').classList.toggle('working',busy);
  $('generate').querySelector('span').textContent=busy?'Gerando…':'Gerar personagem';
  connect(busy?'waiting':'ok',busy?'Geração em andamento':'Execução local');
  for(const el of $('editor').elements)if(el.id!=='generate')el.disabled=busy;
  validate();
}
async function get(path){
  const r=await fetch('api/'+path,{cache:'no-store'});
  if(!r.ok)throw Error();
  return r.json();
}
function offline(){
  online=false;
  $('reload').hidden=false;
  $('generate').disabled=true;
  $('pixieExport').disabled=true;
  $('stageState').hidden=true;
  if(!items.length)$('empty').textContent='Conecte o estúdio local para acessar o elenco.';
  connect('offline','Sem conexão');
  note('Não foi possível acessar o serviço local.',true);
}
async function refresh(){
  clearTimeout(timer);
  try{
    const data=await get('library');
    if(data.defaultRecipe){
      delete blank.reference;
      Object.assign(blank,data.defaultRecipe);
    }
    sunburstAvailable=data.sunburst!==false;
    document.querySelector('#blazerDetails a').hidden=!sunburstAvailable;
    items=data.items;busy=!!data.busy;online=true;$('reload').hidden=true;
    displayList();
    const created=items.find(i=>i.id===waiting);
    const result=created||items.find(i=>i.id===selected?.id)||items.find(i=>i.id==='violeta-api')||items.find(i=>i.id==='violeta')||items[0]||null;
    select(result);
    progress();
    if(busy){timer=setTimeout(poll,950);return}
    if(created){
      $('list').querySelector('[aria-pressed="true"]')?.scrollIntoView({block:'nearest',inline:'nearest'});
      note('Personagem gerada e adicionada ao elenco.');
    }else if(waiting)note('Essa geração não está disponível. Tente novamente.',true);
    waiting='';
  }catch{offline()}
}
async function poll(){
  try{
    const data=await get('status');
    if(data.busy){busy=true;progress(data.stage);timer=setTimeout(poll,1150);return}
    if(data.error&&waiting){
      busy=false;waiting='';progress();note(String(data.error).slice(0,230),true);
    }else await refresh();
  }catch{offline()}
}
$('reload').onclick=refresh;
$('editor').onsubmit=async event=>{
  event.preventDefault();
  if(!online||busy||pending||exporting||!validate())return;
  pending=true;validate();
  const submitted={...draft};
  try{
    const r=await fetch('api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(submitted)});
    const data=await r.json();pending=false;
    if(!r.ok){validate();note(String(data.error||'Revise a receita.').slice(0,220),true);return}
    waiting=data.id||submitted.id;busy=true;progress('Preparando '+title(waiting)+'…');
    timer=setTimeout(poll,1000);
  }catch{pending=false;offline()}
};
fill(blank);
refresh();
