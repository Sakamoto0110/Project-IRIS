/* One local entry point. The gallery only displays files already on disk. */
(function(){
'use strict';
const el=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s));
const canvas=el('#viewer'),hero=el('#hero'),edge=el('#edge'),content=el('#content'),actions=el('#actions');
const poses=[['neutral','Em repouso'],['hello','Aceno'],['hold','Mão aberta'],['effort','Determinação'],['peace','Vitória'],['why','Dúvida'],['stretch','Alongar'],['bravo','Comemorar'],['point','Olha ali'],['shy','Timidez'],['shock','Surpresa'],['walk','Em movimento'],['proud','Confiante'],['cat','Patinhas']];
const clips=[['finger','Abrir e fechar a mão'],['hi','Acenar'],['listen','Escutar'],['think','Pensar'],['explain','Explicar'],['laugh','Rir'],['surprise','Surpresa'],['rest','Espreguiçar']];
const pairs=['Repouso','Palma aberta','Punho fechado','Aceno','Risada','Preocupação','Piscada','Surpresa','Pensativa','Apoio do peso','Moletom','Pijama'].map((label,i)=>['P'+String(i+1).padStart(2,'0'),label]);
const outfits=[['base','Camiseta'],['sage','Moletom'],['pajamas','Pijama']];
const description={finger:'Observe os dedos se fechando em sequência. Para controlar cada um separadamente, abra o editor e escolha Mãos.',hi:'O punho oscila enquanto a Iris pisca. A cauda se afasta do cotovelo para manter o gesto visível.',listen:'Pequenas mudanças no olhar, nas orelhas, na cauda e na respiração mantêm a pose de descanso.',think:'O indicador encontra o queixo enquanto os olhos e o rosto se voltam para o lado.',explain:'A boca alterna formas a partir das letras de uma frase. A demonstração é silenciosa.',laugh:'As pálpebras, as bochechas e os ombros acompanham a risada.',surprise:'As mãos se abrem e as orelhas se levantam. Os cotovelos dobram durante a subida.',rest:'A Iris dobra os cotovelos antes de levantar os braços para manter as mãos dentro da tela.'};
const samples=[['flat','Frontal · 2D'],['deep','Frontal · 3D'],['greet','Aceno · 2D'],['turn','Aceno · 3D']];
const state={tab:'motion',motion:'finger',pose:'hello',outfit:'base',compare:'P10',kind:'api',sample:'flat',material:'stage'};
function toggled(b,yes){b.classList.toggle('active',yes);b.setAttribute('aria-pressed',String(yes))}
function fit(){
 const panel=el('.stage'),h=panel.clientHeight-el('.under').offsetHeight-14;
 const square=state.tab==='blender'&&state.sample==='turn';
 canvas.style.aspectRatio=square?'1 / 1':'2 / 3';
 canvas.style.height=Math.floor(Math.min(h,(panel.clientWidth-2)*(square?1:1.5)))+'px';
}
function bg(name){
 state.material=name;canvas.className=name==='stage'?'stage-bg':name;
 all('[data-material]').forEach(b=>toggled(b,b.dataset.material===name));
}
function adjust(){
 const v=el('#split').value;edge.style.clipPath='inset(0 '+(100-v)+'% 0 0)';el('#wipe').style.left=v+'%';
}
function preview(file,other){
 hero.src=file;hero.alt=el('#title').textContent;el('#openImage').href=file;
 const both=Boolean(other);for(const s of ['#splitbar','#edge','#wipe','#labels'])el(s).hidden=!both;
 el('#surface').hidden=both;
 if(both){edge.src=other;adjust();canvas.className='stage-bg'}else{edge.removeAttribute('src');bg(state.material)}
 fit();
}
function list(items,key,cls='chooser'){
 const wrap=document.createElement('div');wrap.className=cls;
 items.forEach(([id,title],i)=>{
  const button=document.createElement('button');button.dataset.option=id;
  if(cls==='chooser'){
    const tag=document.createElement('small');tag.textContent=key==='compare'?id:String(i+1).padStart(2,'0');
    button.append(tag);
  }
  button.append(document.createTextNode(title));toggled(button,state[key]===id);
  button.onclick=()=>{state[key]=id;show(true)};wrap.append(button);
 });
 content.append(wrap);
}
function link(text,file,primary=false){
 const a=document.createElement('a');a.href=file;a.textContent=text;if(primary)a.className='main';actions.append(a);
}
function title(k,t,desc){el('#overline').textContent=k;el('#title').textContent=t;el('#intro').textContent=desc}
const label=(list,key)=>list.find(([id])=>key===id)[1];
function show(keep=false){
 const pos=keep?el('.pane').scrollTop:0;
 content.replaceChildren();actions.replaceChildren();
 all('#tabs button').forEach(b=>toggled(b,b.dataset.id===state.tab));
 if(state.tab==='motion'){
  const id=state.motion,prefix='exports/Loops/'+id;
  title('Animação local  ·  5 s  ·  24 fps',label(clips,id),description[id]);
  list(clips,'motion');preview(prefix+'.png');
  link('Testar ao vivo ↗','Actor/index.html',true);link('Gatinho no colo','Contact/index.html');link('Sequência editável',prefix+'.json');
 }else if(state.tab==='poses'){
  const file='exports/Poses/'+state.outfit+'/'+state.pose;
  title('14 poses  ·  3 figurinos  ·  2.048 × 3.072',label(poses,state.pose),'Troque a roupa mantendo o gesto. Cada PNG transparente acompanha uma sessão JSON que pode ser aberta no editor.');
  list(outfits,'outfit','switches');list(poses,'pose');preview(file+'.png');
  link('Abrir editor ↗','Iris/index.html',true);link('Sessão da pose',file+'.json');link('Pasta de imagens','exports/Poses/'+state.outfit+'/');
 }else if(state.tab==='compare'){
  const id=state.compare,api=state.kind==='api',prefix=api?'../upscaled/':'comparisons/Local/';
  const diff={P09:'Observe a mudança na boca.',P10:'Observe o pé à direita da imagem e o ângulo do joelho.',P12:'Compare a largura da calça e o acabamento nas barras.'};
  title('12 pares  ·  '+(api?'Gerações independentes':'Mesmo recorte'),id+' · '+label(pairs,id),api?'A imagem com fundo fica à esquerda. À direita, o recorte foi gerado separadamente e colocado no estúdio vazio. '+(diff[id]||'Deslize para comparar os contornos.'):'O mesmo recorte foi colocado sobre o estúdio vazio. A diferença medida nos 12 pares foi de até 1 em 255 por canal de cor.');
  list([['api','Duas gerações'],['local','Composição local']],'kind','switches');list(pairs,'compare');
  preview(prefix+id+'-alpha.png',prefix+id+'-arch.png');
  link('Ver par analisado',api?'reports/Independent/'+id+'.png':'reports/IndependentLocal/Local'+(1+Math.floor((Number(id.slice(1))-1)/3))+'.png',true);
  link('Imagem com fundo',prefix+id+'-arch.png');
 }else{
  const deep=state.sample==='deep'||state.sample==='turn';
  title('Modelos editáveis · Blender 5.3',deep?'Volume e articulações':'Arte original articulada',deep?'O volume permite movimentos em profundidade. O perfil e as costas são estimativas a partir da A09 frontal. O arquivo de poses abre livre para edição.':'O rig frontal usa a arte da A09 em camadas. Selecione o controle do punho e, nas propriedades, use Pose 2 para abrir a mão ou 3 para fechar.');
  list(samples,'sample');
  const art={flat:'Blender/renders/001-neutral.png',greet:'Blender/renders/024-greeting.png',deep:'Depth/renders/ink-front-1.png',turn:'Depth/renders/ink-medium-35.png'};
  preview(art[state.sample]);
  if(deep){
   link('Girar em 3D ↗','Depth/index.html',true);link('Iris 3D · poses','Depth/Iris-pose.blend');link('Controles','Depth/Controls.png');link('Demonstração','Depth/Iris-depth.blend');link('Modelo GLB','Depth/Iris-depth.glb');link('Vídeo','Depth/Iris-motion.mp4');link('Guia 3D','Depth/README.md');
  }else{
   link('Iris 2D · Blender','Blender/Iris.blend',true);link('Controles','Blender/Controls.png');link('Guia 2D','Blender/README.md');link('Exemplos','Blender/Poses.png');
  }
 }
 el('.pane').scrollTop=pos;
}
all('#tabs button').forEach(b=>b.onclick=()=>{state.tab=b.dataset.id;show()});
all('[data-material]').forEach(b=>b.onclick=()=>bg(b.dataset.material));
el('#split').oninput=adjust;
function slide(e){
 if(state.tab!=='compare')return;
 const b=canvas.getBoundingClientRect();el('#split').value=100*(e.clientX-b.left)/b.width;adjust();
}
canvas.onpointerdown=e=>{if(state.tab==='compare'){canvas.setPointerCapture(e.pointerId);slide(e)}};
canvas.onpointermove=e=>{if(e.buttons===1)slide(e)};
new ResizeObserver(fit).observe(el('.stage'));
show();
})();
