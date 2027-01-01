/* A single render queue runs pose edits, clip playback and secondary motion.
   The character's authored clip stays at 24 fps. The spring may advance between
   samples, and the queue goes idle after both the clip and the hair settle. */
const hair=new IrisHair(model);
let hairSettings={active:true,strength:1,wind:0};
// Re-evaluating the body also restores the file's baked hair. Reapply the
// solved angles with zero elapsed time on a camera-only or comparison redraw.
// A previous "at rest" result must not drift toward gravity in tiny steps.
const headSlot=16*model.joints.indexOf(model.byName.head);
const headMatrix=model.palette.subarray(headSlot,headSlot+16);
const lastHead=new Float32Array(16);
let asleep=null;
function advanceHair(dt){
 if(viewOriginal)return false;
 const {active,strength,wind}=hairSettings;
 const unchanged=asleep&&current===asleep.frame&&active===asleep.active&&
   strength===asleep.strength&&wind===asleep.wind&&headMatrix.every((v,i)=>v===lastHead[i]);
 const moving=hair.step(unchanged?0:dt,hairSettings);
 if(moving){asleep=null;return true;}
 if(!unchanged){lastHead.set(headMatrix);asleep={active,strength,wind,frame:current};}
 return false;
}
let demoStart=null,lastSample=null,dirty=false,settling=false,lastFit=4.58;
const motionToggle=$('#hairActive'),amountControl=$('#hairAmount'),windControl=$('#hairWind');
const sway=$('#sway');
const signedFlow=v=>{
 const percent=Math.round(100*Math.abs(v));
 return percent?(v<0?'← ':'→ ')+percent+'%':'0%';
};
function syncHair(){
 const {active,strength,wind}=hairSettings;
 motionToggle.disabled=viewOriginal;
 motionToggle.setAttribute('aria-pressed',String(!viewOriginal&&active));
 motionToggle.querySelector('span:last-child').textContent=viewOriginal?'Original':active?'Ativo':'Inativo';
 motionToggle.title=viewOriginal?'Selecione Depois para ajustar o movimento do cabelo.':'Ligar ou desligar a resposta do cabelo ao movimento';
 amountControl.value=String(strength);windControl.value=String(wind);
 amountControl.disabled=windControl.disabled=viewOriginal||!active;
 $('#hairReset').disabled=viewOriginal;
 $('#hairAmountValue').value=Math.round(strength*100)+'%';
 $('#hairWindValue').value=signedFlow(wind);
 amountControl.setAttribute('aria-valuetext',Math.round(strength*100)+' por cento');
 windControl.setAttribute('aria-valuetext',wind===0?'Sem vento':Math.round(Math.abs(wind)*100)+' por cento para a '+(wind<0?'esquerda':'direita'));
}
function resetHair(){
 hairSettings={active:true,strength:1,wind:0};syncHair();refresh();
}
function stopDemo(){
 demoStart=null;sway.disabled=false;sway.querySelector('span').textContent='Balançar';
}
function demoPose(time){
 if(demoStart===null)return edit;
 const seconds=(time-demoStart)/1000;
 // Ease into a glance, look back, nod and settle exactly onto the user pose.
 const knots=[[0,0,0,0],[.41,-31,-6,-4],[1.05,25,8,5],[1.52,-6,11,-2],[1.84,2,-3,1],[2.22,0,0,0]];
 if(seconds>=knots.at(-1)[0]){stopDemo();return edit;}
 const idx=knots.findIndex((q,i)=>i>0&&q[0]>=seconds);
 const a=knots[idx-1],b=knots[idx],u=clamp((seconds-a[0])/(b[0]-a[0])),s=u*u*(3-2*u);
 const body={...edit.body};
 for(const [i,key]of ['yaw','nod','tilt'].entries()){
   const [,lo,hi]=bodyControls[key];
   const base=body[key]||0;
   const offset=a[i+1]+(b[i+1]-a[i+1])*s;
   body[key]=clamp(base+offset,lo,hi);
 }
 return {...edit,body};
}
motionToggle.onclick=()=>{hairSettings.active=!hairSettings.active;syncHair();refresh()};
for(const [key,el,zero]of [['strength',amountControl,1],['wind',windControl,0]]){
 el.oninput=()=>{hairSettings[key]=Number(el.value);syncHair();refresh()};
 el.ondblclick=()=>{el.value=String(zero);el.oninput()};
}
$('#hairReset').onclick=resetHair;
sway.onclick=()=>{
 demoStart=performance.now();sway.disabled=true;sway.querySelector('span').textContent='Balançando…';
 refresh();
};
function requestDraw(){
 if(!renderId&&!document.hidden)renderId=requestAnimationFrame(tick);
}
function refresh(){dirty=true;requestDraw()}
function draw(now=performance.now(),fullResolution=false){
 dirty=false;
 const gap=lastSample===null?0:Math.max(0,(now-lastSample)/1000);
 // Sleeping edits need one normal tick at wake-up. A long idle interval
 // before a new head angle would otherwise discard its initial impulse.
 const dt=!settling&&!playing&&gap>.35?1/60:gap;
 lastSample=now;
 w=Math.max(1,scene.clientWidth);h=Math.max(1,scene.clientHeight);c.phone=w<550;
 if(!pick)$('#hint').textContent=c.phone?'Arraste para girar · Toque nos controles':'Arraste para girar · Roda para zoom · Shift + arraste para mover';
 model.pose(current,demoPose(now));
 settling=advanceHair(dt);
 if(focus)c.center=focusPoint();
 // Leave breathing room beside the bob on portrait viewports. Keep any manual zoom.
 if(focus==='face'&&(c.zoom===4.58||c.zoom===lastFit)){
   const ppm=Math.min(h/(c.phone?2.17:2.08),w/1.17);
   c.zoom=lastFit=Math.min(4.58,w*.855/(.34*ppm));
 }
 cam=cameraBasis(c,w,h);
 const moving=!fullResolution&&(playing||!!drag||demoStart!==null||settling);
 const pixels=moving?1080000:3250000;
 const ratio=Math.min(moving?1.16:Math.max(1.85,Math.min(2.5,devicePixelRatio||1)),Math.sqrt(pixels/(w*h)));
 display.resize(Math.round(w*ratio),Math.round(h*ratio));display.render(cam,ratio);
 guide();updateControls();
 if(playing||settling||demoStart!==null)requestDraw();
}
function setPlay(v){
 playing=Boolean(v);
 playBtn.textContent=playing?'Ⅱ Pausar':'▶ Iniciar';
 playBtn.setAttribute('aria-label',playing?'Pausar animação':'Reproduzir animação');
 if(playing){then=performance.now();elapsed=0}
 refresh();
}
function tick(){
 renderId=0;
 if(document.hidden)return;
 const now=performance.now();
 if(playing){
   elapsed+=Math.min(250,Math.max(0,now-then))*24*(+$('#speed').value)/1000;then=now;
   if(elapsed>=1){
     const count=Math.floor(elapsed);elapsed-=count;current=(current-1+count)%292+1;dirty=true;
   }
 }
 const ready=lastSample===null||now-lastSample>=1000/60-.9;
 if(dirty||settling||demoStart!==null){
   if(ready)draw(now);else requestDraw();
 }else if(playing)requestDraw();
}
document.addEventListener('visibilitychange',()=>{
 if(document.hidden){
   if(renderId)cancelAnimationFrame(renderId);
   renderId=0;lastSample=null;stopDemo();setPlay(false);
 }else refresh();
});
