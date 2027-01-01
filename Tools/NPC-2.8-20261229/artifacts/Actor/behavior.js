/* Offline performance controller. Outputs ordinary Iris-NPC poses.
   Speech is a grapheme-to-shape timing approximation for silent previews.
   No speech synthesis, network, recording or audio input. */
(function(root){
'use strict';
const R=root.IrisRig,F=root.IrisFace,H=root.IrisHands,K=root.IrisBones;
const tau=2*Math.PI;
const labels=[
  ['listen','Escutar','Sorriso leve, postura relaxada'],
  ['hi','Cumprimentar','Aceno e piscadinha'],
  ['finger','Mão aberta e fechada','Flexão progressiva dos dedos'],
  ['think','Pensar','Indicador no queixo'],
  ['explain','Explicar','Gesto com a palma da mão'],
  ['laugh','Rir','Bochechas, olhos e ombros'],
  ['surprise','Surpreender-se','Mãos levantadas e orelhas atentas'],
  ['rest','Espreguiçar','Braços acima dos ombros']
];
function describe(text,speed=1){
 const clean=String(text||'').slice(0,320).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase();
 const rate=Number.isFinite(speed)?K.clamp(speed,.55,1.8):1;
 const channels={A:'A',E:'E',I:'I',O:'O',U:'U',Y:'I',M:'M',B:'M',P:'M',F:'F',V:'F',L:'L',T:'L',D:'L',N:'L'};
 const out=[];let t=0;
 for(const c of clean){
  const id=channels[c]||'rest';
  const length=(/[.,!?]/.test(c)?.24:/\s/.test(c)?.07:id==='rest'?.043:/[AEIOU]/.test(c)?.116:.072)/rate;
  out.push({id,c,t,end:t+length});t+=length;
 }
 return {steps:out,duration:t};
}
function shapeAt(track,t){
 if(!track||t<0||t>=track.duration)return {id:'rest',strength:0};
 let i=0,j=track.steps.length-1;
 while(i<j){const m=(i+j)>>1;if(track.steps[m].end>t)j=m;else i=m+1}
 const cue=track.steps[i],a=(t-cue.t)/(cue.end-cue.t);
 const strength=cue.id==='rest'?0:Math.min(1,.32+3.5*Math.min(a,1-a));
 return {id:cue.id,strength};
}
function mouth(face,shape){
 if(shape.id==='rest'||!shape.strength)return face;
 const from=F.resolve(face),to=F.resolve({viseme:shape.id});
 const r={...face};
 for(const d of F.controls.filter(d=>d.group==='Boca')){
  const w=shape.strength*(d.id==='smile'?.48:.89);
  r[d.id]=from[d.id]+(to[d.id]-from[d.id])*w;
 }
 r.viseme=shape.id;return r;
}
const smooth=u=>{u=K.clamp(u,0,1);return u*u*(3-2*u)};
const blink=(s,t,d=.105)=>smooth(1-Math.abs(s-t)/d);
function behavior(id,phase,look='base'){
 const t=K.clamp(Number.isFinite(phase)?phase:0,0,1);
 const cycle=Math.sin(t*tau);
 let q=R.example('neutral');q.face={preset:'smile'};
 switch(id){
  case 'hi':
   q=R.example('hello');q.body.handL=-4+17*Math.sin(t*tau*2);q.body.flexL+=3*cycle;
   q.face.blinkRight=blink(t,.57,.09);q.body.liftL=3+2*cycle;
   break;
  case 'finger':{
    q=R.example('hold');q.body.upperR=41;q.body.flexR=121;
    q.body.handR=18+5*cycle;q.body.yaw=-8;q.face={preset:'smile',gazeX:-.66,gazeY:-.16};
    const closed=t<.5?smooth((t-.08)/.3):1-smooth((t-.57)/.30);
    const curl=[.26,.13,.08,.04,0].map((delay,i)=>smooth((closed-delay)/(1-delay)));
    q.R=H.resolve({preset:'open',side:'R',palm:true,fingers:curl,spread:.84*(1-closed)+.10,turn:.09*closed});
    break;
  }
  case 'think':
    Object.assign(q.body,{head:2+cycle*2,upperL:8,flexL:159.25,handL:10.75,yaw:10,pitch:-2,earL:4});
    q.L=H.resolve({side:'L',preset:'point'});q.front='L';q.face={preset:'curious',gazeX:.64,gazeY:-.42};
    break;
  case 'explain':
    q=R.example('why');Object.assign(q.body,{upperR:7,flexR:0,handR:0,upperL:-29,flexL:-94+6*cycle,handL:-7-6*cycle,yaw:3,head:-3});
    q.face={preset:'smile',browRight:.48};q.R=H.resolve({preset:'relaxed',side:'R'});
    break;
  case 'laugh':
    q.face={preset:'laughing',mouthOpen:.7+.23*Math.sin(4*t*tau)};q.body.pitch=-3;
    q.body.head=6+1.4*cycle;q.body.liftL=q.body.liftR=6+4*Math.sin(4*t*tau);
    q.body.earL=9;q.body.earR=-9;q.body.breath=.45*Math.sin(t*tau*4);
    break;
  case 'surprise':
    q=R.example('shock');q.body.pitch=-4+cycle;q.body.head=-4;q.body.liftR=4;q.body.liftL=4;
    break;
  case 'rest':
    q=R.example('stretch');q.body.head=1+3*cycle;q.body.nod=-3;q.face={preset:'sleepy',blinkLeft:.91,blinkRight:.91};
    break;
  default:
    q.body.earL=3*Math.sin(t*tau*2);q.body.earR=-2*cycle;q.body.head=1+.8*cycle;
    q.body.yaw=2*cycle;q.body.pitch=1.2*Math.sin(t*tau*2);q.face={preset:'smile',gazeX:.15*cycle};
 }
 q.look=look;
 return R.clean(q);
}
function clip(id,seconds,length,look,track){
 const p=K.clamp(seconds/length,0,1),neutral=behavior('listen',p,look);
 // Raise and lower using distinct shoulder/elbow timing; hand travel leads
 // the elbow on the way down. Avoid interpolating Euler angles through a flip.
 const enter=smooth((p-.04)/.19),exit=smooth((.96-p)/.20),blend=Math.min(enter,exit);
 const v=behavior(id,K.clamp((p-.215)/.56,0,1),look),q=R.mix(neutral,v,blend);
 if(['hi','finger','surprise','explain'].includes(id)){
  for(const s of K.S){
   const t=p<.5?smooth((p-.10)/.135):smooth((.90-p)/.14);
   q.body['upper'+s]=v.body['upper'+s]*t;
   q.body['hand'+s]=v.body['hand'+s]*blend;
  }
 }
 if(id==='rest'){
   // Fold the elbows before lifting the upper arms. Avoid a straight
   // horizontal sweep beyond the sides of the portrait frame.
   const shoulder=127*Math.pow(blend,2.32);
   const fore=blend<.36?142*smooth(blend/.36):142-15*smooth((blend-.36)/.64);
   q.body.upperR=shoulder;q.body.upperL=-shoulder;
   const clearance=19*smooth((shoulder-40)/40)*smooth((127-shoulder)/23);
   q.body.flexR=fore+clearance-shoulder;q.body.flexL=-q.body.flexR;
 }
 const f=F.resolve(q.face);
 q.body.breath+=.54*Math.sin(tau*p);
 q.body.tip+=8*Math.sin(tau*p*2);q.body.sway+=4.5*Math.sin(tau*p);
 const b=Math.max(blink(p,.165,.031),blink(p,.839,.035));
 for(const k of ['blinkLeft','blinkRight'])q.face[k]=f[k]+(1-f[k])*b;
 if(track)q.face=mouth(q.face,shapeAt(track,seconds));
 return R.clean(q);
}
// Keep both fingertip arcs in the portrait frame even when the user
// interrupts a gesture midway. In the medium shot we track the hands and face,
// in the full shot the camera only pulls back if the pose exceeds the stage.
function camera(pose,medium=false) {
 const geom=K.forward(pose.body),p=geom.p,a=geom.a;
 let x0=p.face[0]-170,x1=p.face[0]+170,y0=p.face[1]-164;
 for(const s of K.S){
  const wrist=p['wrist'+s],angle=a['hand'+s];
  for(const [distance,r] of [[0,23],[62,66],[98,51],[115,23]]){
   const pt=K.add(wrist,K.rot([0,distance],angle));
   x0=Math.min(x0,pt[0]-r);x1=Math.max(x1,pt[0]+r);y0=Math.min(y0,pt[1]-r);
  }
  const e=p['elbow'+s];
  x0=Math.min(x0,e[0]-36);x1=Math.max(x1,e[0]+36);
 }
 const ext=Math.max(512-x0,x1-512,1);
 const safe=Math.min(490/ext,(1455-22)/Math.max(1,1455-y0));
 const z=medium?Math.min(1.55,safe):Math.min(1,safe);
 const x=512*(1-z),y=z<1?1455*(1-z):Math.max(0,22-y0*z);
 return {z,x,y};
}
class Player{
 constructor(){
  this.id='listen';this.look='base';this.now=0;this.changeTime=0;this.focus=[0,0];
  this.eyes=[0,0];this.head=[0,0];this.last=behavior(this.id,0);this.from=this.last;
  this.track=null;this.spoken=0;this.shape='rest';this.phase=0;
 }
 change(id){
   if(!labels.some(x=>x[0]===id))return;
   this.from=R.clean(this.last);this.id=id;this.changeTime=this.now;
 }
 say(text,speed=1){this.track=describe(text,speed);this.spoken=this.now}
 tick(delta){
  const dt=Number.isFinite(delta)?K.clamp(delta,0,.1):0;this.now+=dt;
  const age=this.now-this.changeTime,period=this.id==='finger'?3.15:3.85;
  this.phase=(age/period)%1;
  const target=behavior(this.id,this.phase,this.look);
  const q=R.mix(this.from,target,smooth(age/.58));q.look=this.look;
  for(let i=0;i<2;i++){
    const u=Number.isFinite(this.focus[i])?K.clamp(this.focus[i],-1,1):0;
    this.eyes[i]+=(u-this.eyes[i])*(1-Math.exp(-dt*17));
    this.head[i]+=(u-this.head[i])*(1-Math.exp(-dt*4.5));
  }
  q.body.yaw=K.clamp(q.body.yaw+this.head[0]*8,-12,12);
  q.body.pitch=K.clamp(q.body.pitch+this.head[1]*5,-8,8);
  const f=F.resolve(q.face);
  q.face.gazeX=K.clamp(f.gazeX+this.eyes[0]*.83,-1,1);
  q.face.gazeY=K.clamp(f.gazeY+this.eyes[1]*.74,-1,1);
  const v=shapeAt(this.track,this.now-this.spoken);
  q.face=mouth(q.face,v);this.shape=v.id;
  this.last=R.clean(R.animate(q,this.now));
  return this.last;
 }
}
root.IrisPerformance=Object.freeze({labels,Player,clip,behavior,describe,shapeAt,mouth,camera});
})(typeof window!=='undefined'?window:globalThis);
