'use strict';
function install(){
 const $=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s));
 const scene=$('#scene'),ctx=scene.getContext('2d'),o=$('#overlay');
 const counters={actions:0,buttons:0,sliders:0,checks:0,visible:0,poseSwitches:0,wardrobe:0,playbacks:0,animationSamples:0,pins:0,face:0,hands:0,changesOfView:0,referenceReplays:0,canvasSamples:0};
 const misses=[],looks={},moods={},gestures={},costs=new Uint32Array(500);
 const fail=(id,detail)=>{if(misses.length<30)misses.push({i:counters.actions,id,detail});if(misses.length>=30)throw Error('Assertion storm: '+JSON.stringify(misses[0]))};
 const check=(value,id,detail)=>{counters.checks++;if(!value)fail(id,detail)};
 function click(s){
   const el=typeof s==='string'?$(s):s;
   if(!el||el.disabled){fail('action-unavailable',String(s));return false}
   el.click();counters.buttons++;return true;
 }
 const toggle=(e,on)=>{if(e.classList.contains('active')!==on)click(e)};
 const pose=id=>{click('[data-pose="'+id+'"]');counters.poseSwitches++};
 const tab=id=>click('[data-tab="'+id+'"]');
 const back=id=>click('[data-bg="'+id+'"]');
 function select(v){$('#look').value=v;$('#look').dispatchEvent(new Event('change',{bubbles:true}));counters.wardrobe++}
 function slider(sel,v){
  const el=$(sel);if(!el){fail('missing-slider',sel);return}
  el.value=String(v);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));counters.sliders++;
 }
 const wait=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())));
 const inc=(table,k)=>table[k]=(table[k]||0)+1;
 let initial='',replay=0,seed=3092926;const ran=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
 const alpha=([x,y])=>ctx.getImageData(Math.round(x),Math.round(y),1,1).data[3];
 const checksum=()=>{
   const d=ctx.getImageData(355,40,312,311).data;let a=2166136261;
   for(let i=0;i<d.length;i+=3)a=Math.imul(a^d[i],16777619)>>>0;
   return String(a);
 };
 function playback(){click('#play');counters.playbacks++}
 async function act(){
  const t0=performance.now(),i=counters.actions,h=i%64,k=Math.floor(i/64),dir=k%2?'R':'L';
  if(h===0){click('#reset');back('clear');tab('body');toggle($('#idle'),false);toggle($('#guides'),false);click('[data-camera=full]')}
  else if(h<5){
   if(h===1){click('#pin-ankleL');click('#pin-ankleR');counters.pins+=2}
   slider('#field-y',25+h*4);slider('#field-x',Math.round(40*ran()-20));
  }else if(h===5){
   click('#reset');select(['base','sage','pajamas'][k%3]);pose(IrisRig.examples[k%IrisRig.examples.length].id);
   tab('face');back(k%2?'clear':'arch');
  }else if(h<18){
   const mood=IrisFace.presets[(h+k*3)%IrisFace.presets.length].id;
   click('#inspector [data-value="'+mood+'"]');counters.face++;
   const sound=IrisFace.visemes[(k+h)%IrisFace.visemes.length].id;
   click('#inspector [data-value="'+sound+'"]');
   slider('#field-gazeX',ran()*2-1);slider('#field-gazeY',ran()*2-1);
   slider('#field-blinkLeft',ran());slider('#field-browRight',ran()*2-1);
   if($('#field-yaw')){slider('#field-yaw',Math.round(18*ran()-9));slider('#field-pitch',Math.round(10*ran()-5))}
   if(h===6)click('[data-camera=face]');
   if(h===14)click('[data-camera=full]');
   check(IrisLab.state().pose.face.preset===mood,'face-preset',mood);inc(moods,mood);
  }else if(h<31){
   if(h===18){click('[data-camera="'+dir+'"]');counters.changesOfView++}
   const code=IrisHands.presets[(k+h)%IrisHands.presets.length].id;
   click('#inspector [data-value="'+code+'"]');counters.hands++;
   click('#inspector [data-value="'+((k+h)%2?'palm':'back')+'"]');
   for(let j=0;j<5;j++)slider('#field-digit'+j,ran());
   slider('#field-turn',ran());slider('#field-spread',ran());
   check(IrisLab.state().pose[dir].preset===code,'hand-preset',code);inc(gestures,dir+code);
  }else if(h<38){
   if(h===31){click('[data-camera=full]');tab('body');toggle($('#guides'),true);back('solid')}
   slider('#field-upper'+dir,Math.round(ran()*156-78));slider('#field-flex'+dir,Math.round(ran()*300-150));
   slider('#field-tip',Math.round(ran()*220-110));slider('#field-torso',Math.round(ran()*16-8));
   slider('#field-knee'+dir,Math.round(ran()*90-45));slider('#field-head',ran()*44-22);
   if($('#field-yaw')){slider('#field-yaw',Math.round(18*ran()-9));slider('#field-pitch',Math.round(10*ran()-5))}
  }else if(h===38){
   toggle($('#guides'),false);tab('motion');back('clear');
   click(all('#inspector button').find(b=>b.textContent.startsWith('Exemplo')));
   slider('#field-duration',3.2);toggle($('#idle'),true);playback();
  }else if(h<45){
   counters.animationSamples++;
   check(+$('#scrub').value>=0&&+$('#scrub').value<=1,'playback-range');
  }else if(h===45){
   if($('#play').textContent==='Pausar')playback();
   toggle($('#idle'),false);slider('#scrub',ran());
  }else if(h===46){
   click(all('#inspector button').find(b=>b.textContent==='+ Quadro'));check(IrisLab.state().keys.length===5,'insert-key');
  }else if(h===47){
   click(all('#inspector button').find(b=>b.textContent==='Excluir'));check(IrisLab.state().keys.length===4,'remove-key');
  }else if(h===48){
   tab('body');const before=JSON.stringify(IrisLab.state());click('#undo');click('#redo');
   check(JSON.stringify(IrisLab.state())===before,'undo-redo');
  }else{
   const id=IrisRig.examples[(h-49+k)%IrisRig.examples.length].id;
   select(['base','sage','pajamas'][(h+k)%3]);pose(id);back(['arch','clear','solid'][(h+k)%3]);
  }
  await wait();const q=IrisLab.live(),p=IrisLab.points(),state=IrisLab.state();
  inc(looks,q.look);
  check(Object.values(q.body).every(Number.isFinite)&&Object.values(p).flat(3).every(Number.isFinite),'finite-rig');
  check(JSON.stringify(IrisLab.validate(state).pose)===JSON.stringify(state.pose),'serialization');
  if(h===0){
   const sum=checksum();if(initial==='')initial=sum;replay++;check(sum===initial,'neutral-checksum',[sum,initial]);counters.referenceReplays++;
  }
  if(h>0&&h<=4){
   check(IrisBones.metric(p.ankleL,[581,1336])<.02&&IrisBones.metric(p.ankleR,[416,1336])<.02,'pins-stability');
  }
  if(h<6||h>=14&&h<18||h>=31){
    const bg=state.background;
    if(bg!=='clear')check(alpha([0,0])===255,'opaque-backdrop');
    if(p.face[0]>1&&p.face[0]<1023&&p.face[1]>1&&p.face[1]<1535){
     check(alpha(p.face)>240,'visible-head',p.face);counters.visible++;
    }
    counters.canvasSamples++;
  }
  check(document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight,'fits-screen');
  const dt=performance.now()-t0;costs[Math.min(499,Math.ceil(dt))]++;counters.actions++;
  return {dt,i,issues:misses.length};
 }
 window.cycleRigTest={act,report:()=>{
  const pct=level=>{let n=0;for(let j=0;j<costs.length;j++){n+=costs[j];if(n>=counters.actions*level)return j}return 500};
  return {initial,counters,looks,gestures,moods,misses,p50Ms:pct(.50),p95Ms:pct(.95),p99Ms:pct(.99),dom:document.getElementsByTagName('*').length,jsMiB:(performance.memory?.usedJSHeapSize||0)/1048576};
 }};
}
module.exports={install};
